"""Pilot bounded quotient test. Uses only v1's two auxiliary rows and G0."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extension import *
from math import log2

def pair(A,B,M,x,y):
    h=gcd(A,B,M)
    N=M//h
    g=gcd(A//h,N)
    L=N//g
    r0,s0=L,0
    r1,s1=((B//h)*pow(A//(h*g),-1,L))%L,-g
    vals=[]
    while True:
        if r1*x<=abs(s1)*y or r1==0:
            vals.append((r0,s0,r1,s1))
            if r1:
                q,r2=divmod(r0,r1)
                vals.append((r1,s1,r2,s0-q*s1))
            break
        q,r2=divmod(r0,r1)
        r0,r1,s0,s1=r1,r2,s1,s0-q*s1
    def cost(v):
        r,s,t,u=v
        a=(r*x+abs(s)*y)//N
        b=(t*x+abs(u)*y)//N
        return (2*a+1)*(2*b+1),a,b,v,N
    return min(map(cost,vals))

def attempt(a,k,d,p,cap=8192):
    n=(d+1)*p
    Z=bound(a,k,d,p,d+1)
    G,_=integer_data(a,d,p,d+1)
    T=a**n*extra(a,n-1)
    M=a**(n+1)*extra(a,n)
    check(M%T==0)
    D0,z0=integer_data(a,d,p,-1)
    D1,z1=integer_data(a,d,p,-2)
    x=bound(a,k,d,p,-1)//D0
    y=bound(a,k,d,p,-2)//D1
    c0=anchor(z0,k,M)
    c1=anchor(z1,k,M)
    if Z>=lcm(G,T//gcd(c0,c1,T)):
        return None,'transfer',0,0
    A,B=c0*D1,c1*D0
    if 2*x*y>cap*M//gcd(A,B,M):
        return None,'packing',0,0
    count,w,h,rows,N=pair(A,B,M,x,y)
    if count>cap:
        return None,'limit',count,0
    r,s,t,u=rows
    check(abs(r*u-s*t)==N and (r*A+s*B)%M==0 and (t*A+u*B)%M==0)
    cG=anchor(integer_data(a,d,p,0)[1],k,T)
    g=gcd(c0,T); P=T//g
    inv=pow(c0//g,-1,P)
    beta=cG*D0%T
    tests=0
    for i in range(w+1):
        for j in range(-h if i else 1,h+1):
            X=u*i-s*j
            Y=-t*i+r*j
            if abs(X)>x or abs(Y)>y:
                continue
            tests+=1
            rhs=beta*X%T
            if rhs%g:
                continue
            z=(rhs//g*inv)%P
            if min(z,P-z)<=Z:
                return None,'survivor',count,tests
    return list(rows)+[0],'quotient',count,tests

def pilot(cap):
    failed=json.load(open('result_v1/failures.json'))
    stats=Counter()
    examples=[]
    counts=[]; tests=[];accepted=[]
    for a,k,reason in failed:
        rows,name,size,n=attempt(a,k,12,schedule(a,k)[1],cap)
        if name=='survivor': print('survivor',a,k)
        if rows is None:
            examples.append((a<<(149-k),a,k,name,size))
        else:
            accepted.append([a,k])
            counts.append(size);tests.append(n)
        stats[name]+=1
        if a in [3823,3833,3847,3947,4001,4093]:
            print(a,k,reason,name,size,n)
    print('cap',cap,'total',len(failed),dict(stats),'sum sizes',sum(counts),'max',max(counts),'tests',sum(tests),'max tests',max(tests))
    print('first misses',sorted(examples)[:10])
    print('largest accepted odd',accepted[-5:])
if __name__=='__main__':
    pilot(int(sys.argv[1]))
