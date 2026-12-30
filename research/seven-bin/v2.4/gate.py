"""Lantern 2.4. All arithmetic here is integral. Scores have units of 1/256."""
import math,json,itertools,hashlib
from pathlib import Path
from functools import lru_cache
from collections import Counter
ROOT=Path(__file__).resolve().parent
S=1<<133;K=99*S;H=1<<40;LANE=128;MASK=(1<<128)-1;Q=H
def need(x,msg):
    if not x:raise ArithmeticError(msg)
def ceil(x,y):return -(-x//y)
def norm2(v):return sum(x*x for x in v)
def up(n):return math.isqrt(n-1)+1 if n else 0
def dot(x,y):return sum(a*b for a,b in zip(x,y,strict=True))
def norm(v):return up(norm2(v))
def pack(V):
    s=0
    for v in reversed(V):s=(s<<LANE)+v
    return s
def unpack(x,n=65):
    v=[]
    for j in range(n):
        t=x&MASK
        if t>=1<<127:t-=1<<128
        v.append(t);x=(x-t)>>LANE
    need(x==0,'packing')
    return v
def cast(a,d):
    need(abs(a)<=d and d>0,'cast domain')
    if not a:return 0
    if a<0:return -cast(-a,d)
    t=d.bit_length()-a.bit_length();t+=int(a<<t<d)
    shift=min(133,t+7)
    w,r=divmod(a<<shift,d)
    return (w+int(2*r>d or (2*r==d and w%2)))<<(133-shift)
def encode(Z):
    def word(x):
        a=abs(x)
        if a<128:return a+32768*(x<0)
        b=a.bit_length()-8
        need(b<=253 and not a%2**b,'BF16')
        return (a>>b)+128*b+32768*(x<0)
    return ''.join(f'{word(x):04x}' for x in Z)
@lru_cache(None)
def expunit(x):
    need(type(x)==int and abs(x)<=512,'range')
    # Taylor remainder < 1/H. t is in units of 1/256.
    p=b=y=1
    for j in range(1,31):
        y*=x;b*=256*j;p=p*256*j+y
    return (H*p)//b
need(H*2**31*32<math.factorial(31)*30,'Taylor')
AMIN=min(expunit(i*8) for i in range(-64,65))
need(AMIN>H//8 and max(expunit(i*8) for i in range(-64,65))<8*H,'tilt')
CO=json.loads((ROOT/'coeff.json').read_text())
@lru_cache(None)
def approx(d,g,k):
    co=CO[f'{d},{g},{k}']
    need(len(co)==d+1 and all(type(t)==int for t in co),'coeff')
    def err(x):
        y=sum(t*x**j for j,t in enumerate(co))
        need(0<y<4*Q,'q range')
        return abs(expunit(g*x)-y)+2+ceil(6*Q,AMIN)
    a=max(ceil(256*err(x),256+k*x*x) for x in range(-16,17))
    return co,a,ceil(k*a,256)
def direction(u):
    need(len(u)==3 and all(type(x)==int for x in u) and sorted(map(abs,u)) in ([1,1,2],[2,2,4]),'u')
@lru_cache(None)
def monomial_count(index):
    v=math.factorial(len(index))
    for n in Counter(index).values():v//=math.factorial(n)
    return v
class Summary:
    # No keys, values, positions, or distinct-row table retained.
    def __init__(self,u,degree=4):
        direction(u);self.u=u;self.n=0;self.degree=degree
        self.bank=[{} for _ in range(5)];self.scatter=[0]*64
    def append(self,A,b,v,mult=1):
        need(len(A)==3 and len(b)==61 and len(v)==64 and type(mult)==int and mult>=1 and self.n+mult<=2**20 and all(type(x)==int for x in (*A,*b,*v)) and max(map(abs,A))<=8 and sum(map(abs,b))<=4 and max(map(abs,v))<=16,'input')
        self.n+=mult
        w=mult*expunit(8*dot(A,self.u))
        vec=pack(v)*w
        for i,x in enumerate(v):self.scatter[i]+=vec*x
        total=(vec<<128)+w
        axes=[i for i,t in enumerate(b) if t]
        for h,bucket in enumerate(self.bank):
            if h>self.degree and h not in (2,4):continue
            tgt=total if h<=self.degree else w
            for p in itertools.combinations_with_replacement(axes,h):
                t=math.prod(b[i] for i in p)*monomial_count(p)
                bucket[p]=bucket.get(p,0)+t*tgt
    def seal(self):
        self.m,*self.U=unpack(self.bank[0][()])
        self.G=[[self.m*t-x*y for t,y in zip(unpack(row,64),self.U)] for x,row in zip(self.U,self.scatter)]
        self.cap=min(sum(r[i] for i,r in enumerate(self.G)),max(sum(map(abs,r)) for r in self.G))
        need(self.cap>=0 and self.m>0,'scatter')
        return self
    def project(self,r):
        need(len(r)==61 and all(type(x)==int and abs(x)<=4 for x in r),'residual query')
        return [unpack(sum(v*math.prod(r[i] for i in p) for p,v in b.items()),65 if h<=self.degree else 1) for h,b in enumerate(self.bank)]
    def check(self,D,N,rho,Z):
        m=self.m
        need(D>0 and rho>=0,'mass')
        b=norm([m*(K*t-1600*D*z) for t,z in zip(N,Z)])
        h=norm([K*t-1600*m*z for t,z in zip(self.U,Z)])+up((160*m)**2*norm2(Z))
        charge=up(m*rho*(h*h+K*K*self.cap))
        return math.isqrt((160*m*D)**2*norm2(Z))-b-charge
    def test(self,X,d,g,k,old):
        need(1<=d<=self.degree and g in (0,1,2,4,8,16),'domain')
        co,c0,c2=approx(d,g,k)
        rho=c0*c0*self.m+2*c0*c2*X[2][0]+c2*c2*X[4][0]
        D,*N=(dot(co,col) for col in zip(*X[:d+1]))
        Z=[cast(v,16*D) for v in N]
        slack=self.check(D,N,rho,Z)
        before=self.check(D,N,rho,old)
        return dict(degree=d,coeff_id=[d,g,k],direction=self.u,cap=self.cap,c0=c0,c2=c2,new=encode(Z),accept=(slack>=0 and D*D>self.m*rho),slack=slack,old_pass=(before>=0 and D*D>self.m*rho),old_slack=before,m=self.m,rho=rho,D=D)
