"""Integer-only certificate that 257 integer counts cannot differ at order >=46.

The theorem applies to any nonzero integer polynomial p of degree <=256 and
coefficient l1 norm <=4096. All certificate-generation heuristics end in exact
linear identities and strict rational inequalities, verified again below.
"""
from fractions import Fraction
from math import comb, factorial, isqrt, lcm
from hashlib import sha256
import json

LIMIT = 4096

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
    for m in range(1,18):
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
    for _ in range(46):
        R=mul(R,PHI[1])
    exps=[0,46]+[0]*16
    chain=[]
    while True:
        progress=False
        for m in range(2,14):
            k=exps[m]
            pol=[a*comb(i,k)for i,a in enumerate(R)if i>=k]
            N=norm_abs(pol,m)
            need(N>0,'derivative must be nonzero')
            f=len(PHI[m])-1
            # Monic Chebyshev over [0,256]. Divide by k! for binomial.
            top=LIMIT*(2 if k else 1)*64**k
            if N*factorial(k)**f>top**f:
                R=mul(R,PHI[m])
                exps[m]+=1
                chain.append(m)
                progress=True
        if not progress:
            break
    need(len(R)==172,'initial degree')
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
    if isinstance(mode,str) and mode.startswith('hex'):
        r=int(mode[-1])
        # Twice a real projection at a primitive cube root.
        return [[2 if (i-r)%3==0 else -1 for i in range(n)]],lambda u:u[0]**2,4
    q=len(PHI[mode])-1
    G=[[trace(mode,i-j) for j in range(q)] for i in range(q)]
    def energy(u):
        return sum(a*b*G[i][j]for i,a in enumerate(u) for j,b in enumerate(u))
    return powers(mode,n),energy,q

def duality(R,Y):
    return [[sum(a*b for a,b in zip(R,u[j:]))for j in range(258-len(R))]for u in Y]

def prove_form(R,mode,U,S):
    # The entire proof of a computed dual. No premise about how U was made.
    target,E,f=test_form(mode,258-len(R))
    need(isinstance(S,int)and S>0 and all(len(y)==257 and all(type(x)is int for x in y)
         for y in U),'certificate type')
    need(duality(R,U)==[[S*x for x in row]for row in target],'dual equations')
    worst=max(E(u)for u in zip(*U))
    need(0<worst*LIMIT**2<f*S*S,'strict dual gap')
    return dict(form=mode,degree=len(R)-1,
                squared_ratio_floor_ppm=10**6*worst*LIMIT**2//(f*S*S))

def design_matrix(R):
    # Rational recursion for a trial inverse Gram column. Only prove_form
    # is used for validity. Changing this optimizer cannot remove the checks.
    n=258-len(R)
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
    col=[0]*257
    for j,y in enumerate(h):
        z=R[-1]*R[0]*h[n-j] if j else 0
        col=[s+a*y-b*z for s,a,b in zip([0]+col,B,[0]+B[:0:-1])]
        columns.append(col)
    return list(zip(*columns)),W

def design(R,mode,iters,clip):
    G,W=design_matrix(R)
    target,E,f=test_form(mode,len(G[0]))
    T=1<<30
    Y=[[0]*257 for _ in target]
    S=T*W
    for step in range(iters+1):
        U=[]
        for a,b,c in zip(target,duality(R,Y),Y):
            rhs=[T*x-y for x,y in zip(a,b)]
            U.append([v*W+sum(x*y for x,y in zip(row,rhs))for row,v in zip(G,c)])
        if step==iters:
            return U,S
        scale=[max(S,clip*isqrt(E(u)//f))for u in zip(*U)]
        Y=[[T*x//q for x,q in zip(y,scale)] for y in U]

def run():
    R,chain=initial()
    rows=[]
    def certify(mode,iters=0,clip=6000):
        rows.append(prove_form(R,mode,*design(R,mode,iters,clip)))
    for factor,steps,clip in [(3,1,6000),(2,1,6000),(6,0,6000),(4,32,4200),(2,0,6000)]:
        certify(factor,steps,clip)
        R=mul(R,PHI[factor])
    # A separate initial implication on p, independent of the dual steps.
    # Positive and negative coefficient masses <=LIMIT/2, p(1)=0.
    need((17**46)**2*32**16 > (17*LIMIT**2)**16,'seventeenth root')
    R=mul(R,PHI[17])
    need(len(R)==196,'intermediate degree')
    for r,n in [(1,11),(2,7),(3,11)]:
        certify('hex'+str(r),n,4400)
    R=mul(R,PHI[3])
    certify(8,3,4250)
    R=mul(R,PHI[8])
    certify(5)
    R=mul(R,PHI[5])
    need(len(R)==206,'terminal degree')
    certify('constant',19,4250)
    return dict(status='PASS',degree_cap=256,l1_cap=LIMIT,
              maximum_possible_order_upper_bound=45,agreement_degree_upper_bound=44,
              initial_cyclotomic_chain=chain,initial_degree=171,
              phases=rows,extra_prime=17,terminal_divisor=R)

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
