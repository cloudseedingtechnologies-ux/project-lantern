"""Reproduce Lantern v2 using CPython 3.11+ with only the standard library.
Exact rational or outward rational arithmetic throughout the decisions.
The one binary64 calculation is a deliberately unsafe cancellation control.
"""
from fractions import Fraction as F
from itertools import product
from functools import cache
import json

def need(ok, where):
    if not ok: raise ValueError(where)

def norm2(x):
    return sum(t*t for t in x)

def ratios_ge(a,b,c,d):
    # a/b >= c/d for nonnegative numerators and positive denominators.
    need(min(a,c)>=0 and min(b,d)>0,'ratio domain')
    reverse=False
    while True:
        l,p=divmod(a,b)
        r,q=divmod(c,d)
        if l!=r: return (l<r if reverse else l>r)
        if not p or not q: return (p==0 if reverse else q==0)
        a,b,c,d=b,p,d,q
        reverse=not reverse

def check_xyw(X,Y,W):
    need(min(X,Y,W)>=0,'square sign')
    if W<X+Y: return False
    H=W-X-Y
    if X==0 or Y==0: return True
    if H==0: return False
    return ratios_ge(H,2*X,2*Y,H)

def scaled(D,m,z,r,q=112):
    # QD, Qz and Q^2 m, Q^2 r must all be integers.
    Q=1<<q
    def exact(u):
        need(u==int(u),'inexact cast')
        return int(u)
    d0=exact(D*Q)
    M=[exact(x*Q*Q) for x in m]
    Z=[exact(x*Q) for x in z]
    R=exact(r*Q*Q)
    need(d0>0 and R>=0 and len(Z)==len(M)>0,'scaled domain')
    X=norm2([99*a-100*d0*b for a,b in zip(M,Z)])
    Y=(99*R)**2
    W=norm2([10*d0*b for b in Z])
    A=max(99*abs(a)+100*abs(d0*b) for a,b in zip(M,Z))
    L=max(1,len(M)*A*A+Y).bit_length()
    need(max(X+Y,W)<2**L and 4*X*Y<2**(2*L),'lengths')
    H=W-X-Y
    ok=check_xyw(X,Y,W)
    need(ok==(H>=0 and H*H>=4*X*Y),'cross product')
    return ok

def predicate(D,m,z,r):
    if D<=0 or r<0: return False
    x=norm2([99*a-100*D*b for a,b in zip(m,z)])
    y=(99*r)**2
    h=100*D**2*norm2(z)-x-y
    return h>=0 and h*h>=4*x*y

def scalar(z,M,H,c,r,ED=0):
    return all(predicate(1+e+sum(s),[M+sum(b*x for b,x in zip(c,s))],[z],r)
               for s in product(*[(-h,h) for h in H]) for e in {-ED,ED})

def strict_groups():
    z=F(1,2)
    h=F(1,6)
    a=F(1,8)
    r=2*h*a
    need(not scalar(z,z,[2*h],[z],r),'old witness')
    need(scalar(z,z,[h,h],[z-a,z+a],0),'new witness')
    need(F(10,27)-F(10,33)<2*r,'any common slope')
    need(r/(z-h-r)==F(1,7) and r/(z-r)==F(1,11),'worst cases')
    # Controlled grid. Original slope 1/2; revised slopes 1/2 ± a.
    totals=[0,0,0,0]
    for i,j in product(range(1,32),range(1,33)):
        h,a=F(i,64),F(j,64)
        r=2*h*a
        first=scalar(z,z,[2*h],[z],r)
        second=scalar(z,z,[h,h],[z-a,z+a],0)
        need(first==(11*r<=z-h) and second==(11*r<=z),'scalar cross-check')
        totals[2*first+second]+=1
    need(totals[2]==0,'lost group coverage')
    return dict(old_pass=totals[3],new_pass=totals[3]+totals[1],added=totals[1],
                lost=totals[2],neither=totals[0],total=sum(totals))

# Positive Taylor polynomial and a geometric tail. Reciprocal bounds for x<0.
@cache
def exp_bounds(x):
    if x<0:
        l,u=exp_bounds(-x)
        return 1/u,1/l
    need(0<=x<=6,'Taylor input')
    t=s=F(1)
    for k in range(1,41):
        t=t*x/k
        s+=t
    tail=t*x/41/(1-x/42)
    return s,s+tail

def phi(b,q):
    if b==0:
        need(q==0,'zero-support branch')
        return (F(1),F(1))
    return tuple((q*e+b*b*f)/(q+b*b) for e,f in zip(exp_bounds(b),exp_bounds(-q/b)))

def variance_grid():
    # n equally weighted logits [-b,0,...,0,b]. Even n; half the values
    # are 1/2-v, half 1/2+v. The two outliers carry opposite values.
    # In normalized page units a=1, c=z=1/2 and D_min=L.
    counts=[0,0,0,0]
    for n,j in product((2,4,8,16,32,64,128,256),range(1,17)):
        b=F(j,8)
        q=2*b*b/n
        L=phi(-b,q)
        U=phi(b,q)
        U2=phi(2*b,4*q)
        eb,em=exp_bounds(b),exp_bounds(-b)
        old=tuple(((eb[i]-em[1-i])/2)**2 for i in range(2))
        mstar=tuple(min(U[i],max(L[i],(eb[i]+em[i])/2)) for i in range(2))
        need(mstar[0]>=em[1] and eb[0]>=mstar[1],'clipped chord signs')
        rad=tuple(min((eb[i]-mstar[1-i])*(mstar[i]-em[1-i]),
                      U2[i]-L[1-i]**2,
                      q*((eb[i]-1)/b)**2-(L[1-i]-1)**2) for i in range(2))
        need(0<=rad[0]<=rad[1] and L[0]>=1,'variance')
        # Independently check actual first and second moment intervals.
        actual_d=tuple((n-2+eb[k]+em[k])/n for k in range(2))
        m2=tuple((n-2+exp_bounds(2*b)[k]+exp_bounds(-2*b)[k])/n for k in range(2))
        need(L[0]<=actual_d[1] and actual_d[0]<=U[1],'mass ordering')
        need(m2[0]-actual_d[1]**2<=rad[1],'variance ordering')
        for i in range(1,33):
            v=F(i,64)
            def verdict(radius,lo):
                if (22*v)**2*radius[1]<=lo[0]**2: return True
                if (22*v)**2*radius[0]>lo[1]**2: return False
                raise ValueError('undecidable with current Taylor terms')
            a=verdict(old,(1,1))
            bpass=verdict(rad,L)
            if bpass:
                # |N-zD| = v (exp(b)-exp(-b))/n in these synthetic rows.
                need(11*v*(eb[1]-em[0])/n <= actual_d[0]/2,'actual error cross-check')
            counts[2*a+bpass]+=1
    need(counts[2]==0,'lost variance coverage')
    return dict(old_pass=counts[3],new_pass=counts[3]+counts[1],added=counts[1],
                lost=counts[2],neither=counts[0],total=sum(counts))

def nonregression():
    # Split off page one. Retain the old slope for the remaining page.
    yes=extra=total=0
    for a,b,c in product(range(5),repeat=3):
        slopes=[F(a,4),F(b,4)]
        shared=F(c,4)
        for h,k in product((F(1,64),F(1,16),F(1,8)),repeat=2):
            for t in (F(1,2),F(29,64)):
                r=F(1,1024)+k*abs(slopes[1]-shared)
                first=scalar(t,F(1,2),[h+k],[shared],r+h*abs(slopes[0]-shared),F(1,512))
                second=scalar(t,F(1,2),[h,k],[slopes[0],shared],r,F(1,512))
                need(not first or second,'singleton containment')
                yes+=first
                extra+=second and not first
                total+=1
    return dict(total=total,old_pass=yes,new_pass=yes+extra,added=extra,lost=0)

def arithmetic():
    # Uniform sufficient family. exp(log(2))=2. Here rho=1/8, omega<=3/4.
    A=11*(F(1,256)+F(1,32)*F(3,4)+F(1,8)*F(1,8))
    B=(1-2*F(1,64))*F(1,2)
    need(A==F(121,256) and B==F(124,256) and A<B,'uniform sufficient condition')
    Q=2**112
    A=(99+100)*Q**2
    L=(64*A**2+(99*Q**2)**2).bit_length()
    T=(2**34*64*Q**2).bit_length()
    need((L,T)==(470,265),'width')
    q=1<<52
    integers=(q,q-1)
    J=2*norm2(integers)-sum(integers)**2
    need(J==1 and F(J,(2*q)**2)==F(1,2**106),'exact scatter')
    a,b=1.,1.-2.**-52
    naive=(a*a+b*b)/2-((a+b)/2)**2
    need(naive==0,'cancellation control')
    need(scaled(F(11,16),[F(11,16)],[1],F(1,16)),'equality')
    need(not scaled(F(11,16),[F(11,16)],[1],F(1,16)+F(1,Q*Q)),'one tick')
    need(not scaled(1,[0],[1],0),'negative sign')
    need(not scaled(1,[0],[0],F(1,Q*Q)) and scaled(1,[0],[0],0),'zero')
    need(not scaled(1,[-1]*64,[1]*64,1),'width extreme')
    need(scaled(1,[1],[F(29,32)],0) and 11*F(3,32)>F(29,32),'strict pretest')
    for X,Y,W in product(range(33),range(33),range(97)):
        H=W-X-Y
        need(check_xyw(X,Y,W)==(H>=0 and H**2>=4*X*Y),'integer predicate')
    return dict(scatter_bits=T,squared_terms_bits=L,unsigned_product_bits=2*L,
                division_operand_bits=L+1,integer_checks=33*33*97,
                exact_variance='2^-106',binary64_naive=naive)

if __name__=='__main__':
    print(json.dumps(dict(arithmetic=arithmetic(),group_example=strict_groups(),
        moment_grid=variance_grid(),singleton_refinement=nonregression()),indent=2,sort_keys=True))
