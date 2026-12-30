"""Independent raw-row check. Run python3 -IBS intervals.py /path/to/Lantern-Desktop-Factor-v1.0.0.zip"""
from hashlib import sha256
from math import factorial,isqrt
from pathlib import Path
import json,struct,sys,zipfile

from functools import cache
K=148
# Exact Taylor coefficients, with common scale K! 512^K. The scale cancels.
C=[factorial(K)//factorial(i)*512**(K-i) for i in range(K+1)]
@cache
def exp_box(a):
    # Replace q*k/512 by (q*k+128*abs(q))/512. 0 <= a/512 <= 1 here.
    # The positive tail is bounded by twice its first term (ratio <= 1/2).
    if not 0<=a<=512: raise ValueError(a)
    lo=0
    for c in reversed(C):lo=lo*a+c
    div=512*(K+1)
    return lo,lo+(2*a**(K+1)+div-1)//div

def bf_abs_units(w):
    # Finite positive BF16 or +0, measured in 2^-133 units.
    return w if w<128 else (128+w%128)<<((w>>7)-1)
def nearest(lo,hi,den_min,den_max):
    if lo==hi==0:return 0,0
    if lo<=0<=hi:raise ValueError('unresolved sign')
    if hi<0:
        u,v=nearest(-hi,-lo,den_min,den_max)
        return u+32768,-v
    # Search for a candidate then strictly separate both neighbors.
    a,b=0,0x7f7f
    while a<b:
        m=(a+b)//2
        if (bf_abs_units(m)+bf_abs_units(m+1))*den_max>2*lo:b=m
        else:a=m+1
    v=bf_abs_units(a)
    if (a and (bf_abs_units(a-1)+v)*den_max>=2*lo) or a==0x7f7f or (v+bf_abs_units(a+1))*den_min<=2*hi:
        raise ValueError('unresolved rounding boundary')
    return a,v
def sq(lo,hi):
    return (0 if lo<=0<=hi else min(lo*lo,hi*hi)),max(lo*lo,hi*hi)
def decide(raw,q):
    if len(raw)!=20480 or abs(q) not in (1,2):raise ValueError('fixture domain')
    low=[0]*5; high=[0]*5
    for k,*v in struct.iter_unpack('<5h',raw):
        if any(abs(x)>128 for x in v):raise ValueError('value tick')
        l,h=exp_box(128*abs(q)+q*k)
        for j,n in enumerate([1]+[t<<126 for t in v]):
            low[j]+=min(l*n,h*n)
            high[j]+=max(l*n,h*n)
    dl,du=low[0],high[0]
    if dl<=0:raise ValueError('mass')
    bits=[]
    tl=tu=el=eu=0
    for l,u in zip(low[1:],high[1:]):
        word,v=nearest(l,u,dl,du)
        bits.append('%04x'%word)
        a,b=sq(l,u);tl+=a;tu+=b
        a,b=sq(l-max(dl*v,du*v),u-min(dl*v,du*v));el+=a;eu+=b
    if 100*eu<=tl:result='YES'
    elif 100*el>tu:result='IMPOSSIBLE'
    else:raise ValueError('unresolved ten percent boundary')
    # The nearest vector minimizes squared distance. Report signed offsets
    # from 1/10 in 10^-120 units using outward integer square roots.
    s=10**120
    if not tl:raise ValueError('zero norm outside this diagnostic')
    diff=[isqrt(el*s*s//tu)-s//10,isqrt(eu*s*s//tl)+1-s//10]
    return dict(query=q,raw_sha256=sha256(raw).hexdigest(),nearest_BF16=bits,decision=result,
                relative_error_minus_1_over_10_units_1e_minus_120=[str(n) for n in diff])

def main(path):
    expected='0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b'
    if sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('archive pin')
    with zipfile.ZipFile(path) as z:
        table={s:decide(z.read('Lantern-Desktop-Factor-v1.0.0/portable/samples/'+s+'.bin'),q)
               for s,q in [('refill00',-1),('refill01',-1),('refill40',1),('refill57',1)]}
    print(json.dumps(table,indent=2,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]))
