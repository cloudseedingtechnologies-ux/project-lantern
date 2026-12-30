"""Exact robust page test in a rational plane. Standard library, integer inputs.
Each row (x,t,L,U) gives m*(x,t), L <= m <= U. Clear shared denominators
first using positive scale factors for (x,t) and masses, respectively.
"""
from functools import cmp_to_key
from math import gcd
from itertools import groupby

def sign(x):
    return (x > 0) - (x < 0)

def radical(a, b, d):
    """sign(a + b sqrt(d))."""
    if not b or not d:
        return sign(a)
    if a*b >= 0:
        return sign(b)
    return sign(a)*sign(a*a - b*b*d)

def two(a, b, d, c, e):
    """sign(a + b sqrt(d) + c sqrt(e)). Square only opposite signs."""
    u = radical(a, b, d)
    v = sign(c) if e else 0
    if not u or not v or u == v:
        return u or v
    return u*radical(a*a + b*b*d - c*c*e, 2*a*b, d)

def compare(q, r):
    """Order (a+b sqrt(d))/h, h>0."""
    a,b,d,h = q
    x,y,z,k = r
    return two(a*k - x*h, b*k, d, -y*h, z)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def primitive(a):
    g = gcd(*a)
    return tuple(x//g for x in a)

def basis(vecs):
    A = B = None
    aa = bb = 0
    for v in vecs:
        if not any(v):
            continue
        if A is None:
            A = primitive(v)
            aa = dot(A,A)
            continue
        c = dot(A,v)
        if B is None:
            w = [aa*x - c*y for x,y in zip(v,A)]
            if any(w):
                B = primitive(w)
                bb = dot(B,B)
        elif aa*bb*dot(v,v) != bb*c*c + aa*dot(v,B)**2:
            raise ValueError("rank above two, use a different certificate")
    return A,B,aa,bb

def changes(a,b,t,aa,bb):
    """Signs of a+b*r+t*sqrt(aa+bb*r*r) near -infinity, then switch roots."""
    first = sign(-b) or sign(a)
    if t == 0:
        return first, [(-a*sign(b),0,0,abs(b))] if b else []
    p, q, w = b*b - t*t*bb, 2*a*b, a*a - t*t*aa
    if first*t < 0:
        first *= sign(p) or sign(-q) or sign(w)
    else:
        first = sign(t)
    disc = q*q - 4*p*w
    roots = []
    if p and disc > 0:
        roots = [(-q*sign(p),s,disc,2*abs(p)) for s in (-1,1)]
    elif not p and q:
        roots = [(-w*sign(q),0,0,abs(q))]
    return first, [(n,s,d,h) for n,s,d,h in roots
                   if radical(a*h+b*n,b*s,d)*t < 0]

def sweep(rows):
    """Return the exact maximum sqrt(norm2)+offset and the Boolean gate.
    Reject unsupported input or a zero lower bound on total mass.
    """
    rows = list(rows)
    if not rows or not rows[0][0]:
        raise ValueError("supply positive dimension and at least one row")
    dim = len(rows[0][0])
    base, constant, inc, fixed = [0]*dim, 0, [], 0
    for x,t,l,h in rows:
        if len(x)!=dim or any(type(v) is not int for v in (*x,t,l,h)) or not 0<=l<=h:
            raise ValueError("integer coordinates, common dimension and 0 <= L <= U required")
        fixed += l
        base = [v+l*u for u,v in zip(x,base)]
        constant += l*t
        if h > l:
            inc.append((tuple((h-l)*u for u in x), (h-l)*t))
    if not fixed:
        raise ValueError("no positive total lower mass")
    A,B,aa,bb = basis([base]+[x for x,_ in inc])
    rank = int(A is not None) + int(B is not None)
    best, count = None, 0
    for polarity in ((1,-1) if rank else (1,)):
        vec = base[:]
        offset = constant
        chosen = []
        events = []
        for i,(x,t) in enumerate(inc):
            a = polarity * dot(A,x) if rank else 0
            if B is not None:
                b = polarity * dot(B,x)
                initial, roots = changes(a,b,t,aa,bb)
                events.extend((r,i) for r in roots)
            else:
                initial = radical(a,t,aa) if A is not None else sign(t)
            chosen.append(initial>0)
            if initial>0:
                vec = [v+u for v,u in zip(vec,x)]
                offset += t
        def record():
            nonlocal best,count
            count += 1
            n = dot(vec,vec)
            if best is None or two(offset-best[1],1,n,-1,best[0]) > 0:
                best = n,offset
        record()
        key = cmp_to_key(compare)
        events.sort(key=lambda item:key(item[0]))
        for _,items in groupby(events, key=lambda item:key(item[0])):
            for _,i in items:
                x,t = inc[i]
                f = -1 if chosen[i] else 1
                chosen[i] = not chosen[i]
                vec = [v+f*u for v,u in zip(vec,x)]
                offset += f*t
            record()
    n,c = best
    if count > 2*len(inc)+2:
        raise ArithmeticError("unexpected number of events")
    return dict(norm2=n,offset=c,safe=c<=0 and n<=c*c,patterns=count,rank=rank)
