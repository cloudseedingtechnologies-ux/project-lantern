"""Integer reference for Euclidean mass boxes. No floating arithmetic.
Input rows are (lower, upper, residual-vector, headroom). The contract
must be established upstream. Pass means all independent mass choices
satisfy ||sum m_i x_i|| <= sum m_i h_i. Hold requests more evidence.
"""
from itertools import combinations,product
from collections import Counter
from math import isqrt

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def prepare(pages):
    rows=list(pages)
    if not rows: raise ValueError('empty')
    d=len(rows[0][2])
    if d==0: raise ValueError('empty vector')
    v=[0]*d
    b=total=0
    directions=[]
    for l,u,x,h in rows:
        if (len(x)!=d or not all(type(a) is int for a in (l,u,h,*x))
                or not 0<=l<=u): raise ValueError('integer box required')
        total+=l
        b+=(l+u)*h
        for j,k in enumerate(x): v[j]+=(l+u)*k
        if l<u: directions.append((tuple((u-l)*a for a in x),(u-l)*h))
    if total<=0: raise ValueError('strictly positive lower mass required')
    return [(tuple(v),b)]+directions

def split(pages,scale=1<<40):
    """Sufficient old gate with upward norms and fixed-point q. Exact q* on
    the axis grid. Every choice of q is valid."""
    if type(scale) is not int or scale<1:raise ValueError("positive integer scale required")
    pages=list(pages)
    prepare(pages)
    v=[0]*len(pages[0][2])
    room=0
    for l,u,x,h in pages:
        r2=dot(x,x)*scale**2
        s=isqrt(r2)
        s+=int(s*s<r2)
        q=0 if s==0 else max(l*scale,min(u*scale,scale*((l+u)*s-(u-l)*h*scale)//(2*s)))
        for j,k in enumerate(x):v[j]+=q*k
        room+=min(m*h*scale**2-abs(m*scale-q)*s for m in (l,u))
    return room>=0 and dot(v,v)*scale**2<=room*room

def add(g,i,j,w):
    if not w:return
    z=g[i].get(j,0)+w
    if z:g[i][j]=g[j][i]=z
    else:del g[i][j],g[j][i]

def expand(data):
    """Use the homogeneous signs graph. Index zero is a reference sign.
    The constant and edge sums are in units of four times squared margin."""
    g={i:{} for i in range(len(data))}
    c=sum(dot(x,x)-h*h for x,h in data)
    for i,j in combinations(g,2):
        x,a=data[i];y,b=data[j]
        add(g,i,j,2*(dot(x,y)-a*b))
    return c,g

def free_bound(c,g):
    return c+sum(abs(w) for i,row in g.items() for j,w in row.items() if j>i)

def clone(g):
    return {i:r.copy() for i,r in g.items()}

def join(g,i,j,sign):
    """Constrain sign i to sign times sign j, deleting i."""
    edges=g.pop(i)
    for k,w in edges.items():
        del g[k][i]
        if k!=j:add(g,k,j,sign*w)
    return sign*edges.get(j,0)

def top(row):
    return sorted(row,key=lambda j:(-abs(row[j]),j))

def reduce_star(g,i):
    """Maximize out i. A tail beyond the strongest three is charged in full.
    Binary sign symmetry makes a three-neighbor table exactly pairwise."""
    row=g.pop(i)
    for j in row:del g[j][i]
    neighbors=top(row)
    ids=neighbors[:3]
    cost=sum(abs(row[j]) for j in neighbors[3:])
    if not ids:return cost
    denom=1<<(len(ids)-1)
    terms=[]
    for bits in product((-1,1),repeat=len(ids)-1):
        s=dict(zip(ids,(1,)+bits))
        terms.append((s,abs(sum(row[j]*s[j] for j in ids))))
    def avg(a):
        q,r=divmod(a,denom)
        if r:raise ArithmeticError('lost exact power-of-two scale')
        return q
    for j,k in combinations(ids,2):
        add(g,j,k,avg(sum(v*s[j]*s[k] for s,v in terms)))
    return cost+avg(sum(v for s,v in terms))

def shrink(c,g,log):
    while g:
        # Exact simplifications first. The reference sign is interchangeable
        # with any other sign because flipping every sign changes no product.
        i=min(g,key=lambda i:(len(g[i]),i))
        if len(g[i])<=3:
            log['low_degree']+=1
            c+=reduce_star(g,i)
            continue
        best=None
        for i,r in g.items():
            j=max(r,key=lambda j:(abs(r[j]),-j))
            strength=2*abs(r[j])-sum(map(abs,r.values()))
            if strength>=0:
                candidate=(strength,-i,-j)
                if best is None or candidate>best:best=candidate
        if best is None:break
        _,i,j=best
        c+=join(g,-i,-j,1 if g[-i][-j]>0 else -1)
        log['dominant']+=1
    return c

def relax(c,g,log):
    while g:
        c=shrink(c,g,log)
        if not g: break
        # Pick the star with lowest discarded magnitude.
        def discarded(i):
            r=g[i]
            return sum(abs(r[j]) for j in top(r)[3:]),i
        i=min(g,key=discarded)
        log['charged_stars']+=1
        c+=reduce_star(g,i)
    return c

def visit(c,g,depth,log):
    log['nodes']+=1
    c=shrink(c,g,log)
    if not g:return c
    log['largest_core']=max(log['largest_core'],len(g))
    if not depth:return relax(c,g,log)
    upper=relax(c,clone(g),log)
    if upper<=0:return upper
    # Branch on the relative sign of the strongest pair. Both children
    # together cover all endpoints. Keep the parent's valid upper bound.
    w,i,j=max((abs(w),-i,-j) for i,row in g.items() for j,w in row.items() if i<j)
    child=[]
    for s in (1,-1):
        gg=clone(g)
        cc=c+join(gg,-i,-j,s)
        child.append(visit(cc,gg,depth-1,log))
    return min(upper,max(child))

def assess(pages,depth=0):
    """Returns diagnostic bounds on 4*(||X||²-H²), or a sign failure.
    Even with a finite depth, a nonpositive upper bound proves safety.
    No lower bound is claimed by a positive upper bound."""
    if type(depth) is not int or depth<0:raise ValueError('nonnegative depth')
    p=prepare(pages)
    guard=p[0][1]-sum(abs(h) for _,h in p[1:])
    if guard<0:return dict(verdict='HOLD',guard=guard)
    c,g=expand(p)
    raw=free_bound(c,g)
    log=Counter()
    # Each 3-neighbor elimination divides by at most 4, at most n times per path.
    scale=1<<(2*len(p))
    g={i:{j:w*scale for j,w in row.items()} for i,row in g.items()}
    val=visit(c*scale,g,depth,log)
    # The endpoint objective is integral, so flooring the final upper bound is safe.
    bound=min(raw,val//scale)
    return dict(verdict='PASS' if bound<=0 else 'HOLD', guard=guard,raw=raw,
                upper=bound,log=dict(log))

def pair(pages):
    p=prepare(pages)
    if len(p)>3:raise ValueError('at most two uncertain groups')
    if p[0][1] < sum(abs(h) for x,h in p[1:]):return False
    c,g=expand(p)
    h1=g[0].get(1,0); h2=g[0].get(2,0); J=g.get(1,{}).get(2,0)
    # max over equal endpoint signs vs opposite endpoint signs
    return c + max(J+abs(h1+h2),-J+abs(h1-h2))<=0
