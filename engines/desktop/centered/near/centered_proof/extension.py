"""A constrained exact proof search for the existing centered Lantern reader.

Usage: python3 -IBS extension.py <new-output-directory>
A successful row provides two explicit congruences or a direct bound. All
threshold choices are exact integer inequalities. This file never imports
or executes the reader or any code from the reference archives.
"""
from collections import Counter
from functools import cache,lru_cache
from hashlib import sha256
from math import factorial as fac,gcd,lcm
from pathlib import Path
import gzip
import json
import sys

C=1<<64
PIN='085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707'

def check(condition):
    if not condition:
        raise ArithmeticError('invalid proof step')

def limits(a,k,d):
    """B, numerator(lambda), denominator(lambda), including C6 transfer."""
    if d==6:
        return 1<<296,1,1<<4450
    b=(6*a).bit_length()
    order=min(168,2*(820//b))
    B=102<<592
    return B,(2*B*C)<<((order+1)*b),(C-6)*fac(order)<<((order+1)*k+order.bit_length()-1)

@cache
def poly(d,p,i,j):
    """Coefficients in powers of v at u=j+v, i=-1 for W, -2 for (u-d/2)W."""
    f=[1]
    for x in range(d+1):
        for _ in range(p-(i==x)+(i==-2 and x==d//2)):
            f=[(j-x)*y+z for y,z in zip(f+[0],[0]+f)]
    return tuple(f)

@cache
def area(d,p,i):
    """Exact numerator and denominator of integral of abs(row) on [0,d]."""
    if i==d+1:
        # Reflection preserves the absolute area of G_i.
        return max(area(d,p,h) for h in range(d//2+1))
    f=poly(d,p,i,0)
    L=lcm(*range(1,len(f)+1))
    def ev(j):
        z=0
        for r in range(len(f),0,-1):
            z=(z+f[r-1]*(L//r))*j
        return z
    val=[ev(j) for j in range(d+1)]
    return sum(abs(x-y) for x,y in zip(val,val[1:])),L

def v2(z):
    return (z&-z).bit_length()-1

@cache
def derivative_data(d,p,i):
    """g_r is gcd_j R^(r)(j), w_r=R^(r)(0), starting at r=m."""
    if i==d+1:
        # A common divisor for every G_i. Reflected derivatives differ by signs.
        gs=zip(*(derivative_data(d,p,h)[0] for h in range(d//2+1)))
        return tuple(gcd(*vs) for vs in gs),()
    m=p-(i>=0)
    rows=zip(*(poly(d,p,i,j) for j in range(d+1)))
    g=[]; w=[]
    for r,coefs in enumerate(rows):
        if r<m:
            check(not any(coefs))
        else:
            g.append(fac(r)*gcd(*coefs))
            w.append(fac(r)*coefs[0])
    check(g[0]>0)
    return tuple(g),tuple(w)

@lru_cache(maxsize=128)
def integer_data(a,d,p,i):
    """Uniform k>=64 divisor and descending coefficients for V_R(0)."""
    gs,ws=derivative_data(d,p,i)
    D=0
    z=[]
    power=1
    for s in range(len(gs)-1,-1,-1):
        D=gcd(D,(gs[s]*power)<<(64*s))
        if ws:
            z.append(ws[s]*power)
        power*=a
    check(D>0)
    return D,tuple(z)

def anchor(z,k,M):
    c=0
    for b in z:
        c=(c<<k)+b
    return c%M

@cache
def factorial_gcd(n):
    return tuple(gcd(*(fac(v)*fac(s-v) for v in range(s+1))) for s in range(n+1))

@lru_cache(maxsize=128)
def extra(a,n):
    """gcd of r!s!a^(n-r-s) for 0<=r+s<=n."""
    g=0
    for f in factorial_gcd(n):
        g=gcd(a*g,f)
    return g

def bound(a,k,d,p,i):
    """Floor of a rigorous upper bound on the raw integer |V_R . h|."""
    m=p-(i>=0)
    n=(d+1)*p-1 if i>=0 else (d+1)*p-1-i
    B,L,E=limits(a,k,d)
    I,R=area(d,p,i)
    den=(C-d)*R*E<<(k*(m+1))
    main=(C*fac(n)*L*R)<<(k*(n+1))
    err=C*B*(a**(n+1))*I*E
    return (main+err)//den

def reduce_two(A,B,M,x,y):
    """Find two independent (r,s) with M | A*r+B*s and cost < M/gcd(A,B,M)."""
    h=gcd(A,B,M)
    N=M//h
    g=gcd(A//h,N)
    L=N//g
    # Start with basis determinant -N. The first coordinate is nonnegative.
    if x*y>=N:
        return None,'box'
    r0,s0=L,0
    r1,s1=((B//h)*pow(A//(h*g),-1,L))%L,-g
    previous=r0*x<N
    cap=(N-1)//x if x else N
    while True:
        passed=False
        if r1<=cap:
            if abs(s1)*y>=N:
                break
            passed=(r1*x+abs(s1)*y<N)
            if previous and passed:
                check(abs(r0*s1-s0*r1)==N)
                check((r0*A+s0*B)%M==0 and (r1*A+s1*B)%M==0)
                check(abs(r0)*x+abs(s0)*y<N and abs(r1)*x+abs(s1)*y<N)
                return [r0,s0,r1,s1],'paired'
        if r1==0:
            break
        q,r2=divmod(r0,r1)
        r0,r1,s0,s1=r1,r2,s1,s0-q*s1
        previous=passed
    return None,'continued_fraction'

def proof(a,k,d,p,strong=True):
    """Return witness []/[-1]/[-2]/[r,s,t,u] or None, then method or stop reason."""
    n=(d+1)*p
    Z=bound(a,k,d,p,d+1)
    if Z==0:
        return [],'raw'
    G,_=integer_data(a,d,p,d+1)
    if Z<G:
        return [],'common'
    T=a**n*(extra(a,n-1) if strong else 1)
    M=a**(n+1)*(extra(a,n) if strong else 1)
    check(M%T==0)
    D0,z0=integer_data(a,d,p,-1)
    D1,z1=integer_data(a,d,p,-2)
    X=bound(a,k,d,p,-1)//D0
    Y=bound(a,k,d,p,-2)//D1
    c0=anchor(z0,k,M)
    if not X and Z<lcm(G,T//gcd(c0,T)):
        return [-1],'W'
    c1=anchor(z1,k,M)
    if not Y and Z<lcm(G,T//gcd(c1,T)):
        return [-2],'linear'
    if Z>=lcm(G,T//gcd(c0,c1,T)):
        return None,'transfer'
    return reduce_two(c0*D1,c1*D0,M,X,Y)

def schedule(a,k):
    b=(6*a).bit_length()
    p=12 if b<=10 else 11 if b==11 else 10 if b==12 else 9 if b==13 else 8 if b<=15 else 7
    return (4 if k>=115 else 6),p

def digest(xs):
    return sha256(b''.join(n.to_bytes(19,'big') for n in sorted(xs))).hexdigest()

def sweep(dst,A=4095,exhaustive=False,strong=True):
    """Finite search. Standard stop at first miss per odd numerator."""
    check(1<=A<10923 and A%2==1)
    dst.mkdir(mode=0o700)
    got=set(); reasons=Counter(); phases=Counter(); misses=[]; trials=0
    little={}; intervals=[]; postmiss=0
    with (dst/'rows.jsonl.gz').open('xb') as raw:
        with gzip.GzipFile(fileobj=raw,filename='',mode='wb',compresslevel=6,mtime=0) as out:
            for a in range(1,A+1,2):
                first=None
                for k in range(149,63,-1):
                    if a>1<<(k-64):
                        break
                    trials+=1
                    u,v=schedule(a,k)
                    margin,phase=proof(a,k,12,v,strong)
                    if margin is not None:
                        near,how=proof(a,k,6,u,strong)
                        if near is None:
                            margin=None
                            phase='midpoint_'+how
                    if margin is None:
                        reasons[phase]+=1
                        misses.append([a,k,phase])
                        if first is None:
                            first=k
                        if not exhaustive:
                            break
                        continue
                    if first is not None:
                        postmiss+=1
                    t=a<<(149-k)
                    check(t not in got)
                    got.add(t)
                    phases['6_'+how]+=1;phases['12_'+phase]+=1
                    entry=[a,k,u,near,v,margin]
                    if t in (1,113,127,191,255,693,1365,2047,2731,3001):
                        little[t]=entry
                    out.write((json.dumps(entry,separators=(',',':'))+'\n').encode('ascii'))
                if not exhaustive and (first is None or first<149):
                    intervals.append([a,k+1 if first is not None or a>1<<(k-64) else k])
    result=dict(max_odd=A,exhaustive=exhaustive,strong=strong,trials=trials,
                succeeded_after_first_miss=postmiss,positive=len(got),signed=len(got)*2+1,
                first_missing=next(i for i in range(1,len(got)+2) if i not in got),
                positive_sha256=digest(got),reasons=dict(reasons),phases=dict(phases),
                witness_compressed_sha256=sha256((dst/'rows.jsonl.gz').read_bytes()).hexdigest())
    for name,data in [('summary',result),('failures',misses),('examples',little),('intervals',intervals)]:
        if not intervals and name=='intervals':
            continue
        (dst/(name+'.json')).write_text(json.dumps(data,sort_keys=True)+'\n',encoding='ascii')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    check(len(sys.argv) in (2,3,4,5))
    sweep(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>=3 else 4095,
          '--all' in sys.argv[3:],'--plain' not in sys.argv[3:])
