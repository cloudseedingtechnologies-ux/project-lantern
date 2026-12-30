"""Common binomial division of four bivariate Laurent polynomials at seal time."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weights import bank,need,T,enc
from functools import lru_cache
from collections import defaultdict
MAX_E=18
LIM=64
def first(P):
    # The lowest nonzero homogeneous part. Stop as soon as one coordinate witnesses it.
    if not P:return []
    def col(j):return [(x,y,w[j])for (x,y),w in P.items()if w[j]]
    vs=[col(j)for j in range(4)]
    for r in range(T+1):
        for values in vs:
            if not values:continue
            s=tuple(sum(w*x**(r-i)*y**i for x,y,w in values)*math.comb(r,i) for i in range(r+1))
            if any(s):return s
    return []
def zero(P,a,b):
    # Each projected component is an integer of magnitude at most 2^18.
    z=defaultdict(int)
    for (x,y),v in P.items():z[a*x+b*y]+=sum(w<<(j*20) for j,w in enumerate(v))
    return not any(z.values())
def signs(P,extend):
    if not P:return (1<<160)-1,[],None,0
    F=first(P)
    if len(F)==1:return 0,[],0,0
    bits=0;dirs=[];scanned=0
    def candidates():
        if not F or not extend:
            yield from bank.RAYS
            return
        for a in range(0,LIM+1):
            for b in range(-LIM,LIM+1):
                if (a>0 or b>0) and math.gcd(a,b)==1:yield a,b
    for a,b in candidates():
        if F and sum(k*a**(len(F)-1-j)*b**j for j,k in enumerate(F)):continue
        scanned+=1
        if zero(P,a,b):
            if abs(a)+abs(b)<=16:bits|=1<<bank.RAYS.index((a,b))
            if extend:dirs.append((b,-a) if b>0 else (-b,a))
    if F:need(len(dirs)<=len(F)-1,'root count')
    return bits,sorted(dirs,key=lambda t:(abs(t[0])+abs(t[1]),t)),len(F)-1 if F else None,scanned
def divide(P,u,v):
    # On each line, partial sums are the coefficients after division by 1-X^u Y^v.
    # Reject a stride at the first nonzero terminal sum or storage bound.
    need(u>0 or u==0 and v>0,'orientation')
    prev=None;result={};volume=[0]*4
    for k in sorted(P,key=lambda k:(u*k[1]-v*k[0],k)):
        x,y=k
        group=u*y-v*x
        if group!=prev:
            if prev is not None and any(s):return None
            s=[0]*4
        elif any(s):
            hops=(x-xx)//u if u else (y-yy)//v
            need(hops>0 and (xx+hops*u,yy+hops*v)==k,'primitive step')
            if len(result)+hops>2048:return None
            for j,a in enumerate(s):
                volume[j]+=hops*abs(a)
                if volume[j]>262144:return None
            for j in range(hops):
                result[xx+j*u,yy+j*v]=tuple(s)
        for j,a in enumerate(P[k]):s[j]+=a
        xx,yy=x,y;prev=group
    if any(s):return None
    need(bool(result),'null quotient')
    return result
def split(P,candidates):
    K=[];rejected=[]
    # Try a discarded direction again only after a successful division in another direction.
    while len(K)<MAX_E:
        old=len(K)
        for u,v in candidates:
            candidate=divide(P,u,v)
            if candidate is not None:
                K.append((u,v));P=candidate
                if len(K)==MAX_E:break
            else:rejected.append((u,v))
        if len(K)==old:break
    need(all(sum(abs(q[j])for q in K)<=256 for j in range(2)),'Laurent support')
    return P,K,len(rejected)
def check(P,H,K):
    # Independent multiplication in the Laurent ring. Used only in audit controls.
    for x,y in reversed(K):
        out=defaultdict(lambda:[0]*4)
        for (a,b),z in H.items():
            for j,v in enumerate(z):
                out[a,b][j]+=v
                out[a+x,b+y][j]-=v
        H={k:tuple(z)for k,z in out.items()if any(z)}
    need(H==P,'factor identity')
    return True
