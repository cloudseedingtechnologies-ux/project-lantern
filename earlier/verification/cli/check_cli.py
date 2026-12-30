"""Exact second calculation from the CLI's Eight Stars II message. No dependency on its source."""
from itertools import combinations, product
from math import comb
from functools import lru_cache
from collections import Counter
from fractions import Fraction as F
import json

def require(test):
    if not test:
        raise ArithmeticError("inconsistent result")

def shift(e):
    return F(2)**e

@lru_cache(None)
def formats(a,b,p):
    # All scalar optima here are positive and in the normal range of every tested format.
    x=2*a*b/(a+b)
    k=x.numerator.bit_length()-x.denominator.bit_length()
    k-=int(x<shift(k))
    require(-14<=k<=15 and shift(k)<=x<shift(k+1))
    step=shift(k-p+1)
    pair=[(x//step+i)*step for i in (0,1)]
    loss=lambda z:max(abs(z/a-1),abs(z/b-1))
    return min((loss(z),z) for z in pair)

def allowed(rows):
    return 9*max(x for x,_ in rows)<=11*min(x for x,_ in rows)

@lru_cache(None)
def depth(rows,group):
    """Binary decision-tree leaf cost under uniform assignments, and minimum worst depth."""
    if allowed(rows):
        return (0,0)
    n=len(rows)
    if group=='all':
        masks=range(1,1<<(n-1)) # complement symmetry
    else:
        masks=[sum(1<<i for i,(_,bits) in enumerate(rows) if bits[j]) for j in range(len(rows[0][1]))]
    options=[]
    for mask in masks:
        if not 0<mask<2**n-1:
            continue
        left,right=[tuple(r for i,r in enumerate(rows) if mask>>i&1==bit) for bit in (0,1)]
        l,u=depth(left,group)
        r,v=depth(right,group)
        options.append((n+l+r,1+max(u,v)))
    return tuple(map(min,zip(*options)))

def distinguish(rows,w):
    # Can an arbitrary linear parity bit of the positions solve the class?
    n=len(rows)
    if allowed(rows):
        return 0
    m=len(w)
    def groups(mask):
        return [tuple(r for r in rows if sum(b*(mask>>i&1) for i,b in enumerate(r[1]))%2==p) for p in (0,1)]
    for mask in range(1,2**m-1):
        if all(g and allowed(g) for g in groups(mask)):
            return n
    require(sorted(w) in ([9,9,27,27],[1,9,27,27]) and n==6)
    heavy=[i for i,v in enumerate(w) if v==27]
    even,odd=groups(sum(1<<i for i in heavy))
    require(len(odd)==4 and allowed(odd) and len(even)==2)
    require(even[0][1][heavy[0]]!=even[1][1][heavy[0]])
    return n+len(even)

def scalar():
    W=(27,9,9,27,9,9,1,9)
    totals=Counter()
    rows_by_size={}
    peak={p:F(0) for p in [8,11,24,53]}
    for m in (2,3,4):
        sizes=Counter()
        for hidden in combinations(range(8),m):
            keep=[i for i in range(8) if i not in hidden]
            w=tuple(W[i] for i in hidden)
            A=sum(W[i] for i in keep)
            for kept in product((0,1),repeat=8-m):
                count=5-sum(kept)
                if not 0<=count<=m:
                    continue
                B=sum(W[i]*b for i,b in zip(keep,kept))
                rows=tuple((B+sum(v*b for v,b in zip(w,bits)),bits)
                           for bits in product((0,1),repeat=m) if sum(bits)==count)
                n=len(rows)
                require(n==comb(m,count))
                ys=[F(a,400) for a,_ in rows]
                a,b=min(ys),max(ys)
                retained=F(B,4*A)
                fixed=all(10*abs(y-retained)<=y for y in ys)
                ok=allowed(rows)
                require(ok==(max(9*y/10 for y in ys)<=min(11*y/10 for y in ys)))
                require(not fixed or ok)
                for p in peak:
                    loss,z=formats(a,b,p)
                    require((10*loss<=1)==ok)
                    if ok:
                        require(all(10*abs(y-z)<=y for y in ys))
                        peak[p]=max(peak[p],loss)
                unrestricted,worst=depth(rows,'all')
                literal,lit_worst=depth(rows,'literal')
                require(unrestricted==distinguish(rows,w))
                totals['worst_bits']=max(totals['worst_bits'],worst)
                totals['worst_literal']=max(totals['worst_literal'],lit_worst)
                totals.update(dict(states=1,fixed_states=int(fixed),adaptive_states=int(ok),
                                   singleton_states=int(a==b),bits=unrestricted,reading_bits=literal,
                                   mixed_gains=n*int(ok and not fixed and a!=b),
                                   three_leaf_rows=n*int(unrestricted>n)))
                sizes.update(dict(rows=n,fixed=n*fixed,adaptive=n*ok,ambiguous=n*int(ok and a!=b)))
        rows_by_size[m]=dict(sizes)
        totals.update(sizes)
    require([totals[k] for k in ('rows','fixed','adaptive','ambiguous','mixed_gains','bits','reading_bits','three_leaf_rows')]==[8624,1060,3784,1120,850,4960,5515,360])
    a,b=F(2579,2816),F(10,9)
    x=2*a*b/(a+b)
    require(1+F(1,256)<x<1+F(1,128) and formats(a,b,8)==(F(1,10),1))
    require(max(abs(F(129,128)/y-1) for y in [a,b])==F(259,2579))
    return dict(sizes=rows_by_size,totals=dict(totals),peak_relative_by_significand={str(p):str(x) for p,x in peak.items()})

def norm2(z):
    return sum(v*v for v in z)

def triangle(P):
    # P expressed in integer hundredths. Here each is a right triangle with legs length four.
    (x,y),r,s=P
    require(r==(x,y+4) and s==(x+4,y))
    c=x+2,y+2
    q=F(8,norm2(c))
    z=[(1-q)*u for u in c]
    px,py=(z[0]-x)/4,(z[1]-y)/4
    p=[1-px-py,py,px]
    require(min(p)>0 and sum(p)==1)
    require([sum(a*b for a,b in zip(p,w)) for w in zip(*P)]==z)
    # Every point is active. Their weighted mean equals z, giving a matching lower bound.
    for y0 in P:
        require(norm2([a-b for a,b in zip(y0,z)])==q*norm2(y0))
    pairs=[]
    for a,b in combinations(P,2):
        u=100*norm2([x-y for x,y in zip(a,b)])-norm2(a)-norm2(b)
        pairs.append(u<=0 or u*u<=4*norm2(a)*norm2(b))
    return dict(minimax_relative_squared=str(q),center=[str(v/100) for v in z],all_pairs_pass=all(pairs))

def vector():
    A=[(9,24),(9,28),(13,24)]
    B=[(7,25),(7,29),(11,25)]
    a,b=map(triangle,(A,B))
    require(a['all_pairs_pass'] and F(a['minimax_relative_squared'])>F(1,100) and F(b['minimax_relative_squared'])<F(1,100))
    # Any BF16 center for B must satisfy both coordinate restrictions for every disk.
    # Nonpositive coordinates are ruled out by the first disk alone. No rectangles supplied by CLI.
    require(min(B[0])**2*100>norm2(B[0]))
    def bf(code):
        exp,f=divmod(code,128)
        return f if not exp else (128+f)<<(exp-1)
    S=1<<133
    coords=[[100*bf(i) for i in range(0x7f80)
        if all(100*(100*bf(i)-p[j]*S)**2<=norm2(p)*S*S for p in B)] for j in (0,1)]
    valid=[(x,y) for x,y in product(*coords)
           if all(100*((x-S*u)**2+(y-S*v)**2)<=(u*u+v*v)*S*S for u,v in B)]
    require(not valid)
    return dict(A=a,B=b,BF16_coordinate_counts=list(map(len,coords)),BF16_valid=len(valid))

def tightness():
    # 64 dimensions, four hidden positions. All boundary examples share the same s,Q.
    W=[1,1,3,3]; B=[F(1)]*64; m=len(W); U=sum(W); T=16
    mu=[F(3,2)]*64
    s=[m*t for t in mu]; N=[m*b+U*x for b,x in zip(B,s)]
    D=m*T; Q=m*norm2(mu)+16
    E=(m*norm2(W)-U**2)*(m*Q-norm2(s))
    q=F(E,norm2(N))
    z=[(1-q)*x/D for x in N]
    checked=0
    for axis in range(64):
        for sg in (1,-1):
            V=[[mu[j]+(w-2)*2*sg*int(axis==j) for j in range(64)] for w in W]
            require(list(map(sum,zip(*V)))==s and sum(map(norm2,V))==Q)
            Y=[(b+sum(w*x for w,x in zip(W,col)))/T for b,col in zip(B,zip(*V))]
            require(norm2([D*y-n for y,n in zip(Y,N)])==E)
            require(norm2([y-u for y,u in zip(Y,z)])==q*norm2(Y))
            checked+=1
    return dict(boundary_states=checked,relative_squared=str(q),dimension=64)
if __name__=='__main__':
    print(json.dumps(dict(scalar=scalar(),vector=vector(),tightness=tightness()),indent=2,sort_keys=True))
