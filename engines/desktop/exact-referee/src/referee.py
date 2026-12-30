"""Desktop exact delivered-vector referee, version 1. No submitted code runs.
Single head, 64 BF16 coordinates, exact scale 1. Returned values are widened
little-endian binary64 words. Accuracy alone grants no proof or runtime credit.
"""
import hashlib, math, os, struct
from functools import lru_cache
from pathlib import Path

FORMATS=('FP64','FP32','BF16')
SCORE=1<<266                 # all BF16 dot products are integer multiples of 1/SCORE
VALUE_SHIFT=1074-133         # BF16 → binary64 least-subnormal units
BUDGET=(128,256,512,1024,2048,4096)
def need(ok,text):
    if not ok:raise ValueError(text)
def sha(b):return hashlib.sha256(b).hexdigest()
def store(p,x):
    with p.open('xb') as f:
        f.write(x);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==x,'readback')
@lru_cache(65536)
def bf(u):
    """Finite BF16 value in units 2**-133, no float operations."""
    e=(u>>7)&255
    need(e!=255,'nonfinite BF16 input')
    return ((u&127)+128*(e!=0))*(1<<max(e-1,0))*(-1 if u>>15 else 1)
def decode(z,mode):
    """All 64 output words in units 2**-1074. Verify requested format exactly."""
    need(mode in FORMATS and len(z)==512,'format or vector length')
    q=[]
    for w in struct.unpack('<64Q',z):
        e=(w>>52)&2047
        need(e!=2047,'nonfinite returned value')
        m=((w&((1<<52)-1))+((1<<52) if e else 0))<<max(0,e-1)
        if m and mode!='FP64':
            p,minimum=(24,-149) if mode=='FP32' else (8,-133)
            shift=max(1074+minimum,m.bit_length()-p)
            need(m.bit_length()-1<=1074+127 and ((m>>shift)<<shift)==m,'wrong requested precision')
        q.append(-m if w>>63 else m)
    return tuple(q)
def group(src):
    """Q[64], K[T,64], V[T,64] in contiguous BF16 little endian."""
    need(len(src)>=384 and (len(src)-128)%256==0,'input geometry')
    n=(len(src)-128)//256
    q=[bf(w) for w in struct.unpack_from('<64H',src)]
    kv=memoryview(src)[128:]
    out={}
    def rows(a):return struct.iter_unpack('<64H',a)
    for k,v in zip(rows(kv[:128*n]),rows(kv[128*n:]),strict=True):
        score=sum(qi*bf(ki) for qi,ki in zip(q,k,strict=True))
        pair=out.setdefault(score,[0,[0]*64]);pair[0]+=1
        for i,x in enumerate(v):pair[1][i]+=bf(x)
    return canonical(out)
def canonical(groups):
    return tuple(sorted(((s,n,tuple(v)) for s,(n,v) in groups.items()),reverse=True))
def ceil(a,b):return -(-a//b)
@lru_cache(2048)
def bound(g,p):
    """Outward integer endpoints of 2**p exp(-g 2**-266), g nonnegative."""
    need(g>=0 and p>0,'range')
    d=1<<p
    if g==0:return d,d
    if g>=p*SCORE:return 0,1         # Euler's number is strictly greater than 2
    k=max(0,(8*g-1).bit_length()-266)
    den=SCORE<<k
    need(0<g*8<=den,'scale')
    # Terms decrease on [0,1/8]. Odd partial sums are lower, even are upper.
    guard=k+16;w=d<<guard
    a=b=lo=hi=w
    for i in range(1,p+guard+4):
        a=(a*g)//(i*den);b=ceil(b*g,i*den)
        if i&1:
            upper=hi;lo-=b;hi-=a
            if b<=1:break
        else:
            lo+=a;hi+=b
    else:raise ArithmeticError('Taylor budget')
    a=max(0,lo);b=min(upper,w)
    for _ in range(k):
        a=(a*a)//w;b=ceil(b*b,w)
    a>>=guard;b=ceil(b,1<<guard)
    need(0<=a<=b<=d,'exponential bound')
    return a,b
def inner(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True) if a and b)
def ratios(groups,z):
    """Coefficients of 100 ||Z z - N||² - ||N||² by sum of score pairs."""
    vv=[]
    for s,n,v in groups:
        t=tuple(a<<VALUE_SHIFT for a in v)
        a=tuple(n*x-y for x,y in zip(z,t,strict=True))
        vv.append((s,t,a))
    c={}
    for i,(s,t,a) in enumerate(vv):
        for j in range(i+1):
            r,u,b=vv[j]
            c[s+r]=c.get(s+r,0)+(2 if i!=j else 1)*(100*inner(a,b)-inner(t,u))
    c={s:a for s,a in c.items() if a}
    if not c:return ()
    h=max(c);scale=math.gcd(*c.values())
    return tuple((h-s,c[s]//scale) for s in sorted(c,reverse=True))
@lru_cache(512)
def sign(coeffs,budget=BUDGET):
    if not coeffs:return 'PASS','equality',0
    if all(a>0 for s,a in coeffs):return 'FAIL','strictly positive',0
    if all(a<0 for s,a in coeffs):return 'PASS','strictly negative',0
    for p in budget:
        lo=hi=0
        for g,a in coeffs:
            l,h=bound(g,p)
            if a<0:l,h=h,l
            lo+=a*l;hi+=a*h
        if lo>0:return 'FAIL','interval',p
        if hi<=0:return 'PASS','interval',p
    return 'HOLD','increase precision',budget[-1] if budget else 0
def decision(groups,output,mode,limit=96):
    need(mode in FORMATS,'unknown format')
    if output is None:return {'status':'REFUSAL'}
    z=decode(output,mode)
    need(groups and all(len(t)==64 and n>0 for _,n,t in groups),'empty or malformed score record')
    if len(groups)>limit:return {'status':'HOLD','via':'distinct-score limit'}
    c=ratios(groups,z)
    status,why,p=sign(c)
    return dict(status=status,via=why,bits=p,terms=len(c),coefficient_sha256=sha(repr(c).encode('ascii')))
def project(raw,head):
    """Unpack one RKV1 head. Cobalt V72.3 layout only. Return the exact bytes."""
    need(len(raw)>=32,'RKV1 header')
    magic,t,n,k,d,layer,sink,pages=struct.unpack_from('<4s7I',raw)
    need(magic==b'RKV1' and d==64 and k>0 and n%k==0 and 0<=head<n,'RKV1 geometry')
    need(0<=sink<=t and t>0 and pages==(t-sink)//128,'RKV1 page scope')
    size=t*128
    need(len(raw)==32+n*128+2*k*size,'RKV1 length')
    start=32+128*head
    row=32+128*n+size*(head//(n//k))
    val=row+size*k
    return raw[start:start+128]+raw[row:row+size]+raw[val:val+size]
if __name__=='__main__':
    import argparse,json
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('rkv1',type=Path)
    ap.add_argument('head',type=int)
    ap.add_argument('mode',choices=FORMATS)
    ap.add_argument('z64le',type=Path,help='64 final words, exactly widened to little-endian doubles')
    opt=ap.parse_args()
    raw=opt.rkv1.read_bytes();src=project(raw,opt.head);v=opt.z64le.read_bytes()
    r=decision(group(src),v,opt.mode)
    print(json.dumps(dict(input_sha256=sha(raw),head=opt.head,stored_sha256=sha(src),mode=opt.mode,
               z_sha256=sha(v),delivered_accuracy=r,native_proof='HOLD'),sort_keys=True))
