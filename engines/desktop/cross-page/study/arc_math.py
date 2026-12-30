"""Discrete polynomial approximation and signed-residual prices, built once per degree."""
import functools, math
from fractions import Fraction
from rom import enc,dec,floor_exp,common,PREFIX,TICKS,BIG,pad
from sources import need
K=range(-128,129)
NODES={
6:(-125,-100,-56,0,56,100,125),
7:(-126,-106,-71,-25,25,71,106,126),
8:(-126,-111,-82,-44,0,44,82,111,126),
9:(-126,-114,-91,-58,-20,20,58,91,114,126),
10:(-127,-116,-97,-69,-36,0,36,69,97,116,127),
11:(-127,-118,-102,-78,-49,-17,17,49,78,102,118,127),
12:(-127,-120,-105,-85,-59,-31,0,31,59,85,105,120,127),
13:(-127,-121,-108,-91,-68,-42,-14,14,42,68,91,108,121,127)}
def point(j):return (j+1)//2 if j%2 else -(j//2)
def basis(k,d):
    h=1
    yield h
    for j in range(d):
        h=h*(k-point(j))//(j+1)
        yield h
def poly(c,k):return sum(a*b for a,b in zip(c,basis(k,len(c)-1),strict=True))
def interpolate(y,knots):
    # Lagrange through the integer knots, converted to the unit-diagonal central factorial basis.
    den=[math.prod(i-k for k in knots if k!=i)for i in knots]
    acc=[]
    for j in range(len(knots)):
        x=point(j)
        t=sum(Fraction(v*math.prod(x-k for k in knots if k!=i),a)for v,i,a in zip(y,knots,den,strict=True))
        acc.append(t-sum(co*h for co,h in zip(acc,basis(x,j-1))) if j else t)
    return tuple(map(round,acc))
def panel_size(d):return (d+2)*44
ABSIZE=2*(257+256)
def read_weights(buf):
    last=PREFIX+ABSIZE
    vals=tuple(dec(buf[i:i+2],False) for i in range(PREFIX,last,2))
    return vals[:257],vals[257:]
def getpoly(buf,q,d):
    at=PREFIX+ABSIZE+TICKS.index(q)*panel_size(d)
    row=tuple(dec(buf[at+j:at+j+44]) for j in range(0,panel_size(d),44))
    return row[:-1],row[-1]
def width(m,d):
    # A signed field for each column and order. |h_j(k)| maximized at an endpoint.
    maxima=[math.comb(128+j//2,j)for j in range(d+1)]
    return tuple(((v*m).bit_length()+8)//8 for v in maxima)
def sizes(d):
    return (width(2048,d),)+(width(1<<18,d),)*4
def levels(buf,d):
    return len(buf),PREFIX+ABSIZE+32*panel_size(d),37+sum(sum(w)for w in sizes(d))
def generate(d):
    grid={i:floor_exp(i)for i in {k*q for k in K for q in TICKS}}
    A=[0]*257;B=[0]*256;payload=bytearray()
    for q in TICKS:
        knots=NODES[d]
        c=interpolate([grid[q*k]for k in knots],knots)
        err=[grid[q*k]-poly(c,k)for k in K]
        radius=[max(abs(z),abs(z+int(k!=0)))for k,z in zip(K,err)]
        step=(max(radius)+16382)//16383
        need(0<step*16383<BIG//4,'precision')
        for i,r in enumerate(radius):
            A[i]=max(A[i],(r+step-1)//step)
            if i:
                # The difference envelope of neighboring residuals, both possible roundoff signs.
                val=err[i]-err[i-1]
                edge=max(abs(val-int(i!=129)),abs(val+int(i!=128)))
                B[i-1]=max(B[i-1],(edge+step-1)//step)
        payload.extend(b''.join(enc(t,44)for t in (*c,step)))
    need(max(A)<=16383 and max(B)<=32766,'prices')
    buf=pad(common()+b''.join(enc(u,2,False)for u in A+B)+payload)
    need(levels(buf,d)[-1]<=512,'root')
    return buf
def certify(buf,d):
    # Separate coding of the central factorials and the residual proof via Padé brackets.
    from truth import _weight
    A,B=read_weights(buf)
    def h(k,j):
        t=k+(j-1)//2
        return math.comb(t,j) if t>=0 else (-1)**j*math.comb(j-t-1,j)
    M=[0]*(d+1);maxerr=0;maxstep=0
    for q in TICKS:
        c,t=getpoly(buf,q,d)
        need(0<t*16383<BIG//4,'step')
        maxstep=max(maxstep,t)
        last=None
        for i,k in enumerate(K):
            v=0
            for j,x in enumerate(c):
                u=h(k,j)
                M[j]=max(M[j],abs(u))
                v+=x*u
            lo,hi=_weight(q*k,384)
            lo-=v<<40;hi-=v<<40
            r=max(abs(lo),abs(hi))
            need(r<=(t*A[i])<<40,'residual')
            maxerr=max(maxerr,r)
            if last is not None:
                need(max(abs(hi-last[0]),abs(lo-last[1]))<=(t*B[i-1])<<40,'edge')
            last=lo,hi
    need(M==[math.comb(128+j//2,j) for j in range(d+1)],'basis ranges')
    n,used,root=levels(buf,d)
    need(not any(buf[used:]),'padding')
    return dict(degree=d,sites=32*257,edges=32*256,root=root,used=used,reserved=n,
        q344_step=maxstep,max_residual_384=maxerr,poly_max_error=(maxerr/(1<<384)),max_basis=M)
