"""Shared early buffer. Streamed projection lower certificate plus analytic full-tail budget.
Every number stored is integral. Full precision exact-work checks are done separately."""
from pathlib import Path
import sys,math,json
from fractions import Fraction as Q
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
TH=48
MAX=512
SWITCH=4096
CUT=32
def coeff(x):
    # floor(H*T18)+1, within 2/H of exp on [-1,1], exactly bounded
    need(type(x)==int and abs(x)<=64,'outside')
    y=p=b=1
    for t in range(1,19):
        y*=x;b*=64*t;p=p*64*t+y
    return ((1<<17)*p)//b+1
C=[coeff(x) for x in range(-64,65)]
def solve(core,L,R):
    need(len(core)<=MAX and len(R)==64 and all(type(x)==int for x in R) and 60*abs(R[0])+4*max(map(abs,R[1:]))<=64,'query')
    N=[0]*64;D=0
    for k,v in core:
        z=sum(i*j for i,j in zip(R,k))
        p=60-k[0]+2*abs(L)-L*(sum(k[1:])//2)
        w=C[64+z]<<(20-p)
        D+=w
        N=[x+w*t for x,t in zip(N,v)]
    need(0<D<1<<48 and max(map(abs,N))<=16*D,'finite')
    return encode(cast(x,16*D) for x in N)
class Head:
    def __init__(self,L):
        self.L=L;self.m=self.t=self.p=self.count=0
    def update(self,k,v):
        s=sum(x if i%2 else -x for i,x in enumerate(v))
        p=60-k[0]+2*abs(self.L)-self.L*(sum(k[1:])//2)
        if k[0]>=TH:
            w=1<<(CUT-p)
            self.count+=1
            self.m+=w
            self.p+=w*min(16*(s-128),121*(s-128))
        else:self.t+=1<<max(CUT-p,0)
    def screen(self):
        # Require ||true y|| >= 1 by projection. Exact BF16 nearest.
        if self.count>MAX or self.m==0 or self.p<121*1152*self.t:return None
        u=Q(44,1<<16)+Q(121*self.t,self.m)
        return math.ceil((u+(1+u)/256+Q(1,1<<30))*10**9)
def run(out):
    out.mkdir(exist_ok=False)
    a=[]
    with (out/'early.jsonl').open('x') as f:
        for seed in CASES:
            H=[Head(l) for l in LS];core=[];p={l:[] for l in LS}
            for n,(k,v) in enumerate(rows(seed,SWITCH-1),1):
                check(k,v)
                if k[0]>=TH:core.append((k,v))
                for h in H:
                    h.update(k,v)
                    if n<1024:continue
                    c=h.screen()
                    p[h.L].append((n,c,h.m,h.t,h.p))
                    if n==1024:
                        for r in RS:
                            f.write(json.dumps(dict(seed=seed,n=n,L=h.L,R=r,z=solve(core,h.L,r),
                                upper_ppb=c),separators=(',',':'))+'\n')
            for l in LS:
                q=p[l];miss=[n for n,c,*_ in q if c==None or c>10**8]
                rec=dict(seed=seed,L=l,max_rows=len(core),prefixes=len(q),
                   worst=max((c for n,c,*_ in q if c!=None),default=None),
                   no_screen=sum(c==None for n,c,*_ in q),fails=len(miss),first=miss[:1],last=miss[-1:],
                   md=hashlib.sha256(json.dumps(q,separators=(',',':')).encode()).hexdigest())
                a.append(rec);print(seed,l,len(core),rec['worst'],rec['no_screen'],rec['fails'],miss[:1],miss[-1:])
    with (out/'bounds.json').open('x') as f:json.dump(a,f,sort_keys=True,indent=1);f.write('\n')
if __name__=='__main__':run(Path(sys.argv[1]))
