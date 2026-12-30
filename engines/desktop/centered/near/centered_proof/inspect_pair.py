"""Investigate extra divisor in actual matrix minors near first omitted tick."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extension import *
from math import log2
def vector(a,k,d,p,i):
    m=p-(i>=0)
    z=[]
    for j in range(d+1):
        f=poly(d,p,i,j)
        y=0
        for r in range(len(f)-1,m-1,-1): y=(y<<k)+f[r]*fac(r)*a**(len(f)-1-r)
        z.append(y)
    return z

def inspect(a,k,d,p):
    n=(d+1)*p
    D0,z0=integer_data(a,d,p,-1)
    D1,z1=integer_data(a,d,p,-2)
    U=vector(a,k,d,p,-1)
    V=vector(a,k,d,p,-2)
    M=a**(n+1)*extra(a,n)
    M2=gcd(*(U[0]*w-V[0]*v for v,w in zip(U,V)))
    h=gcd(U[0]*D1,V[0]*D0,M)
    h2=gcd(U[0]*D1,V[0]*D0,M2)
    N=M//h;N2=M2//h2
    check(M2%M==0 and N2%N==0)
    X=bound(a,k,d,p,-1)//D0
    Y=bound(a,k,d,p,-2)//D1
    B0=bound(a,k,d,p,-1)
    B1=bound(a,k,d,p,-2)
    full=gcd(*U)//D0,gcd(*V)//D1
    print(a,k,p,'M gain',round(log2(M2//M),3),'N gain',N2//N,'raw D gains',full,'costs',X.bit_length(),Y.bit_length(),'gap',round(log2(N)-log2(X*Y),3) if X*Y else None,'old',reduce_two(U[0]*D1,V[0]*D0,M,X,Y)[1],'new',reduce_two(U[0]*D1,V[0]*D0,M2,X,Y)[1])
for a in [127,191,255,341,343,681,683,693,945,1023,1365,1367,2047,2731,3001,3761,3823,3833,3851,3907,4001,4095,4331,4501,4999,5459,5463]:
    inspect(a,149,12,schedule(a,149)[1])
