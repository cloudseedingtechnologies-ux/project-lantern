"""Exact finishing path. Storage and work grow with requested precision.
Remove even multiplicities only when sign invariance is proved. The direct route
is always available if reduction is skipped or makes the polynomial too large.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from signed import *
def primitive(a):
    a=trim(a)
    if not a:return ()
    u=gcd(*a)*sg(a[-1])
    return tuple(z//u for z in a)
def divide(f,g):
    v=list(f);q=[0]*(len(f)+1-len(g))
    need(g and len(f)>=len(g),'divide shape')
    for j in range(len(q)-1,-1,-1):
        z,m=divmod(v[j+len(g)-1],g[-1])
        need(m==0,'quotient')
        for i,b in enumerate(g):v[i+j]-=b*z
        q[j]=z
    need(not any(v),'remainder')
    return trim(q)
def multiply(f,g):
    r=[0]*(len(f)+len(g)-1)
    for i,v in enumerate(f):
        for j,w in enumerate(g):r[i+j]+=v*w
    return trim(r)
def common(f,g,stats):
    a,b=primitive(f),primitive(g)
    while b:
        while len(a)>=len(b):
            k=len(a)-len(b)
            c=[x*b[-1] for x in a]
            for j,x in enumerate(b):c[k+j]-=x*a[-1]
            stats[0]+=1;stats[1]=max(stats[1],max(map(int.bit_length,c)))
            a=primitive(c)
        a,b=b,a
    return a
def reduce_sign(f):
    if len(f)<=2:return f,(0,0,0)
    stats=[0,0]
    u=primitive(f);c=common(u,[i*u[i] for i in range(1,len(u))],stats)
    if len(c)==1:return f,(0,*stats)
    w=divide(u,c)
    y=square=(1,);i=1
    while len(w)>1:
        g=common(w,c,stats);v=divide(w,g)
        if i%2:y=multiply(y,v)
        for _ in range(i//2):square=multiply(square,v)
        w=g;c=divide(c,g);i+=1
        need(i<=13,'degree')
    need(u==multiply(multiply(y,square),square),'identity')
    if sum(map(abs,y))>=1<<601:return f,(0,*stats)
    return tuple(sg(f[-1])*v for v in y),(len(f)-len(y),*stats)
def finish(D,N,T,initial,first,algebra=True,cap=None):
    """Return provably nearest-even witness and exact feasibility, or unresolved if capped."""
    p=184;trip=initial;rounds=0;numtests=0;extra=0;maxpeak=0;steps=0;cached=None
    while True:
        rounds+=1
        z,f,s,_,_=first if p==184 else surface(D,N,T,trip,p)
        ok,m=midpoint(D,N,T,trip,p,z);numtests+=m
        if ok:
            if algebra and s is None:
                if cached is None:
                    reduced,meta=reduce_sign(f)
                    cached=f,reduced;extra,steps,maxpeak=meta
                if cached[0]==f and extra:
                    s=sign_test(cached[1],T,trip,p)[0]
            if s is not None:
                return z,s>=0,(p,rounds,numtests,extra,steps,maxpeak)
        next_p=2*p
        if cap is not None and next_p>cap:return None,None,(p,rounds,numtests,extra,steps,maxpeak)
        p=next_p;trip=refine(T,p)
