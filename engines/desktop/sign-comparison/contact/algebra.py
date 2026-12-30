"""Exact, sufficient sign tests for sum f[j] exp(j |T|/2^149).
No polynomial fitted to data, decimal exponentials or grade inputs.
The caller reverses negative slopes. A failed proof yields None. See LIFT.md.
"""
from functools import lru_cache
from math import comb, gcd

class Guard(Exception):
    pass

def need(x,why):
    if not x:raise ValueError(why)

def product(u,v):
    c=[0]*(len(u)+len(v)-1)
    for j,b in enumerate(u):
        for k,d in enumerate(v):
            c[j+k]+=b*d
    return c

@lru_cache(None)
def transform(n):
    # Row r gives [z^r] (1-z)^n R((1+z)/(1-z)).
    cols=[product([comb(j,i) for i in range(j+1)],[(-1)**i*comb(n-j,i) for i in range(n-j+1)]) for j in range(n+1)]
    return tuple(zip(*cols))

@lru_cache(None)
def matrix(n,h):
    # A centered, parity-sparse integer map. Constructed once, offline.
    need(n in (6,12) and h in (1,2,3,4),'shape')
    nodes=list(range(-(n//2),n//2+1))*h
    distrib=[]
    for j in range(n+1):
        c=[1]
        for x in nodes[:j]+nodes[j+1:]:
            c=product(c,[-x,1])
        distrib.append(c)
    rows=[]
    for r,weights in enumerate(transform(n)):
        row=[sum(x*y for x,y in zip(weights,col)) for col in zip(*distrib)]
        g=gcd(*row)
        need(g and all(not v or (i+r+1-len(nodes))%2==0 for i,v in enumerate(row)),'parity')
        rows.append(tuple(v//g for v in row))
    return tuple(rows)

def encode():
    out=bytearray()
    for h,width in ((3,9),(4,11)):
        for r,row in enumerate(matrix(12,h)):
            v=list(row[(13*h-1-r)%2::2])
            v+=[0]*((13*h+1)//2-len(v))
            for x in v:out.extend(x.to_bytes(width,'little',signed=True))
    need(len(out)==6058,'length')
    return bytes(out)

def unpack(buf,h):
    need(h in (3,4) and len(buf)==6058,'image')
    start,width=(0,9) if h==3 else (2340,11)
    cells=(13*h+1)//2
    result=[]
    for j in range(13):
        first=(13*h-1-j)%2
        v=[0]*(13*h)
        for i in range(cells):
            x=int.from_bytes(buf[start:start+width],'little',signed=True)
            start+=width
            if 2*i+first<len(v):v[2*i+first]=x
            else:need(x==0,'padding')
        result.append(tuple(v))
    return tuple(result)

def unanimous(c):
    if min(c)>=0 and max(c)>0:return 1
    if max(c)<=0 and min(c)<0:return -1
    return None

def lift(f,T,h,limit=2559,table=None):
    """Return (strict sign or None, state, height used, normalized proof rows).
    T positive. f in ascending exponent order. No unchecked saturation.
    """
    need(type(T) is int and 0<T<=1<<149 and all(type(x) is int for x in f),'input')
    n=len(f)-1;d=n//2
    need(n in (6,12) and h in (1,2,3,4) and sum(map(abs,f))<1<<601,'contract')
    b=(T&-T).bit_length()-1
    a=T>>b
    k=149-b
    L=(n+1)*h
    coeff=matrix(n,h) if table is None else table
    top=0
    def check(bits):
        nonlocal top
        if bits>limit:raise Guard
        top=max(top,bits)
    def add(x,y):
        check(max(x.bit_length(),y.bit_length())+int(bool(x and y)))
        return x+y
    def mul(x,y):
        check(x.bit_length()+y.bit_length() if x and y else 0)
        return x*y
    def shift(x):
        check(x.bit_length()+k if x else 0)
        return x<<k
    try:
        strides=[mul(a,j) for j in range(1,d+1)]
        squares=[mul(v,v) for v in strides]
        a2=squares[0]
        even=[add(f[d+j],f[d-j]) for j in range(1,d+1)]
        odd=[mul(add(f[d+j],-f[d-j]),strides[j-1]) for j in range(1,d+1)]
        result=[0]*(n+1);q=0
        for i in range(L):
            live=odd if i&1 else even
            if i>1:
                for j in range(d):
                    live[j]=mul(live[j],squares[j])
            t=f[d] if i==0 else mul(i,q)
            for x in live:t=add(t,x)
            q=shift(t)
            for r in range((L-1-i)%2,n+1,2):
                result[r]=add(mul(a2,result[r]),mul(coeff[r][i],q))
        vote=unanimous(result)
        return vote,'proved' if vote else 'mixed',top,tuple(result)
    except Guard:
        return None,'width',top,()

def direct(f,T):
    if T==0:
        a=sum(f)
        return (a>0)-(a<0),'at_zero'
    if not any(f):return 0,'identity'
    sig=unanimous(f)
    if sig:return sig,'same'
    c=[sum(a*b for a,b in zip(row,f)) for row in transform(len(f)-1)]
    sig=unanimous(c)
    if sig:return sig,'transformed'
    # For z=tanh(t/2), 0<z<t/2<=2^-r. Floor after each division
    # is exact for the fully evaluated nonnegative dyadic tail's floor.
    r=150-(T-1).bit_length()
    i=next(i for i,v in enumerate(c) if v)
    tail=0
    for j in range(len(c)-1,i,-1):tail=(abs(c[j])+tail)>>r
    if abs(c[i])>tail:return (1 if c[i]>0 else -1),'tail'
    return None,'open'

def prove(f,T,limit=2559):
    need(type(T) is int and 0<=T<=1<<149 and len(f) in (7,13)
        and all(type(x) is int for x in f) and sum(map(abs,f))<1<<601,'polynomial')
    sign,method=direct(f,T)
    if sign is not None:return sign,method,0
    peak=0
    for h in (1,2,3,4):
        sign,why,bits,_=lift(f,T,h,limit)
        peak=max(peak,bits)
        if sign:return sign,'lift'+str(h),peak
        if why=='width':break
    return None,why,peak
