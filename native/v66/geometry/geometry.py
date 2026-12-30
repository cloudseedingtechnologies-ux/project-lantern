"""Minimax direction + scale for two numerator rays. Python 3.10+.
No proposal can pass without the independent rational checker.
"""
from fractions import Fraction as F
Rational=(F,int)
from math import sqrt,isfinite
def dot(a,b):
    if len(a)!=len(b):raise ValueError("dimension")
    return sum(x*y for x,y in zip(a,b))
def mul(c,v):return tuple(c*i for i in v)
def mix(a,b):return tuple(x+y for x,y in zip(a,b))
def ensure(b):
    if not b:raise ValueError("check failed")
def validate(C,t):
    ensure(type(t) in Rational and 0<t<1 and len(C)>0)
    ensure(all(type(x) in Rational for m,d,e in C for x in (*m,d,e)))
    ensure(all(len(m)==len(C[0][0]) and d>0 and e>=0 for m,d,e in C))
def ok(C,t,z):
    """Exact test for maximum rel. error <= t under corner-ball model."""
    validate(C,t);a=1-t*t;zz=dot(z,z)
    ensure(all(type(x) in Rational for x in z))
    if not zz:return False
    for m,d,e in C:
        ensure(len(m)==len(z))
        A=sum((a*x-d*y)**2 for x,y in zip(m,z))
        B=(a*e)**2
        H=t*t*d*d*zz-A-B
        if H<0 or H**2<4*A*B:return False
    return True
def curved(C,t,L):
    """Exact obstruction from nonnegative dual weights. L=0 is never valid."""
    validate(C,t)
    ensure(all(type(x) in Rational for x in L))
    if len(L)!=len(C) or min(L)<0 or not any(L):return False
    m=tuple(sum(x*c for x,c in zip(row,L)) for row in zip(*(r[0] for r in C)))
    A=(1-t*t)*sum(d*c for (_,d,_),c in zip(C,L))
    B=sum((dot(o,o)-e*e)*c/F(d) for (o,d,e),c in zip(C,L))
    H=t*sum(e*c for (_,_,e),c in zip(C,L))
    # sqrt(A*B)+H > norm(m)
    if A*B<0:return False
    Z=dot(m,m)-H*H-A*B
    return Z<0 or Z**2<4*H*H*A*B
def midpoint(C):
    """Proposal from the two endpoint nominal ratios. Exact optimum at e=f=0."""
    a,d,_=C[0];b,e,_=C[2]
    x=mul(2/(d+C[1][1]),a)
    y=mul(2/(e+C[3][1]),b)
    X=sqrt(dot(x,x));Y=sqrt(dot(y,y))
    if min(X,Y)<=0:return tuple(F(0) for _ in x)
    return tuple(F((Y*j+X*k)/(X+Y)) for j,k in zip(x,y))
def no_scalar(C,t,m):
    """One center angular obstruction, valid for all positive scalings."""
    validate(C,t)
    ensure(all(type(x) in Rational for x in m))
    return any(dot(m,n)<=0 or dot(m,n)**2<(1-t*t)*dot(m,m)*dot(n,n) for n,d,e in C)
def search(C,t,unit=None):
    """Each of the two consecutive pairs shares a numerator.
    The float search is exploratory. Exact final checks guard both verdicts.
    unit, if provided, restricts to that one ray. A failed restricted search is unknown."""
    validate(C,t);ensure(len(C)==4 and C[0][0]==C[1][0] and C[2][0]==C[3][0])
    if any(e*e>t*t*dot(m,m) or not dot(m,m) for m,d,e in C):return "NO",None
    if unit is None:
        candidate=midpoint(C)
        if ok(C,t,candidate):return "YES",candidate
    p=float(t);a=1.-p*p
    M=[tuple(map(float,C[i][0])) for i in (0,2)]
    n=[sqrt(dot(x,x)) for x in M]
    U=[mul(1/j,m) for m,j in zip(M,n)]
    cos=dot(*U)
    if unit is not None:
        v=tuple(map(float,unit));v=mul(1/sqrt(dot(v,v)),v)
        cost=[dot(v,u) for u in U]
        if min(cost)<=0:return "?",None
    g=[];lo=0;hi=float("inf")
    for j,(_,den,eps) in enumerate(C):
        d=float(den);e=float(eps);r=n[j//2]
        lo=max(lo,e/(d*p)); hi=min(hi,(r-e)/(d*(1-p)))
        g.append((a*d/(2*r),(r*r-e*e)/(2*d*r),p*e/r))
    if not 0<hi or lo>hi or not isfinite(hi):return "?",None
    def calc(R):
        vals=[A*R+B/R+H for A,B,H in g]
        i=0 if vals[0]>=vals[1] else 1
        j=2 if vals[2]>=vals[3] else 3
        x,y=vals[i],vals[j]
        if unit is not None:
            return max(x/cost[0],y/cost[1])**2,None,None
        if cos*x>=y: c,d=x,0
        elif cos*y>=x:c,d=0,y
        elif 1-cos*cos>0:
            c=(x-cos*y)/(1-cos*cos);d=(y-cos*x)/(1-cos*cos)
        else:return float("inf"),None,None
        return c*x+d*y,(c,d),(i,j)
    for _ in range(96):
        u=(2*lo+hi)/3;v=(lo+2*hi)/3
        if calc(u)[0]<=calc(v)[0]:hi=v
        else:lo=u
    R=(lo+hi)/2; val,cs,ij=calc(R)
    if unit is not None:
        v=tuple(map(float,unit));q=mul(1/sqrt(dot(v,v)),v)
    else:
        if not cs:return "?",None
        q=mix(mul(cs[0],U[0]),mul(cs[1],U[1]))
        q=mul(1/sqrt(dot(q,q)),q)
    if unit is None:z=tuple(F(a*R*x) for x in q)
    else:z=mul(F(a*R/sqrt(dot(v,v))),unit)
    if ok(C,t,z):return "YES",z
    if unit is None:
        L=[F(0)]*4
        for k,j in enumerate(ij):L[j]=F(cs[k]/n[k])
        if curved(C,t,L):return "NO",tuple(L)
    return "?",None
