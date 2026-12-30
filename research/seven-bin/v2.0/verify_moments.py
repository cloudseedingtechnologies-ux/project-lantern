"""Independent finite grids of nonsymmetric supports. Run using python3 -IBS.
Each strict check encloses direct sums on BOTH sides with rational intervals.
For exp, sum a Taylor series at |x|/8 through degree 32, then square thrice.
"""
from fractions import Fraction as F
from math import isqrt
from functools import cache
from random import Random
from json import dumps

def check(v,name):
    if not v: raise ArithmeticError(name)

def sqrtbounds(x):
    K=1<<56
    p=isqrt((x.numerator*K*K)//x.denominator)
    return F(p,K),F(p+1,K)

@cache
def expint(x):
    if x<0:
        low,high=expint(-x)
        return 1/high,1/low
    # Quantize to an outward 192-bit fractional grid at each squaring.
    K=1<<192
    t=s=F(1)
    r=x/8
    check(r<=2,'range')
    for k in range(1,33):
        t=t*r/k
        s+=t
    lo,hi=s,s+t*r/33/(1-r/34)
    for _ in range(3):
        lo,hi=F((K*lo**2)//1,K),F(-((-K*hi**2)//1),K)
    return lo,hi

def phi(a,q,side):
    if a==0:
        check(q==0,'degenerate')
        return F(1)
    return (q*expint(a)[side]+a*a*expint(-q/a)[side])/(q+a*a)

def mean(v):return sum(v)/len(v)

def run():
    seed=73291
    rng=Random(seed)
    asym=positive=0
    for s in range(128):
        n=5+s%9
        x=[F(1,2),-F(1,4),F(1,8)]
        cols=[[F(rng.randint(-15,15),16) for _ in range(n)] for _ in x]
        contrib=[[xj*(k-mean(z)) for k in z] for xj,z in zip(x,cols)]
        t=list(map(sum,zip(*contrib)))
        ell=-sum(map(min,contrib))
        b=sum(map(max,contrib))
        asym+=ell!=b
        bound=[sqrtbounds(mean([a*a for a in vec])) for vec in contrib]
        upper=sum(u for l,u in bound)
        qm=max([F(0)]+[l+u-upper for l,u in bound])**2
        qp=min(ell*b,upper**2)
        positive+=qm>0
        q=mean([a*a for a in t])
        check(-ell<=min(t)<=max(t)<=b and sum(t)==0 and qm<=q<=qp,'logits')
        lo=max(F(1),phi(-ell,qm,0))
        hi=phi(b,qp,1)
        hi2=phi(2*b,4*qp,1)
        a=expint(-ell)[0]
        B=expint(b)[1]
        star=min(hi,max(lo,(a+B)/2))
        cap=min(hi2-lo*lo,(B-star)*(star-a),qp*((B-1)/b)**2-(lo-1)**2)
        e=[expint(u) for u in t]
        el,eu=map(mean,zip(*e))
        check(lo<el<=eu<hi,'mass enclosure')
        check(mean([u*u for l,u in e])-el*el<cap,'variance enclosure')
        # Two value coordinates with arbitrary signs.
        v=[[F(rng.randint(-24,24),32) for _ in range(n)] for _ in range(2)]
        sig2=cov2=F(0)
        for coord in v:
            w=[u-mean(coord) for u in coord]
            sig2+=mean([a*a for a in w])
            cp=mean([max(l*a,u*a) for (l,u),a in zip(e,w)])
            cm=mean([min(l*a,u*a) for (l,u),a in zip(e,w)])
            cov2+=max(cp**2,cm**2)
        check(cov2<cap*sig2,'covariance')
    check(phi(0,0,0)==phi(0,0,1)==1,'singleton')
    return dict(seed=seed,pages=128,asymmetric=asym,positive_q_lower=positive,
                strict_mass=128,strict_variance=128,strict_vector_covariance=128)
if __name__=='__main__':
    print(dumps(run(),sort_keys=True,indent=2))
