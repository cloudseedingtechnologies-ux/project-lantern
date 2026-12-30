"""Proof prototype for the first missing tick. Run: python3 -IBS first.py"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scout import *

def solve(A,b):
    m=[list(xs)+[y] for xs,y in zip(A,b)]
    for k in range(len(m)):
        row=[x/m[k][k] for x in m[k]]
        m=[row if j==k else [v-u[k]*t for v,t in zip(u,row)] for j,u in enumerate(m)]
    return [u[-1] for u in m]

def primitives(i,aux):
    p=shape(12,12,i,aux)[-1]
    return [v-p[0] for v in p]
def diffs(xs):return [v-u for u,v in zip(xs,xs[1:])]
def var(xs):return sum(map(abs,diffs(xs)))
@cache
def annihilate(i,s):
    d=12
    P=primitives(i,False)
    Q=[primitives(j,True) for j in range(s)]
    I=[j for k in range(s//2) for j in (k,d-1-k)]
    c=solve([[diffs(q)[k] for q in Q] for k in I],[-diffs(P)[k] for k in I])
    S=[t+sum(a*b for a,b in zip(c,values)) for t,values in zip(P,zip(*Q))]
    if any(diffs(S)[k] for k in I):raise ValueError
    rad=max(map(abs,S))
    TV=var(P)+sum(abs(a)*var(q) for a,q in zip(c,Q))
    return rad,TV,c

def value(a,k,i,s):
    A,U,R,D=row(12,12,i,False,a,k)
    rad,TV,c=annihilate(i,s)
    ramp=A*rad
    exponential=A*TV*F(12*a,1<<k)
    extrau=sum(abs(v)*A*row(12,12,j,True,a,k)[1]/row(12,12,j,True,a,k)[0] for j,v in enumerate(c))
    return ramp,exponential,extrau,U

if __name__=='__main__':
    a,k=127,149
    for s in (2,4,6):
        print('s',s)
        for i in range(7):
            z=value(a,k,i,s)
            print('G',i,'passes',sum(z)<1,'log2 price [ramp, exponential, added U, G U]',[lg(x) for x in z])
