"""Off-budget independent high-order audit. Only the physical stream generator is shared."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from math import comb, isqrt
from pathlib import Path
from struct import pack
import json
import sys


def need(ok, why):
    if not ok:
        raise ArithmeticError(why)


def ceil(n,d):
    return -((-n)//d)


def analytic():
    checks=[]
    # L and U lower-bound |q| and upper-bound exp(|q|/4) in each range.
    for L,H,U,P,cut in [(1,1,F(4,3),12,1512),(2,2,F(2),13,601),(3,16,F(55),13,453)]:
        x=F(H,4)
        term=total=F(1)
        for j in range(1,26):
            term *= x/j
            total += term
        need(total+term*x/26/(1-x/27)<U,'exp cap')
        k=(1+F(1024,L))**P
        d=U/2**128
        eta=(k+1)*d/(1-d)
        norm=25*F(L,512+L)**P/(2**18*U**2)
        b=(2*eta+(1+eta)/256+F(1,2**133)/norm)/(1-eta)
        need(eta<1 and 0<b<F(cut,100000)<F(1,10),'direct guarantee')
        checks.append(dict(q_abs=[L,H],order_cap=P,U=str(U),relative_bound=str(b),
                           upper_trillionths=ceil(b.numerator*10**12,b.denominator)))
    return checks


def units(w):
    """Magnitude word to integer multiples of the least subnormal."""
    need(0<=w<=0x7f7f,'finite magnitude')
    e,f=divmod(w,128)
    return (128+f)<<(e-1) if e else f


def nearest(x):
    x=abs(x)
    lo,hi=0,0x7f7f
    while lo+1<hi:
        mid=(lo+hi)//2
        if units(mid)<=x:
            lo=mid
        else:
            hi=mid
    side=2*x-(units(lo)+units(hi))
    return hi if side>0 or (side==0 and hi%2==0) else lo


def test_ray(v,z,a,b):
    """x=s*v in BF16 ticks for a<=s<=b. z is fixed in the same units."""
    A=sum(t*t for t in v)
    J=sum(t*u for t,u in zip(v,z,strict=True))
    K=sum(u*u for u in z)
    need(A>0 and 0<a<=b,'nonzero ray')
    def relative_sq(s):
        return (A*s*s-2*J*s+K)/(A*s*s)
    vals=[relative_sq(a),relative_sq(b)]
    if J>0 and a*J<K<b*J:
        vals.append(relative_sq(F(K,J)))
    lo,hi=min(vals),max(vals)
    need(lo>=0,'negative squared distance')
    return ('PASS' if 100*hi<=1 else 'FAIL' if 100*lo>1 else 'UNRESOLVED'),lo,hi


def controls():
    n=0
    eps=F(1,2**80)
    for sign in (-1,1):
        for left in (0,1,126,127,128,254,255,256,257,0x3f7f,0x3f80):
            mid=F(units(left)+units(left+1),2)
            for dx,word in [(-eps,left),(F(0),left+(left%2)),(eps,left+1)]:
                need(nearest(sign*(mid+dx))==word,'adjacent BF16 midpoint')
                n+=1
        for boundary,orient in [(F(10,11),1),(F(10,9),-1)]:
            for dx,expected in [(-eps,'FAIL'),(F(0),'PASS'),(eps,'PASS')]:
                s=boundary+orient*dx
                need(nearest(s)==1 and test_ray((sign,),(sign,),s,s)[0]==expected,'exact tenth')
                n+=1
            need(test_ray((sign,),(sign,),boundary-eps,boundary+eps)[0]=='UNRESOLVED','straddle')
            n+=1
    return n


@lru_cache(None)
def powers(t,bits):
    """Outward powers of r=exp(t/512) as integers scaled by 2**bits."""
    Q=1<<bits
    term=total=F(1)
    x=F(t,512)
    for j in range(1,bits+1):
        term *= x/j
        total += term
        tail=term*x/(j+1)/(1-x/(j+2))
        if Q*tail<1:
            break
    need(0<tail and Q*tail<1,'series remainder')
    l=total*Q//1
    u=(total+tail)*Q
    h=ceil(u.numerator,u.denominator)
    need(h>=l>Q,'positive increment')
    low=[Q]
    high=[Q]
    for i in range(256):
        low.append(low[-1]*l//Q)
        high.append(ceil(high[-1]*h,Q))
    return low,high


def bracket(rows,q,p,bits):
    count=Counter()
    agg=defaultdict(lambda:[0]*4)
    for k,*v in rows:
        h=128+(k if q>0 else -k)
        count[h]+=1
        for j,t in enumerate(v):
            agg[h][j]+=t
    need(set(count)==set(range(257)) and len(rows)==2048,'full range')
    nonzero=sorted(k for k,sums in agg.items() if any(sums))
    start=nonzero[0]
    need(nonzero==list(range(start,start+p+1)),'contiguous coefficients')
    v=agg[start+p]
    need(abs(v[0])==25,'height')
    for j in range(p+1):
        c=comb(p,j)*(-1)**(p-j)
        need(agg[start+j]==[c*t for t in v],'binomial signs')
    L,H=powers(abs(q),bits)
    Q=1<<bits
    dl=sum(n*L[h] for h,n in count.items())
    dh=sum(n*H[h] for h,n in count.items())
    # Use exact integer powers of the positive lower and upper increments.
    a=F((L[start]*(L[1]-Q)**p)<<126, dh*Q**p)
    b=F((H[start]*(H[1]-Q)**p)<<126, dl*Q**p)
    need(0<a<=b and b*max(map(abs,v))<=2**133,'physical interval')
    return v,a,b


def audit(rows,q,p):
    for bits in (192,384,768,1536):
        v,a,b=bracket(rows,q,p,bits)
        words=[nearest(a*t) for t in v]
        if words!=[nearest(b*t) for t in v]:
            continue
        z=[units(w)*(-1 if t<0 else 1) for w,t in zip(words,v)]
        status,lo,hi=test_ray(v,z,a,b)
        if status=='UNRESOLVED':
            continue
        fmt=['%04x'%(w+32768 if t<0 and w else w) for w,t in zip(words,v)]
        scale=10**24
        lower=isqrt(lo.numerator*scale//lo.denominator)
        upper=isqrt(hi.numerator*scale//hi.denominator)+1
        return dict(bits=bits,nearest=fmt,relative_trillionths=[lower,upper],
                    decision='FEASIBLE' if status=='PASS' else 'IMPOSSIBLE')
    return dict(decision='UNRESOLVED')


def run(seed):
    base=Path(__file__).resolve().parent
    need(sha256((base/'challenge.py').read_bytes()).hexdigest()==
        'a905924fe557bc3ef7a21e5f36eff024ed31264afa1ce40087dcf73e507b4e62','generator pin')
    sys.path.insert(0,str(base))
    from challenge import streams
    checks=analytic()
    n=controls()
    calls=[]
    for name,family,m,rows,qs in streams(seed):
        if family!='high_order':
            continue
        p=(8,9,10,11,12,13,13,12)[int(name[-2:])]
        raw=sha256(b''.join(pack('<5h',*r) for r in rows)).hexdigest()
        for q in qs:
            ans=audit(rows,q,p)
            covered=p<=12 or abs(q)>=2
            if covered:
                need(ans['decision']=='FEASIBLE','analytic contradiction')
            calls.append(dict(name=name,q=q,order=p,raw=raw,covered=covered,**ans))
    need(len(calls)==32 and sum(x['covered'] for x in calls)==30,'case count')
    return dict(seed=seed,controls=n,analytic=checks,calls=calls,
                counts=dict(Counter(r['decision'] for r in calls)))


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
