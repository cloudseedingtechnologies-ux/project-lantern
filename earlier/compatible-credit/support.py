"""Exact scaled support. Labels are suffix credits (q-s)."""
from math import gcd,lcm
from fractions import Fraction as F
def spectrum(c):
    # Bit at index (W+r)//2, for sign sum r. Credit units are integers.
    b=1
    for a in c:b|=b<<abs(a)
    return sum(map(abs,c)),b
def reachable(w,b):
    while b:
        k=b&-b;b-=k
        yield 2*(k.bit_length()-1)-w
def feasible(w,b,lo,hi):
    # Restrict bits before asking for a nonempty hull. Empty sets stay empty.
    left=max(0,(w+lo+1)//2);right=min(w,(w+hi)//2)
    if right<left:return None
    m=(b>>left)&((1<<(right-left+1))-1)
    if m==0:return None
    return 2*(left+(m&-m).bit_length()-1)-w,2*(left+m.bit_length()-1)-w
def support(d,c,a,b,L):
    """Return L times the box-relaxed support on a<=c·eta<=b.
    L must be a multiple of all nonzero |c|. Requires nonempty real interval."""
    if len(c)!=len(d) or a>b:raise ValueError('shape or interval')
    uncon=mid=slack=0;cuts=[];weight=0
    for x,y in zip(d,c):
        uncon+=abs(x)
        if x:mid+=y if x>0 else -y
        else:slack+=abs(y)
        if y:
            k=abs(y)
            if L%k:raise ValueError('inexact scale')
            cuts.append(((x if y>0 else -x)*(L//k),k))
            weight+=k
    if b< -weight or a>weight:raise ValueError('empty real band')
    if a<=mid+slack and b>=mid-slack:return L*uncon
    r=b if b<mid-slack else a
    slope=r-weight
    for lam,k in sorted(cuts):
        slope+=2*k
        if slope>=0:break
    return lam*r+sum(abs(L*x-lam*y) for x,y in zip(d,c))
def binary_support(d,c,a,b,cap):
    layer={0:0};peak=1;visits=0
    for x,y in zip(d,c):
        nxt={}
        for r,v in layer.items():
            for s,t in ((r+y,v+x),(r-y,v-x)):
                visits+=1
                if s not in nxt:
                    if len(layer)+len(nxt)>=cap:return None,max(peak,len(layer)+len(nxt)),visits
                    nxt[s]=t
                elif nxt[s]<t:nxt[s]=t
        peak=max(peak,len(layer)+len(nxt));layer=nxt
    return max((t for s,t in layer.items() if a<=s<=b),default=None),peak,visits
def scale(c):return lcm(*(abs(x) for x in c if x))
def controls():
    from itertools import product
    def actual(d,c,l,h):
        vals=[sum(x*z for x,z in zip(d,t)) for t in product((-1,1),repeat=len(d)) if l<=sum(x*z for x,z in zip(c,t))<=h]
        return max(vals,default=None)
    ab={}
    for name,d in [('A',[1,1]),('B',[2,2])]:
        c=[1,1];r=[-2,0,2];t=[-1+2*actual(d,c,q,q)-q*q for q in r]
        z=[-1+2*support(d,c,q,q,1)-q*q for q in r]
        if z!=t:raise AssertionError(name)
        ab[name]=dict(credits=r,exact=t,conditioned=z,L1=-1+2*sum(d))
    assert ab['A']['exact']==[-9,-1,-1] and ab['B']['exact']==[-13,-1,3]
    n=empty=tight=0;gap=None;maxgap=F(-1)
    for size in range(4):
        for c in product((-2,-1,0,1,2),repeat=size):
            w,m=spectrum(c);S=list(reachable(w,m));L=scale(c)
            for d in product((-2,0,1),repeat=size):
                for l,h in [(i,i) for i in range(-w-1,w+2)]+[(-w,0),(0,w),(-w,w),(-1,2)]:
                    best=actual(d,c,l,h);ends=feasible(w,m,l,h)
                    if best is None:
                        assert ends is None;empty+=1;continue
                    low,high=ends
                    z=F(support(d,c,low,high,L),L)
                    # Exact rational recomputation on every kink, independently of weighted median.
                    points=[F(0)]+[F(x,y) for x,y in zip(d,c) if y]
                    upper=min(max(low*t,high*t)+sum(abs(x-t*y) for x,y in zip(d,c)) for t in points)
                    check,_,_=binary_support(d,c,l,h,64)
                    assert z==upper and best==check and best<=z<=sum(map(abs,d))
                    n+=1;tight+=int(z==best)
                    if z-best>maxgap:maxgap=z-best;gap=[d,c,l,h,best,str(z)]
    assert actual([1,0],[1,2],1,1)==-1 and support([1,0],[1,2],1,1,2)==2
    # A missing factor permits acceptance at q=0 for zero-credit suffix with +1 true violation.
    return dict(A_B=ab,C=dict(d=[1,0],c=[1,2],r=1,continuous=1,binary=-1),
                checked=n,empty=empty,tight=tight,largest_observed_gap=gap,
                factor_two=dict(d=[1],c=[0],prefix=-1,wrong=0,true=1),
                empty_control=dict(c=[2],r=0),wrong_multiplier=dict(c=[-1],d=[-1],r=1,exact=1))
if __name__=='__main__':
    import json
    print(json.dumps(controls(),sort_keys=True,indent=2))
