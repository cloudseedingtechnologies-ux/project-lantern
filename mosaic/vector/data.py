"""Publicly reproducible workloads for Lantern vector cancellation."""
import random, json, runpy
from hashlib import sha256
from math import isqrt
from pathlib import Path

root=Path(__file__).resolve().parent
frozen=runpy.run_path(str(root/"original/check.py"))
def key(C,pages):
    return sha256(json.dumps([C,pages],separators=(",",":")).encode()).hexdigest()

def original():
    r=random.Random(20261228)
    for i in range(12000):
        d=1+i%7
        def vec(b):
            return tuple(r.randint(-b,b) for j in range(d))
        a=vec(30)
        C=a,isqrt(sum(k*k for k in a))+r.randint(1,160)
        def page(h):
            return ((vec(12),r.randint(-20,20)),r.randint(0,h))
        yield "single",i,C,[page(6)]
        yield "multi",i,C,[page(5) for j in range(2+r.randrange(4))]
    for i in range(5000):
        C=(r.randint(-60,60),),r.randint(-30,100)
        pages=[(((r.randint(-20,20),),r.randint(-20,20)),r.randint(0,4)) for _ in range(r.randint(0,6))]
        yield "scalar",i,C,pages

def old(C,pages):
    x,t=C
    if t<0 or t*t<=sum(v*v for v in x):return False
    return sum(frozen["minimum_grid"](C,a,w,2**20) for a,w in pages)<=2**20

def critical(x,pages):
    # Least integral scalar at which every corner is in the cone.
    def corner(i,y,s):
        if i==len(pages):
            n=sum(a*a for a in y)
            return isqrt(n-1)+1-s if n else -s
        (g,t),w=pages[i]
        return max(corner(i+1,y,s),corner(i+1,tuple(a+w*b for a,b in zip(y,g)),s+w*t))
    return corner(0,x,0)

def fresh(seed):
    rng=random.Random(seed)
    for d in (2,3,8,16,64,128):
        for n in (5,6,8,10):
            for k in range(16):
                vec=lambda:tuple(rng.randint(-17,17) for _ in range(d))
                x=vec()
                P=[((vec(),rng.randint(-9,9)),rng.randint(1,4)) for _ in range(n)]
                tau=critical(x,P)
                for step in (0,-1):
                    yield f"{d}-{n}-{k}-{step}",(x,tau+step),P,step==0

