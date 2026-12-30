"""Exact planar Lorentz test for arbitrarily many pages. Python integers only.
Sweep p(u) = ((1-u^2),2u)/(1+u^2). No angular sampling or float roots.
Run python3 -IBS circle.py PATH_TO_PRIOR_check.py
"""
from functools import cmp_to_key
from itertools import groupby
from random import Random
from collections import Counter
from math import isqrt
import runpy
import sys
import json

def sign(x):
    return (x>0)-(x<0)

def affine_sign(a,b,d):
    """sign(a+b sqrt(d)), d >= 0."""
    if d==0 or b==0: return sign(a)
    if a==0 or sign(a)==sign(b): return sign(b)
    return sign(a)*sign(a*a-d*b*b)

def compare(r,s):
    """Sign of (a + b sqrt(d))/c minus (e + f sqrt(h))/j, positive c,j."""
    a,b,d,c=r
    e,f,h,j=s
    A=a*j-e*c
    B=b*j
    C=-f*c
    first=affine_sign(A,B,d)
    last=sign(C*h)
    if not first:return last
    if not last or first==last:return first
    return first*affine_sign(A*A+B*B*d-C*C*h,2*A*B,d)

def planar(C,pages):
    """Return (safe, violating_mask_or_None, full_cone_checks).
    Precondition: 2D integer vectors, nonnegative integer widths.
    """
    (x,y),tau=C
    active=set()
    events=[]
    wraps=False
    for i,(((a,b),s),w) in enumerate(pages):
        if w<0:raise ValueError('negative width')
        if not w:continue
        # Sign of A*u^2+B*u+C0. Omit double roots as they cannot change sign.
        A=-a-s
        B=2*b
        C0=a-s
        positive=(A,-B,C0)>(0,0,0)
        if positive:
            active.add(i)
            x+=w*a
            y+=w*b
            tau+=w*s
        if A:
            D=B*B-4*A*C0
            if D>0:
                for h in (-1,1):events.append(((-B*sign(A),h,D,2*abs(A)),i))
        elif B:
            wraps=True
            events.append(((-C0*sign(B),0,0,abs(B)),i))
    checked=1
    if tau<0 or tau*tau<x*x+y*y:return False,tuple(sorted(active)),checked
    key=cmp_to_key(compare)
    events.sort(key=lambda ev:key(ev[0]))
    consumed=0
    for _,group in groupby(events,key=lambda ev:key(ev[0])):
        for _,i in group:
            consumed+=1
            ((a,b),s),w=pages[i]
            if i in active:
                active.remove(i)
                w=-w
            else:active.add(i)
            x+=w*a
            y+=w*b
            tau+=w*s
        if consumed==len(events) and not wraps:break # Last arc repeats first mask.
        checked+=1
        if tau<0 or tau*tau<x*x+y*y:return False,tuple(sorted(active)),checked
    return True,None,checked

def main(path):
    ref=runpy.run_path(path)
    def audit(C,P,name):
        safe,mask,n=planar(C,P)
        if ref['endpoints'](C,P)!=safe:raise ValueError((C,P,safe))
        if mask is not None:
            x,t=C
            for i in mask:
                (g,s),w=P[i]
                x=ref['add'](x,g,w)
                t+=s*w
            if ref['cone'](x,t):raise ValueError('invalid witness')
        if n>max(1,2*len(P)):raise ValueError('cell count')
        stats[name+'_cases']+=1
        stats[name+'_safe']+=safe
        stats[name+'_checks']+=n
    stats=Counter()
    rng=Random(20261228)
    for k in range(12000):
        d=1+k%7
        vec=lambda n:tuple(rng.randint(-n,n) for _ in range(d))
        x=vec(30)
        C=(x,isqrt(sum(v*v for v in x))+rng.randint(1,160))
        unused_one_page=((vec(12),rng.randint(-20,20)),rng.randint(0,6))
        pages=[((vec(12),rng.randint(-20,20)),rng.randint(0,5)) for _ in range(2+rng.randrange(4))]
        if d==2:
            audit(C,pages,'old')
            if planar(C,pages)[0] and sum(ref['minimum_grid'](C,W,w,2**20) for W,w in pages)>2**20:
                stats['old_recovered']+=1
    rng=Random(7829)
    for k in range(2400):
        n=rng.randint(0,9)
        size=(1,2,3,8,25,2**96,2**200)[k%7]
        g=lambda:rng.randint(-size,size)
        C=((g(),g()),rng.randint(-2,10)*size)
        P=[(((g(),g()),g()),rng.randrange(4)) for _ in range(n)]
        if k%4==0 and n>1:
            ((a,b),t),w=P[0]
            P[1]=(((a*2,b*2),t*2),1)
        audit(C,P,'stress')
    print(json.dumps(dict(sorted(stats.items())),indent=2))
if __name__=='__main__':main(sys.argv[1])
