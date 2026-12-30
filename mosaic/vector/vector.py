"""Integer robust page test. No bottom-up enumeration of page endpoints.

C=(x,tau), pages=[((g,t),w), ...]. Multiply all quantities by positive
common scales beforehand so that C and each w*(g,t) use the same unit.
fast returns a sufficient boolean, stage, and dominant merge count.
exact returns a decision, a responsible mask, the peak squared excess
(or None when a negative scalar already fails), and work counters.
"""
from itertools import combinations
from collections import Counter

def _terms(C,pages):
    x,t=C
    if not x or any(type(a)!=int for a in (*x,t)): raise ValueError("integer center")
    P=[]
    for (g,s),w in pages:
        if len(g)!=len(x) or any(type(a)!=int for a in (*g,s,w)) or w<0:
            raise ValueError("page or width")
        P.append(tuple(w*a for a in (*g,s)))
    return (*x,t), P

def _pair(i,j):
    return (i,j) if i<j else (j,i)

def _plus(J,i,j,v):
    k=_pair(i,j)
    n=J.get(k,0)+v
    if n: J[k]=n
    elif k in J: del J[k]

def _gram(C,P):
    # Q(a,b) = spatial inner product minus scalar product
    U=[tuple(2*a+sum(p[j] for p in P) for j,a in enumerate(C))]+P
    def Q(a,b):
        return sum(v*w for v,w in zip(a[:-1],b[:-1]))-a[-1]*b[-1]
    c=sum(Q(a,a) for a in U)
    J={}
    for i,j in combinations(range(len(U)),2):
        t=2*Q(U[i],U[j])
        if t:J[i,j]=t
    return c,J

def _graph(J):
    rows={}
    for (i,j),v in J.items():
        rows.setdefault(i,{})[j]=v
        rows.setdefault(j,{})[i]=v
    return rows

def _order(rows):
    for i,r in rows.items():
        j=max(r,key=lambda z:(abs(r[z]),-z))
        yield (sum(map(abs,r.values()))-2*abs(r[j]),i,j)

def _fold(c,J,i,j,s):
    # Constrain spin i to s times spin j. Zero edges are removed.
    T={}
    for (a,b),v in J.items():
        if i!=a and i!=b:T[a,b]=v
    for (a,b),v in J.items():
        if i==a or i==b:
            k=a if i==b else b
            if k==j:c+=s*v
            else:_plus(T,k,j,s*v)
    return c,T

def fast(C,pages):
    """Sufficient only. No labels or corner lookups. Polynomial in page count."""
    A,P=_terms(C,pages)
    if A[-1]+sum(min(0,p[-1]) for p in P)<0:return False,"negative",0
    c,J=_gram(A,P)
    steps=0
    while True:
        upper=c+sum(map(abs,J.values()))
        if upper<=0:return True,("merge" if steps else "absolute"),steps
        if not J:return False,"positive",steps
        rows=_graph(J)
        gap,i,j=min(_order(rows))
        if gap>0:break
        c,J=_fold(c,J,i,j,1 if rows[i][j]>0 else -1)
        steps+=1
    # Use at most two negative-product triangles, charging only remaining
    # edge capacity. A common edge must never be spent twice.
    capacities={e:abs(v) for e,v in J.items()}
    for step in (1,2):
        best=(0,())
        for i,j,k in combinations(sorted(rows),3):
            edges=((i,j),(i,k),(j,k))
            a,b,d=(J.get(e,0) for e in edges)
            if a*b*d<0:
                best=max(best,(min(capacities[e] for e in edges),edges))
        amount,edges=best
        if amount==0:break
        upper-=2*amount
        for e in edges:capacities[e]-=amount
        if upper<=0:return True,"triangle"+str(step),steps
    return False,"unresolved",steps

def _opt(c,J,alive,stats):
    """Return the exact maximum and a maximizing spin assignment."""
    stats["nodes"]+=1
    if not J:
        stats["leaves"]+=1
        return c,{i:1 for i in alive}
    rows=_graph(J)
    gap,i,j=min(_order(rows))
    if gap<=0:
        stats["merges"]+=1
        sign=1 if rows[i][j]>0 else -1
        r,z=_opt(*_fold(c,J,i,j,sign),alive-{i},stats)
        z[i]=sign*z[j]
        return r,z
    u=min(rows,key=lambda k:(len(rows[k]),k))
    if len(rows[u])==3:
        stats["stars"]+=1
        # |a s1+b s2+d s3| is even. Its only terms are constant and pairs.
        # Scale the entire child by 4 so all coefficients remain integers.
        a,b,d=sorted(rows[u])
        h=rows[u]
        T={e:4*v for e,v in J.items() if u not in e}
        v0=4*c
        for s,t in ((-1,-1),(-1,1),(1,-1),(1,1)):
            k=abs(h[a]+s*h[b]+t*h[d])
            v0+=k
            _plus(T,a,b,s*k)
            _plus(T,a,d,t*k)
            _plus(T,b,d,s*t*k)
        r,z=_opt(v0,T,alive-{u},stats)
        if r%4:raise ArithmeticError("star scale")
        z[u]=1 if sum(v*z[k] for k,v in h.items())>=0 else -1
        return r//4,z
    stats["splits"]+=1
    # Remaining graph has minimum nonzero degree >=4. Split a pair,
    # not a complete page word. Opposite global spin signs are equivalent.
    choices=[]
    for s in (1,-1):
        r,z=_opt(*_fold(c,J,i,j,s),alive-{i},stats)
        z[i]=s*z[j]
        choices.append((r,z))
    return max(choices,key=lambda p:p[0])

def exact(C,pages):
    A,P=_terms(C,pages)
    stats=Counter()
    if A[-1]+sum(min(0,p[-1]) for p in P)<0:
        mask=sum(1<<j for j,p in enumerate(P) if p[-1]<0)
        stats["negative"]=1
        return False,mask,None,stats
    value,z=_opt(*_gram(A,P),set(range(len(P)+1)),stats)
    mask=sum(1<<j for j in range(len(P)) if z[0]==z[j+1])
    y=tuple(v+sum(p[k] for j,p in enumerate(P) if mask>>j&1) for k,v in enumerate(A))
    if value!=4*(sum(v*v for v in y[:-1])-y[-1]**2):raise ArithmeticError("back-substitution")
    return value<=0,mask,value//4,stats

