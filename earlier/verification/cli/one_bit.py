"""Strict synthetic separation for a split energy flag. Python 3 standard library."""
from fractions import Fraction as F
from struct import pack,unpack
import json

def check(ok):
    if not ok:raise ArithmeticError("failed one-bit witness")
def n2(v):
    return sum(x*x for x in v)
def minus(a,b):
    return tuple(x-y for x,y in zip(a,b))
def bf(v):
    bits=unpack('>I',pack('>f',float(v)))[0]
    return bits & 65535 == 0 and F(float(v))==v
def pair(a,b):
    return (F(a),F(b))*32

C=pair(27,13)
Z=pair(27,F(103,8))
t2=F(1,100)
d=1-t2
def deficit(z,y):
    return n2(minus(z,y))-t2*n2(y)

def observe(dev):
    a=minus(C,dev)
    b=tuple(u+v for u,v in zip(C,dev))
    check(all(map(bf,a+b)))
    s=tuple(x+y for x,y in zip(a,b))
    Q=n2(a)+n2(b)
    check(s==pair(54,26) and Q==59776)
    energyA=2*(n2(a[::2])+n2(b[::2]))-n2(s[::2])
    y=tuple((x+3*t)/4 for x,t in zip(a,b))
    check(n2(minus(y,C))==288)
    check(n2(minus(y[::2],C[::2]))==energyA/16)
    return y,energyA

def run():
    check(all(map(bf,Z)))
    p=[F(n,600) for n in (177,123,163,137)]
    base=[observe(pair(x,y)) for x,y in [(-6,0),(6,0),(0,-6),(0,6)]]
    Y=[y for y,_ in base]
    check(Y==[pair(x,y) for x,y in [(24,13),(30,13),(27,10),(27,16)]])
    M=tuple(sum(a*b for a,b in zip(p,col)) for col in zip(*Y))
    check(M==tuple(d*x for x in C) and sum(p)==1 and min(p)>0)
    lower=sum(a*deficit(M,y) for a,y in zip(p,Y))
    check(lower==F(396,625))
    # A positive flag gives ||err_A||^2<=1/32, ||err_B||^2<=288.
    u=minus(M,Z)
    vA,vB=F(27,100),F(12,25)
    check(vA*vA==n2(u[::2])*F(1,32) and vB*vB==n2(u[1::2])*288)
    bound=deficit(Z,C)+d*288+2*(vA+vB)
    check(bound==-F(6,25))
    # Genuine positive-flag example with dispersion on both groups.
    xs=[1]*3+[0]*29
    ys=[54,41]+[49,47]*4+[48]*22
    dev=tuple(F(v,8) for pair_i in zip(xs,ys) for v in pair_i)
    for e in (dev,tuple(-x for x in dev)):
        y,energy=observe(e)
        check(0<energy==F(3,16)<=F(1,2) and deficit(Z,y)<=bound)
    return {'dimension':64,'weights':[1,3],'energy':59776,'unflagged_lower':str(lower),
            'feasible_flag_upper':str(bound),'witness_group_A_energy':str(energy),
            'true_flag_nonconstant_witnesses':2,'witnesses_ruling_out_unflagged_answer':len(Y)}
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
