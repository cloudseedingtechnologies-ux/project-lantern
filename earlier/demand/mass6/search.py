"""Exploratory scalar count moments. No scoring set and no random seeds."""
from pathlib import Path
from functools import lru_cache
from math import log2
from bisect import bisect_right
import sys,json
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'demand6'/'oracle'))
import physical
def add(A,B):return [a+b for a,b in zip(A,B,strict=True)]
def sub(A,B):return [a-b for a,b in zip(A,B,strict=True)]
def positive(A):return [max(0,x)for x in A]
def negative(A):return [max(0,-x) for x in A]
def mass(W,D):return sum(a*b for a,b in zip(W,D))
def pad(p,a):return [0]*a+list(p)+[0]*(257-a-len(p))
def grow(p,j):return [x-y for x,y in zip([0]*j+p,p+[0]*j)]
def product(strides):
    a=[1]
    for d in strides:a=grow(a,d)
    return a
def cycles(m,n):
    return [1+i%m for i in range(n)]
def price(a):return sum(map(abs,a))//2
def cp(z):return (abs(z)+127)//128
def weights(q):
    return [physical.exponential(k*q)[0]>>640 for k in range(-128,129)]
@lru_cache(None)
def coeffs():
    res=[]
    seen=set()
    for j in range(1,24):
        p=[1]
        for i in range(1,47):
            p=grow(p,(i-1)%j+1)
            if len(p)>257 or price(p)>2800:break
            if tuple(p)not in seen:
                seen.add(tuple(p))
                res.append((price(p),p,cycles(j,i)))
    for i in range(2,128):
        p=grow([1],i)
        res.append((1,p,[i]))
    return sorted(res)
@lru_cache(None)
def choices(q):
    W=weights(q)
    # Short difference stencils for increasingly fine changes in normalization.
    return [(c,p,d,mass(p,W),mass(p,W[257-len(p):]))for c,p,d in coeffs()]
def steps(W,q,span,limit=2048):
    S=[]
    need=W[-1]-W[-2]
    left=limit
    # Preserve a no-hole interval spanning [0,span] on each doubling.
    while span<need:
        best=None
        for c,p,d,a,b in choices(q):
            if c>left:break
            if a>span:continue
            if best is not None and c>2*best[1]:break
            if b<=(span>>2):continue
            l,h=0,258-len(p)
            while l<h:
                k=(l+h)//2
                if mass(p,W[k:])<=span:l=k+1
                else:h=k
            k=l-1
            val=mass(p,W[k:])
            key=(val*10**6//(span*c),-c,val)
            if best is None or key>best[0]:best=(key,c,d,p,k,val)
        if best is None:return None
        _,c,d,p,k,val=best
        left-=c
        S.append((val,pad(p,k),[k-128,d]))
        assert val<=span
        span+=val
    return S
@lru_cache(None)
def numerators(q):
    W=weights(q)
    out=[]
    for j in range(1,20):
        p=[1]
        for i in range(1,57):
            p=grow(p,(i-1)%j+1)
            if len(p)>257:break
            v=mass(W,p)<<126
            if v>(1<<532):continue
            if v<(1<<507):continue
            c=sum(cp(t) for t in p)
            if c>1700:continue
            out.append((c,p,cycles(j,i)))
    return sorted(out)
def construct(q,strides,detail=False):
    W=weights(q)
    P=product(strides)
    if len(P)>257:return None
    diff=pad(P,257-len(P))
    # D1-D0 at positive q
    delta=mass(W,diff)
    assert delta>0
    S=steps(W,q,delta,2048-257-price(P))
    if S is None:return None
    slack=2048-257-price(P)-sum(price(s)for d,s,_ in S)
    if detail:print('budget',q,len(strides),price(P),len(S),slack,round(log2(delta)-512,2))
    common=[1]*257
    for val,p,src in S:common=add(common,negative(p))
    C=add(common,negative(diff))
    lo=W[0];hi=W[-1]
    h0=mass(W,C)
    choices0=[]
    for c,p,code in numerators(q):
        if c>slack:break
        v=mass(W,p)<<126
        if v*9>(h0+(slack-c)*hi)*40:continue
        for k in range(258-len(p)):
            # Shift only changes weights. Arithmetic here is an offline search.
            t=mass(W[k:],p)<<126
            if t*9>(h0+(slack-c)*hi)*40:break
            if t*11<(h0+(slack-c)*lo)*10:continue
            floorcost=mass(W[k:],[cp(x) for x in p])
            n=slack-c
            for b in (11,9):
                for m in (1,2,3,4):
                    target=(b*t)//(10*m)
                    rem=target-h0-floorcost
                    if n*lo<rem<n*hi:
                        choices0.append((c,k,code,b,m,target,p))
            if choices0:break
        if choices0:break
    if not choices0:return None
    c,k,code,b,m,target,p=choices0[0]
    N=pad(p,k)
    D=add(C,[cp(x)for x in N])
    n=slack-c
    residual=target-mass(W,D)
    at=bisect_right(W,residual//n)-1
    assert 0<=at<256
    high,rest=divmod(residual-n*W[at],W[at+1]-W[at])
    D[at]+=n-high
    D[at+1]+=high
    used=[]
    for v,s,g in S[::-1]:
        if rest>v:
            D=add(D,s)
            rest-=v
            used.append(g)
    E=add(D,diff)
    assert 0<target-mass(W,D)<delta and sum(E)==sum(D)==2048
    assert min(D+E)>0 and all(cp(v)<=min(n,r)for v,n,r in zip(N,D,E))
    return dict(q=q,degree=len(strides),strides=strides,difference_origin=129-len(P),signal=code,signal_origin=k-128,denominator=b,word=m,
                fixed_terms=c,delta_rows=price(P),switch_rows=sum(price(z)for v,z,s in S),adjustable=n,
                number_switches=len(S),changed=len(used),count0=D,count1=E,values=N)
if __name__=='__main__':
    for i,j in [(22,22),(21,27),(19,30),(20,29),(15,26),(14,31)]:
        for q in [12,13,14,11,10,15,16,9,8]:
            s=construct(q,cycles(i,j),True)
            if s:
                print('found',j,q,s['signal'],s['fixed_terms'],s['adjustable'])
                break
