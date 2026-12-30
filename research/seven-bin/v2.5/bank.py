"""Fixed-width moment specification. Python integers are the simulator.
Distinct packing lanes are interpreted as balanced signed integers."""
import sys,math,json,random,hashlib,itertools
from pathlib import Path
from fractions import Fraction as Q
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from gate import need,cast,encode,up
from wide import qs
N=65536
W=64
S=1<<W
A=1<<24
J=Q(37973,100000)**2-Q(1,32)
CASES={2412036:(1024,4096,16384,32768,65536),2512211:(1024,4096,16384),2512212:(1024,4096,16384)}
LS=(-2,-1,0,1,2)
RS=tuple(qs())+tuple((0,)+(v,)*63 for v in (-11,11))
def rows(seed,n):
    rng=random.Random(seed)
    for j in range(n):
        k=[rng.randint(-60,60)]+[0]*63
        for l in rng.sample(range(1,64),4):k[l]=rng.choice((-1,1))
        v=[(1 if i%2 else -1)*rng.randint(0,16) for i in range(64)]
        if j%257==1:v=[-x for x in last]
        last=v
        yield k,v
def pack(x):
    z=0
    for v in reversed(x):z=(z<<W)+v
    return z
def unpack(x,d):
    result=[]
    for _ in range(d):
        y=x&(S-1)
        if y>=S//2:y-=S
        result.append(y);x=(x-y)>>W
    need(x==0,'overflow');return result
def gram(m,U,T):
    return [[m*y-x*z for y,z in zip(unpack(t,64),U)] for x,t in zip(U,T)]
def square(g):
    p=[[0]*64 for _ in range(64)]
    for i,x in enumerate(g):
        for j in range(i+1):p[i][j]=p[j][i]=sum(map(int.__mul__,x,g[j]))
    return p
def caps(g,degree=4):
    def one(g):return max(sum(map(abs,r)) for r in g)
    a=[sum(x[i] for i,x in enumerate(g)),one(g)]
    if degree>=2:
        g=square(g);a.append(up(one(g)))
        if degree>=4:
            g=square(g);a.append(up(up(one(g))))
    return a
def normsq(u):return sum(x*x for x in u)
def dn(x,h=10**9):return math.isqrt((x.numerator*h*h)//x.denominator)
def lim(K,c,lost):
    # K, c are lower bounds on mean/std and norm of the mean.
    # lost is an upper bound on omitted anchor weight divided by retained.
    if K<=2 or c<Q(1,1<<99):return None
    sq=J/(K*K-32*J)
    u=Q(dn(sq)+1,10**9)
    # true omitted probability <= e^2*lost. diameter 16.
    d=121*lost/(c*(1-Q(6,5)/K))
    if d>=1:return None
    v=(u+(1+u)/256+Q(1,1<<30)+d)/(1-d)
    return math.ceil(v*10**9)
def audit(m,U,T,lost):
    need(m>0,'empty anchor')
    G=gram(m,U,T);b=caps(G);L=min(b)
    c=normsq(U)
    K=dn(Q(c,L),10**6) if L else 100000000
    cf=dn(Q(c,(16*m)**2),10**6)
    upper=lim(Q(K,10**6),Q(cf,10**6),Q(lost,A*m))
    return dict(K_micro=K,mean_micro=cf,tail_q24=lost,mass=m,caps=b,upper_ppb=upper,
        status='PASS' if upper is not None and upper<=100000000 else 'HOLD')
def check(k,v):
    need(len(k)==len(v)==64 and all(type(x)==int for x in k+v) and abs(k[0])<=60 and
      sum(map(abs,k[1:]))==4 and max(map(abs,k[1:]))==1 and max(map(abs,v))<=16,'domain')
def query(B,R):
    need(len(R)==64 and all(type(x)==int for x in R) and 60*abs(R[0])+4*max(map(abs,R[1:]))<=64,'range')
    D,*N=unpack(B[0],65)
    D*=50000*64;N=[x*50000*64 for x in N]
    for t,row in zip(R,B[1:]):
        if not t:continue
        a,*b=unpack(row,65)
        D+=38309*t*a
        N=[v+38309*t*x for v,x in zip(N,b)]
    need(D>0 and max(map(abs,N))<=16*D,'denominator')
    return encode([cast(x,16*D) for x in N])
class Bank:
    def __init__(self,L,F=24):
        need(type(L)==int and -8<=L<=8 and type(F)==int and 0<=F<=32,'bank')
        self.L=L;self.F=F;self.n=0;self.lost=self.dropped=self.mass=0
        self.B=[0]*65;self.T=[0]*64
    def update(self,k,v,z):
        need(self.n<N,'horizon')
        p=60+2*abs(self.L)-k[0]-self.L*(sum(k[1:])//2)
        self.n+=1
        if p>self.F:
            self.dropped+=1;self.lost+=1<<max(0,self.F+24-p)
            return
        w=1<<(self.F-p)
        self.mass+=w
        hv=z*w;x=(hv<<W)+w
        self.B[0]+=x
        for i,b in enumerate(k):
            if b:self.B[i+1]+=b*x
        for i,b in enumerate(v):self.T[i]+=hv*b
    def seal(self):
        m,*U=unpack(self.B[0],65)
        need(m==self.mass,'mass')
        out=audit(m,U,self.T,self.lost)
        wire=b''.join(x.to_bytes(65*8,'little',signed=True) for x in self.B)
        out.update(dropped=self.dropped,sha256=hashlib.sha256(wire).hexdigest())
        return out
def run(out):
    out.mkdir(exist_ok=False)
    results=[]
    with (out/'requests.jsonl').open('x') as g:
        for seed,ns in CASES.items():
            banks=[Bank(l) for l in LS]
            sha=hashlib.sha256()
            for n,(k,v) in enumerate(rows(seed,max(ns)),1):
                check(k,v)
                sha.update(bytes(x+64 for x in k+v))
                z=pack(v)
                for b in banks:b.update(k,v,z)
                if n not in ns:continue
                for b in banks:
                    d=b.seal()
                    info=dict(seed=seed,n=n,L=b.L,F=b.F)
                    results.append(dict(**info,stream=sha.hexdigest(),**d))
                    for R in RS:
                        rec=dict(**info,R=R,z=query(b.B,R),status=d['status'])
                        g.write(json.dumps(rec,separators=(',',':'))+'\n')
                    print(seed,n,b.L,d['K_micro'],d['upper_ppb'],d['status'],flush=True)
    with (out/'seals.json').open('x') as g:json.dump(results,g,indent=1,sort_keys=True);g.write('\n')
if __name__=='__main__':run(Path(sys.argv[1]))
