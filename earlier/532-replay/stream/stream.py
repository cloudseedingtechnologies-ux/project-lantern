"""Linear-work Lantern screen in exact integer arithmetic. See STREAM.md."""
from itertools import product
from math import isqrt
import json

def gate(C, b, pages, pivot=True):
    """pages is a reiterable sequence of (v, h) rows. Integers, one scale.
    Return True if certified safe. False means unresolved. Input validation
    of page coverage, scale and outward enclosures belongs to the caller."""
    mass = 0
    p = -1
    best = 0
    anchor = ([0]*len(C), 0)
    for i, (v, h) in enumerate(pages):
        if len(v)!=len(C):
            raise ValueError("dimension mismatch")
        mass += abs(h)
        score = sum(x*x for x in v) + h*h
        if pivot and score > best:
            p, best, anchor = i, score, (v, h)
    if b < mass:  # squaring alone would be unsound
        return False
    w, g = anchor
    sides = [([a+s*x for a,x in zip(C,w)], b+s*g)
             for s in ((-1,1) if p>=0 else (0,))]
    R = [0]*len(C)
    a = mass - abs(g)
    worst = 0
    # Three tangent choices per side. The zero choice alone is exact for two pages.
    sums = [[0,0,0] for _ in sides]
    for i,(v,h) in enumerate(pages):
        if i == p:
            continue
        worst = max(worst,abs(h))
        for j,x in enumerate(v):
            R[j] += abs(x)
        for (Y,k),q in zip(sides,sums):
            l = sum(y*x for y,x in zip(Y,v)) - k*h
            q[0] += abs(l)
            q[1] += abs(l-a*h)
            q[2] += abs(l+a*h)
    common = sum(x*x for x in R)
    gap2 = max(0,2*worst-a)**2
    for (Y,k),q in zip(sides,sums):
        correction = min(2*q[0]-gap2,2*min(q[1],q[2])+a*a)
        if sum(y*y for y in Y)-k*k+common+correction > 0:
            return False
    return True

def grid():
    choices=list(product((-64,-32,-16,-8,0,8,16,32,64),(0,4,12),(0,1,2)))
    rows=[]
    for orth in (False,True):
        safe=one=none=old=extra=0
        for A,(k,j,l),(n,r,u) in product((1,2,4,8,16),choices,choices):
            def vertex(m,t):
                X=-2*A+k*m+(0 if orth else n*t)
                Y=n*t if orth else 0
                H=20*A+(10-j)*m+(10-r)*t
                return H>=0 and X*X+Y*Y<=H*H
            truth=all(vertex(m,t) for m,t in product((l,2),(u,2)))
            C=[-4*A+(2+l)*k+(0 if orth else (2+u)*n),(2+u)*n if orth else 0]
            b=40*A+(2+l)*(10-j)+(2+u)*(10-r)
            pages=[([(2-l)*k,0],(2-l)*(10-j)),
                   ([0,(2-u)*n] if orth else [(2-u)*n,0],(2-u)*(10-r))]
            # Old q* by the two support values in each page's axial direction.
            def split(x,t,m):
                plus=max(2*m*(t+x),4*(t+x))
                minus=max(2*m*(t-x),4*(t-x))
                return (plus-minus)//2,(plus+minus)//2
            x,c=split(k,j-10,l)
            y,d=split(n,r-10,u)
            z=40*A-c-d
            opt=z>=0 and (x-4*A+(0 if orth else y))**2+(y*y if orth else 0)<=z*z
            yes=gate(C,b,pages)
            cheap=gate(C,b,pages,False)
            if yes!=truth or ((opt or cheap) and not yes): raise ArithmeticError("grid")
            safe+=truth; one+=yes; none+=cheap; old+=opt; extra+=cheap and not opt
        rows.append(dict(orthogonal=orth,cases=5*len(choices)**2,oracle=safe,one=one,none=none,old=old,added_without_pivot=extra))
    return rows

def sparse():
    out=[]
    for n in (3,4,8,16,32,63,126,252,504,1008):
        copies=max(1,n//63)
        # 63 orthogonal omitted directions at most. U=1, L=0, k=16, j=10.
        C=[0]*64
        pages=[]
        for i in range(n):
            axis=1+i%63
            v=[0]*64
            v[axis]=8
            C[axis]+=8
            pages.append((v,0))
        energy=256*n*copies
        A=isqrt((energy-1)//99)+1
        for a in (A-1,A):
            C[0]=-a
            truth=99*a*a>=energy
            opt=(10*a>=8*n and a*a+energy//4<=(10*a-8*n)**2)
            if opt or any(gate(C,10*a,pages,p)!=truth for p in (False,True)):
                raise ArithmeticError("axes")
        out.append([n,A])
    return out

def controls():
    # No sign check would certify a vector of length 0 with a negative budget.
    if gate([0],1,[([0],2)]): raise ArithmeticError("sign")
    # Dense rotation can lose power. 4 orthogonal Hadamard rows of length 2.
    H=[[1,1,1,1],[1,-1,1,-1],[1,1,-1,-1],[1,-1,-1,1]]
    if any(sum(sum(s*v for s,v in zip(e,col))**2 for col in zip(*H))!=16
           for e in product((-1,1),repeat=4)): raise ArithmeticError("orthogonality")
    if gate([0]*4,4,[(v,0) for v in H]): raise ArithmeticError("rotated")
    if not gate([0]*4,4,[([2*int(i==j) for i in range(4)],0) for j in range(4)]):
        raise ArithmeticError("axis")
    return dict(sign_guard="held",axis="passed",rotation="safe but held")

if __name__=="__main__":
    print(json.dumps(dict(grid=grid(),sparse_n_A=sparse(),controls=controls()),indent=2))
