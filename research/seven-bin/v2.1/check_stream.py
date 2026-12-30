"""Exact integer decisions with a separate rational enclosure of dense attention.
Stdlib only. Outputs use round-to-nearest ties-even BF16 in [-1,1].
Queries and keys here are scalar. Values are 2D, represented in half units.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from collections import Counter
import json
from random import Random
from math import factorial

def need(v,m):
    if not v: raise ArithmeticError(m)

def norm2(y): return sum(a*a for a in y)

# Scores are integers in units of 1/32. P = 1024 * 32^2 * p.
def P(t): return 1048576+1112*32*t+469*t*t

def cast(a,b):
    if a==0: return 0
    if a<0: return -cast(-a,b)
    need(a<=b and a*(1<<126)>=b,'BF16 range')
    j=b.bit_length()-a.bit_length()
    if (a<<j)<b: j+=1
    u=133-7-j
    need(u>=0,'exponent')
    q,r=divmod(a<<(7+j),b)
    q+=2*r>b or (2*r==b and q%2==1)
    need(128<=q<=256,'significand')
    return q<<u

S=1<<133
need(cast(257,512)==S//2 and cast(259,512)==130*S//256,'ties')

@lru_cache(None)
def dense_weight(t):
    # 50 positive Taylor terms, geometric tail, reciprocal when negative.
    r=F(abs(t),32)
    a=b=F(1)
    for k in range(1,51):
        a*=r/k
        b+=a
    l,h=b,b+a*r/51/(1-r/52)
    if t<0: l,h=1/h,1/l
    l*=10**42
    h*=10**42
    return int(l),-((-h)//1)

def oracle(rows,z):
    # Returns +1 on proved accuracy and -1 on proved inaccuracy.
    if not any(z) and all(a==b==0 for t,a,b in rows):return 1
    Nlo=[0,0]
    Nhi=[0,0]
    Dlo=Dhi=0
    for t,a,b in rows:
        l,h=dense_weight(t)
        Dlo+=l
        Dhi+=h
        for j,w in enumerate((a,b)):
            Nlo[j]+=min(w*l,w*h)
            Nhi[j]+=max(w*l,w*h)
    def lower(l,h):return 0 if l<=0<=h else min(l*l,h*h)
    def upper(l,h):return max(l*l,h*h)
    E=[]
    for l,h,w in zip(Nlo,Nhi,z):
        E.append((l*S-2*max(Dhi*w,Dlo*w),h*S-2*min(Dhi*w,Dlo*w)))
    if 100*sum(upper(*e) for e in E)<=S*S*sum(map(lower,Nlo,Nhi)):return 1
    if 100*sum(lower(*e) for e in E)>S*S*sum(map(upper,Nlo,Nhi)):return -1
    return 0

def decide(rows,mom=None):
    # All P and D scaled identically. N and M have extra factor 2, C has 4.
    direct=tuple(sum(P(t)*w for t,w in col) for col in ziprows(rows))
    if mom is not None:
        from_mom=tuple(sum(c*v for c,v in zip((1048576,1112*32,469),r)) for r in mom)
        need(from_mom==direct,'streaming moment disagreement')
        direct=from_mom
    D,*v=direct
    N=v[:2]
    M=v[2:4]
    scatter=v[4]*D-norm2(N)
    need(D>0 and scatter>=0,'moments')
    z=tuple(cast(2660*x,2*D*2669) for x in N)
    u=tuple(cast(x,2*D) for x in N)
    # 1/U=525/532 and 1/L=570/532. With common scale 1064
    # the endpoints are 1050 and 1140, center 1095, half-width 45.
    def box(z):
        return all(sum((abs(99*1095*a*S-100*2*D*e*w)+99*45*b*S)**2
                   for a,b,w in zip(N,M,z))<=100*(2*D*e)**2*norm2(z) for e in (1050,1140))
    def ball(z):
        X=sum((99*S*a-100*2*D*w)**2 for a,w in zip(N,z))
        W=100*(2*D)**2*norm2(z)
        Ynum=99**2*9*scatter*S*S
        H=(W-X)*5320-Ynum
        return H>=0 and H**2>=4*X*Ynum*5320
    b=box(z)
    vtest=ball(u)
    if b:need(oracle(rows,z)==1,'box disagrees with direct dense inequality')
    if vtest:need(oracle(rows,u)==1,'ball disagrees with direct dense inequality')
    return b,vtest

def features(a,b):
    return (1,a,b,abs(a),abs(b),a*a+b*b)

def ziprows(rows):
    return zip(*[[(t,w) for w in features(a,b)] for t,a,b in rows])

def add(stats,b,v):
    stats['cases']+=1
    stats['box']+=b
    stats['ball']+=v
    stats['both']+=b and v
    stats['either']+=b or v
    stats['defer']+=not (b or v)

# Additional moments are a separate escalation path, never free.
CAP=10
def rawp(t,d):
    # Integer weight scaled by 32^d d!, valid on scores t/32.
    return sum(h*t**j for j,h in enumerate(coef(d)))

@lru_cache(None)
def coef(d):return tuple((32**(d-j))*factorial(d)//factorial(j) for j in range(d+1))

@lru_cache(None)
def ratio(d):
    # Relative error p_d(s)/exp(s) has derivative -s^d exp(-s)/d!.
    # The extrema on [-1,1] occur among -1,0,1.
    vals=[]
    for t in (-32,0,32):
        lo,hi=dense_weight(-t)
        vals.extend([F(rawp(t,d)*u,coef(d)[0]*10**42) for u in (lo,hi)])
    l,h=min(vals),max(vals)
    need(0<l<=h,'ratio interval')
    r=(h-l)**2/(4*l*h)
    return r.numerator,r.denominator

def ladder(rows,history):
    # Read tensors of the six value features. Only sigma and the mean needed here.
    for d in range(3,CAP+1):
        D,N1,N2,C=(sum(w*t for w,t in zip(coef(d),history[j])) for j in (0,1,2,5))
        mu=[N1,N2]
        s=C*D-norm2(mu)
        need(s>=0 and D>0,'negative variance')
        z=[cast(x,2*D) for x in mu]
        X=sum((99*S*a-200*D*w)**2 for a,w in zip(mu,z))
        W=100*(2*D)**2*norm2(z)
        a,b=ratio(d)
        Y=99**2*a*s*S*S
        H=(W-X)*b-Y
        if H>=0 and H**2>=4*X*Y*b:
            need(oracle(rows,z)==1,'ladder disagrees with direct dense inequality')
            return 'degree_%02d'%d
    return 'remaining'

def degrees(rows):
    return [[sum(t**j*w for t,w in col) for j in range(CAP+1)] for col in ziprows(rows)]

def grid():
    info=Counter()
    for a,b,c in product(list(product(range(-2,3),repeat=2)),repeat=3):
        rows=[(-32,*a),(0,*b),(32,*c)]
        p,q=decide(rows)
        add(info,p,q)
        if not (p or q): info[ladder(rows,degrees(rows))]+=1
        if a==b==c:
            need(p or q,'lost constant')
            info['constant']+=1
        if all(x[0]*y[0]+x[1]*y[1]>=0 for x,y in ((a,b),(a,c),(b,c))):
            info['acute']+=1
            if not (p or q):info['acute_defer']+=1
        if min(a+b+c)>=0:
            need(p,'orthant failed')
            info['nonnegative']+=1
    need(info['cases']==15625 and info['constant']==25,'grid count')
    return info

def prefixes():
    rng=Random(14281)
    info=Counter()
    for i in range(64):
        mom=[[0]*(CAP+1) for _ in range(6)]
        rows=[]
        for n in range(1,65):
            k=rng.randint(-8,8)
            a,b=rng.randint(-2,2),rng.randint(-2,2)
            rows.append((k,a,b))
            for j,w in enumerate(features(a,b)):
                for m in range(CAP+1):mom[j][m]+=w*k**m
            x=rng.choice([-4,-3,-2,-1,1,2,3,4])
            rotated=[[v*x**j for j,v in enumerate(m)] for m in mom]
            current=[(x*k,a,b) for k,a,b in rows]
            p,q=decide(current,rotated)
            add(info,p,q)
            if not (p or q):info[ladder(current,rotated)]+=1
    return info

if __name__=='__main__':
    print(json.dumps(dict(grid=grid(),signed_prefixes=prefixes(),oracle_disagreements=0),
                     sort_keys=True,indent=2))
