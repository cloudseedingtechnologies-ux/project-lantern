"""Uniform centered certificate ranges by exact Hermite interpolation, no candidate executions.
Build integer tables independently of the original integration code, with synthetic division.
All arithmetic is offline. A failed inequality says nothing about an actual bank.
"""
from pathlib import Path
import hashlib,os,json,sys
from functools import lru_cache
from math import factorial as fact, gcd,lcm
from collections import Counter
H=Path(__file__).resolve().parent
PIN="085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707"
def need(x):
    if not x:raise ArithmeticError("region proof")
def poly(d,p,j):
    y=[1]
    for u in range(j-d,j+1):
        for _ in range(p):
            y=[u*y[0]]+[u*y[i]+y[i-1] for i in range(1,len(y))]+[y[-1]]
    return y

@lru_cache(None)
def table(d,p):
    N=(d+1)*p-1
    M=lcm(*range(1,N+2))
    weights=[M//(r+1) for r in range(N+1)]
    f=[0]*(d+1)
    g=[[0]*(N+1) for _ in f]
    for j in range(d+1):
        u=poly(d,p,j)
        for i in range(d+1):
            c=[0]*(N+1)
            c[-1]=1
            for r in range(N,0,-1):c[r-1]=u[r]-(j-i)*c[r]
            need(u[0]==(j-i)*c[0])
            v=p-int(j==i)
            need(not any(c[:v]) and c[v])
            for r,x in enumerate(c):g[i][r]=gcd(g[i][r],x)
            if j<d:f[i]+=abs(sum(z*w for z,w in zip(c,weights)))
    out=[]
    for i in range(d+1):
        need(0<f[i]<<(2*p-2)<=M*d*fact(d)**p)
        need(g[i][p-1]==(fact(i)*fact(d-i))**p)
        coefficients=[(N-r,(fact(r)//fact(p-1)*x)<<(64*(r-p+1))) for r,x in enumerate(g[i]) if x]
        # Derivatives above a given order remain divisible if the tick denominator is larger.
        out.append((f[i],coefficients))
    return M,out

def endpoints(d,p,a,mm,ell):
    """Constant arrays per row. LHS = A*2^(-kp) + B*2^(k(dp-l)) < C."""
    m,t=table(d,p)
    degree=(d+1)*p-1
    b=296 if d==6 else 601
    # C=2 bounds exp(dt). Charge 2 for the factor exp(6t) in addition.
    if d==6:
        v,w,l=1,1<<4450,0
    else:
        v,w,l=1<<(b+2+ell*(mm+1)),fact(mm)*(1<<(mm.bit_length()-1)),mm+1
    A0=(1<<(b+1))*a**(degree+1)*w
    B=2*fact(degree)*m*v
    C0=fact(p-1)*m*w
    # Include actual odd factors of a. The derivative multipliers are exact integers.
    xp=[1]
    for _ in range(degree):xp.append(xp[-1]*a)
    params=[]
    for I,items in t:
        A=A0*I
        # At k<=149, the highest derivative bounds the odd part of the common divisor.
        D=gcd(*(x*xp[z] for z,x in items))
        if A>=((C0*D)<<(149*p)):return None
        params.append((A,B,C0*D))
    def passes(k):
        e=k*(d*p-l)
        return all(((A<<max(0,-e))+(B<<(k*p+max(0,e)))) < C<<(k*p+max(0,-e)) for A,B,C in params)
    return passes
def span(p,a,m,e):
    mid=endpoints(6,4,a,m,e)
    sign=endpoints(12,p,a,m,e)
    if not mid or not sign:return None
    def valid(k):return mid(k) and sign(k)
    if not valid(149):return None
    lo=63+(a-1).bit_length()
    hi=149
    while lo+1<hi:
        z=(lo+hi)//2
        if valid(z):hi=z
        else:lo=z
    need(valid(hi) and valid(149) and a<=1<<(hi-64))
    # The sum of two exponential functions of k is convex. Still check every integer.
    need(all(valid(k) for k in range(hi,150)))
    return hi

def main():
    need(hashlib.sha256((H/"centered.py").read_bytes()).hexdigest()==PIN)
    selected={}
    tested=set()
    ticks=set()
    rates=Counter()
    for a in range(1,1024,2):
        e=(6*a).bit_length()
        m=min(168,2*(820//e))
        for p in (13,12,11,10,9,8,7,6):
            if 12*p>m+1:continue
            tested.add(p)
            first=span(p,a,m,e)
            if first and (a not in selected or selected[a][0]>first):
                selected[a]=[first,p,m]
    for a,(kmin,p,m) in selected.items():
        rates[p]+=150-kmin
        for k in range(kmin,150):
            t=a<<(149-k)
            need(0<t<=1<<85 and t not in ticks)
            ticks.add(t)
    block=0
    while block+1 in ticks:block+=1
    need(all((a<<(149-k)) in ticks for a,k0 in {1:115,3:129,5:139,7:146,9:149}.items() for k in range(k0,150)))
    print(json.dumps(dict(scope="Sufficient ranges for centered reader. No maximality claim.",
        positive=len(ticks),signed_including_zero=2*len(ticks)+1,contiguous_radius=block,
        odd_numerators=len(selected),maximum_odd=max(selected),maximum_tick=max(ticks),
        selected_by_p=rates,examined_orders=sorted(tested),policy_sha256=PIN,
        ranges=selected),sort_keys=True,indent=2))
if __name__=="__main__":main()
