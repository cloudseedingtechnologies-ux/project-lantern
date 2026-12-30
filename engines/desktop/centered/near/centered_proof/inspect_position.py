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
    M2=gcd(*(U[5]*w-V[5]*v for v,w in zip(U,V)))
    h=gcd(U[0]*D1,V[0]*D0,M)
    h2=gcd(U[5]*D1,V[5]*D0,M2)
    N=M//h;N2=M2//h2
    check(M2%M==0)
    X=bound(a,k,d,p,-1)//D0
    Y=bound(a,k,d,p,-2)//D1
    B0=bound(a,k,d,p,-1)
    B1=bound(a,k,d,p,-2)
    full=gcd(*U)//D0,gcd(*V)//D1
    print(a,k,p,'M gain',round(log2(M2//M),3),'N gain',N2//N,'raw D gains',full,'costs',X.bit_length(),Y.bit_length(),'gap',round(log2(N)-log2(X*Y),3) if X*Y else None,'old',reduce_two(U[0]*D1,V[0]*D0,M,X,Y)[1],'new',reduce_two(U[5]*D1,V[5]*D0,M2,X//2,Y//4)[1])
for a in [3823,3833,3847,3851,3863,3869,3877,3881,3889,3907,3911,3917,3919,3923,3929,3931,3943,3947,3953,3967,3989,4001]:
    inspect(a,149,12,schedule(a,149)[1])
