"""Offline certificate, with exact common denominator divisions. Distinct from
the proposed fixed one-pass sign test. Does not assume that any input divides."""
from math import gcd
from algebra import matrix,unanimous,Guard,need
def reduced(f,T,h,limit=2559):
    need(len(f) in (7,13) and type(T) is int and 0<T<=1<<149 and h in range(1,5)
         and all(type(x) is int for x in f) and sum(map(abs,f))<1<<601,'input')
    r=(T&-T).bit_length()-1;a=T>>r;k=149-r
    n=len(f)-1;d=n//2;v=list(f);q=0;b=1;rows=[0]*(n+1)
    bound=0;coeff=matrix(n,h)
    def check(l):
        nonlocal bound
        if l>limit:raise Guard
        bound=max(bound,l)
    def add(x,y):
        check(max(x.bit_length(),y.bit_length())+int(bool(x and y)))
        return x+y
    def mul(x,y):
        check(x.bit_length()+y.bit_length() if x and y else 0)
        return x*y
    try:
        for i in range(h*(n+1)):
            z=0
            for x in v:z=add(z,x)
            z=add(mul(z,b),mul(i,q))
            check(z.bit_length()+k if z else 0)
            z<<=k
            g=gcd(z,a)
            u=a//g;b=mul(b,u);q=z//g
            for j,w in enumerate(coeff):
                rows[j]=add(mul(rows[j],u),mul(w[i],q))
            v=[mul(x,j-d) for j,x in enumerate(v)]
    except Guard:
        return None,'width',bound,()
    s=unanimous(rows)
    return s,('proved' if s else 'mixed'),bound,tuple(rows)
