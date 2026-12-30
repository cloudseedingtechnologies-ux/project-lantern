"""Independent scorer controls. No candidate imports or stored decisions."""
import json
import sys
from pathlib import Path
from math import comb, factorial, gcd
from random import Random
from fractions import Fraction as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
import full as Q

A = Q.A
Z = (0,)*64
ONE = Z[:-1]+(1,)
UNIT = Z[:-1]+(0x3f80,)


def need(ok):
    if not ok:
        raise ArithmeticError('referee control')


def test_classes():
    for i,x in enumerate(Q.LEVEL):
        need(Q._guess(x,1)==i)
        if i:
            h=x+Q.LEVEL[i-1]
            need(Q._guess(h,2)==i-(i%2))
            need(Q._guess(3*h-1,6)==i-1)
            need(Q._guess(3*h+1,6)==i)
    ties=0
    for t in (0,1,-1,A,-A):
        for sign in (0,32768):
            for w in (0,1,126,127,128,129,254,255,256,0x3f7f):
                rows=[(-143,4,(sign+v,)*64,1) for v in (w,w+1)]
                got=Q.solve(rows,t)
                v=w+(w%2)
                need(got[0]==((sign+v if v else 0),)*64)
                ties+=1
    return dict(levels=len(Q.LEVEL),midpoints=len(Q.CUT),raw_ties=ties)


def test_margins():
    count=0
    for t in (0,1,-1,A,-A,13292185):
        for den in (9,11):
            for sign in (0,32768):
                for direction in (-1,0,1):
                    # y=10/den min-subnormal units at zero displacement.
                    rows=[(0,0,Z[:-1]+(10+sign,),1),(0,0,Z,den-1)]
                    if direction:
                        rows.append((-144,6,Z[:-1]+(sign+(0 if direction<0 else 2),),1))
                    w,b,p=Q.solve(rows,t)
                    need(w==Z[:-1]+(sign+1,))
                    need(b==(direction==0 or (den==9 and direction<0) or (den==11 and direction>0)))
                    count+=1
    for num,den,t in ((33,31,44616017624380943706644622625123768908233975),
                       (154,87,407510960938781792102614973228054261146878280)):
        rows=[(0,0,Z[:-1]+(0xbf80,),num),(0,1,UNIT,den)]
        for delta in (-1,0,1):
            w,b,p=Q.solve(rows,t+delta)
            need(w==ONE and b==(delta>=0))
    return dict(raw_boundaries=count,edge_cases=6)


def test_polys():
    rng=Random(271207)
    for _ in range(500):
        c=[rng.randrange(-(1<<594),1<<594) for _ in range(13)]
        need(Q._digits(Q._pack(c))==c)
    growth={}
    for k in range(1,7):
        rows=[(0,b,Z[:-1]+(0xbf80 if (b+k)%2 else 0x3f80,),comb(k,b)) for b in range(k+1)]
        for t in (1,-1):
            words,ok,p=Q.solve(rows,t)
            need(words==Z and not ok)
            growth[k]=p
        need(Q.solve(rows,0)==(Z,True,0))
    # Exact one-sided Horner power containment by an independent Taylor sum at j*u/A.
    cnt=0
    for p in (96,192,384):
        for u in (0,A,A//3):
            powers=Q._powers(u,p)
            for j in range(13):
                x=F(u*j,A)
                v=w=F(1)
                for k in range(1,193):
                    w=w*x/k
                    v+=w
                low=v*(1<<p)
                hi=low+2*w*x*(1<<p)/193
                need(powers[j]<=low<=hi<powers[j]+Q.POW_ERROR)
                cnt+=1
    return dict(packed_coefficients=500,extreme_cancellation_max_grid_exponents=growth,exponential_enclosures=cnt)


def test_congruence():
    # Small analogues use the modulus hypothesis only, not the integral bound.
    tests=0
    for den in (2,3,5):
        for u in range(1,den+1):
            for d in (1,2,3):
                beta=den*u*factorial(d)
                for n in (4,9,15,25,35,49):
                    if gcd(beta,n)!=1:continue
                    for j in range(d+1):
                        # Expand the Hermite numerator at j*u/den.
                        poly=[1]
                        for k in range(d+1):
                            for _ in range(n-int(k==0)):
                                v=[0]*(len(poly)+1)
                                for i,x in enumerate(poly):
                                    v[i]+=(j-k)*u*x
                                    v[i+1]+=den*x
                                poly=v
                        a=sum(factorial(k)//factorial(n-1)*poly[k] for k in range(n-1,len(poly)))
                        need((a%n==0)==(j!=0))
                        if j==0:need(a%n==(den**(n-1)*((-u)**d*factorial(d))**n)%n)
                        tests+=1
    return tests


def malformed():
    args=[([],1),([(0,0,Z,1)],A+1),([(0,0,Z,1)],False)]
    for j,b,w,c in [(-145,0,Z,1),(1,0,Z,1),(0,7,Z,1),(0,-1,Z,1),(0,0,Z,65537),(0,0,Z,0),(0,0,Z[:-1],1)]:
        args.append(([(j,b,w,c)],1))
    for w in (-1,65536,0x3f81,0x7f80,0x7fc0,0xff80,True):
        args.append(([(0,0,Z[:-1]+(w,),1)],-1))
    for q in args:
        try:Q.solve(*q)
        except ValueError:continue
        raise ArithmeticError('accepted malformed input')
    return len(args)


if __name__=='__main__':
    print(json.dumps(dict(classes=test_classes(),margins=test_margins(),polynomial=test_polys(),
                    composite_congruence=test_congruence(),invalid=malformed()),sort_keys=True,indent=2))
