"""Compile the finite ROM without any input traces. Run one branch, one triplet.
No floating-point approximations. The compiler uses exact rational polynomials.
"""
from functools import lru_cache
from fractions import Fraction as F
from math import factorial,gcd
import hashlib
Q=1<<160
A=1<<149
R=1<<64
NAMES=('plain','single','direct','indexed')
BUDGETS=(8,12,16,22)
def need(x,msg):
    if not x:raise ArithmeticError(msg)
def up(n,d):return -(-n//d)
def rn(n,d):
    a,b=divmod(n,d)
    return a+int(2*b>d or 2*b==d and a%2)
def mant(x):
    need(abs(x)<1<<191,'192-bit lane')
    return x
def prod(a,b):
    v=a*b
    need(abs(v)<1<<383,'384-bit product')
    return v
def log_pin(p,q):
    if p==q:return 0
    v=F(p-q,p+q)
    u=2*sum(v**(2*k+1)/(2*k+1) for k in range(106))
    h=u+2*v**213/(213*(1-v*v))
    lo=int(Q*u)
    need(0<lo<Q and Q*h<lo+1,'log pin')
    return lo
@lru_cache(None)
def table(name):
    if name in ('single','plain'):return (),(),b''
    d,size=(8,256) if name=='direct' else (16,1024)
    rows=sorted((log_pin(p,q),p,q) for q in range(1,d+1) for p in range(q,3*q)
                if p*1000<2718*q and gcd(p,q)==1)
    addr=[min(range(len(rows)),key=lambda i:abs(2*size*rows[i][0]-(2*j+1)*Q)) for j in range(size)]
    need(len(set(addr))==len(rows)<256,'anchor reachability')
    def entry(r):
        l,p,q=r
        return l.to_bytes(20,'big')+bytes([p,q,0,0])
    raw=(b''.join(entry(rows[i]) for i in addr) if d==8 else bytes(addr)+b''.join(map(entry,rows)))
    return tuple(rows),tuple(addr),raw

# Interpolate degree 48 Taylor polynomial for phi at n Chebyshev roots.
# The monic scaling is not needed for division. Everything is rational.
@lru_cache(None)
def coefficients(n,m,j):
    # R(x)=T_n(2*m*x-(2*j+1)) at bin [j/m,(j+1)/m].
    r,s=[1],[-2*j-1,2*m]
    for _ in range(2,n+1):
        t=[0]*(len(s)+1)
        for i,a in enumerate(s):t[i]-=(4*j+2)*a;t[i+1]+=4*m*a
        for i,a in enumerate(r):t[i]-=a
        r,s=s,t
    need(len(s)==n+1 and 2*s[-1]==(4*m)**n,'leading')
    # Scale Taylor polynomial by 49!, divide out the leading power of two at every step.
    h=factorial(49)
    v=[h//factorial(i+1) for i in range(49)]
    while len(v)>n:
        g=v.pop()
        pos=len(v)-n
        v=[z*s[-1] for z in v]
        h*=s[-1]
        for t in range(n):v[pos+t]-=g*s[t]
    c=tuple(rn(x*Q,h) for x in v)
    need(max(map(abs,c))<=2*Q,'coefficient')
    return c
def const(x):return x.to_bytes(24,'big',signed=True)
def schedules(total,room,plain):
    for k in range(1,min(11,total-2)+1):
        n=total-k
        for b in range(10):
            if b and plain:break
            if n*24*(1<<b)>room:break
            C=up(4*Q,factorial(n+1)<<(n*(k+b+2)))
            radius=3*(C+3)+(3<<k)
            if radius<Q//1024:yield (radius,n*(1<<b),k,b,n,C)
class Program:
    def __init__(self,B,name):
        need(B in BUDGETS and name in NAMES,'policy')
        self.B=B;self.name=name
        self.lookup={'single':0,'plain':0,'direct':1,'indexed':2}[name]
        self.m= (7-self.lookup if self.lookup else 0)
        self.rows,self.addr,d=table(name)
        self.local=tuple(rn(R,factorial(i+1)) for i in range(self.m))
        room=8192-128-len(d)-24*self.m
        self.radius,_,self.k,self.b,self.n,self.C=min(schedules(B-self.lookup,room,name=='plain'))
        self.poly=tuple(coefficients(self.n,1<<(self.k+self.b),j) for j in range(1<<self.b))
        hdr=bytes([self.lookup,B,self.k,self.b,self.n,self.m])+const(self.C)
        self.rom=hdr.ljust(128,b'\0')+d+b''.join(map(const,self.local))+b''.join(
            const(x) for c in self.poly for x in c)
        need(len(self.rom)<=8192 and (not self.m or self.m+1+self.lookup<=B),'cap')
    def info(self):
        return dict(arm=self.name,budget=self.B,slots_lookup=self.lookup,anchors=len(self.rows),
           bytes=len(self.rom),rom_sha256=hashlib.sha256(self.rom).hexdigest(),
           phi_terms=self.n,squares=self.k,segments=1<<self.b,local_terms=self.m,
           single_radius=self.radius,certified_fraction_bits=160-(self.radius-1).bit_length())
    def bracket(self,T):
        need(type(T) is int and abs(T)<=A,'query')
        t=abs(T)<<11
        if not t:return (Q,Q,Q),'origin',0
        if self.lookup:
            m=min(len(self.addr)-1,t*len(self.addr)//Q)
            log,p,q=self.rows[self.addr[m]]
            x=t-log
            if abs(x)<=Q>>(10 if self.lookup==1 else 13):
                c=self.local[-1]
                for a in reversed(self.local[:-1]):c=mant(a+rn(prod(x,c),Q))
                # c is Q64, displacement is still Q160.
                h=mant(Q+rn(prod(x,c),R))
                y=mant(rn(prod(h,p),q))
                r=mant(10+up(12*abs(x),R))
                return clip(y,r),'%s/%s'%(p,q),self.lookup+self.m+1
        k=self.k
        x=t>>k
        need(x<<k==t,'scale')
        co=self.poly[min(len(self.poly)-1,t*len(self.poly)//Q)]
        c=co[-1]
        for a in reversed(co[:-1]):c=mant(a+rn(prod(x,c),Q))
        y=mant(Q+rn(prod(x,c),Q))
        for i in range(k):y=mant(rn(prod(y,y),Q))
        r=mant(up(prod(3*(self.C+3),t),Q)+(3<<k))
        need(r<=self.radius,'radius')
        return clip(y,r),'single',self.lookup+self.n+k

def clip(y,r):
    need(Q-r<=y<=3*Q+r and 0<=r<Q//1024,'clip')
    return max(Q,y-r),max(Q,min(3*Q,y)),min(3*Q,y+r)
if __name__=='__main__':
    import json
    print(json.dumps([Program(b,x).info() for b in BUDGETS for x in NAMES],indent=2,sort_keys=True))
