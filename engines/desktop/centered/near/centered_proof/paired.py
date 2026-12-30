"""Prototype two endpoint-row method, all conclusions by exact integer comparisons."""
from functools import cache
from math import factorial as fac,gcd,lcm,isqrt
from fractions import Fraction
from time import process_time

C=1<<64
def limits(a,k,d):
    if d==6: return 1<<296,1,1<<4450
    b=(6*a).bit_length(); M=min(168,2*(820//b)); B=102<<592
    return B,(2*B*C)<<((M+1)*b), (C-6)*fac(M)<<((M+1)*k+M.bit_length()-1)

@cache
def poly(d,p,i,j):
    f=[1]
    for x in range(d+1):
        for _ in range(p-(i==x)):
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
def shape(d,p):
    A,L=area(d,p,0)
    return A,L,max(area(d,p,i)[0] for i in range(0,d//2+1))

@cache
def endpoint(d,p,i):return tuple(fac(r)*c for r,c in enumerate(poly(d,p,i,0)) if r>=p-1)
def anchor(d,p,i,a,k,M):
    # q^(m-n) V_i(0) modulo M.
    t=a*pow(2,-k,M)%M
    z=0
    for c in endpoint(d,p,i): z=(z*t+c)%M
    return z

def bounds(a,k,d,p):
    n=(d+1)*p-1;B,L,E=limits(a,k,d)
    I0,R,Imax=shape(d,p)
    N=a**(n+1)
    Z=(C-d)*R*E<<(k*p)
    S=(C*fac(n)*L*R)<<(k*(n+1))
    A=C*B*N*E
    return N,(S+A*I0)//Z,(S+A*Imax)//Z

def v2(z): return (z&-z).bit_length()-1

def euclid(s,n,x,y):
    """Return two independent integer relations with cost < n, or None."""
    r0,r1,b0,b1=n,s,0,1
    if x==0: return ((n,0),(s,1)) if y<n else None
    if y==0: return ((n,0),(s,1)) if x==0 else None
    if x*y>=n:return None
    count=0
    while r1:
        if r1*x<n:
            if abs(b1)*y>=n:return None
            if r1*x+abs(b1)*y<n:
                if count:return ((r0,b0),(r1,b1))
                count=1
            else:count=0
        t,r2=divmod(r0,r1)
        r0,r1,b0,b1=r1,r2,b1,b0-t*b1
    if count and abs(b1)*y<n:return ((r0,b0),(r1,b1))
    return None

def test(a,k,d,p,show=False):
    n=(d+1)*p-1
    M,Y,Ymax=bounds(a,k,d,p)
    if not Ymax:return 'direct'
    if M<=Ymax:return None
    D=1<<min(v2(fac(p-1))+p*v2(fac(d)),k+v2(fac(p)))
    X=Y//D
    c0=anchor(d,p,0,a,k,M); cd=anchor(d,p,d,a,k,M)
    g=gcd(c0,M); h=gcd(cd,g)
    N=M//g
    if Ymax>=N:return None
    w=(cd//h)*pow(c0//g,-1,N)%N
    u=g//h
    cert=euclid(w,N,X//u,X)
    if cert:
        (r,s),(r2,s2)=cert
        if abs(r*s2-r2*s)!=N or (r-w*s)%N or (r2-w*s2)%N:raise ValueError
        if abs(r)*(X//u)+abs(s)*X>=N or abs(r2)*(X//u)+abs(s2)*X>=N:raise ValueError
    if show:print(a,k,d,p,'bits M Y Ymax D X g h N cert',*[x.bit_length() for x in (M,Y,Ymax,D,X,g,h,N)],bool(cert))
    return 'paired' if cert else None

if __name__=='__main__':
    for a in (1,3,5,7,15,31,33,63,85,113,127,129,157,169,171,179,191,255,341,343,511,681,683,755,945,1023,1025,1365,1367,2047):
        p={10:12,11:11,12:10,13:9,14:8}.get((6*a).bit_length(),12)
        for d,j in ((6,4),(12,p)):
            print(a,d,j,test(a,149,d,j,True))
