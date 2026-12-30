"""Small grid of scalar headroom totals. Exact with orthogonal uncertain
directions, conservative otherwise. Avoid large arbitrary denominators."""
from math import gcd
from itertools import combinations
from gram import prepare,dot

def bands(pages,cap=4096):
    (base,b),*v=prepare(pages)
    if b<sum(abs(h) for x,h in v):return None
    unit=gcd(*(h for x,h in v)) or 1
    if sum(abs(h) for x,h in v)//unit+1>cap:return None
    const=dot(base,base)+sum(dot(x,x) for x,h in v)
    rem=2*sum(abs(dot(x,y)) for (x,h),(y,k) in combinations(v,2))
    states={0:0}
    for x,h in v:
        a=2*dot(base,x)
        nxt={}
        for r,w in states.items():
            for s in (-1,1):
                y=r+s*h
                z=w+s*a
                if y not in nxt or nxt[y]<z:nxt[y]=z
        states=nxt
    upper=const+rem+max(w-(b+r)**2 for r,w in states.items())
    return dict(upper=upper,orthogonal=rem==0,states=len(states),passed=upper<=0)
