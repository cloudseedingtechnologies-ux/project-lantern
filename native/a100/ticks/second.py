"""Second check of all added obligations by primitive evaluation, first-order
reweighting and derivative matrices reduced at a different prime. No project imports."""
import json
from math import gcd,lcm,factorial
from fractions import Fraction as Q
from pathlib import Path
from functools import lru_cache
from hashlib import sha256

P=998244353
def need(x):
    if not x:raise ArithmeticError('tick verification failed')
def evaluate(c,x):
    y=0
    for b in c[::-1]:y=y*x+b
    return y
def matrix_ok(M):
    for j in range(len(M)):
        s=next(i for i in range(j,len(M))if M[i][j]%P)
        M[s],M[j]=M[j],M[s]
        inv=pow(M[j][j],-1,P)
        for i in range(j+1,len(M)):
            scalar=M[i][j]*inv%P
            M[i]=[(a-scalar*b)%P for a,b in zip(M[i],M[j])]
def polys(d,p,h):
    if d==6:return [tuple(4-int(i==j)for i in range(7))for j in range(7)]
    # Start at degree 13p-h with h one-short multiplicities. Restore to
    # four missing nodes. Put 0..3 extra zeros at 6. Then use helpers.
    out=[]
    missing=[0,4,8,12,2,10,6,1,11,3]
    for size in range(h,4,-1):out.append(tuple(p-int(i in missing[:size])for i in range(13)))
    out.extend(tuple(p-int(i in missing[:4])+s*int(i==6)for i in range(13))for s in range(4))
    out.extend(tuple(p+s*int(i==6) for i in range(13))for s in range(13-h))
    return out
@lru_cache(None)
def profile(mult):
    c=[1]
    for i,v in enumerate(mult):
        for _ in range(v):
            c=[0]+c
            for j in range(len(c)-1):c[j]-=i*c[j+1]
    n=sum(mult);m=min(mult);D=lcm(*range(1,n+3))
    x=range(len(mult))
    areas=[]
    for j in (1,2):
        A=[0]*j+[b*(D//(k+j)) for k,b in enumerate(c)]
        areas.append([Q(evaluate(A,v),D)for v in x])
    G=[];M=[]
    for j in range(n+1):
        vals=[evaluate(c,v)for v in x]
        if j>=m:
            G.append(gcd(*vals)//factorial(m))
            M.append([v%P for v in vals])
        else:need(not any(vals))
        c=[k*b for k,b in enumerate(c)if k]
    return n,m,*areas,G,list(zip(*M))
@lru_cache(None)
def denom(mult,a):
    n,m,_,_,g,_=profile(mult)
    y=0;u=1
    for i,z in enumerate(g[::-1]):
        y=gcd(y,z*u*pow(2,64*(n-m-i)));u*=a
    return y
C=Q(2**64,2**64-12)
def check(d,p,h,a,k,Z):
    q=1<<k;t=Q(a,q)
    B=2**296 if d==6 else 102*2**592
    b=(6*a).bit_length();order=[0]*3+[168]*7+[164,148];m=order[b]
    lam=Q(1,2**4450) if d==6 else Q(2*B*2**64, (2**64-6)*factorial(m)*2**7)*Q(2**b,q)**(m+1)
    M=[];rows=[]
    modt=a*pow(q,-1,P)%P
    for mult in polys(d,p,h):
        n,low,F,G,_,H=profile(mult);den=denom(mult,a)*factorial(low)
        sc=pow(q,n-low,P)*pow(den,-1,P)%P
        vector=[]
        for col in H:
            y=0
            for v in col:y=(modt*y+v)%P
            vector.append(y*sc%P)
        M.append(vector)
        A=Q(B*a**(n+1),den*q**(low+1))*C
        J=[A*(x-t*y)for x,y in zip(F,G)]
        tail=A*Q(1,2)*(d*t)**2*sum(abs(y-x)for x,y in zip(F,F[1:]))
        U=lam*Q(factorial(n)*q**(n-low),den)*C
        rows.append((J,U+tail))
    matrix_ok([[sum(x*y for x,y in zip(z,v))%P for v in zip(*M)]for z in Z])
    largest=0
    for z in Z:
        G=[Q(0)]*(d+1);U=Q(0)
        for t,(J,R)in zip(z,rows):
            if t:
                U+=abs(t)*R
                G=[a+t*b for a,b in zip(G,J)]
        limit=U+(max(G)-min(G))/2
        need(0<limit<1)
        largest=max(largest,limit)
    return -((-largest*10**12)//1)
root=Path(__file__).resolve().parent
data=(root/'panel.json').read_bytes()
need(sha256(data).hexdigest()=='ea6da30dea4ff7e6d245d6b5dd5be929500020dcfc7e45a6b5441de57dbf7534')
ticks=json.loads(data)['certificates']
I=[[int(i==j)for j in range(7)]for i in range(7)]
results=[]
for T,a,k,h,p,_,Z in ticks:
    need(T*2**k==a*2**149 and k>=86 and 1<=a<=255 and a%2==1)
    results.append((check(6,4,0,a,k,I),check(12,p,h,a,k,Z)))
print(json.dumps(dict(COUNT=len(results),CHECKS=20*len(results),RANKS=2*len(results),MAX_TRILLIONTHS=list(map(max,zip(*results))),PRIME=P),sort_keys=True))
