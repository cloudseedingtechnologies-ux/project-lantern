"""Exact finite BF16 search for the intersection of a box and a concentric ball.
Python 3.10+ with standard library. Inputs are integers or Fractions.
The slow implementation deliberately uses exact signs for breakpoints.
"""
from fractions import Fraction as F
from functools import cmp_to_key
from itertools import product
from random import Random
from typing import NamedTuple
from ball import GRID, nearest, exact, smaller
from intersection import violation, accepts

class Answer(NamedTuple):
    feasible: bool
    z: tuple
    margin: tuple    # first entry + 2*sqrt(second entry)
    candidates: int

def compare(x,y):
    return int(smaller(y,x))-int(smaller(x,y))

def events(c,r,d,grid):
    """With c >= 0, return start index and list of (a+sqrt(b), next index)."""
    j0=nearest(d*c,True)
    j1=nearest(c,False)
    # If d=1 and c is a tie, either nearest endpoint minimizes the sum.
    if not r or j0>=j1:
        return j1,[]
    start=j0
    switches=[]
    for j in range(j0,j1):
        x,y=grid[j],grid[j+1]
        a,b=abs(x-d*c),abs(y-d*c)
        C=(y-x)*(2*c-y-x)
        if not (0<=a<b and C>0):
            raise ArithmeticError('midpoint range')
        if 2*r*(b-a)<=C:
            start=j+1
            continue
        if (b*b-a*a)*r>=C*b:
            at=((b*b-a*a)/C,F(0))
        else:
            u=2*r*b-C
            at=(u/(2*r*r),(u*u-4*r*r*a*a)/(4*r**4))
            if at[1]<0:raise ArithmeticError("crossing")
        switches.append((at,j+1))
    if switches and switches[0][1]<=start:raise ArithmeticError("index")
    return start,switches

def solve_joint(center,caps,R,t=F(1,10)):
    c,r=tuple(map(exact,center)),tuple(map(exact,caps))
    R,t=exact(R),exact(t)
    if len(c)!=len(r) or not c or min(r)<0 or R<0 or not 0<=t<1:
        raise ValueError("invalid parameters")
    d=1-t*t
    moves=[]; index=[]
    for i,(x,h) in enumerate(zip(c,r)):
        j,seq=events(abs(x),h,d,GRID)
        index.append(j)
        moves.extend((v,i,k) for v,k in seq)
    def test():
        z=tuple(-GRID[j] if x<0 else GRID[j] for x,j in zip(c,index))
        value=violation(c,r,R,t,z)
        return (value[0],4*value[1]),z,value
    best=test()
    count=1
    moves.sort(key=cmp_to_key(lambda x,y:compare(x[0],y[0])))
    for pos,(v,i,k) in enumerate(moves):
        if index[i]+1!=k:
            raise ArithmeticError("out of order")
        index[i]=k
        if pos+1<len(moves) and compare(v,moves[pos+1][0])==0:
            continue
        trial=test();count+=1
        if smaller(trial[0],best[0]): best=trial
    return Answer(accepts(best[2]),best[1],best[2],count)

def tests():
    # Exhaust all local BF16 possibilities between the nearest enclosing codes
    # of d*c and c (outside choices are dominated). Check objective, not just sign.
    rng=Random(67113)
    ok=rescues=ev=0
    for q in range(640):
        n=2+(q%2)
        t=(F(1,20),F(1,10),F(3,20))[q%3]
        c=tuple(F(rng.randrange(1024,2048)*rng.choice([-1,1]),1024) for _ in range(n))
        r=tuple(F(rng.choice([0,1,4,25,50,101,173,227,383]),1024) for _ in range(n))
        R=F(rng.randrange(0,450),1024)
        ans=solve_joint(c,r,R,t)
        f=ans.margin[0],4*ans.margin[1]
        ok+=ans.feasible;ev+=ans.candidates
        def grid(x):
            d=1-t*t;L=nearest(d*abs(x));U=nearest(abs(x),True)
            return [(-1 if x<0 else 1)*v for v in GRID[L:U+1]]
        for z in product(*(grid(x) for x in c)):
            a,b=violation(c,r,R,t,z)
            if smaller((a,4*b),f):raise ArithmeticError((q,z,ans))
        v=violation(c,r,R,t,[(-1 if x<0 else 1)*GRID[nearest((1-t*t)*abs(x))] for x in c])
        rescues+=ans.feasible and not accepts(v)
    print("640 grid comparisons, feasible, recovered vs rounded uniform, total candidates",ok,rescues,ev)
    c=[1]*64;r=[F(1,4096)]*62+[F(3,4)]*2
    sol=solve_joint(c,r,F(801,1000))
    if not sol.feasible or not sol.candidates<=193: raise ArithmeticError(sol)
    print("64D intersection, first and last coordinates, candidates, margin A+2 sqrt(B)",sol.z[0],sol.z[-1],sol.candidates,sol.margin)
    for rad in [F(0),F(1),F(3)]:
        for t in (F(0),F(1,10)):
            checks=[([0],[0],True),([0],[1],rad==0),([2],[0],True)]
            for center,caps,ok in checks:
                if solve_joint(center,caps,rad,t).feasible!=ok:raise ArithmeticError("zero")
    print("PASS")
if __name__=='__main__':tests()
