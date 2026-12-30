"""Second calculation on the 68 added positive ticks. No imports from the first proof reader.
Expand each polynomial directly at every node. Normalize, apply integer row additions
to the matrices themselves, and test rank at a different prime."""
import json,math
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
from math import factorial as fact
from collections import Counter
P=998244353
def require(q):
    if not q:raise ValueError('row check')
@lru_cache(None)
def roots(d,i,aux):
    s=list(range(d+1))*(12 if d==12 else 4)
    if aux:s+=[d//2]*i
    else:s.remove(i)
    return tuple(s)
@lru_cache(None)
def expand(r,x):
    c=[1]
    for u in r:
        v=x-u
        c=[v*c[0]]+[a+v*b for a,b in zip(c,c[1:])]+[c[-1]]
    return tuple(c)
@lru_cache(None)
def span(r,d):
    # Integrate term by term with a single denominator in u. All roots are rational.
    c=expand(r,0)
    D=math.lcm(*range(1,len(c)+1))
    s=[n*(D//(j+1)) for j,n in enumerate(c)]
    vals=[]
    for x in sorted(set(r)|{0,d}):
        y=0
        for b in s[::-1]:y=(y+b)*x
        vals.append(y)
    return F(max(vals)-min(vals),D)
@lru_cache(None)
def entries(d,i,aux):
    r=roots(d,i,aux)
    m=min(r.count(k) for k in range(d+1));n=len(r)
    co=[tuple(t*fact(j)//fact(m) for j,t in enumerate(expand(r,x)) if j>=m) for x in range(d+1)]
    g=[math.gcd(*u)for u in zip(*co)]
    return n,m,g,[[u%P for u in col] for col in co],span(r,d)
def row(d,i,aux,a,k):
    n,m,g,co,rr=entries(d,i,aux)
    dd=0
    for j,u in enumerate(g):dd=math.gcd(dd,(u*pow(a,n-m-j))<<(64*j))
    require(dd>0 and dd%P)
    q=1<<k
    # At node v, pair against sum of normalized derivatives, expressed at x=t*v.
    weights=[pow(a,n-m-j,P)*pow(q,j,P)*pow(dd,-1,P)%P for j in range(n-m+1)]
    R=[sum(x*y for x,y in zip(col,weights))%P for col in co]
    B=1<<296 if d==6 else 102<<592
    b=(6*a).bit_length();M=min(168,2*(820//b))
    small=F(1,1<<4450) if d==6 else 2*B*F(2**64,2**64-6)*F(1<<b,q)**(M+1)/fact(M)/(1<<(M.bit_length()-1))
    scale=F(2**64,(2**64-12)*fact(m)*dd)
    U=scale*small*fact(n)*q**(n-m)
    A=scale*B*F(a**(n+1),q**(m+1))
    return R,U,A,rr
def rank(M):
    # Fraction-free elimination modulo P
    n=len(M)
    for j in range(n):
        i=next(k for k in range(j,n)if M[k][j])
        M[i],M[j]=M[j],M[i]
        for h in range(j+1,n):
            M[h]=[(x*M[j][j]-y*M[h][j])%P for x,y in zip(M[h],M[j])]
    require(all(M[i][i] for i in range(n)))
@lru_cache(None)
def diff(i,h):
    # Build quotient by a direct sum of monomials (v^n - b^n)/(v-b).
    b=i-6;u=[0]*(2*h);norm=(529-16*b*b)**h
    for k in range(1,h+1):
        for j in range(2*k):u[j]+=math.comb(h,k)*529**(h-k)*(-16)**k*b**(2*k-1-j)
    other=(F(1,4),F(47,4))*h
    width=span(roots(12,i,False)+other,12)*16**h/abs(norm)
    return width,[F(x,norm) for x in u]
counts=Counter()
data=json.loads(Path(__file__).with_name('desktop_result.json').read_bytes())
seen=set()
for tick,a,k,delete,mods in data['added']:
    require(a%2==1 and 0<a and 64<=k<=149 and a<<64<=1<<k and tick==a<<(149-k) and tick not in seen)
    seen.add(tick)
    for d,omit,patch in [(6,[],{}),(12,delete,dict(mods))]:
        M=[];aux=[row(d,j,True,a,k) for j in range(len(omit))]
        for r,u,w,s in aux:
            require(0<u+w*s/2<1)
            M.append(r)
        for i in range(d+1):
            if i in omit:continue
            r,u,w,s=row(d,i,False,a,k)
            if i in patch:
                s,coef=diff(i,patch[i]);require(len(coef)<=len(aux))
                for coeff,(v,b,h,t) in zip(coef,aux):
                    z=round(w*coeff/h)
                    u+=abs(z)*b+abs(w*coeff-z*h)*t
                    r=[(x+z*y)%P for x,y in zip(r,v)]
                    counts['row_additions']+=int(z!=0)
                counts['shaped']+=1
            require(0<u+w*s/2<1)
            M.append(r)
        require(len(M)==d+1)
        rank(M)
        counts.update(matrices=1,inequalities=d+1)
require(len(seen)==68)
print(json.dumps(dict(counts,positive=len(seen),modulus=P,status='PASS'),sort_keys=True))
