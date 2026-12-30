"""Independent synthetic mass tests. Exact integer corners, rational anchor checks."""
from fractions import Fraction as Q
from itertools import product
from math import isqrt, sqrt
from random import Random
from pathlib import Path
import json

def need(condition):
    if not condition:raise ArithmeticError("failed mass test")
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def plus(x,y):return tuple(a+b for a,b in zip(x,y))
def mult(x,s):return tuple(a*s for a in x)
def sqrt_up(x):
    s=1<<32; u=Q(x)*s*s
    j=isqrt(u.numerator//u.denominator)
    return Q(j+(j*j<u),s)
def allowed(X,h,k):
    # h + k must bound sqrt(X), h and k may be signed
    return h+k>=0 and X<=(h+k)**2

def vertex(B,h,v,g):
    # integer scaled vectors v_i and signed scalar g_i. Start by proving
    # nonnegative right sides, then maximize exact binary quadratic.
    if h+sum(min(0,s) for s in g)<0:return False
    q0=dot(B,B)-h*h
    linear=[2*(dot(B,u)-h*d)+dot(u,u)-d*d for u,d in zip(v,g)]
    cross={(i,j):2*(dot(v[i],v[j])-g[i]*g[j]) for i in range(len(g)) for j in range(i)}
    if q0+sum(max(0,x) for x in linear)+sum(max(0,x) for x in cross.values())<=0:return True
    for x in product((0,1),repeat=len(g)):
        if q0+dot(linear,x)+sum(c*x[i]*x[j] for (i,j),c in cross.items())>0:return False
    return True
def direct(B,h,v,g):
    def visit(j,b,u):
        if j==len(g):return allowed(dot(b,b),u,0)
        return visit(j+1,b,u) and visit(j+1,plus(b,v[j]),u+g[j])
    return visit(0,B,h)
def anchor(B,h,v,g):
    for u,b in zip(v,g):
        d=sqrt_up(dot(u,u))
        theta=0 if d==0 else min(1,max(0,(d-b)/(2*d)))
        B=plus(B,mult(u,theta))
        h-=max(theta*d,(1-theta)*d-b)
    return allowed(dot(B,B),h,0)
def test():
    # z=e1, t=1/10, a=99/100. D0=1. M=(z+B)/a.
    # B coordinates and all g,v normalized in millionths. E0=(.1-h)/a.
    # v_i=Delta_i*(a*c_i-z), g_i=Delta_i*(t-a*R_i). Each Delta=0.1.
    rng=Random(6700426);counts={k:0 for k in ['anchor','vertices','all','rescue','interior']}
    first=None
    for _ in range(2048):
        B=tuple(rng.randrange(-40000,40001) for _ in range(3))
        h=rng.randrange(30000,100001)
        v=[tuple(rng.randrange(-24000,24001) for _ in range(3)) for i in range(4)]
        g=[rng.randrange(-3000,10001) for _ in range(4)]
        ok=vertex(B,h,v,g)
        need(ok==direct(B,h,v,g))
        a=anchor(B,h,v,g)
        need(not a or ok)
        counts['all']+=1; counts['anchor']+=int(a); counts['vertices']+=int(ok)
        if ok and not a:
            counts['rescue']+=1
            if first is None:first=dict(B=B,h=h,v=v,g=g)
        if ok:
            for j in range(12):
                s=[rng.randrange(0,101) for _ in v]
                x=mult(B,100)
                for p,t in zip(v,s):x=plus(x,mult(p,t))
                need(allowed(dot(x,x),100*h,dot(g,s)))
                counts['interior']+=1
    # Sign trap, ambiguous zero displacement, and a true zero-penalty unlock.
    need(not vertex((0,),1,[(0,)],[-2]))
    need(not anchor((0,),1,[(0,)],[-2]))
    need(anchor((1,),1,[(0,)],[0]))
    need(not vertex((15,),10,[(0,)],[10]))
    need(vertex((15,),20,[],[]))
    # GQA deficits (1,1), pages A=(100,0), B=(1,1). At equal price
    # raw gain orders A first, but only B certifies both with one read.
    actions=[[100,0],[1,1]]
    need(max(actions,key=sum)==actions[0] and min(actions[1])>=1 and min(actions[0])<1)
    # Geometric radii, hybrid with largest read exactly + one draw in the tail.
    def hybrid(m):
        r=[1<<i for i in range(m-1)];s=sum(r);lo=0.;hi=float(s)
        for _ in range(70):
            x=(lo+hi)/2
            if sum(t/(x+2*t) for t in r)>1:lo=x
            else:hi=x
        return dict(peak_law_peak=s+hi,peak_law_mse=sum(t*(hi+2*t) for t in r)-1,
                    mse_law_peak=2*(s-1),mse_law_mse=s*s-1)
    out={'synthetic':counts,'first_rescue':first,'hybrids':{m:hybrid(m) for m in (3,4,6)}}
    Path('mass.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(out)
if __name__=='__main__':test()
