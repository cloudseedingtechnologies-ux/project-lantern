"""Integer certificate excluding order 44 under the equal-support assumption.

The theorem applies to any nonzero integer polynomial p of degree <=256 and
coefficient l1 norm <=4006. All certificate-generation heuristics end in exact
linear identities and strict rational inequalities, verified again below.
"""
from fractions import Fraction
from math import comb, factorial, isqrt, lcm
from functools import lru_cache
import json

LIMIT = 4096-2*45
N = 256

def need(ok,label):
    if not ok:
        raise ValueError(label)

def mul(a,b):
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):
                c[i+j]+=x*y
    return c

def divmod_monic(a,b):
    need(b[-1]==1,'monic')
    r=list(a)
    q=[0]*max(0,len(r)-len(b)+1)
    for i in range(len(q)-1,-1,-1):
        q[i]=r[i+len(b)-1]
        for j,x in enumerate(b):
            r[i+j]-=x*q[i]
    return q,(r+[0]*len(b))[:len(b)-1]

def cyclotomics():
    out=[[]]
    for m in range(1,20):
        b=[-1]+[0]*(m-1)+[1]
        for j in range(1,m):
            if m%j==0:
                b,r=divmod_monic(b,out[j])
                need(not any(r),'cyclotomic recursion')
        out.append(b)
    return out

PHI=cyclotomics()

def det_abs(A):
    M=[list(row) for row in A]
    n=len(M)
    s=1
    for k in range(n):
        row=next((j for j in range(k,n) if M[j][k]),None)
        if row is None:
            return 0
        M[k],M[row]=M[row],M[k]
        t=M[k][k]
        for j in range(k+1,n):
            for l in range(k+1,n):
                z=t*M[j][l]-M[j][k]*M[k][l]
                need(z%s==0,'exact determinant')
                M[j][l]=z//s
        s=t
    return abs(s)

def norm_abs(poly,m):
    # Multiplication by poly in Z[X]/Phi_m has these image columns.
    columns=[divmod_monic([0]*j+poly,PHI[m])[1] for j in range(len(PHI[m])-1)]
    return det_abs(columns)

def initial():
    R=[1]
    for _ in range(44):
        R=mul(R,PHI[1])
    exps=[0,44]+[0]*16
    chain=[]
    while True:
        progress=False
        for m in range(2,14):
            k=exps[m]
            pol=[a*comb(i,k)for i,a in enumerate(R)if i>=k]
            bound=norm_abs(pol,m)
            need(bound>0,'derivative must be nonzero')
            f=len(PHI[m])-1
            # Monic Chebyshev over [0,256]. Divide by k! for binomial.
            top=LIMIT*(2 if k else 1)*64**k
            if bound*factorial(k)**f>top**f:
                R=mul(R,PHI[m])
                exps[m]+=1
                chain.append(m)
                progress=True
        if not progress:
            break
    need(len(R)==151,'initial degree')
    return R,chain

def powers(m,n):
    # Columns of the remainders X^j mod Phi_m
    return list(zip(*(divmod_monic([0]*j+[1],PHI[m])[1] for j in range(n))))

def trace(m,k):
    # Sum of the kth powers of all primitive mth roots.
    return (m if k%m==0 else 0)-sum(trace(d,k) for d in range(1,m) if m%d==0)

def test_form(mode,n):
    if mode=='constant':
        return [[1]+[0]*(n-1)],lambda u:u[0]**2,1
    if mode in ('sum','difference'):
        return [[1]+[0]*(n-2)+[1 if mode=='sum'else -1]],lambda u:u[0]**2,4
    if isinstance(mode,str) and mode.startswith('hex'):
        r=int(mode[-1])
        # Twice a real projection of Q at a primitive sixth root.
        return [[(-1)**i*(2 if (i-r)%3==0 else -1)for i in range(n)]],lambda u:u[0]**2,4
    if isinstance(mode,str) and mode.startswith('eight'):
        return [powers(8,n)[int(mode[-1])]],lambda u:u[0]**2,1
    q=len(PHI[mode])-1
    G=[[trace(mode,i-j) for j in range(q)] for i in range(q)]
    def energy(u):
        return sum(a*b*G[i][j]for i,a in enumerate(u) for j,b in enumerate(u))
    return powers(mode,n),energy,q

def duality(R,Y):
    return [[sum(a*b for a,b in zip(R,u[j:]))for j in range(N+2-len(R))]for u in Y]

def prove_form(R,mode,U,S):
    # The entire proof of a computed dual. No premise about how U was made.
    target,E,f=test_form(mode,N+2-len(R))
    need(isinstance(S,int)and S>0 and all(len(y)==N+1 and all(type(x)is int for x in y)
         for y in U),'certificate type')
    need(duality(R,U)==[[S*x for x in row]for row in target],'dual equations')
    worst=max(E(u)for u in zip(*U))
    need(0<worst*LIMIT**2<f*S*S,'strict dual gap')
    return dict(form=mode,cap=N,degree=len(R)-1,
                squared_ratio_floor_ppm=10**6*worst*LIMIT**2//(f*S*S))

def design_matrix(R):
    # Rational recursion for a trial inverse Gram column. Only prove_form
    # is used for validity. Changing this optimizer cannot remove the checks.
    n=N+2-len(R)
    gram=[sum(a*b for a,b in zip(R,R[k:]))for k in range(n)]
    h=[Fraction(1)]
    e=gram[0]
    for k in range(1,n):
        f=-Fraction(sum(a*b for a,b in zip(h,gram[k:0:-1])),e)
        h=[a+f*b for a,b in zip(h+[0],[0]+h[::-1])]
        e*=1-f*f
    den=lcm(*(x.denominator for x in h))
    h=[int(den*x)for x in h]
    B=mul(R,h)
    W=int(den*den*e)
    columns=[]
    col=[0]*(N+1)
    for j,y in enumerate(h):
        z=R[-1]*R[0]*h[n-j] if j else 0
        col=[s+a*y-b*z for s,a,b in zip([0]+col,B,[0]+B[:0:-1])]
        columns.append(col)
    return list(zip(*columns)),W

def design(R,mode,iters,clip):
    G,W=design_matrix(R)
    target,E,f=test_form(mode,len(G[0]))
    fast=isinstance(mode,str) and mode.startswith(("hex","eight"))
    T=1<<(38 if fast else 30)
    Y=[[0]*(N+1) for _ in target]
    B=Y
    S=T*W
    for step in range(iters+1):
        U=[]
        for a,b,c in zip(target,duality(R,Y),Y):
            rhs=[T*x-y for x,y in zip(a,b)]
            U.append([v*W+sum(x*y for x,y in zip(row,rhs))for row,v in zip(G,c)])
        if step==iters:
            return U,S
        if fast:
            cap=(T*isqrt(f))//clip
            Z=[[max(-cap,min(cap,x//W))for x in y]for y in U]
            Y=[[h+(h-b)*step//(step+3)for h,b in zip(z,w)]for z,w in zip(Z,B)]
            B=Z
        else:
            scale=[max(S,clip*isqrt(E(u)//f))for u in zip(*U)]
            Y=[[T*x//q for x,q in zip(y,scale)] for y in U]


def prime_rule(prime,d,k):
    """Necessary integer frequency conditions modulo p, ordered residue classes."""
    a,b = divmod(d-k,prime-1)
    a+=k
    m = prime**a
    size = prime - 1 - b
    if k==0:
        weight=[1]*257
    elif k==1:
        weight=list(range(-128,129))
    else:
        need(k==3,'weight choice')
        numerators=[t**3-12289*t for t in range(-128,129)]
        need(all(x%6==0 for x in numerators),'integer derivative')
        weight=[x//6 for x in numerators]
    budget=LIMIT*max(map(abs,weight))
    need(prime in (7,11,17,19)and a>0 and 2*(prime-1)*m>budget,'parameters')
    def maximum(t):
        # For odd prime all centered representatives follow by a global sign.
        c = t*(m//prime)
        choices = sorted(j*m+c for j in range(-budget//m-2,budget//m+3)
                       if 2*abs(j*m+c)<=budget)
        need(not (choices[0]-m>=-budget//2 or choices[-1]+m<=budget//2),'complete range')
        @lru_cache(None)
        def solve(i,left,positive,negative):
            if left==0:
                return 0 if positive==negative else -1
            if size*(len(choices)-i)<left:
                return -1
            u=choices[i]
            best=-1
            for k in range(min(size,left)+1):
                p=positive+k*max(u,0)
                n=negative+k*max(-u,0)
                if 2*max(p,n)>budget:
                    break
                w=solve(i+1,left-k,p,n)
                if w>=0:
                    best=max(best,w+k*u*u)
            return best
        return solve(0,prime,0,0)
    opt=[maximum(t) for t in range(1+prime//2)]
    top=max(0,max(opt))
    need((prime*top)**(prime-1)<(prime-1)**(prime-1)*prime**(2*d),'AM-GM')
    return dict(prime=prime,degree=d,derivative=k,modulus=m,total=budget,max_repetitions=size,energy_bounds=opt)


def run():
    global N
    N=256
    R,chain=initial()
    rows=[]
    def certify(mode,iters=0,clip=6000):
        rows.append(prove_form(R,mode,*design(R,mode,iters,clip)))
    for m in [7,11,17,19]:
        k={7:3,11:1,17:0,19:0}[m]
        need(chain.count(m)==k,'prime root order')
    primes=[prime_rule(m,44,k) for m,k in [(7,3),(11,1),(17,0),(19,0)]]
    for m in (17,19):
        R=mul(R,PHI[m])
    certify(4,2,4250)
    R=mul(R,PHI[4])
    certify(2)
    R=mul(R,PHI[2])
    for m in (7,11):
        R=mul(R,PHI[m])
    need(len(R)==204,'intermediate degree')
    for r,it in [(0,149),(1,19),(2,149)]:
        certify('hex'+str(r),it,4008)
    R=mul(R,PHI[6])
    for m,it in ((2,6),(3,4)):
        certify(m,it,4250)
        R=mul(R,PHI[m])
    for j in range(4):
        certify('eight'+str(j),4,4100)
    R=mul(R,PHI[8])
    for m,it in ((4,7),(2,3)):
        certify(m,it,4250)
        R=mul(R,PHI[m])
    need(len(R)==216,'terminal degree')
    for N,plus,minus in ((256,12,3),(255,9,3),(254,5,4),(253,5,4)):
        certify('sum',plus,4250)
        certify('difference',minus,4180)
    N=252
    certify('constant',32,4150)
    N=256
    return dict(status='PASS',degree_cap=256,l1_cap=LIMIT,
              maximum_possible_order_upper_bound=43,agreement_degree_upper_bound=42,
              initial_cyclotomic_chain=chain,initial_degree=150,
              phases=rows,prime_constraints=primes,terminal_divisor=R)
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))

