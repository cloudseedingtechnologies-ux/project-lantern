"""Pure rational generators for boundary polynomials. No query solver."""
from math import comb, factorial, gcd, lcm
from functools import lru_cache
from fractions import Fraction as Q

SCALE = 1 << 149

def need(ok,why):
    if not ok:
        raise ValueError(why)

@lru_cache(None)
def coeffs(m,d):
    rows = []
    for j,size in enumerate(m):
        if not size:
            rows.append(tuple())
            continue
        series=[Q(1)] + [Q(0)]*(size-1)
        for i,n in enumerate(m):
            if i==j or n==0:
                continue
            x=[Q((-1)**r*comb(n+r-1,r),(j-i)**(n+r)) for r in range(size)]
            series=[sum(x[s]*series[r-s] for s in range(r+1)) for r in range(size)]
        poly=[v/factorial(h) for h,v in enumerate(reversed(series))]
        for _ in range(d):
            poly=[j*v + ((k+1)*poly[k+1] if k+1<size else 0) for k,v in enumerate(poly)]
        rows.append(poly)
    denominator = lcm(*(x.denominator for row in rows for x in row))
    P=tuple(tuple(int(x*denominator) for x in row) for row in rows)
    top=sum(m)-d-1
    for k in range(top+1):
        z=sum(v*comb(k,r)*factorial(r)*j**(k-r) for j,row in enumerate(P)
              for r,v in enumerate(row) if r<=k)
        need(z==(denominator if k==top else 0),'contact moment')
    return P

def pencil(tick,m,d=0):
    g=gcd(tick,SCALE)
    a,b=tick//g,SCALE//g
    h=max(m)-1
    H=[sum(c*a**r*b**(h-r) for r,c in enumerate(v)) for v in coeffs(tuple(m),d)]
    u=gcd(*H)
    need(u>0,'no polynomial')
    return [q//u for q in H]

def mul(x,y):
    v=[0]*(len(x)+len(y)-1)
    for i,a in enumerate(x):
        for j,b in enumerate(y):
            v[i+j]+=a*b
    return v

def power(x,k):
    p=[1]
    for _ in range(k):
        p=mul(p,x)
    return p
