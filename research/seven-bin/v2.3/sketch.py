"""Lantern v2.3 candidate and scalar sketch, Python 3.12. No label or dense reference access."""
import sys,math,hashlib,json
from pathlib import Path
from itertools import combinations
from functools import lru_cache
from fractions import Fraction
import zipfile
ROOT=Path(__file__).resolve().parent
PARENT='41502b9258dbbf490832f2218cce6c3e2f3b286b08c5fc404fd68269c107435d'
def need(x,m):
    if not x:raise ArithmeticError(m)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(path):
    need((path/'SHA256SUMS').is_file(),'v22 directory required')
    with zipfile.ZipFile(ROOT/'Lantern_v2_2_Portable.zip') as z:
        need(digest(ROOT/'Lantern_v2_2_Portable.zip')==PARENT,'parent')
        for name in z.namelist():
            if name.endswith('.py') or name=='poly.json':
                need(z.read(name)==(path/name).read_bytes(),'code mismatch')
    sys.path.insert(0,str(path.resolve()))
    global fx,cp,j,le,Covariance,hexword
    import fixtures as fx, challenge as cp, lift as j, lantern as le
    from explore import Covariance
    from replay import bfhex
    hexword=bfhex
S=1<<133
C=1<<85
DEG=30
M=512
def up(n,d):return -(-n//d)
def root(t):
    a=math.isqrt(t)
    return a+int(a*a!=t)
# |exp(x)-T30(x)| <= 3^31/31! * (1-3/32)^(-1) for |x|<=3.
E=1+up(C*3**31*32,math.factorial(31)*29)
@lru_cache(None)
def poly(s):
    need(type(s)==int and abs(s)<=768,'score outside domain')
    a=d=powr=1
    for i in range(1,DEG+1):
        powr*=s;d*=256*i;a=a*(256*i)+powr
    return C*a//d
def moments(x):
    v=[]
    for _ in range(65):
        r=(x+le.BASE//2)%le.BASE-le.BASE//2
        x=(x-r)>>le.LANE;v.append(r)
    need(x==0,'packed width')
    return tuple(v)
def addr(a,b,slots):
    out={i:w for i,t in enumerate(le.indices(6)) if (w:=le.mon(a,t))}
    for jx,y in j.nonzeros(b)[1]:
        for i,t in enumerate(le.indices(4)):
            w=y*le.mon(a,t)
            if w:out[84+i*183+jx]=w
    for i,k in combinations([i for i,x in enumerate(b) if x],2):
        if (i,k) in slots:out[BASE+slots[i,k]]=b[i]*b[k]
    return out
BASE=84+35*183
def scales():
    return [8**sum(t) for t in le.indices(6)]+[8**sum(t)*(4 if j<61 else 8) for t in le.indices(4) for j in range(183)]+[4]*64
class Bank:
    def __init__(self):
        self.Z=[0]*BASE
        self.slots={}
        self.hist={}
        self.cov=Covariance()
    def append(self,a,b,v,mult):
        need(len(a)==3 and max(map(abs,a))<=8 and len(b)==61 and sum(map(abs,b))<=4 and type(mult)==int and mult>=1,'key')
        need(all(type(w)==int for w in (*a,*b,*v)),'stored integers')
        need(self.cov.n+mult<=2**20 and ((a,b) in self.hist or len(self.hist)<M),'dictionary cap')
        self.hist[a,b]=self.hist.get((a,b),0)+mult
        # A pair cannot have contributed before its first occurrence.
        for p in combinations([i for i,x in enumerate(b) if x],2):
            if p not in self.slots and len(self.slots)<64:
                self.slots[p]=len(self.slots);self.Z.append(0)
        vpack=(le.pack(v)-(le.n2(v)<<(65*le.LANE)))*mult
        for i,t in addr(a,b,self.slots).items(): self.Z[i]+=vpack*t
        for _ in range(mult):self.cov.append(v)
    def project(self,T,u,r):
        need(T in (1,2) and sum(map(abs,u))<=4*T and max(map(abs,r))<=4,'query domain')
        c=le.kernel(u,6,T)[0];d=le.kernel(u,4,T)[0]
        raw=le.dot(c,self.Z[:84])
        drift=[sum(self.Z[84+i*183+k]*w for i,w in enumerate(d))*32**2 for k in range(183)]
        av=[le.dot(a,u) for a,b in self.hist]
        bv=[le.dot(b,r) for a,b in self.hist]
        vm=[le.evalp(le.poly_data[T,6][0],a,32) for a in av]
        vl=[le.evalp(le.poly_data[T,4][0],a,32)*32**2 for a in av]
        return raw,drift,av,bv,vm,vl
    def ask(self,P,g,r):
        raw,drift,av,bv,vm,vl=P
        vector=j.axes(r,g)
        mass,*V=moments(j.UNIT*raw+le.dot(drift,vector))
        need(mass>0,'mass')
        Z=tuple(le.cast(x,16*mass) for x in V)
        q=tuple(j.UNIT*x+y*sum(c*vector[k] for k,c in j.nonzeros(b)[1])
                for x,y,(a,b) in zip(vm,vl,self.hist))
        need(le.dot(q,tuple(self.hist.values()))==mass,'mass identity')
        p=tuple(poly(8*y+g*jx) for y,jx in zip(av,bv))
        return Z,tuple(V),p,tuple(a-b for a,b in zip(p,q))
def blocks():
    for label in ('initial','plain','two_cell'):
        for f,family in enumerate(fx.FAMILIES):
            initial=label=='initial'
            rows=fx.rows(f) if initial else cp.data(f)
            bank=Bank()
            for n,(a,b,v) in enumerate(rows,1):
                bank.append(a,b,v,256 if label=='two_cell' and n<=2 else 1)
                if n not in (fx.STOPS if initial else (128,512)):continue
                block=[]
                for draw,T,g,u,r in fx.queries(f if initial else f+9,n):
                    if not g:P=bank.project(T,u,r)
                    block.append(((label,family,n,draw,T,g),bank.ask(P,g,r)))
                yield bank,block

def levels(n):
    return sorted({k for k in [0,16,32,64,96,128,192,256,320,384,448,480,504,n-1,n] if k<=n})
