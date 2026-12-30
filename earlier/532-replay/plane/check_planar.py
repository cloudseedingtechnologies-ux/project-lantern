"""Recompute grid, test degeneracies, compare exact optima and run many pages."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from planar import sweep
from itertools import product
from random import Random
from math import isqrt
import json

def require(ok,data):
    if not ok:
        raise ArithmeticError(str(data))

def corners(rows):
    # Compare sums of roots + offsets against the sweep, avoiding its sign code.
    s=sweep(rows)
    dim=len(rows[0][0])
    n,c=s['norm2'],s['offset']
    zero=False
    all_safe=True
    for masses in product(*(sorted({l,h}) for x,t,l,h in rows)):
        w=sum(sum(m*r[0][i] for m,r in zip(masses,rows))**2 for i in range(dim))
        b=sum(m*r[1] for m,r in zip(masses,rows))
        all_safe &= b<=0 and w<=b*b
        # Compare sqrt(n)+c to sqrt(w)+b using rational interval separation.
        # Include exact ties. Root difference can be rational and nonzero only
        # for two perfect squares.
        u,v=isqrt(n),isqrt(w)
        if n==w:
            delta=c-b
        elif u*u==n and v*v==w:
            delta=c-b+u-v
        else:
            scale=1
            while True:
                delta=((c-b)<<scale)+isqrt(n<<(2*scale))-isqrt(w<<(2*scale))
                if delta: break
                scale*=2
        require(delta>=0,[rows,masses,s])
        zero |= delta==0
    require(zero and all_safe==s['safe'],[s,rows])
    return s

def controls():
    test=[
        [((0,0),0,1,2)],
        [((0,0),1,1,2)],
        [((1,1),-2,1,1),((-1,-1),0,0,1)],
        [((1,0),-1,1,1),((0,1),1,0,2),((1,0),-1,0,3)],
        [((1,0),-3,1,1),((1,1),-1,0,2),((-1,1),1,0,2),((0,0),0,0,3)],
        [((1,0),-6,1,1),((2,3),-1,0,1),((-4,-6),2,0,1),((6,9),-3,0,1)],
        [((1,0),-1,1,1),((2**120,1),0,0,1),((2**120,2),1,0,1)],
        [((1,0),-1,1,1),((6,8),-10,0,1),((1,0),0,0,1),((0,1),0,0,1)],
    ]
    for rows in test: corners(rows)
    held=[
        [((1,0,0),0,1,1),((0,1,0),-1,0,2),((0,0,1),0,0,3)],
        [((0,1),0,0,1)], [((1,0),0,1,0)], [((1,0),0,-1,1)],
        [((1.0,0),0,1,1)], [((1,0),0,1,1),((1,),0,0,1)]
    ]
    for rows in held:
        try: sweep(rows)
        except ValueError: continue
        raise ArithmeticError(rows)
    rng=Random(8192)
    safe=0
    for j in range(800):
        d=2 if j%2 else 6
        A,B=[tuple(rng.randint(-2,2) for _ in range(d)) for _ in range(2)]
        rows=[]
        for i in range(1+j%9):
            a,b=rng.randint(-6,6),rng.randint(-6,6)
            x=tuple(a*u+b*v for u,v in zip(A,B))
            l=1 if i==0 else rng.randint(0,2)
            rows.append((x,rng.randint(-25,6),l,rng.randint(l,3)))
        safe+=corners(rows)['safe']
    return dict(degenerate=len(test),rejected_inputs=len(held),randomized=800,seed=8192,safe=safe)

def grid():
    # Twice the stated masses. Optimized coordinate and scalar penalty computed at
    # 2x this mass scale so that the clipped optimum is integral after multiplying x.
    pages=list(product((-64,-32,-16,-8,0,8,16,32,64),(-10,-6,2),(0,1,2)))
    def part(k,t,l):
        s=abs(k)
        if not s: return 0,2*max(l*t,2*t)
        q=max(2*l*s,min(4*s,(l+2)*s+(2-l)*t))
        cost=max(abs(2*l*s-q)+2*l*t,abs(4*s-q)+4*t)
        return (q if k>0 else -q),cost
    split={p:part(*p) for p in pages}
    out=[]
    for ortho in (False,True):
        n=good=old=regained=errors=0
        for A,p1,p2 in product((1,2,4,8,16),pages,pages):
            (k,t,l),(j,u,h)=p1,p2
            s=sweep([((-1,0),-10,2*A,2*A),((k,0),t,l,2),((0,j) if ortho else (j,0),u,h,2)])
            a,c=split[p1]
            b,e=split[p2]
            x=-4*A+a+(0 if ortho else b)
            y=b if ortho else 0
            room=40*A-c-e
            opt=room>=0 and x*x+y*y<=room*room
            # Direct independent vertex Boolean.
            ok=all((z:=20*A-i*t-m*u)>=0 and
                (-2*A+i*k+(0 if ortho else m*j))**2+(m*j if ortho else 0)**2<=z*z
                for i,m in product((l,2),(h,2)))
            errors+=s['safe']!=ok
            n+=1
            good+=s['safe']
            old+=opt
            regained+=s['safe'] and not opt
            require(ok or not opt,[p1,p2,A])
        require(errors==0,errors)
        out.append(dict(orthogonal=ortho,cases=n,safe=good,optimized=old,recovered=regained,disagreements=errors))
    return out

def large():
    # 64D vectors on a plane, center axis of ones and alternating axis both
    # length 8. Scale t by 8 as well. Search for adjacent active masses at
    # which the exact pass changes. This is a designed example, not a trace.
    rng=Random(531)
    pages=[]
    for i in range(256):
        a,b=rng.randint(-64,64),rng.randint(-64,64)
        t=rng.randint(-10,2)
        x=tuple(a+(-1 if k%2 else 1)*b for k in range(64))
        pages.append((x,8*t,0,1))
    def solve(A):
        return sweep([((-1,)*64,-80,A,A)]+pages)
    lo,hi=1,10000
    require(not solve(lo)['safe'] and solve(hi)['safe'],'unbracketed')
    while hi-lo>1:
        mid=(lo+hi)//2
        if solve(mid)['safe']: hi=mid
        else: lo=mid
    # A full-rank perturbation. After multiplying everything by 16,
    # add e_i - e_{62+(i mod 2)} to response coordinates of pages 0..61.
    # Both altered coordinates had the same original value.
    base=((-16,)*64,-1280,hi,hi)
    true,upper=[base],[base]
    opt_lower=0
    for i,(x,t,l,h) in enumerate(pages):
        v=[16*u for u in x]
        exact=v[:]
        charge=0
        if i<62:
            exact[i]+=1
            exact[62+i%2]-=1
            charge=2
        require(sum((a-b)**2 for a,b in zip(exact,v))<=charge**2,i)
        true.append((tuple(exact),16*t,l,h))
        upper.append((tuple(v),16*t+charge,l,h))
        opt_lower+=isqrt(sum(u*u for u in x))+t
    X,Y=pages[-1][0],pages[-2][0]
    require(X[0]*Y[1]!=X[1]*Y[0],'tail span')
    require(opt_lower>2*80*hi,'old split bound')
    try: sweep(true)
    except ValueError as err:
        if 'rank' not in str(err): raise
    else: raise ArithmeticError('full rank passed as planar')
    answer=sweep(upper)
    require(answer['safe'],answer)
    return dict(seed=531,dimension=64,omitted=len(pages),lower_A=lo,lower=solve(lo),
                upper_A=hi,upper=solve(hi),rank64_charged=answer,
                old_penalty_lower=opt_lower//2,active_credit=80*hi)
def lost_coordinate():
    active=((0,0,0),-10,1,1)
    true=[active,((6,0,1),0,0,1),((0,8,0),0,0,1),((0,0,1),0,0,1)]
    def project(charge):
        return [((a,b),t+charge*abs(c),l,h) for (a,b,c),t,l,h in true]
    bad=sweep(project(0))['safe']
    paid=sweep(project(1))['safe']
    exact=all(sum(sum(u*r[0][k] for u,r in zip(w,true[1:]))**2 for k in range(3))<=100
              for w in product((0,1),repeat=3))
    require(bad and not paid and not exact,'dropped coordinate control')
    return dict(unpaid=bad,charged=paid,oracle=exact)

if __name__=='__main__':
    print(json.dumps(dict(controls=controls(),large=large(),grid=grid(),projection=lost_coordinate()),sort_keys=True,indent=2))
