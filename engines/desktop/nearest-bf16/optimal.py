"""Compare the actual Desktop answers to the best possible completions of the
eight observed Cobalt words. Standalone integer proof on the paired family.
Usage: python3 -IBS optimal.py /path/to/extracted/Lantern-Desktop-Pair-Sums-v1.0.0
"""
import csv,io,hashlib,json,math,random,sys,zipfile,struct,re,gzip,bisect
from pathlib import Path
from functools import lru_cache
from collections import Counter
C='f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac'
D='5063250bb687d1c2052411031c79b39dfd3129c10c623d65b69498fa334768e6'
K=1<<133
F=10**15
def need(ok,label):
    if not ok:raise ValueError(label)
def pinned(p,h):
    raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==h,'source '+p.name)
    return raw
def scalar(w):
    e=(w>>7)&255
    need(e<255,'nonfinite word')
    a=w&127
    u=a if e==0 else (128+a)<<(e-1)
    return -u if w>=32768 else u
def words(h,n):
    need(re.fullmatch('[0-9a-f]{'+str(4*n)+'}',h),'BF16 width')
    return tuple(map(scalar,struct.unpack('>'+str(n)+'H',bytes.fromhex(h))))
POS=tuple(map(scalar,range(0x7f80)))
def nearest(x,d):
    """Exact nearest integer on the BF16 lattice, including subnormals."""
    need(d>0,'denominator')
    t=abs(x)
    k=bisect.bisect_right(POS,t//d)-1
    need(0<=k<len(POS)-1,'outside test range')
    j=(2*t)-(POS[k]+POS[k+1])*d
    if j>0 or (j==0 and k%2):k+=1
    return POS[k]*(-1 if x<0 else 1)
def data(root):
    source=pinned(root/'drive/Lantern_V2_4_OrderIndep_50Miss_And_TrueE2E_2026-12-28.zip',C)
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        a=json.loads(z.read('v24_experiments/expB_50_strict_misses_replacement.json'))
    obs={}
    for r in a['records']:
        k=tuple(r['key'])
        need(k not in obs and r['new_bf16_hex'].endswith('...') and r['old_bf16_hex'].endswith('...'),'archived fields')
        obs[k]=(r['receipt_line'],words(r['new_bf16_hex'][:-3],8),words(r['old_bf16_hex'][:-3],8))
    need(len(obs)==len(set(x[0] for x in obs.values()))==50,'incomplete records')
    raw=pinned(root/'integration/run/decisions.jsonl.gz',D)
    candidate={}
    for line in gzip.decompress(raw).splitlines():
        r=json.loads(line);k=tuple(r['key'])
        if k not in obs:continue
        need(k not in candidate and r['panel']=='first','duplicate or wrong case')
        candidate[k]=(words(r['hex'],64),words(r['old_hex'],64))
    need(obs.keys()==candidate.keys(),'missing candidate')
    for k,(line,p,old) in obs.items():
        z,x=candidate[k]
        need(x[:8]==old and x!=z,'wrong old answer')
        yield k,line,p,z,x
@lru_cache(None)
def physical(transfer):
    # Only the paired family occurs in these 50 archived inputs.
    randoms=random.Random(923373 if transfer else 22093)
    rows=[]
    for i in range(512):
        a=[randoms.randrange(-8,9) for _ in range(3)]
        b=[0]*61
        if transfer:
            for j in randoms.sample(range(61),4):b[j]=randoms.choice([-1,1])
        elif i<61:b[i]=randoms.choice([-4,4])
        elif i<64:a=[8*int(j+61==i) for j in range(3)]
        else:
            for _ in range(randoms.randrange(1,5)):
                j=randoms.randrange(61);b[j]+=randoms.choice([-1,1])
        v=[randoms.randrange(-16,17) for _ in range(64)]
        if transfer and i in (1,3):
            a=[-q for q in rows[-1][0]];b=[-q for q in rows[-1][1]]
        if i%2:
            v=[-q for q in rows[-1][2]]
            if i>=(4 if transfer else 64):
                a=[max(-8,min(8,q+randoms.choice([-1,0,0,1]))) for q in rows[-1][0]]
                if not transfer:v[i%64]=min(16,v[i%64]+1)
        rows.append((a,b,v))
    return rows
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def problem(key):
    batch,fam,n,query,T,g=key
    need(batch in ('initial','plain','two_cell') and fam=='paired' and n in (128,256,512) and
         0<=query<6 and T in (1,2) and g in (0,1,2,4,8,16),'input key')
    transfer=batch!='initial'
    rng=random.Random(2209400+(11 if transfer else 2)*1000+n)
    for _ in range(1+query):
        u=[1,1,2];rng.shuffle(u)
        a=[T*h*rng.choice([-1,1]) for h in u]
        b=[rng.randrange(-4,5) for _ in range(61)]
    for index,(c,d,v) in enumerate(physical(transfer)[:n]):
        t=8*dot(c,a)+g*dot(d,b)
        need(abs(t)<=768 and max(map(abs,v))<=16,'Taylor domain')
        yield t,(256 if batch=='two_cell' and index<2 else 1),v
R=80
SCALE=math.factorial(R)*256**R
COEFF=tuple(SCALE//(math.factorial(j)*256**j) for j in range(R+1))
def ceil(a,b):return -(-a//b)
TAIL=ceil(SCALE*6**(R+1)*(R+2),math.factorial(R+1)*(R+2-6))
@lru_cache(None)
def lower(t):
    need(0<=t<=6*256,'shifted domain')
    h=0
    for a in reversed(COEFF):h=h*t+a
    return h
def target(key):
    rows=list(problem(key));base=min(t for t,_,_ in rows)
    n=[0]*64;d=0;e=0
    for t,m,v in rows:
        w=lower(t-base)*m
        d+=w;e+=m*TAIL
        for j,q in enumerate(v):n[j]+=q*w
    need(d>0,'positive denominator')
    # Endpoints for K*y with the single common denominator width.
    width=16*d*(d+e);box=[]
    for q in n:
        a=(q-16*e)*K;b=(q+16*e)*K
        box.append((min(a*d,a*(d+e)),max(b*d,b*(d+e))))
    return box,width
def l2(box,width,z):
    lo=hi=0
    for (a,b),v in zip(box,z,strict=True):
        x=v*width
        lo+=max(0,a-x,x-b)**2
        hi+=max(abs(a-x),abs(b-x))**2
    return lo,hi
def ppq(error,norm):
    a,b=error;l,h=norm
    need(0<l<=h and 0<=a<=b,'norm bounds')
    return [math.isqrt(a*F*F//h),math.isqrt((b*F*F-1)//l)+1 if b else 0]
def classify(v,actual):
    if v[0]>actual[1]:return 'strict win'
    if v[1]<actual[0]:return 'better completion possible'
    return 'unresolved'
def case(k,line,p,z,x):
    box,w=target(k)
    zero=(0,)*64;norm=l2(box,w,zero)
    old=l2(box,w,x);new=l2(box,w,z)
    need(100*old[0]>norm[1] and 40000*new[1]<=norm[0],'independent old and new checks')
    nearests=[]
    for a,b in box:
        left=nearest(a,w);right=nearest(b,w)
        need(left==right,'ambiguous nearest')
        nearests.append(left)
    best=tuple(nearests)
    floor=l2(box,w,best)
    free=l2(box[:8],w,p)
    opt=p+best[8:]
    finite=l2(box,w,opt)
    aa=classify(free,new);bb='equal minimum' if opt==z else classify(finite,new)
    need('unresolved' not in (aa,bb),'comparison unresolved')
    need(aa!='strict win' or bb=='strict win','inconsistent containment')
    return dict(key=k,line=line,old=ppq(old,norm),desktop=ppq(new,norm),prefix_only=ppq(free,norm),
                best_completion=ppq(finite,norm),bf16_floor=ppq(floor,norm),
                arbitrary_real_suffix=aa,bf16_suffix=bb,desktop_nearest_lanes=sum(a==b for a,b in zip(z,best)),
                desktop_is_nearest=z==best,updated_prefix_words=sum(a!=b for a,b in zip(z,p)))
def run(root):
    out=sorted((case(*r) for r in data(root)),key=lambda r:r['line'])
    stats={}
    for tag in ('old','desktop','prefix_only','best_completion','bf16_floor'):
        a=sorted(t[tag][0] for t in out);b=sorted(t[tag][1] for t in out)
        stats[tag]=dict(max_ppq=[max(a),max(b)],twice_median_ppq=[a[24]+a[25],b[24]+b[25]])
    return dict(n=len(out),arbitrary_real_suffix=Counter(r['arbitrary_real_suffix'] for r in out),
       bf16_suffix=Counter(r['bf16_suffix'] for r in out),desktop_nearest_vectors=sum(r['desktop_is_nearest'] for r in out),
       desktop_nearest_lanes=sum(r['desktop_nearest_lanes'] for r in out),
       exceptions=[r['line'] for r in out if r['bf16_suffix']!='strict win'],aggregates=stats,rows=out)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
