"""Separate post-selection audit using direct unscaled centered deviations."""
from fractions import Fraction as F
from itertools import product
import json,runpy,time,sys
from pathlib import Path
from math import isqrt
pool=runpy.run_path("pool.py")["pool"]

def raw(center,rows):
    def rec(i,x):
        if i==len(rows):yield sum(j*j for j in x[:-1]),x[-1]
        else:
            for s in (-1,1):yield from rec(i+1,[u+s*w for u,w in zip(x,rows[i])])
    yield from rec(0,center)
def dot(a,b):return sum(x*y for x,y in zip(a[:-1],b[:-1]))-a[-1]*b[-1]
def check(v,D,groups):
    P=[list(map(sum,zip(*(x for w,x in g)))) for g in groups]
    center=v+[D]
    aux=[];rho=F(0)
    for g,A in zip(groups,P):
        S=sum(w for w,x in g)
        energy=F(0);b=F(0)
        for w,x in g:
            # Profiles per unit weight from scratch.
            T=[F(a*S,w)-z for a,z in zip(x,A)]
            energy+=F(w,S)*sum(j*j for j in T[:-1])
            b=max(b,max(abs(dot([d+sum(c*s for c,s in zip(col,t)) for d,col in zip(center,zip(*P))],T))
                        for t in product((-1,1),repeat=len(P))))
        k=dot(A,A);h=k-2*b
        if h<=0:h=max(1,k)
        aux.append((k,b,h));rho+=energy/h
    charge=sum(max(0,2*b+rho*h-k) for k,b,h in aux)
    p,tax,info=pool(v,D,groups)
    assert P==[x+[y] for x,y in zip(p["U"],p["c"])]
    assert tax==charge and F(info["rho"])==rho
    assert list(map(F,info["cross"]))==[b for k,b,h in aux]
    z=max(N-q*q for N,q in raw(center,P))
    return z,tax,rho,max(b for k,b,h in aux)
def audit():
    state=89123
    def draw(n):
        nonlocal state
        state=state*48271%2147483647
        return state%n
    def qr(N):return isqrt(N)+int(isqrt(N)**2!=N)
    res=[]
    # Collisions in mixed fields, varying pair credits, and unequal weights.
    for n in (4,8,12,16):
        for scale in (1,16,256):
            gs=[]
            for i in range(n//2):
                a=[(draw(5)-2)*scale for j in range(7)]+[draw(3)-1]
                a[i%7]+=3*scale
                e=[draw(5)-2 for j in range(7)]+[1]
                gs.append([(1,[x+y for x,y in zip(a,e)]),(2,[2*x-y for x,y in zip(a,e)])])
            v=[draw(5)-2 for j in range(7)]
            X=[x for g in gs for w,x in g];A=sum(abs(x[-1]) for x in X)
            table={}
            for y,c in raw(v+[0],X):table[c]=max(y,table.get(c,-1))
            T=max(qr(y)-c for c,y in table.items())
            tests=[]
            for D in (max(T-1,A),T,T+max(1,T//8)):
                z,t,r,b=check(v,D,gs)
                optimum=max(y-(D+c)**2 for c,y in table.items())
                assert z<=optimum<=z+t
                tests.append(dict(D=D,raw=optimum,group=z,debt=str(t),rho=str(r),cross=str(b)))
            res.append(dict(n=n,scale=scale,v=v,groups=gs,tests=tests))
    return json.dumps(res,sort_keys=True,indent=2)+'\n'
if __name__=="__main__":
    start=time.process_time()
    a=audit()
    if sys.argv[1:]==['--write']:
        with open("audit-pool.json","x") as f:f.write(a)
    else:assert Path("audit-pool.json").read_text()==a
    print("PASS grouping audit, 36 checks, CPU seconds",time.process_time()-start)

