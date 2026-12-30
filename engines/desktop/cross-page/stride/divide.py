"""Integer polynomial decompositions. Group by exact paired directions, never by observed queries."""
from math import gcd
from collections import defaultdict,Counter
from functools import lru_cache
N=2048
MAX=1<<18
MAXSTRIDE=127
MAXCOUNT=48
def need(p,m):
    if not p:raise ValueError(m)
def hull(keys):
    pts=sorted(keys)
    if len(pts)<3:return pts
    def half(xs):
        s=[]
        for x,y in xs:
            while len(s)>1:
                u,v=s[-2];a,b=s[-1]
                if (a-u)*(y-v)>(x-u)*(b-v):break
                s.pop()
            s.append((x,y))
        return s[:-1]
    return half(pts)+half(reversed(pts))
def candidates(P):
    boundary=hull(P)
    if len(boundary)<2:return []
    edges={}
    for (x,y),(u,v) in zip(boundary,boundary[1:]+boundary[:1]):
        i,j=u-x,v-y;g=gcd(i,j)
        edges[i//g,j//g]=g
    result=[]
    for (x,y),n in edges.items():
        if (x>0 or (x==0 and y>0))and(-x,-y)in edges:
            result.append((x,y,min(n,edges[-x,-y])))
    return sorted(result,key=lambda z:(-z[2],z[0],z[1]))
def cancels(P,a,b):
    # One signed mixed-radix integer per projected line, no floating arithmetic.
    h=defaultdict(int)
    for (x,y),c in P.items():h[a*x+b*y]+=sum(v<<(20*i)for i,v in enumerate(c))
    return not any(h.values())
def directions(P,rays):
    if not P:return (1<<len(rays))-1
    mask=0
    for x,y,n in candidates(P):
        a,b=(-y,x)if y<=0 else(y,-x)
        if abs(a)+abs(b)<=16 and cancels(P,a,b):
            mask|=1<<rays.index((a,b))
    return mask
def split(P,u,v):
    """Divide by a possibly nonprimitive directed segment. The quotient must fit."""
    need(u>0 or u==0 and v>0,'orientation')
    def group(k):
        a,b=k
        return u*b-v*a, a%u if u else b%v
    ordered=sorted(P,key=lambda k:(*group(k),k))
    ans={}
    vol=[0]*4
    previous=None
    z=()
    for point in ordered:
        x,y=point
        key=group(point)
        if key!=previous:
            if any(z):return None
            z=P[point]
        else:
            if any(z):
                t=(x-oldx)//u if u else (y-oldy)//v
                need(t>0 and (oldx+t*u,oldy+t*v)==point,'residue')
                if len(ans)+t>N:return None
                for j,p in enumerate(z):
                    vol[j]+=abs(p)*t
                    if vol[j]>MAX:return None
                for l in range(t):ans[oldx+l*u,oldy+l*v]=z
            z=tuple(a+b for a,b in zip(z,P[point]))
        previous=key
        oldx,oldy=x,y
    if any(z):return None
    return ans
def strides(P,x,y,maxlen):
    # A first occupied coefficient must have another term in its residue class.
    # Every candidate stride therefore divides at least one strictly positive gap.
    a,b=min(P)
    maximum=min(maxlen,MAXSTRIDE//max(x,abs(y)))
    if not maximum:return ()
    gaps=[(u-a)//x if x else v-b for u,v in P if (u-a)*y==(v-b)*x and (u,v)!=(a,b)]
    return tuple(k for k in range(maximum,0,-1)if any(h%k==0 for h in gaps))
def reduce(P):
    factors=[];fail=0
    while P and len(factors)<MAXCOUNT:
        initial=len(factors)
        for x,y,n in candidates(P):
            if not cancels(P,-y,x):continue
            for k in strides(P,x,y,n):
                u,v=k*x,k*y
                while len(factors)<MAXCOUNT:
                    part=split(P,u,v)
                    if part is None:
                        fail+=1
                        break
                    need(part,'empty')
                    factors.append((u,v));P=part
                if len(factors)==MAXCOUNT:break
            if len(factors)==MAXCOUNT:break
        if len(factors)==initial:break
    need(all(sum(abs(t[j])for t in factors)<=256 for j in [0,1]),'support bound')
    return tuple(sorted(factors)),P,fail
def add(P,k,v):
    x=tuple(t+u for t,u in zip(P[k],v))if k in P else v
    if any(x):P[k]=x
    else:P.pop(k,None)
def coalesce(rows):
    P={}
    for x,y,*v in rows:add(P,(x,y),tuple(v))
    return P
def expand(C):
    out={}
    for directions,H in C:
        for u,v in reversed(directions):
            w=H.copy()
            for (x,y),vec in H.items():add(w,(x+u,y+v),tuple(-t for t in vec))
            H=w
        for k,vec in H.items():add(out,k,vec)
    return out
def colors(rows):
    # Integer scale and four-vector direction. No label or page-order information.
    C=defaultdict(dict)
    for x,y,i,j,k,l in rows:
        w=i,j,k,l
        g=gcd(*w)
        if not g:continue
        if next(s for s in w if s)<0:g=-g
        key=tuple(a//g for a in w)
        add(C[key],(x,y),w)
    return [p for _,p in sorted(C.items())if p]
def orient(P):
    # On candidate lines, insist on the first two exact scalar moments vanishing.
    if len(P)<5:return [P]
    if candidates(P) and any(cancels(P,-y,x)for x,y,_ in candidates(P)):return [P]
    j=next(i for i,t in enumerate(next(iter(P.values())))if t)
    left=dict(P)
    found=[]
    for a,b in SMALL:
        if len(left)<5:break
        groups=defaultdict(list)
        for x,y in left:groups[x*b-y*a].append((x,y))
        take={}
        for ks in groups.values():
            if len(ks)<5:continue
            if sum(left[k][j]for k in ks):continue
            if sum(left[k][j]*(k[0] if a else k[1])for k in ks):continue
            for k in ks:take[k]=left.pop(k)
        if take:found.append(take)
    if left:found.append(left)
    return found
SMALL=tuple(sorted(((x,y)for x in range(9)for y in range(-8,9)if(x>0 or y>0)and gcd(x,y)==1),
             key=lambda t:(abs(t[0])+abs(t[1]),t)))
def merge(items):
    totals=defaultdict(dict)
    for key,part in items:
        for k,v in part.items():add(totals[key],k,v)
    return [(t,v)for t,v in sorted(totals.items())if v]
def cost(items):
    return sum(35*len(part)+70*len(k)+200 for k,part in items)
def components(rows,method):
    P=coalesce(rows)
    if not P:return [],0
    base,H,f=reduce(P)
    E=[(base,H)]
    if method=='wide' or len(H)<=128 or cost(E)<=13500:return E,f
    if method not in ('forest','line'):raise ValueError(method)
    C=colors(rows)
    if len(C)>192:return E,f
    ans=[]
    for p in C:
        for group in (orient(p) if method=='line'else [p]):
            k,h,bad=reduce(group);f+=bad
            ans.append((k,h))
            if sum(len(s)for _,s in ans)>2048:return E,f
    if cost(merge(ans))<cost(E):return merge(ans),f
    return E,f
