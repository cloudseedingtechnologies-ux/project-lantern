"""Prototype of normalized auxiliary-row and congruence proof."""
from functools import cache
from math import factorial as fac,gcd,lcm,isqrt
from time import process_time
from itertools import accumulate

C=1<<64
def limits(a,k,d):
    if d==6: return 1<<296,1,1<<4450
    b=(6*a).bit_length(); M=min(168,2*(820//b)); B=102<<592
    return B,(2*B*C)<<((M+1)*b), (C-6)*fac(M)<<((M+1)*k+M.bit_length()-1)

@cache
def poly(d,p,i,j):
    """W/(u-i) when 0<=i<=d, W, W(u-d/2),... otherwise i=-1,-2,..."""
    f=[1]
    for x in range(d+1):
        extras=(-i-1 if i<0 and x==d//2 else 0)
        for _ in range(p-(i==x)+extras):
            f=[(j-x)*y+z for y,z in zip(f+[0],[0]+f)]
    return tuple(f)

@cache
def area(d,p,i):
    f=poly(d,p,i,0)
    L=lcm(*range(1,len(f)+1))
    def ev(j):
        z=0
        for r in range(len(f),0,-1):z=(z+f[r-1]*(L//r))*j
        return z
    val=[ev(j) for j in range(d+1)]
    return sum(abs(x-y) for x,y in zip(val,val[1:])),L

@cache
def Garea(d,p):
    return max(area(d,p,i) for i in range(0,d//2+1))
def v2(z):
    if z==0: return 10**9
    return (z&-z).bit_length()-1

@cache
def rowdata(d,p,i):
    m=p-(i>=0)
    T=[(fac(r)*gcd(*xs),fac(r)*xs[0]) for r,xs in enumerate(zip(*(poly(d,p,i,j) for j in range(d+1)))) if r>=m]
    gs,ends=zip(*T)
    v=[v2(g) for g in gs]
    base=min(v[0]//64+1,len(gs))
    return tuple(v[:base]),tuple(g>>v2(g) for g in gs),ends

@cache
def rescale(a,d,p,i):
    v,odd,coef=rowdata(d,p,i)
    g=0; y=1; z=[]
    for c,b in zip(reversed(coef),reversed(odd)):
        g=gcd(g,b*y)
        z.append(c*y)
        y*=a
    return g,v,z

def primecost(a,k,d,p,i):
    g,v,z=rescale(a,d,p,i)
    return g<<min(e+j*k for j,e in enumerate(v)),z

def anchor(z,k,M):
    c=0
    for b in z:c=(c<<k)+b
    return c%M

def bound(a,k,d,p,i):
    m=p-(i>=0)
    n=(d+1)*p-i-1 if i<0 else (d+1)*p-1
    B,L,E=limits(a,k,d)
    I,R=area(d,p,i) if i<=d else Garea(d,p)
    N=a**(n+1)
    Z=(C-d)*R*E<<(k*(m+1))
    S=(C*fac(n)*L*R)<<(k*(n+1))
    A=C*B*N*E
    return N,(S+A*I)//Z

def euclid(s,n,x,y):
    """Return two independent integer relations with cost < n, or None."""
    r0,r1,b0,b1=n,s,0,1
    if x==0:return ((n,0),(s,1)) if y<n else None
    if y==0:return None
    if x*y>=n:return None
    good=0
    lo,hi=(n-1)//x,(n-1)//y
    while r1:
        if r1<=lo:
            if abs(b1)>hi:return None
            if r1*x+abs(b1)*y<n:
                if good:return ((r0,b0),(r1,b1))
                good=1
            else:good=0
        t,r2=divmod(r0,r1)
        r0,r1,b0,b1=r1,r2,b1,b0-t*b1
    if good and abs(b1)*y<n:return ((r0,b0),(r1,b1))
    return None

def test(a,k,d,p,i=-1,j=-2,show=False):
    Mraw,Ymax=bound(a,k,d,p,d+1)
    if not Ymax:return 'direct'
    m0,Y0=bound(a,k,d,p,i); m1,Y1=bound(a,k,d,p,j)
    M=min(m0,m1)
    D0,z0=primecost(a,k,d,p,i);D1,z1=primecost(a,k,d,p,j)
    X0=Y0//D0; X1=Y1//D1
    c0=anchor(z0,k,M); c1=anchor(z1,k,M)
    if M<Mraw:raise ValueError
    T=Mraw//gcd(c0,c1,Mraw)
    if Ymax>=T:return None
    if X0==0 and Ymax<Mraw//gcd(c0,Mraw):return 'one'
    if X1==0 and Ymax<Mraw//gcd(c1,Mraw):return 'one'
    g=gcd(c0*D1,M); h=gcd(c1*D0,g)
    N=M//g
    w=((c1*D0)//h)*pow(c0*D1//g,-1,N)%N
    u=g//h
    cert=euclid(w,N,X0//u,X1)
    if cert:
        (r,s),(r2,s2)=cert
        if abs(r*s2-r2*s)!=N or (r-w*s)%N or (r2-w*s2)%N:raise ValueError
        if abs(r)*(X0//u)+abs(s)*X1>=N or abs(r2)*(X0//u)+abs(s2)*X1>=N:raise ValueError
    if show:print(a,k,d,p,'bits M Ymax T D0 D1 X0 X1 g h N gap',*[x.bit_length() for x in (M,Ymax,T,D0,D1,X0,X1,g,h,N)],N.bit_length()-(X0//u).bit_length()-X1.bit_length(),bool(cert))
    return 'paired' if cert else None

if __name__=='__main__':
    for a in (63,127,169,171,191,255,341,343,511,681,683,755,945,1023,1025,1365,1367,2047,2265,2731,3001,4095,5275,5461,5463,7999,8191,10001,10921):
        p={10:12,11:11,12:10,13:9,14:8,15:8,16:7,17:7}.get((6*a).bit_length(),12)
        for d,j in ((6,4),(12,p)):
            print(a,d,j,test(a,149,d,j,show=True))
