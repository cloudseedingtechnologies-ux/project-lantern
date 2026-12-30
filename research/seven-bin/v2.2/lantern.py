"""Projected symmetric moment hierarchy. Exact Python integer and rational arithmetic.
Tests use 3 projected key coordinates and a 61-coordinate residual. Run via replay.py.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import factorial, isqrt
import json
from pathlib import Path

def require(x,msg):
    if not x: raise ArithmeticError(msg)
def dot(a,b):
    require(len(a)==len(b),'dimensions')
    return sum(x*y for x,y in zip(a,b))
def n2(a):return sum(v*v for v in a)

# Packing is a linear evaluation at 2^128. All intermediate arithmetic is unbounded.
# No lane is decoded until the coefficient bounds guarantee unique decoding.
LANE=128
BASE=1<<LANE
MASK=BASE-1
def pack(v):
    require(len(v)==64 and max(map(abs,v))<=16,'value')
    z=n2(v)
    for w in reversed(v):z=(z<<LANE)+w
    return (z<<LANE)+1

def unpack(z):
    a=[]
    for _ in range(66):
        j=z&MASK
        if j>=BASE//2:j-=BASE
        a.append(j);z=(z-j)>>LANE
    require(z==0 and a[0]>0 and a[-1]>=0,'packing or denominator')
    return a

LIMIT=10**24
@lru_cache(None)
def exp_bound(r):
    r=F(r)
    require(abs(r)<=4,'exp range')
    if r<0:
        l,u=exp_bound(-r)
        return F(LIMIT*LIMIT//(u*LIMIT),LIMIT),F(-((-LIMIT*LIMIT)//(l*LIMIT)),LIMIT)
    t=p=F(1)
    for i in range(1,48):
        t=t*r/i;p+=t
    h=p+t*r/48/(1-r/49)
    return F(p*LIMIT//1,LIMIT),F(-((-h*LIMIT)//1),LIMIT)

poly_data={(r['radius'],r['degree']):(tuple(r['coefficients_Q32']),F(r['delta_units_1e8'],10**8))
           for r in json.loads(Path(__file__).with_name('poly.json').read_text())['polynomials']}

@lru_cache(None)
def indices(m):
    return tuple((a,b,c) for a,b,c in product(range(m+1),repeat=3) if a+b+c<=m)

def mon(t,p):return t[0]**p[0]*t[1]**p[1]*t[2]**p[2]
@lru_cache(None)
def kernel(u,m,T):
    a,e=poly_data[T,m]
    coeff=[]
    for p in indices(m):
        j=sum(p)
        mult=factorial(j)//(factorial(p[0])*factorial(p[1])*factorial(p[2]))
        coeff.append(a[j]*mult*mon(u,p)*32**(m-j))
    return tuple(coeff),1-e,1+e

def evalp(c,t,den):
    return sum(k*t**j*den**(len(c)-1-j) for j,k in enumerate(c))

def cast(a,d):
    # nearest-even in units of the BF16 subnormal; inputs are in [-1,1].
    require(d>0 and abs(a)<=d,'cast domain')
    if a<0:return -cast(-a,d)
    if a==0:return 0
    s=d.bit_length()-a.bit_length()
    if (a<<s)<d:s+=1
    j=min(133,s+7)
    q,r=divmod(a<<j,d)
    q+=(2*r>d or (2*r==d and q%2==1))
    return q<<(133-j)

S=1<<133
def decide(stats,k2):
    # stats in units (1, 1/16, 1/256). k2 is a variance multiplier squared.
    d,*v=stats;C=v.pop()
    scatter=d*C-n2(v)
    require(k2>=0 and scatter>=0 and d>0,'nonnegative scatter')
    z=tuple(cast(a,16*d) for a in v)
    X=sum((99*a*S-100*16*d*w)**2 for a,w in zip(v,z))
    W=100*(16*d)**2*n2(z)
    b=k2.denominator
    Y=99**2*S*S*scatter*k2.numerator
    H=(W-X)*b-Y
    return (H>=0 and H**2>=4*X*Y*b),z

def tile(a,b):
    require(0<a<=b,'ratio order')
    return (b-a)**2/(4*a*b)

# A residual interval [-h,h]. The slope uses w=1+h²/3 so 1/w ≈ tanh(h)/h.
@lru_cache(None)
def constants(m,T,g):
    h=F(g,16)
    w=1+h*h/3
    require(w>h and 0<=h<=1,'tilt domain')
    e=poly_data[T,m][1]
    L,U=1-e,1+e
    e0,e1=exp_bound(1-w)
    a=e0/U
    b=max(exp_bound(-h)[1]/(w-h),exp_bound(h)[1]/(w+h))/L
    u=h+w-1
    rem=(exp_bound(u)[1]-1-u)/u**2 if u else F(1,2)
    # p(t) <= U exp(T). tau cap multiplies sum (delta+w-1)^2 / Dhat.
    return (a,b,e1/L,rem*U*exp_bound(T)[1],tile(exp_bound(-h)[0]/U,exp_bound(h)[1]/L))

class Sketch:
    def __init__(self,m=4):
        require(m in range(2,7),'degree')
        self.m=m
        self.n=0
        self.core=[[0]*62 for p in indices(m)]
        # Auxiliary unweighted residual Gram and sums, packed triangular storage.
        self.gram=[[0]*(j+1) for j in range(61)]
        self.sum=[0]*61
    def append(self,a,b,v):
        require(len(a)==3 and len(b)==61 and max(map(abs,a))<=8 and sum(map(abs,b))<=4,'key')
        require(self.n<2**20,'test width contract')
        pck=pack(v)
        nz=[(j,w) for j,w in enumerate(b) if w]
        for j,w in nz:
            self.sum[j]+=w
            for k,r in nz:
                if k<=j:self.gram[j][k]+=w*r
        for p,block in zip(indices(self.m),self.core):
            w=mon(a,p)
            if not w:continue
            y=pck*w
            block[0]+=y
            for j,t in nz:block[1+j]+=y*t
        self.n+=1

    def project(self,T,u,v):
        require(self.n>0 and T in (1,2) and len(u)==3 and sum(map(abs,u))<=4*T,'projected range')
        require(len(v)==61 and max(map(abs,v))<=4,'query range')
        # Only reads maintained parameters. No loop over n.
        weights,L,U=kernel(tuple(u),self.m,T)
        contracted=[dot(weights,axis) for axis in zip(*self.core)]
        core=contracted[0]
        drift=dot(contracted[1:],v)
        lin=dot(self.sum,v)
        sq=sum(v[j]*(r[j]*v[j]+2*dot(r[:j],v[:j])) for j,r in enumerate(self.gram))
        require(sq>=0,'PSD')
        return core,drift,lin,sq

    def read(self,projection,T,g):
        require(isinstance(g,int) and 0<=g<=16,'residual gain')
        core,drift,lin,sq=projection
        # q_i=p(t_i)*(w+delta_i), w=(768+g²)/768, delta_i=g*b_i·v/256.
        packed=(768+g*g)*core+3*g*drift
        stats=unpack(packed)
        a,b,t0,B,skip=constants(self.m,T,g)
        u2=self.n*g**4+6*g**3*lin+9*g*g*sq
        require(u2>=0,'squared residual')
        tau_hi=t0*(1+B*F(u2*(2**32)*32**self.m,768*stats[0]))
        pivot=2*a*b/(a+b)
        t=min(pivot,tau_hi)
        require(t>=a,'mean cap')
        k2=(b-t)*(t-a)/(t*t)
        require(k2<=tile(a,b),'impossible refinement')
        raw=unpack(core)
        # unsafe control deliberately omits the name-bearing charge; never delivered.
        err=poly_data[T,self.m][1]
        methods={'projected':decide(raw,skip),
                 'affine':decide(stats,tile(a,b)),
                 'gram':decide(stats,k2),
                 'unsafe':decide(raw,err**2/(1-err**2))}
        return methods,packed,stats[0].bit_length(),k2<tile(a,b)
