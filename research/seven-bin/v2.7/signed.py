"""Lantern 2.7. All precision decisions use integers. No generator or scoring imports."""
from math import factorial,comb,gcd
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prior.prior.rescue import Groups,word,decode
A=1<<149
Q=1<<184
L=494646357079911655827977834886132105266863720
def need(b,why):
    if not b:raise ArithmeticError(why)
def rn(n,d):
    q,r=divmod(n,d)
    return q+int(2*r>d or 2*r==d and q%2)
def up(n,d):return -((-n)//d)
def sg(x):return (x>0)-(x<0)
def trim(v):
    v=list(v)
    while v and v[-1]==0:v.pop()
    return tuple(v)
def pin(a,b):
    if not a:return Q
    c=h=1
    for j in range(64,0,-1):
        c=b*j*h+a*c;h*=j*b
    y=rn(Q*c,h)
    need((2*y-1)*h<2*Q*c and 2*Q*(c*factorial(65)+2*h)<(2*y+1)*h*factorial(65),'table pin')
    return y
class Front:
    def __init__(self):
        self.digits=tuple(tuple(pin(2*i+int(j==5),2<<(6*j)) for i in range(64)) for j in range(1,6))
        self.co=tuple(rn(Q,factorial(i)) for i in range(6))
        entries=self.co+sum(self.digits,())
        header=bytes([27,184,11,5])+L.to_bytes(19,'big')
        self.rom=header.ljust(128,b'\0')+b''.join(y.to_bytes(24,'big',signed=True) for y in entries)
        need(len(self.rom)==7952 and max(entries)<1<<191,'ROM cap')
        # Pin floor(2^149 log 2) by the positive atanh series.
        x=2*sum(F(1,(2*k+1)*3**(2*k+1)) for k in range(70))
        need(L<A*x<A*(x+F(9,4*141*3**141))<L+1,'root index')
        d=F(1,1<<31)
        e=F(1,2)*sum(d**j for j in range(5))+F(1,2)*sum(d**j for j in range(3,6))+Q*d**6/(720*(1-d))
        need(e<F(501,1000) and F(11,4)*(e+F(5,2))+F(33,32)*F(5,2)<11,'radius')
    def trip(self,T):
        need(type(T) is int and abs(T)<=A,'query')
        if T==0:return (Q,Q,Q)
        t=abs(T)<<35
        i=min(t>>154,(1<<30)-1)
        x=t-((2*i+1)<<153)
        need(abs(x)<=1<<153,'cell')
        y=self.co[-1]
        for c in self.co[-2::-1]:
            need(abs(y*x)<1<<383,'mul')
            y=c+rn(y*x,Q)
            need(0<y<4*Q,'Horner')
        for j,d in enumerate(self.digits):
            f=d[(i>>(24-6*j))&63]
            need(0<y*f<1<<383,'mul')
            y=rn(y*f,Q)
        need(Q<=y<=3*Q,'exp')
        return (max(Q,y-11),y,min(3*Q,y+11))
def refine(T,p):
    # Lower and upper grids from directed Taylor summation at p+24 bits.
    s=1<<(p+24)
    if not T:return (s>>24,)*3
    x=abs(T)
    a=b=h=l=s
    k=0
    while b>1:
        k+=1
        a=a*x//(A*k);b=up(b*x,A*k)
        l+=a;h+=b
    h+=1
    return l>>24,rn(l+h,1<<25),up(h,1<<24)
def data(rows,T):
    g=Groups()
    for row in rows:g.append(row)
    bank=g.get()
    d,*n=zip(*(bank if T>=0 else bank[::-1]))
    return bank,d,n
def center(D,N,c,p):
    # Use exact central powers. A common scale cancels.
    w=tuple((c**k)<<(p*(6-k)) for k in range(7))
    def mul(v):return sum(a*b for a,b in zip(w,v) if b)
    d=mul(D)
    need(0<d<1<<(6*p+171),'central mass')
    memo={v:word(mul(v),d) for v in set(N)}
    return tuple(memo[v] for v in N)

def polynomial(D,N,words):
    # -99 <N,N> + 200 D <N,z> - 100 <z,z>D^2.
    g=[0]*13;v=[0]*7;u=0
    for (col,w),copies in Counter(zip(N,words)).items():
        z=decode(w);u+=copies*z*z
        for i,a in enumerate(col):
            if not a:continue
            v[i]+=copies*a*z
            for j in range(i,7):
                if col[j]:g[i+j]+=copies*(1 if i==j else 2)*a*col[j]
    f=[-99*a for a in g]
    for i,k in enumerate(v):
        h=200*k-100*u*D[i]
        for j,a in enumerate(D):f[i+j]+=h*a
    need(sum(map(abs,f))<1<<601,'integer height')
    return trim(f)
def translate(poly,r,sigma):
    a=[0]*len(poly)
    for j,f in enumerate(poly):
        if f:
            for i in range(j+1):a[i]+=f*comb(j,i)*r**(j-i)*sigma**i
    strip=0
    while strip<len(a) and not a[strip]:strip+=1
    return a[strip:],strip

def sign_test(poly,T,trip,p,mode='signed',proof=False):
    # Tuple is sign (None if unresolved), exact multiplicity removed, enclosure.
    if not poly:return 0,0,(0,0)
    if not T:return sg(sum(poly)),0,(sum(poly),)*2
    l,c,h=trip
    S=1<<p
    need(S<=l<=c<=h<=3*S,'triplet')
    r=1 if 2*c<3*S else 2
    sigma=1 if r==1 or abs(T)>L else -1
    a,m=translate(poly,r,sigma)
    need(a and (p!=184 or sum(map(abs,a))<1<<622),'shift')
    if len(a)==1:return sg(a[0]),m,(a[0],a[0])
    # Local polynomial evaluated at a coarser pivot. Signed offset keeps the direction.
    pivot=rn(c,1<<24)<<24
    t=sigma*(pivot-r*S)
    need(abs(t)<=S,'pivot')
    left=sigma*(l-pivot);right=sigma*(h-pivot)
    if left>right:left,right=right,left
    radius=max(abs(left),abs(right))
    if mode=='symmetric':left,right=-radius,radius
    def approx(v):
        y=v[-1]<<(2*p)
        for k in v[-2::-1]:
            z=y*t
            if p==184:need(abs(z)<1<<1200,'fixed product')
            y=(k<<(2*p))+rn(z,S)
        return y
    f=approx(a);b=approx([i*a[i] for i in range(1,len(a))])
    # Half a tick per recurrence at |t/S| <= 1. The whole displacement stays in [-1,1].
    second=sum(abs(a[i])*comb(i,2) for i in range(2,len(a)))
    err=6+up(6*radius,S)+second*radius*radius
    lo=f+min(b*left,b*right)//S-err
    hi=f+up(max(b*left,b*right),S)+err
    if p==184:need(max(abs(lo),abs(hi),abs(b*left),abs(b*right))<1<<1200,'final sign')
    return 1 if lo>0 else (-1 if hi<0 else None),m,(lo,hi)

def surface(D,N,T,trip,p=184,mode='signed'):
    w=center(D,N,trip[1],p)
    f=polynomial(D,N,w)
    a,m,b=sign_test(f,T,trip,p,mode)
    return w,f,a,m,b
def midpoint(D,N,T,trip,p,w):
    # The candidate is RN-even at the exact central rational. Test both neighbors independently.
    ntests=0
    for v,c in set(zip(N,w)):
        i=-(c&32767) if c>>15 else c
        z=decode(c)
        for side in (-1,1):
            j=i+side
            if abs(j)>0x3f80:continue
            y=decode(abs(j)+(32768 if j<0 else 0))
            g=trim([side*((z+y)*d-2*a) for a,d in zip(v,D)])
            s,_,_=sign_test(g,T,trip,p)
            ntests+=1
            if s is None or s<0 or s==0 and i%2:return False,ntests
    return True,ntests
