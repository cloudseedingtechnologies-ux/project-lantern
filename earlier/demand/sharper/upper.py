"""Integer certificate excluding order 43 under the equal-support assumption.

The theorem applies to any nonzero integer polynomial p of degree <=256 and
coefficient l1 norm <=4008. All certificate-generation heuristics end in exact
linear identities and strict rational inequalities, verified again below.
"""
from fractions import Fraction
from math import comb, factorial, isqrt, lcm
from functools import lru_cache
import json

LIMIT = 4096-2*44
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
    for _ in range(43):
        R=mul(R,PHI[1])
    exps=[0,43]+[0]*16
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
    need(len(R)==144,'initial degree')
    return [-x for x in R],chain

def powers(m,n):
    # Columns of the remainders X^j mod Phi_m
    return list(zip(*(divmod_monic([0]*j+[1],PHI[m])[1] for j in range(n))))

def trace(m,k):
    # Sum of the kth powers of all primitive mth roots.
    return (m if k%m==0 else 0)-sum(trace(d,k) for d in range(1,m) if m%d==0)

def test_form(mode,n):
    if isinstance(mode,tuple):
        label,form,den=mode
        need(len(form)==n and den>0,'scalar mode')
        return [form],lambda u:u[0]*u[0],den*den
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
    return dict(form=mode[0] if isinstance(mode,tuple)else mode,cap=N,degree=len(R)-1,
                squared_ratio_floor_ppm=10**6*worst*LIMIT**2//(f*S*S))

@lru_cache(None)
def design_matrix(key,N):
    R=list(key)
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
    G,W=design_matrix(tuple(R),N)
    target,E,f=test_form(mode,len(G[0]))
    fast=isinstance(mode,(str,tuple))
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



from itertools import combinations_with_replacement

def residue_columns(R,r,h):
    """Column j of the weighted residue map on X^j R."""
    cols=[]
    for j in range(N+2-len(R)):
        g=[0]*r
        for i,a in enumerate(R,j):
            g[i%r]+=h[i]*a
        cols.append(g)
    return cols

def exclude(cols,g,r,certify,iters=0,clip=4030):
    # In the putative case g, this functional equals its l1 norm.
    s=[int(x>0)-int(x<0)for x in g]
    z=[sum(a*b for a,b in zip(s,c))for c in cols]
    certify(('residue'+str(r)+' '+','.join(map(str,s)),z,sum(map(abs,g))),iters,clip)

def prime(R,r,k,certify):
    d=43
    u,b=divmod(d-k,r-1)
    m=r**(k+u)
    if k==0:
        h=[1]*257
    elif k==1:
        h=list(range(-128,129))
    else:
        need(k==3,'prime derivative')
        y=[t**3-12289*t for t in range(-128,129)]
        need(all(x%6==0 for x in y),'integer derivative')
        h=[x//6 for x in y]
    cols=residue_columns(R,r,h)
    for g in cols:
        need(sum(g)==0 and all(x%m==0 for x in g),'prime modulus')
        for j in range(1,b):
            need(sum(x*pow(i,j,r)for i,x in enumerate(g))%(r*m)==0,'power sums')
    n=LIMIT*max(map(abs,h))//(2*m)
    need(0<b<r and n<r,'Newton conditions')
    total=0
    # Smaller pairs are impossible by Newton. Enumerate the remaining
    # disjoint multisets up to overall sign.
    for size in range(b,n+1):
        groups={}
        for a in combinations_with_replacement(range(r),size):
            key=tuple(sum(pow(i,j,r)for i in a)%r for j in range(1,b))
            for y in groups.get(key,[]):
                if set(a)&set(y):
                    continue
                g=[m*(a.count(i)-y.count(i)) for i in range(r)]
                exclude(cols,g,r,certify,3,4058)
                total+=1
            groups.setdefault(key,[]).append(a)
    return dict(modulus=r,derivative=k,scale=m,b=b,mass_limit=n,exceptions=total)

def nine(R,certify):
    m=3**10
    h=list(range(-128,129))
    cols=residue_columns(R,9,h)
    for g in cols:
        need(all(x%m==0 for x in g),'nine scale')
        need(all((x-g[0])%(3*m)==0 for x in g),'nine residues')
        need(all(sum(g[j::3])==0 for j in range(3)),'triple sums')
    B=LIMIT*max(map(abs,h))
    need(B<9*m,'zero residue or impossible')
    # Nonzero multiples of 3m with each triple summing to zero have to be
    # one +3m and one -3m within a triple, up to sign.
    for j in range(9):
        g=[0]*9
        g[j]=3*m
        g[(j+3)%9]=-3*m
        exclude(cols,g,9,certify,3,4058)
    return dict(modulus=9,derivative=1,scale=m,total=B,exceptions=9)

def run():
    global N
    N=256
    R,chain=initial()
    rows=[]
    def certify(mode,iters=0,clip=6000):
        rows.append(prove_form(R,mode,*design(R,mode,iters,clip)))
    def add(m):
        nonlocal R
        R=mul(R,PHI[m])
    def scalar(label,z,t,k):
        certify((label,z,t),k,4013)
    primes=[]
    for m,k in [(11,1),(17,0),(19,0),(7,3)]:
        need(chain.count(m)==k,'prime root order')
        if m==7:
            for j,it in ((3,4),(4,12),(2,5)):
                certify(j,it,4250)
                add(j)
        primes.append(prime(R,m,k,certify))
        add(m)
    need(len(R)==199,'intermediate degree')
    certify(5,28,4250)
    add(5)
    for j,it in enumerate((64,76,64,70)):
        certify('eight'+str(j),it,4025)
    add(8)
    primes.append(nine(R,certify))
    add(9)
    n=N+2-len(R)
    for j in range(3):
        scalar('third'+str(j),[2 if i%3==j else -1 for i in range(n)],2,5)
    add(3)
    for j in range(3):
        certify('hex'+str(j),2,4013)
    add(6)
    scalar('second',[(-1)**i for i in range(N+2-len(R))],1,6)
    add(2)
    for j,y in enumerate(powers(4,N+2-len(R))):
        scalar('fourth'+str(j),y,1,14)
    add(4)
    need(len(R)==220,'terminal degree')
    for N,plus,minus in ((256,15,10),(255,75,7),(254,32,6),(253,None,4),
                         (252,9,4),(251,6,4),(250,7,4)):
        certify('difference',minus,4013)
        if plus is not None:
            certify('sum',plus,4013)
        else:
            n=N+2-len(R)
            for a,b,it in [(1,2,33),(14,-2,16)]:
                scalar('edge '+str(a),[a,b]+[0]*(n-4)+[b,a],16,it)
    N=249
    certify('constant',89,4013)
    N=256
    return dict(status='PASS',degree_cap=256,l1_cap=LIMIT,
              maximum_possible_order_upper_bound=42,agreement_degree_upper_bound=41,
              initial_cyclotomic_chain=chain,initial_degree=143,
              phases=rows,residue_constraints=primes,terminal_divisor=R)
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))

