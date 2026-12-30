"""Exact coordinate systems for four signed value channels. No query input."""
from math import gcd
from itertools import permutations,combinations
from collections import Counter,defaultdict

EYE=tuple(tuple(int(i==j) for j in range(4))for i in range(4))
def primitive(v):
    g=gcd(*v)
    if not g:return ()
    if next(z for z in v if z)<0:g=-g
    return tuple(x//g for x in v)
def dot(x,y):return sum(a*b for a,b in zip(x,y,strict=True))
def det(M):
    if not M:return 1
    if len(M)==1:return M[0][0]
    return sum((-1)**j*a*det(tuple(row[:j]+row[j+1:] for row in M[1:])) for j,a in enumerate(M[0]) if a)
def independent(rows,limit=4):
    """Rank-revealing scan of at most four lanes. Keep small integer witnesses."""
    basis=[];pivots=[]
    R=[]
    for v in rows:
        if not v:continue
        u=v
        for p,z in zip(pivots,basis):
            if u[p]:
                u=primitive(tuple(z[p]*a-u[p]*b for a,b in zip(u,z)))
                if not u:break
        if u:
            pivots.append(next(i for i,x in enumerate(u)if x))
            basis.append(u);R.append(v)
            if len(R)==limit:break
    return tuple(R),tuple(pivots)
def duals(M):
    """Return nonzero integral multiples of rows of inverse transpose."""
    if len(M)!=4 or not det(M):raise ValueError('singular frame')
    vec=[]
    for i in range(4):
        S=M[:i]+M[i+1:]
        w=tuple((-1)**(i+j)*det(tuple(r[:j]+r[j+1:]for r in S))for j in range(4))
        w=primitive(w)
        if any((dot(w,row)!=0)!=(i==k)for k,row in enumerate(M)):raise ValueError('inverse')
        vec.append(w)
    return tuple(vec)
def separate(P,F):
    """F is a right (synthesis) basis. Only retain integral rank-one contributions."""
    if any(max(map(abs,u))>262144 for u in F):return ()
    G=duals(F)
    out=[]
    for u,v in zip(G,F):
        n=dot(u,v)
        slab={}
        vol=0
        for p,z in P.items():
            k,r=divmod(dot(u,z),n)
            if r:return ()
            if k:
                vol+=abs(k)
                if vol*max(map(abs,v))>262144:return ()
                slab[p]=tuple(k*b for b in v)
        if slab:out.append(slab)
    return out
def frequent(P):
    # May be implemented by in-place heapsort of indices by primitive direction.
    freq=Counter(primitive(z) for z in P.values())
    order=sorted(freq,key=lambda h:(-freq[h],sum(map(abs,h)),h))
    return independent(order+list(EYE))[0]
def projected(P,u,v):
    lines=defaultdict(lambda:[0,0,0,0])
    for (x,y),z in P.items():
        q=lines[u*y-v*x]
        for i in range(4):q[i]+=z[i]
    return (tuple(z) for z in lines.values() if any(z))
def complement(rows):
    # Nullspace by extending a line-sum row basis with coordinate axes.
    orig,_=independent(rows)
    if len(orig)in(4,0):return ()
    T=independent((*orig,*EYE))[0]
    return duals(T)[len(orig):]
RAYS=tuple(sorted(((x,y)for x in range(5)for y in range(-4,5)if (x>0 or y>0)
             and gcd(x,y)==1 and abs(x)+abs(y)<=4),key=lambda t:(abs(t[0])+abs(t[1]),t)))
def annihilator(P):
    # Each null vector row w makes w.V divisible by 1-X^u Y^v.
    # At most 36 retained normals for the twelve primitive slopes of norm <= 4.
    candidates=Counter()
    for x,y in RAYS:candidates.update(complement(projected(P,x,y)))
    order=sorted(candidates,key=lambda h:(-candidates[h],sum(map(abs,h)),h))
    U=independent(order+list(EYE))[0]
    return duals(U)
def powers_vanish(P):
    for j in range(4):
        if sum(z[j]for z in P.values()):return False
        for a in range(2):
            if sum(k[a]*z[j]for k,z in P.items()):return False
    return True
