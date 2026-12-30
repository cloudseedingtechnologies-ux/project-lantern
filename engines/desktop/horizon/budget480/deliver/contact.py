"""Independent physical controls for signed BF16 contacts. Import rows() without any file access."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256
from functools import lru_cache
import json

# Fixed after a small development search, independent of any future draw.
FACTORS=(1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,23,11,12,16,10,7,4,2,9,13,15,1,25,5,21,
         20,6,7,8,17,18,12,19,2,15,3,22,10,13,4,6,1,11,14,8,9,5,3,4,7,1,21,2,17,9,
         16,23,5,11,13,6,10,3,12,1,4,14,9,8,7)
STARTS=(-2016,-2048,-2047,-2042)
QUERY=(15,1)
def need(b,k):
    if not b:raise ArithmeticError(k)

@lru_cache(maxsize=1)
def coefficients():
    p=[1]
    for u in FACTORS:
        p=[a-b for a,b in zip(p+[0]*u,[0]*u+p)]
    need(len(p)==739 and sum(map(abs,p))==183420 and p.count(0)==7,'polynomial')
    return tuple(p)

def rows(start=-2016,sign_probe=False):
    """Return 2,048 legal (x,y,v0,v1,v2,v3) tuples. Same mathematical target for every start.
    Use QUERY = (15,1). sign_probe selects two opposite, tiny lanes and one exact constant.
    """
    need(type(start)is int and -2048<=start<=1310 and type(sign_probe)is bool,'arguments')
    p=coefficients()
    counts=[]
    for z in p:
        if not z:counts.append(0)
        elif sign_probe:counts.append((abs(z)+127)//128)
        else:
            c=(abs(z)-1)//(255 if z>0 else 769)+1
            counts.append(c+(-z-c)%4)
    pad=2048-sum(counts)
    need(pad>=0 and (sign_probe or pad==4),'capacity')
    counts[0]+=pad
    result=[]
    for i,(z,c) in enumerate(zip(p,counts)):
        if not z:continue
        s=start+i
        x=max(-128,min(128,s//15))
        y=s-15*x
        targets=(64*c,z,-z,0) if sign_probe else ((257*c+z)//4,0,0,0)
        need(sign_probe or 4*targets[0]-257*c==z,'congruence')
        qr=[divmod(v,c)for v in targets]
        for j in range(c):
            row=(x,y,*(q+(j<r)for q,r in qr))
            need(max(map(abs,row))<=128,'range')
            result.append(row)
    need(len(result)==2048,'length')
    return result

def group(raw):
    g={}
    for x,y,*v in raw:
        score=15*x+y
        a=g.setdefault(score,[0]*5)
        for i,w in enumerate((1,*v)):a[i]+=w
    return g

def sign_witness(g,sign_probe=False):
    # This function receives only projected counts and physical signed sums.
    left=min(g)
    right=max(g)
    p=[]
    for s in range(left,right+1):
        c,v,w,u,z=g.get(s,[0]*5)
        if sign_probe:
            need(64*c==v and u==-w and z==0,'other lanes')
            p.append(w)
        else:
            need(w==u==z==0,'other lanes')
            p.append(4*v-257*c)
    need(any(p) and sum(a[0]for a in g.values())==2048,'nonzero')
    # Each pass gives (1-T) times the new polynomial, with a checked zero remainder.
    j=adds=0
    peak=0
    while True:
        total=0
        v=[]
        for t in p:
            total+=t
            v.append(total)
            adds+=1
            peak=max(peak,abs(total).bit_length())
        if total:break
        p=v[:-1]
        j+=1
    need(all(z>=0 for z in p) and total>0 and (j&1)==1,'negative sign')
    need(len(p)<=1025,'quotient degree')
    # 1<T=exp(1/512)<512/511, T^1024=e^2<9, D/T^left>=2048.
    # Thus the signed residual ratio lies in (−9*total/(2048*511^j),0).
    n=9*total
    d=2048*511**j
    k=(d//n).bit_length()-1
    need(1<<k>257 and (n<<134)<d,'strict signs')
    return dict(order=j,degree=len(p)-1,sum_at_one=total,negative=True,ratio_abs_below_power_of_two=-k,
                prefix_additions=adds,peak_prefix_bits=peak)

def wire(raw):
    return b''.join(sum((z+128)<<(9*i)for i,z in enumerate(row)).to_bytes(7,'little')
        for row in raw).ljust(20480,b'\0')

def outcomes(raw,sign_probe,adapters):
    # Unmetered offline formulas. The production readers are deliberately never called.
    g=group(raw)
    witness=sign_witness(g,sign_probe)
    need(len(g)==732 and witness['order']==77,'projection')
    chosen=[0x3f00,0x8000,0,0] if sign_probe else [0x3f00,0,0,0]
    vf=adapters['verify']
    # Use a legal coordinate pair for each score, even at an extreme.
    sites=[(*vf['coords'](s),*v)for s,v in g.items()]
    bounds,d=vf['bounds'](sites,*QUERY)
    for (l,h),word in zip(bounds,chosen):
        need(vf['nearest'](l,d)==word==vf['nearest'](h,d),'independent nearest')
    methods=[]
    for r,q,f in ((243,486,105),(496,486,348),(248,248,108),(480,480,340),
                  (486,486,347),(488,480,342),(494,486,348),(496,487,349)):
        table=adapters[r]
        t=[0]*5
        for s,vals in g.items():
            a=table[32+s//64]
            b=table[65+s%64]
            w=(a*b)>>(2*r-q)
            for j,z in enumerate(vals):t[j]+=w*z
        delta=t[2] if sign_probe else 4*t[1]-257*t[0]
        words=[]
        centers=[]
        for x,(l,h) in zip(t[1:],bounds):
            low,rem=divmod(x<<(f+126),t[0])
            mu=low+(rem!=0 and low%2==0)
            need((mu-2)*d<l<<f<=h<<f<(mu+2)*d,'containment')
            centers.append(mu)
            w=vf['nearest'](mu,1<<f)
            need(w==vf['nearest'](x<<126,t[0]),'jam')
            words.append(w)
        center_delta=centers[1]if sign_probe else centers[0]-(257<<(124+f))
        need(abs(center_delta)<=1,'contact')
        worst=sum(max(abs(l-d*vf['value'](w)),abs(h-d*vf['value'](w)))**2 for (l,h),w in zip(bounds,words))
        min_norm=sum(max(0,l,-h)**2 for l,h in bounds)
        need(65536*worst<min_norm,'strictly better than 1/256')
        methods.append(dict(R=r,Q=q,F=f,retained_delta=delta,jam_offset=center_delta,contact=True,
            accurate=True,signed_nearest=words==chosen,words=[f'{w:04x}' for w in words]))
    return dict(raw_sha256=sha256(wire(raw)).hexdigest(),J=len(g),P=len(g),start=min(g),end=max(g),
        sign_probe=sign_probe,words=[f'{w:04x}' for w in chosen],witness=witness,formulas=methods)

def controls():
    src=run_path(str(Path(__file__).resolve().with_name('verify.py')))
    drivers={r:src['rom'](r)for r in (243,248,480,486,488,494,496)}
    drivers['verify']=src
    examples=[]
    for mode in (False,True):
        digits=[]
        fixed=[]
        for start in STARTS:
            raw=rows(start,mode)
            g=group(raw)
            fixed.append([(s-start,v)for s,v in g.items()])
            case=outcomes(raw,mode,drivers)
            digits.append(tuple(d['signed_nearest']for d in case['formulas'][:2]))
            examples.append(case)
        need(all(t==fixed[0]for t in fixed),'common shift')
        need(digits==[(True,False),(False,False),(False,True),(True,True)],'agreement control')
    return dict(query=QUERY,independent_pairs=8,mathematically_distinct_targets=2,controls=examples)
if __name__=='__main__':print(json.dumps(controls(),indent=2,sort_keys=True))

