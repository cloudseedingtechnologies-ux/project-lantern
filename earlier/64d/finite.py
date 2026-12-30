"""Exact common-output decisions for a finite set of rational attention vectors.

Python 3.10+ standard library. Run python3 -IBS finite.py for the fixtures.
Use Fraction(1,10) for 10%. Floats are interpreted as their exact binary values.
solve() enumerates supports. Reserve it for small n. bounds() scales linearly.
"""
from fractions import Fraction as Q
from itertools import combinations

T = Q(1, 10)

def vectors(Y, t):
    Y = [tuple(map(Q, y)) for y in Y]
    if not Y or not Y[0] or any(len(y) != len(Y[0]) for y in Y) or not 0 <= t < 1:
        raise ValueError("Need equal nonempty dimensions and 0 <= t < 1")
    return Y

def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))

def sub(x,y):
    return tuple(a-b for a,b in zip(x,y,strict=True))

def sq(v):
    return dot(v,v)

def mean(p,Y):
    return tuple(dot(p,col) for col in zip(*Y,strict=True))

def bounds(Y, z, p, t=T):
    """Lower > 0 proves infeasibility. Upper <= 0 proves z works. Else unresolved."""
    Y = vectors(Y,t)
    z, p, t = tuple(map(Q,z)), tuple(map(Q,p)), Q(t)
    if len(p)!=len(Y) or min(p)<0 or sum(p)!=1:
        raise ValueError("Need one nonnegative probability per point, summing to 1")
    lower = (1-t*t)*dot(p,map(sq,Y)) - sq(mean(p,Y))
    upper = max(sq(sub(y,z))-t*t*sq(y) for y in Y)
    return lower, upper

def linear(matrix, rhs):
    """Exact Gaussian elimination. None marks a singular support."""
    rows = [list(row)+[r] for row,r in zip(matrix,rhs,strict=True)]
    for i in range(len(rows)):
        k = next((k for k in range(i,len(rows)) if rows[k][i]), None)
        if k is None:
            return None
        rows[i],rows[k] = rows[k],rows[i]
        rows[i] = [x/rows[i][i] for x in rows[i]]
        for k,row in enumerate(rows):
            if k!=i and row[i]:
                rows[k] = [x-row[i]*y for x,y in zip(row,rows[i])]
    return [row[-1] for row in rows]

def solve(Y,t=T):
    """Return (minimum worst squared margin, best z for that margin, dual p)."""
    Y, t = vectors(Y,t), Q(t)
    n, d = len(Y), len(Y[0])
    for size in range(1,min(n,d+1)+1):
        for ids in combinations(range(n),size):
            y0 = Y[ids[0]]
            V = [sub(Y[i],y0) for i in ids[1:]]
            G = [[dot(v,w) for w in V] for v in V]
            rhs = [(1-t*t)*sq(v)/2-t*t*dot(v,y0) for v in V]
            beta = linear(G,rhs)
            if beta is None or sum(beta)>1 or any(b<0 for b in beta):
                continue
            p = [Q(0)]*n
            for i,b in zip(ids,[1-sum(beta)]+beta):
                p[i] = Q(b)
            z = mean(p,Y)
            lo,hi = bounds(Y,z,p,t)
            if lo == hi:
                return lo,z,tuple(p)
    raise ArithmeticError("No matching support. Check the implementation.")

def require(ok):
    if not ok:
        raise ArithmeticError("Fixture mismatch")

def scenarios(c):
    # Mean of a visible c·1 and an unread c·1 + 20 e_i at equal attention.
    return [tuple(c+10*(i==j) for j in range(64)) for i in range(64)]

def demo():
    Y = scenarios(Q(9))
    # All pairs have the same geometry by permutation symmetry.
    pair = solve(Y[:2])[0]
    triple = solve(Y[:3])[0]
    require(pair==Q(-116,25) and triple==Q(902,75))
    p = [Q(1,64)]*64
    bad = bounds(Y,mean(p,Y),p)
    require(bad==(Q(17519,400),)*2)
    print("Pair, triple, 64-way optimal squared margins:",pair,triple,bad[0])

    c = Q(49,4)
    Y = scenarios(c)
    opt = bounds(Y,mean(p,Y),p)
    retained = bounds(Y,[c]*64,p)[1]
    bf16 = bounds(Y,[Q(99,8)]*64,p)[1]
    require(opt==(Q(-421,400),)*2 and retained==Q(51,100) and bf16==Q(-99,100))
    box = solve([[c]*64,[c+10]*64])[0]
    require(box>0)
    print("Retained, optimal real, chosen BF16 margins:",retained,opt[0],bf16)
    print("Infeasibility witness for the wider box only:",box)
    require(solve([[0],[0]])[0]==0 and solve([[0],[1]])[0]>0)
    require(solve([[9],[11]])[0]==0)
    print("PASS zero, mixed zero, and exact equality")

if __name__=="__main__":
    demo()
