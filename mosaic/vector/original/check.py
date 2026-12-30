"""Exact checks of the *new* page-share certificate. Standard library, no data needed."""
import random, json
from itertools import product
from math import isqrt
from fractions import Fraction as F
from collections import Counter

def require(condition):
    if not condition: raise AssertionError("check failed")
def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))
def cone(x,t):
    return t>=0 and dot(x,x)<=t*t
def add(x,y,k=1):
    return tuple(a+k*b for a,b in zip(x,y,strict=True))
def passes(C,W,w,p,q):
    x,t=C
    g,s=W
    return cone(add(tuple(p*a for a in x),g,w*q),p*t+w*q*s)
def minimum_grid(C,W,w,q):
    # Round up sqrt(D)*(q*w) exactly. Another ceiling divides by Delta.
    x,t=C
    g,s=W
    delta=t*t-dot(x,x)
    H=dot(x,g)-t*s
    D=H*H+delta*(dot(g,g)-s*s)
    require(delta>0 and t>0 and D>=0 and w>=0)
    n=D*(q*w)**2
    j=isqrt(n)
    p=max(0,(q*w*H+j+(j*j<n)+delta-1)//delta)
    require(passes(C,W,w,p,q))
    require(p==0 or not passes(C,W,w,p-1,q))
    return p
def endpoints(C,pages):
    x,t=C
    for corner in product((0,1),repeat=len(pages)):
        y,s=x,t
        for a,(W,w) in zip(corner,pages):
            g,b=W
            if a:
                y=add(y,g,w)
                s+=w*b
        if not cone(y,s):return False
    return True

def example():
    # m = z = 1. Multiplying C by 8 represents an upper mass of 1/8.
    C=((-8,),80)
    W=((98,),10)
    require(passes(C,W,1,1,1))
    require(minimum_grid(C,W,1,1)==1)
    require(not passes(((-8000,),80000),W,1001,1,1))
    require(8+98>80+10)
    # With masses in [0,1/10], means 2 and 0 use opposing directions.
    C=((-10,),100)
    pages=[(W,1),(((-100,),10),1)]
    require(endpoints(C,pages))
    require([minimum_grid(C,w,a,10) for w,a in pages]==[8,10])
    require(not cone((0,),-1) and cone((0,),0))
    require(cone((0,),0) and not cone((1,),0))
    for n in range(2001):
        r=F(n,8000)
        y=(1+2*r)/(1+r)
        require((10*abs(y-1)<=abs(y)) == (8*r<=1))
    # Exact delivered vectors, including dense zero and signed cancellation.
    for i,j in product(range(-32,33),repeat=2):
        for a,b in ((0,0),(i,j),(i+1,j-2),(2,0),(10,-1),(-3,-17)):
            error=100*((i-a)**2+(j-b)**2)
            ball=(99*i-100*a)**2+(99*j-100*b)**2
            require((error<=i*i+j*j)==(ball<=100*(a*a+b*b)))

def scalar_support(C,pages):
    (x,),t=C
    return all(sum(w*max(0,sign*g-s) for ((g,),s),w in pages)<=t-sign*x
               for sign in (-1,1))

def test():
    example()
    rng=random.Random(20261228)
    counts=Counter()
    for k in range(12000):
        d=1+k%7
        vec=lambda n:tuple(rng.randint(-n,n) for _ in range(d))
        x=vec(30)
        C=(x,isqrt(dot(x,x))+rng.randint(1,160))
        W=(vec(12),rng.randint(-20,20))
        scale=rng.randint(0,6)
        # For one interval no grid is needed. Check the cost against one.
        p=minimum_grid(C,W,scale,2**20)
        require((p<=2**20)==endpoints(C,[(W,scale)]))
        counts["one_page"]+=1
        pages=[((vec(12),rng.randint(-20,20)),rng.randint(0,5)) for _ in range(2+rng.randrange(4))]
        numerators=[minimum_grid(C,w,a,2**20) for w,a in pages]
        ok=sum(numerators)<=2**20
        full=endpoints(C,pages)
        require(not ok or full)
        counts["multiple_pages"]+=1
        counts["share_pass" if ok else "safe_box_held" if full else "unsafe_box_held"]+=1
        counts["minimum_grid_comparisons"]+=1+len(pages)
    for _ in range(5000):
        C=((rng.randint(-60,60),),rng.randint(-30,100))
        pages=[(((rng.randint(-20,20),),rng.randint(-20,20)),rng.randint(0,4)) for _ in range(rng.randint(0,6))]
        require(scalar_support(C,pages)==endpoints(C,pages))
        counts["scalar_support_vs_enumeration"]+=1
    return dict(sorted(counts.items()),false_passes=0,scalar_mass_checks=2001,
                delivered_vector_checks=65*65*6,seed=20261228,share_denominator=2**20,
                scope="Synthetic cone arithmetic. A held box does not establish an incorrect delivery.")
if __name__=="__main__":print(json.dumps(test(),indent=2))
