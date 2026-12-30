"""Lantern v2.5 cancellation branch. Python integers emulate specified finite lanes.
Input values use finite BF16 words with |v|<=1. Signed zeros canonicalize to zero.
"""
from math import comb, factorial
A=1<<149
V=1<<133
K=6

def check(ok,reason):
    if not ok: raise ValueError(reason)

def ceil(a,b): return -((-a)//b)
def near(n,d):
    q,r=divmod(n,d)
    return q+int(r*2>d or (r*2==d and q%2))

def decode(w):
    check(type(w)==int and 0<=w<=65535 and (w&32767)<=0x3f80,'invalid BF16')
    x=w&32767
    e=x>>7
    mag=x if not e else ((128+x%128)<<(e-1))
    return -mag if w>=32768 else mag

def word(x,d):
    # x/d in units of one minimum subnormal
    check(abs(x)<=V*d and d>0,'word domain')
    a=abs(x)
    s=max(0,a.bit_length()-d.bit_length()-7)
    if s and a<(d<<(s+7)): s-=1
    r=near(a,d<<s)
    if r==256:r=128;s+=1
    return (32768 if x<0 and r else 0)+128*s+r

def row(r):
    j,b,v,n=r
    check(type(j)==type(b)==type(n)==int and -144<=j<=0 and 0<=b<=6 and 1<=n<=65536 and len(v)==64,'row')
    return j,b,tuple(map(decode,v)),n

class Groups:
    def __init__(self):
        self.count=0;self.bank=[[0]*65 for _ in range(7)];self.bad=False
    def append(self,r):
        try:
            j,b,v,n=row(r)
            check(not self.bad and self.count+n<=65536,'count')
            a=n<<(j+144)
            for c,x in enumerate((1,*v)): self.bank[b][c]+=a*x
            self.count+=n
        except (ValueError,TypeError):
            self.bad=True
            raise
    def get(self):
        check(not self.bad and self.count,'invalid state')
        return self.bank

class Blocks:
    """Single-row parser. Fixed r, prototype V. All completed blocks have the same ratio."""
    def __init__(self,r,v):
        check(type(r)==int and 1<=r<=6 and len(v)==64 and all(1<<131<=abs(decode(a))<=V or decode(a)==0 for a in v),'prototype')
        self.r=r;self.v=tuple(v);self.count=[0]*7;self.j=None;self.bad=False;self.seen=False
    def append(self,rec):
        try:
            j,b,v,n=row(rec)
            check(not self.bad and n==1 and b<=self.r and (self.j==None or self.j==j),'group')
            sign=(-1)**(self.r-b)
            check(all(z==sign*decode(a) for z,a in zip(v,self.v)) and self.count[b]<comb(self.r,b),'pattern')
            self.j=j;self.count[b]+=1
            if sum(self.count)==1<<self.r:
                self.count=[0]*7;self.j=None;self.seen=True
        except (ValueError,TypeError):
            self.bad=True
            raise
    def get(self):
        check(not self.bad and self.seen and self.j==None,'incomplete or invalid')
        return [[comb(self.r,b)*x for x in (1,*(int((-1)**(self.r-b))*decode(w) for w in self.v))] if b<=self.r else [0]*65 for b in range(7)]

def factor(t,p):
    # residual exp(t)-1 = t*phi(t), t=|T|/A
    check(type(t)==int and 0<=t<=A and p in (7,192),'query')
    Q=1<<p
    n=6 if p==7 else 48
    check(16*Q<factorial(n+2),'tail') # <= 2/(n+2)! < 1/(8Q)
    c=Q
    for j in range(n,0,-1):c=Q+near(t*c,A*(j+1))
    h=A*Q
    return (h+t*max(Q,c-1),h+t*c,h+t*(c+1),h)

def combine(bank,co):
    return tuple(sum(x*k for x,k in zip(v,co)) for v in zip(*bank))

def certify(bank,T,x,p):
    check(type(T)==int and abs(T)<=A,'query')
    if T<0:bank=bank[::-1]
    l,c,h,q=x
    check(q<=l<=c<=h<=3*q,'exp')
    d,*n=combine(bank,[c**b*q**(6-b) for b in range(7)])
    w=tuple(word(x,d) for x in n)
    z=tuple(map(decode,w))
    margins=[]
    for k in range(7):
        # Coefficients of (l+h w)^b q^(6-b) (1+w)^(6-b).
        co=[sum(comb(b,i)*comb(6-b,k-i)*l**(b-i)*h**i for i in range(max(0,k+b-6),min(k,b)+1))*q**(6-b) for b in range(7)]
        D,*N=combine(bank,co)
        check(D>0,'denominator')
        rhs=sum(y*y for y in N)
        lhs=100*sum((a*D-y)**2 for a,y in zip(z,N))
        check(max(lhs,rhs).bit_length()<=(4800 if p==192 else 2560),'width')
        margins.append(rhs-lhs)
    return w,min(margins)>=0

def route(bank,T,p):
    return certify(bank,T,factor(abs(T),p),p)

LOG2=494646357079911655827977834886132105266863720
def shifted(bank,T):
    check(type(T)==int and abs(T)<=A,'query')
    Q=128;H=A*Q
    t=abs(T)-LOG2
    check(-A<t and 3*t<A,'shift')
    c=Q
    for j in range(6,0,-1):c=Q+near(t*c,A*(j+1))
    x=2*(H+t*c)
    lo=max(H,x-2*abs(t)-4*Q)
    hi=min(3*H,x+2*abs(t))
    return certify(bank,T,(lo,max(lo,min(x,hi)),hi,H),7)
