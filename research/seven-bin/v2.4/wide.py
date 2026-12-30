"""Continuous query certificate. 64D synthetic keys and signed BF16 values.
All persistent moment lanes decode exactly, all other operations use Python integers."""
import sys,json,random,math,hashlib,itertools
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import need,up,dot,cast,encode,norm2
W=192
Q=1<<133
MASK=(1<<W)-1
CO=(4411046283,4784073805,2015848280)
def pack(v):
    x=0
    for t in reversed(v):x=(x<<W)+t
    return x
def unpack(v,n):
    r=[]
    for i in range(n):
        x=v&MASK
        if x>=1<<(W-1):x-=1<<W
        r.append(x);v=(v-x)>>W
    need(v==0,'decode');return r
def band(r):
    l,h=0,1<<12
    for j in range(8):
        if h*h>=r:break
        h*=2
    return h
def power(A,p):
    B=A
    for _ in range(p):
        B=[[sum(i*j for i,j in zip(r,s)) for s in B] for r in B]
    v=max(sum(map(abs,row)) for row in B)
    for _ in range(p):v=up(v)
    return v
def rank(X):
    # Modular elimination. Full rank modulo 65537 proves full rank over Q.
    piv={}
    for x in X:
        x=list(x)
        for j,a in enumerate(x):
            a%=65537
            if not a:continue
            if j in piv:
                for h in range(j,64):x[h]=(x[h]-a*piv[j][h])%65537
            else:
                w=pow(a,-1,65537)
                piv[j]=[(w*b)%65537 for b in x];break
    return len(piv)
def rows(n=65536):
    r=random.Random(2412036)
    for i in range(n):
        a=r.randint(-60,60);b=[0]*63
        for j in r.sample(range(63),4):b[j]=r.choice((-1,1))
        v=tuple((1 if j%2 else -1)*(8+r.randint(-8,8)) for j in range(64))
        if i%257==1:v=tuple(-x for x in last)
        last=v
        yield (a,*b),v
def qs():
    r=random.Random(2421033)
    yield (0,)*64
    yield (0,)+(16,)*63
    yield (0,)+(-16,)*63
    for _ in range(5):yield (0,)+tuple(r.randint(-16,16) for j in range(63))
    for j in (-1,1):
        for _ in range(2):yield (j,)+tuple(r.randint(-1,1) for i in range(63))
class Quadratic:
    def __init__(self):
        self.m=0;self.B=[0]*2145;self.T=[0]*64;self.n=0
    def append(self,k,v):
        need(self.n<65536 and len(k)==len(v)==64 and all(type(t)==int for t in k+v) and abs(k[0])<=60 and sum(map(abs,k[1:]))<=4 and max(map(abs,v))<=16,'domain')
        self.n+=1
        z=pack(v)<<(k[0]+60)
        w=(z<<W)+(1<<(k[0]+60))
        self.B[0]+=w
        nz=[(i,t) for i,t in enumerate(k) if t]
        for i,x in nz:
            self.B[i+1]+=w*x
            for j,y in nz:
                if j>i:break
                self.B[65+i*(i+1)//2+j]+=w*(x*y)
        for i,t in enumerate(v):self.T[i]+=z*t
    def seal(self):
        m,*U=unpack(self.B[0],65)
        G=[[m*x-u*t for x,t in zip(unpack(row,64),U)] for row,u in zip(self.T,U)]
        caps=[sum(r[i] for i,r in enumerate(G)),power(G,0),power(G,1),power(G,2)]
        cap=min(caps)
        center=norm2(U)
        slack=25*center-144*cap
        valid=(m>0 and slack>=0 and (center<<200)>=(16*m)**2)
        return dict(n=self.n,caps=caps,m=m,center_sq_units=center,margin=slack,uniform=valid,
            ratio_floor_1e6=(math.isqrt(center*10**12//cap) if cap else None),
            state_sha256=hashlib.sha256(b''.join(x.to_bytes(65*W//8,'big',signed=True) for x in self.B)).hexdigest())
    def ask(self,q):
        need(len(q)==64 and all(type(x)==int for x in q) and 60*abs(q[0])+4*max(map(abs,q[1:]))<=64,'query region')
        F=self.B
        # Decode each moment before multiplication would also work. Here the final count and lane range suffice.
        t=F[0]*(CO[0]*4096)
        t+=dot(q,F[1:65])*(CO[1]*64)
        t+=CO[2]*sum(F[65+i*(i+1)//2+j]*(x*q[j]*(1 if i==j else 2)) for i,x in enumerate(q) for j in range(i+1))
        D,*N=unpack(t,65)
        need(D>0,'denominator')
        return tuple(cast(x,16*D) for x in N)
def controls():
    need(F(11,4)**2*81<624 and ((F(11,4)-F(4,11))/2)<F(6,5),'analytic constants')
    need(F(1,256)+F(257,256)*F(5,54)+F(1,2**30)<F(1,10),'rounding')
    a=Quadratic()
    for i in (-1,1):a.append((0,)*64,(i,)+(0,)*63)
    need(not a.seal()['uniform'],'missing center')
    try:a.ask((2,)+(0,)*63)
    except ArithmeticError:pass
    else:raise ArithmeticError('range')
def run(v,dest):
    sys.path.insert(0,str(v.resolve()))
    import poly_proof as pp
    need(pp.DATA[0][1]==CO and pp.prove(*pp.DATA[0])['delta_units_1e8']<4000000,'uniform polynomial bound')
    need(pp.exp_bounds(F(1))[1]<F(11,4),'exponential')
    controls()
    a=Quadratic();held=[];pre=[];anti=None;sha=hashlib.sha256();lo=60;hi=-60
    for i,(k,v) in enumerate(rows(),1):
        if i<=256:held.append(k)
        if i==1:first=v
        if i==2:anti=dot(v,first)
        lo=min(lo,k[0]);hi=max(hi,k[0])
        sha.update(bytes(x+64 for x in k+v));a.append(k,v)
        if i in (1024,4096,16384,32768,65536):
            obj=a.seal()
            obj['words']=[encode(a.ask(q)) for q in qs()]
            pre.append(obj)
            print(i,obj['uniform'],obj['ratio_floor_1e6'],flush=True)
    full=rank(held)
    need(full==64 and anti<0 and hi-lo==120,'data')
    ans=dict(prefixes=pre,key_rank=full,dot_first_pair_over_256=anti,core_width_ln2=hi-lo,queries=list(qs()),
         count_moments=2145,signed_lane_bits=W,stream_sha256=sha.hexdigest(),summary_bytes=2145*65*24,
         scatter_scratch_bytes=64*64*24,dense_bf16_bytes=65536*128*2)
    with dest.open('x') as f:json.dump(ans,f,indent=1,sort_keys=True);f.write('\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
