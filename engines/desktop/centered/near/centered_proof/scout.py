"""Initial exploratory rows. Prints base-2 diagnostics only, no conclusions from them."""
from fractions import Fraction as F
from functools import cache
from math import gcd,lcm,factorial as fac,log2
from collections import Counter
C=1<<64

def mult(f,g):
    ret=[0]*(len(f)+len(g)-1)
    for j,x in enumerate(f):
        for k,y in enumerate(g):
            ret[j+k]+=x*y
    return ret

def ev(f,x):
    y=0
    for v in reversed(f): y=x*y+v
    return y

def translate(f,a):
    g=[]
    for c in reversed(f):
        g=mult(g,[a,1])
        g[0]+=c
    return g

@cache
def shape(d,p,i,aux=False):
    m=p-int(not aux)
    nodes=[x for x in range(-d//2,d//2+1) for _ in range(p)]
    if not aux:nodes.remove(i-d//2)
    else:nodes.extend([0]*i)
    f=[1]
    for a in nodes: f=mult(f,[-a,1])
    n=len(nodes)
    data=[translate(f,v) for v in range(-d//2,d//2+1)]
    gcds=[gcd(*row) for row in zip(*data)]
    if not all(g==0 for g in gcds[:m]) or gcds[m]==0: raise ValueError
    c=lcm(*range(1,n+2))
    prim=[0]+[x*(c//(j+1)) for j,x in enumerate(f)]
    vals=[ev(prim,x) for x in range(-d//2,d//2+1)]
    R=F(max(vals)-min(vals),2*c)
    return n,m,tuple(gcds),R,tuple(F(x,c) for x in vals)

def base(d,a,k):
    if d==6:return 1<<296,F(1,1<<4450)
    b=(6*a).bit_length(); M=min(168,2*(820//b)); B=102<<592
    return B,F(2*B*C<<((M+1)*b), (C-6)*fac(M)<<((M+1)*k+M.bit_length()-1))
@cache
def row(d,p,i,aux,a,k):
    n,m,gcds,R,vals=shape(d,p,i,aux)
    B,lam=base(d,a,k)
    D=0
    for r in range(m,n+1):
        D=gcd(D,(fac(r)*gcds[r]*a**(n-r))<<(k*(r-m)))
    A=F(C*B*a**(n+1),(C-d)*D <<(k*(m+1)))
    U=F(C*fac(n)<<(k*(n-m)),(C-d)*D)*lam
    return A,U,R,D

def lg(f):
    return round(log2(f.numerator)-log2(f.denominator),2)
def table(a,k,d,p):
    B,lam=base(d,a,k)
    print(a,k,d,p,'B',lg(B),'lambda',lg(lam))
    for aux in (False,True):
        print('H' if aux else 'G',' i log2 A log2 U log2 AR log2 D')
        for i in range(d+1 if aux else d//2+1):
            A,U,R,D=row(d,p,i,aux,a,k)
            print(i,lg(A),lg(U),lg(A*R),lg(D))

if __name__=='__main__':
    for d,p in ((6,4),(12,12),(12,13),(12,11)):
        table(127,149,d,p)
