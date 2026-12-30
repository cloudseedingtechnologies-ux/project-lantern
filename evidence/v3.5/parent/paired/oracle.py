"""Astra EE3. Standalone exact integer reference. CPython 3.12, standard library only."""
from functools import lru_cache
from hashlib import sha256
from collections import Counter
from pathlib import Path
import csv, io, json, lzma, struct, sys, zipfile

PINS = {
    'Four':('a571fa6d4e5a44e1548de645973fd9e74c082bf7ec009e670613255e794b3a17','b2771bd24be9e6957b45d052d628562764c26a4ae9db61e07da3e6690ed130a0'),
    'Seal':('aaf8997859b8a267686fc35a63d7bc64bbee9b25ac2ea23c15cc1228a2e9355c','038b01636a6aff9fa4aa08753446cc79dc3bf5620bc0dd437bf6ebda6ebbcca1'),
    'Relay':('7aa1aeb5c1e374576dc238bec59668a3f17e2a9bead6beddc89465e8dd639153','ea7baca16e53e1124baefe96b3a18e798d1843a70d29a5c5d1dc078581fa5dcb'),
    'Side':('568b946ecc4a613869c70fc06d8bb560f372d01104e2f02b292af576e7d244a6','e0125c7131d76c9b8d77daa49a25b0da7af7784ccf4210c9a0945009c96849b4')
}
QUERIES=tuple(range(-16,0))+tuple(range(1,17))
BITS=(224,480,864,1536,3072)
def check(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def streams(root):
    root=Path(root)
    if root.is_file():
        check(sha(root.read_bytes())=='0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b','archive pin')
        with zipfile.ZipFile(root)as z:
            yield from load(lambda f:z.read('Lantern-Desktop-Factor-v1.0.0/'+f))
    else:yield from load(lambda f:(root/f).read_bytes())
def load(read):
    seen=set()
    for panel,pins in PINS.items():
        j,x=(read('records/ad'+panel+'/streams.'+f) for f in ('json','xz'))
        check((sha(j),sha(x))==pins,'pinned input '+panel)
        meta=json.loads(j)
        content=lzma.decompress(x)
        check(len(meta)*20480==len(content),'stream bytes')
        for i,item in enumerate(meta):
            raw=content[i*20480:i*20480+20480]
            uid=sha(raw)
            check(item['m']==7 and uid==item['raw'] and uid not in seen,'stream identity')
            seen.add(uid)
            yield panel,item['name'],raw

@lru_cache(1)
def grouped(raw):
    check(len(raw)==20480,'length')
    sums={}
    for k,*v in struct.iter_unpack('<5h',raw):
        check(-128<=k<=128 and all(-128<=vi<=128 for vi in v),'row')
        col=sums.setdefault(k,[0]*5)
        col[0]+=1
        for j,t in enumerate(v,1):col[j]+=t
    return tuple((k,n,tuple(t<<126 for t in vs))for k,(n,*vs) in sorted(sums.items()))

@lru_cache(None)
def powers(u,b):
    # Odd and even truncations of the alternating series bracket exp(-u/512).
    check(1<=u<=16,'step')
    S=1<<b
    p=r=d=1
    for j in range(1,b+6):
        f=j*512
        r*=-u
        p=p*f+r
        d*=f
        if j%2 and (-r*S)<d:break
    check(j%2==1 and (-r*S)<d and p>0,'step bounds')
    l=(S*p)//d
    h=-((-S*(p-r))//d)
    check(0<l<=h<=S and h-l<=2,'exp')
    lo=hi=S
    out=[(S,S)]
    for _ in range(256):
        lo=lo*l>>b
        hi=-((-hi*h)>>b)
        out.append((lo,hi))
    return out

def units(w):
    check(type(w)is int and 0<=w<=65535 and (w&32767)<32640,'finite BF16')
    v=w&32767
    x=v if v<128 else (128+v%128)<<((v>>7)-1)
    return -x if w>=32768 else x
def rnd(a,b):
    # Round a/b in BF16 least-positive units, including ties to even.
    check(b>0,'denominator')
    sign=32768 if a<0 else 0
    n=abs(a)
    shift=max(0,(n//b).bit_length()-8)
    den=b<<shift
    m,r=divmod(n,den)
    m+=int(2*r>den or (2*r==den and m%2==1))
    w=shift*128+m
    check(w<32640,'round overflow')
    return w|sign

def bounds(rows,q,b):
    P=powers(abs(q),b)
    low=[0]*4;high=[0]*4
    dl=dh=0
    for k,count,col in rows:
        lo,hi=P[128-k if q>0 else 128+k]
        dl+=lo*count
        dh+=hi*count
        for j,c in enumerate(col):
            low[j]+=c*(lo if c>=0 else hi)
            high[j]+=c*(hi if c>=0 else lo)
    check(dl>0 and dl<=dh,'mass')
    return dl,dh,list(zip(low,high))

def nearest(rows,dl,dh,lanes):
    words=[]
    for j,(l,h) in enumerate(lanes):
        a=rnd(l,dh if l>=0 else dl)
        b=rnd(h,dl if h>=0 else dh)
        if a==b:words.append(a);continue
        _,d,c=rows[0]
        if all(n*c[j]==d*v[j] for _,n,v in rows):words.append(rnd(c[j],d))
        else:return None
    return words
def sq(l,h):
    check(l<=h,'ordered endpoints')
    return (0 if l<=0<=h else min(l*l,h*h)),max(l*l,h*h)
def score(dl,dh,lanes,words):
    check(len(words)==4,'width')
    lo=hi=0
    for (l,h),w in zip(lanes,words):
        z=units(w)
        yl,yh=sq(l,h)
        el,eh=sq(l-max(z*dl,z*dh),h-min(z*dl,z*dh))
        lo+=yl-100*eh
        hi+=yh-100*el
    return lo,hi
def identity(rows,words):
    # Exact coefficient test on sum N_j^2 - 100 sum (N_j-D Z_j)^2.
    z=[units(w) for w in words]
    polynomial=[0]*513
    for j in range(4):
        entries=[(k+128,t[j],t[j]-n*z[j]) for k,n,t in rows]
        for k,x,y in entries:
            for l,u,v in entries:polynomial[k+l]+=x*u-100*y*v
    return not any(polynomial)

def compact(n,b,upper):
    # Outward endpoints displayed with up to 36 high bits. Read mpE as m*2^E.
    s=max(0,abs(n).bit_length()-36)
    a=-((-n)>>s) if upper else n>>s
    return str(a)+'p'+str(s-2*b)
def decide(raw,q,proposal=None,bits=BITS):
    check(type(q)is int and q in QUERIES,'query')
    rows=grouped(raw)
    for b in bits:
        dl,dh,lanes=bounds(rows,q,b)
        words=nearest(rows,dl,dh,lanes) if proposal is None else proposal
        if words is None:continue
        lo,hi=score(dl,dh,lanes,words)
        if lo>=0:verdict,route='YES','interval'
        elif hi<0:verdict,route=('IMPOSSIBLE' if proposal is None else 'FAIL'),'interval'
        elif identity(rows,words):lo=hi=0;verdict,route='YES','identity'
        else:continue
        return dict(verdict=verdict,words=' '.join('%04x'%w for w in words),bits=b,
                    margin_lo=compact(lo,b,False),margin_hi=compact(hi,b,True),method=route)
    return dict(verdict='HOLD',words='',bits=bits[-1],margin_lo='',margin_hi='',method='unresolved')

def build(root):
    out=io.StringIO()
    wr=csv.DictWriter(out,['panel','name','raw','q','verdict','words','bits','margin_lo','margin_hi','method'],lineterminator='\n')
    wr.writeheader()
    for panel,name,raw in streams(root):
        uid=sha(raw)
        for q in QUERIES:wr.writerow(dict(panel=panel,name=name,raw=uid,q=q,**decide(raw,q)))
    return out.getvalue().encode('ascii')
if __name__=='__main__':sys.stdout.buffer.write(build(sys.argv[1]))
