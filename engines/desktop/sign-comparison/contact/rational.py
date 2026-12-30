"""Independent interval signs via an integral ratio for tanh(T/2^150).
Standard library. One shared box per tick. The certificate is the interval,
not the decimal approximation. See LIFT.md for the proof and costs.
"""
from functools import lru_cache
from algebra import transform,need
P=1200
S=1<<P
H=1<<150

@lru_cache(maxsize=256)
def box(T,stages=88):
    need(type(T) is int and 0<T<=1<<149 and 1<=stages<=128,'box input')
    lower,upper=0,S
    numerator=T<<(2*P)
    need(numerator.bit_length()<=2559,'ratio numerator')
    for j in range(stages-1,-1,-1):
        base=((2*j+1)*H)<<P
        a,b=base+T*lower,base+T*upper
        need(0<a<=b<1<<2559,'ratio denominator')
        lower,upper=numerator//b,-(-numerator//a)
        need(0<=lower<=upper<=S,'ratio')
    return lower,upper

def interval(f,T):
    n=len(f)-1
    need(n in (6,12) and all(type(x) is int for x in f) and sum(map(abs,f))<1<<601,'coefficient bound')
    c=[sum(a*b for a,b in zip(f,row)) for row in transform(n)]
    L,H=box(T)
    sc=P-sum(map(abs,c)).bit_length()
    need(0<=sc<=P,'scale')
    low=high=0
    for v in reversed(c):
        p=low*(H if low<0 else L)
        q=high*(L if high<0 else H)
        need(p<=q and p.bit_length()<=2559 and q.bit_length()<=2559,'products')
        low=(v<<sc)+(p>>P)
        high=(v<<sc)-((-q)>>P)
        need(low<=high and low.bit_length()<=P+1 and high.bit_length()<=P+1,'endpoints')
    return 1 if low>0 else -1 if high<0 else None
