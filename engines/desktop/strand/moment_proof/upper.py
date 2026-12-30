"""Integer certificate excluding order 42 for arbitrary supports.

The theorem applies to any nonzero integer polynomial p of degree <=256 and
coefficient l1 norm <=4096. All certificate-generation heuristics end in exact
linear identities and strict rational inequalities, verified again below.
"""
from fractions import Fraction
from math import comb, factorial, isqrt, lcm
from functools import lru_cache
import json

LIMIT = 4096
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
    for _ in range(42):
        R=mul(R,PHI[1])
    exps=[0,42]+[0]*16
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
    need(len(R)==143,'initial degree')
    return R,chain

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
    need(0<worst*LIMIT**2<f*S*S,'strict dual gap '+str(mode[0]if isinstance(mode,tuple)else mode)+' at '+str(len(R)-1))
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
        if step==iters or max(E(u)for u in zip(*U))*LIMIT**2<f*S*S:
            return U,S
        if fast:
            cap=(T*isqrt(f))//clip
            Z=[[max(-cap,min(cap,x//W))for x in y]for y in U]
            Y=[[h+(h-b)*step//(step+3)for h,b in zip(z,w)]for z,w in zip(Z,B)]
            B=Z
        else:
            scale=[max(S,clip*isqrt(E(u)//f))for u in zip(*U)]
            Y=[[T*x//q for x,q in zip(y,scale)] for y in U]



from itertools import combinations_with_replacement, product

def residue_columns(R,r,h):
    """Column j of the weighted residue map on X^j R."""
    cols=[]
    for j in range(N+2-len(R)):
        g=[0]*r
        for i,a in enumerate(R,j):
            g[i%r]+=h[i]*a
        cols.append(g)
    return cols

def exclude(cols,g,r,certify):
    # In the putative case g, this functional equals its l1 norm.
    s=[int(x>0)-int(x<0)for x in g]
    z=[sum(a*b for a,b in zip(s,c))for c in cols]
    certify(('residue'+str(r)+' '+','.join(map(str,s)),z,sum(map(abs,g))))

def prime(R,r,k,certify):
    d=42
    u,b=divmod(d-k,r-1)
    m=r**(k+u)
    if k==0:
        h=[1]*257
    elif k==1:
        h=list(range(-128,129))
    elif k==4:
        y=[t**4-2*t**3-16393*t*t+2*t for t in range(-128,129)]
        need(all(x%24==0 for x in y),'quartic derivative')
        h=[x//24 for x in y]
        mid=(max(h)+min(h))//2
        h=[x-mid for x in h]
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
                exclude(cols,g,r,certify)
                total+=1
            groups.setdefault(key,[]).append(a)
    return dict(modulus=r,derivative=k,scale=m,b=b,mass_limit=n,exceptions=total)


def nine(R,certify):
    m=3**10
    h=list(range(-128,129))
    cols=residue_columns(R,9,h)
    for g in cols:
        need(all(x%m==0 for x in g),'nine scale')
        need(all((x-y)%(3*m)==0 for x,y in zip(g,g[3:])),'nine residues')
        need(sum(g[:3])%(3*m)==0,'nine classes')
        need(all(sum(g[j::3])==0 for j in range(3)),'triple sums')
    B=LIMIT*max(map(abs,h))
    need(B<9*m,'nine budget')
    # If all classes are zero modulo three, one opposite pair is possible.
    for j in range(9):
        g=[0]*9
        g[j]=3*m
        g[(j+3)%9]=-3*m
        exclude(cols,g,9,certify)
    # Otherwise exactly one class is zero. Each nonzero class costs at
    # least four units, exhausting the integer budget of eight.
    for zero,i,j in product(range(3),repeat=3):
        g=[0]*9
        for s,c,k in [(1,(zero+1)%3,i),(-1,(zero+2)%3,j)]:
            for t in range(3):
                g[c+3*t]=m*s*(1-3*(k==t))
        exclude(cols,g,9,certify)
    return dict(modulus=9,derivative=1,scale=m,total=B,exceptions=36)

def eight(R,certify):
    m=2**16
    h=list(range(-128,129))
    cols=residue_columns(R,8,h)
    for g in cols:
        need(all(x%m==0 for x in g),'eight scale')
        need(all(x+y==0 for x,y in zip(g,g[4:])),'opposite halves')
        need(all((x-y)%(2*m)==0 for x,y in zip(g,g[2:])),'eight parity')
    B=LIMIT*max(map(abs,h))
    # Every nonzero polynomial in this test needs at least 43 nonzero
    # coefficients by Vandermonde. Only two indices maximize |h|, hence
    # the bound on the norm of the eight grouped values is strict.
    need(B<=8*m and sum(abs(x)==128 for x in h)<43,'strict by support')
    total=0
    for a in product(range(-3,4),repeat=4):
        if not any(a)or sum(map(abs,a))>3 or next(x for x in a if x)<0:
            continue
        if any((x-y)%2 for x,y in zip(a,a[2:])):
            continue
        g=[m*x for x in a]+[-m*x for x in a]
        exclude(cols,g,8,certify)
        total+=1
    return dict(modulus=8,derivative=1,scale=m,total=B,exceptions=total)

def ten(R):
    m=400
    h=[1]*257
    cols=residue_columns(R,10,h)
    for g in cols:
        need(all(x%m==0 for x in g),'ten scale')
        need(all(x+y==0 for x,y in zip(g,g[5:])),'opposite halves')
        a=[(-1)**j*x//m for j,x in enumerate(g[:5])]
        need(sum(a)==0,'alternating mass')
        for k in (1,2):
            need(sum(x*j**k for j,x in enumerate(a))%5==0,'alternating powers')
    need(LIMIT//(4*m)<3,'Newton for ten')
    return dict(modulus=10,derivative=0,scale=m,total=LIMIT,exceptions=0)

def branch(R,N,sign,LIMIT,steps=11):
    from math import gcd
    # Input R is reciprocal, hence Q plus or minus its reversal gives
    # p plus or minus its reversal after convolution. Fold symmetric pairs.
    need(R==R[::-1] and sign in (1,-1),'reciprocity')
    B=2*LIMIT
    n=N+1-len(R)
    d=(n+1+(sign==1))//2
    h=N//2+1
    weight=[2]*h
    if N%2==0:
        weight[-1]=1
    def inner(a,b):
        return sum(x*y for x,y in zip(a,b))
    def weighted(a):
        return [w*x for w,x in zip(weight,a)]
    def mass(a):
        return sum(w*abs(x) for w,x in zip(weight,a))
    cols=[]
    for j in range(d):
        full=[0]*j+R+[0]*(n-j)
        col=[x+sign*y for x,y in zip(full,full[::-1])]
        need(col==[sign*y for y in col[::-1]],'fold')
        cols.append(col[:h])
    # Exact backward orthogonalization. No dependence on normalization.
    U=[None]*d
    V=[None]*d
    q=[None]*d
    C=[None]*d
    cap=[None]*d
    for i in reversed(range(d)):
        z=cols[i]
        for j in range(i+1,d):
            t=inner(z,V[j])
            z=[x*q[j]-t*y for x,y in zip(z,U[j])]
            g=gcd(*z)
            z=[x//g for x in z]
        U[i]=z
        V[i]=weighted(z)
        q[i]=inner(z,V[i])
        C[i]=[inner(a,V[i])for a in cols]
        need(q[i]>0 and C[i][i]>0 and not any(C[i][i+1:]),'triangular basis')
        need(not any(inner(z,V[j])for j in range(i+1,d)),'orthogonality')
        cap[i]=B*max(map(abs,z))
    def proves(y,c):
        # Witness for every completion of this integer prefix.
        rhs=B*max(map(abs,y))
        for j in range(d):
            h=inner(y,V[j])
            if j<len(c):
                rhs-=(c[j]*h)//q[j]
            else:
                rhs+=(cap[j]*abs(h)+q[j]-1)//q[j]
        return rhs<0
    # The following dyadic search only suggests y. The entire pruning
    # criterion is the exact integer inequality above.
    T=1<<40
    T2=T*T
    den=[isqrt(s*T2)for s in q]
    A=[[x*T2//w for x in u]for u,w in zip(U,den)]
    D=[weighted(u)for u in A]
    visits=[0]*(d+1)
    cuts=[0]*(steps+1)
    def prune(c,w):
        Y=Y0=[0]*h
        wc=weighted(w)
        e=inner(w,wc)
        H=B+16
        for step in range(steps+1):
            numer=H*T2-inner(Y,wc)
            z=[y+(numer*x)//e for y,x in zip(Y,w)]
            if step:
                for j in range(len(c),d):
                    s=inner(D[j],Y)
                    z=[x-(s*u//T2) for x,u in zip(z,A[j])]
            if B*max(map(abs,z))<H*T and proves(z,c):
                cuts[step]+=1
                return True
            clipped=[max(-T,min(T,x))for x in z]
            Y=[v+step*(v-t)//(step+3)for v,t in zip(clipped,Y0)]
            Y0=clipped
        return False
    def visit(prefix,c,w):
        j=len(prefix)
        visits[j]+=1
        if j==d:
            full=[sum(t*x for t,x in zip(prefix,r)) for r in zip(*cols)]
            need(mass(full)>B,'surviving integer completion')
            return
        if j and prune(c,w):
            return
        v=inner(prefix,C[j])
        lo=-((cap[j]+v)//C[j][j])
        hi=(cap[j]-v)//C[j][j]
        if j==0:
            lo=max(2,lo)
        for t in range(lo,hi+1):
            m=v+C[j][j]*t
            factor=m*T2//den[j]
            ww=[x+(factor*y)//T for x,y in zip(w,A[j])]
            visit(prefix+[t],c+[m],ww)
    visit([],[],[0]*h)
    return dict(degree=N,parity=sign,visits=visits,cuts=cuts)


def run():
    R,chain=initial()
    rows=[]
    def certify(mode,clip=4104):
        label=mode[0]if isinstance(mode,tuple)else mode
        budget=18 if str(label).startswith('residue')else 145
        rows.append(prove_form(R,mode,*design(R,mode,budget,clip)))
    def add(m):
        nonlocal R
        R=mul(R,PHI[m])
    def scalar(label,z,t):
        certify((label,z,t))
    def thirds(label):
        n=N+2-len(R)
        for j in range(3):
            s=-1 if label=='hex'else 1
            scalar(label+str(j),[s**i*(2 if i%3==j else -1)for i in range(n)],2)
        add(6 if label=='hex'else 3)
    def fourths():
        for j,z in enumerate(powers(4,N+2-len(R))):
            scalar('fourth'+str(j),z,1)
        add(4)
    primes=[]
    for m,k in [(17,0),(19,0),(11,1),(7,3)]:
        need(chain.count(m)==k,'prime root order')
        primes.append(prime(R,m,k,certify))
        add(m)
    need(len(R)==193,'first degree')
    thirds('third')
    need(chain.count(5)==4,'quartic order')
    primes.append(prime(R,5,4,certify))
    add(5)
    primes.append(nine(R,certify))
    add(9)
    fourths()
    need(len(R)==207,'second degree')
    primes.append(eight(R,certify))
    add(8)
    certify(2,4200)
    add(2)
    primes.append(ten(R))
    add(10)
    scalar('second',[(-1)**i for i in range(N+2-len(R))],1)
    add(2)
    thirds('hex')
    thirds('third')
    need(len(R)==221,'third degree')
    # The bounds below imply |Q(-1)| <= 1. A nonzero value is then
    # odd, so at least one coordinate of Q(i) must be odd as well.
    n=N+2-len(R)
    u=[(-1)**i for i in range(n)]
    for j,y in enumerate(powers(4,n)):
        for sign in (1,-1):
            scalar('pair'+str(j)+' '+str(sign),[x+sign*z for x,z in zip(u,y)],2)
    add(2)
    fourths()
    need(len(R)==224,'terminal degree')
    need(sum(map(abs,R))>LIMIT,'constant quotient')
    trees=[]
    for cap in range(256,len(R)-1,-1):
        for sign in (1,-1):
            t=branch(R,cap,sign,LIMIT)
            trees.append(dict(N=cap,sign=sign,nodes=sum(t['visits']),cuts=sum(t['cuts']),
                              full=t['visits'][-1]))
    return dict(status='PASS',degree_cap=256,l1_cap=LIMIT,
              maximum_possible_order_upper_bound=41,agreement_degree_upper_bound=40,
              initial_cyclotomic_chain=chain,initial_degree=142,
              phases=rows,residue_constraints=primes,terminal_divisor=R,trees=trees)
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))

