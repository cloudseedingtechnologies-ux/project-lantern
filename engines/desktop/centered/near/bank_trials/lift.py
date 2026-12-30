"""Physical realization of high-order sign probes by exact integer sums of squares."""
from math import isqrt
from physical import need
from generators import one
from dual import shaping,basis
from pencil import shape,ss,specialize,order,moment

def square_terms(n):
    """First three greedy terms, then near-root search with direct verification."""
    terms=[]
    for _ in range(3):
        h=isqrt(n);terms.append(h);n-=h*h
    if not n:return terms
    scale=1
    while n%4==0:
        n//=4;scale*=2
    for a in range(isqrt(n),max(-1,isqrt(n)-8),-1):
        r=n-a*a
        for b in range(isqrt(r),max(-1,isqrt(r)-96),-1):
            h=r-b*b
            for c in range(isqrt(h),-1,-1):
                v=h-c*c
                d=isqrt(v)
                if d*d==v:return terms+[p*scale for p in (a,b,c,d)]
    raise ValueError('four-term tail unresolved')
def orthogonal(R):
    a,b,r=shape(R)
    # p_0 + (x-1) p_1(x). Split b over two lanes.
    base=1<<156
    need(b%2==0,'slope parity')
    u,v=divmod(b//2,base)
    parts=[[base,0,-u,u,0,0,0],[1,0,-v,v,0,0,0]]
    a-=base**2+1
    diag=r[::2]
    diag[2]-=u*u+v*v
    for i,odd in enumerate(r[1::2]):
        need(odd%2==0,'odd parity')
        k=isqrt(abs(odd//2)) or 1
        z,y=divmod(odd//2,k)
        for left,right in ((z,k),(y,1)):
            lane=[0]*i+[-left,left-right,right]+[0]*(4-i)
            diag[i]-=left**2;diag[i+1]-=right**2
            parts.append(lane)
    if min(a,*diag)<0:raise ValueError('negative diagonal')
    for j,x in enumerate(diag):
        for p in square_terms(x):
            parts.append([0]*j+[-p,p]+[0]*(5-j))
    for p in square_terms(a):
        parts.append([p]+[0]*6)
    need(len(parts)<=64,'lanes')
    parts.extend([[0]*7 for _ in range(64-len(parts))])
    need(sum(map(sum, [ss(v)for v in parts]))==sum(R),'sum at 1')
    need([sum(q)for q in zip(*(ss(v)for v in parts))]==R,'sum of squares')
    return parts
def expand(H,f):
    R=[100*h+2*v for h,v in zip(ss(H),f)]
    G=orthogonal(R)
    N=[[100*h+x for h,x in zip(H,G[0])]]+G[1:]
    D=[99*h for h in H]
    rows=[]
    for j,(d,*col) in enumerate(zip(D,*N)):
        left=d
        for b in range(max(abs(x).bit_length() for x in col)):
            if b>277:raise ValueError('input width')
            h=max(0,b-133)
            w=one(b-h)
            values=[(w|(32768 if x<0 else 0)) if abs(x)>>b&1 else 0 for x in col]
            if any(values):
                rows.append([h-144,j,values,1]);left-=1<<h
        need(left>=0,'mass')
        for h in range(144):
            if left>>h&1:rows.append([h-144,j,[0]*64,1])
        if left>>144:rows.append([0,j,[0]*64,left>>144])
    need(sum(c for e,j,v,c in rows)<=65536,'tokens')
    return rows,D,N
def shape40():
    W=shaping(basis(),(1,0,1,0,1,0))
    need(order(W)==40 and moment(W,40)<0,'shape order')
    return W
