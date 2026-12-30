"""Independent raw-row checker. Usage: python3 -IBS verify_shared.py shared fresh.json"""
import sys,hashlib,json
from pathlib import Path
from random import Random
from math import isqrt
from fractions import Fraction as F

SEEDS={2412036:65536,2512211:16384,2512212:16384}
UNIT=10**6
PPB=10**9
LIM=10**8
def check(b,msg):
    if not b: raise ArithmeticError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(t):
    d=dict(t);check(len(d)==len(t),'duplicate member');return d
def raw(seed):
    rng=Random(seed)
    for z in range(SEEDS[seed]):
        j=rng.randrange(121)-60
        b=[0]*63
        for i in rng.sample(range(63),4):b[i]=2*rng.randrange(2)-1
        v=[(-1 if i%2==0 else 1)*rng.randrange(17) for i in range(64)]
        if z%257==1:v=[-t for t in last]
        yield j,b,v
        last=v

def square(a):
    c=[[0]*64 for _ in range(64)]
    for i,x in enumerate(a):
        for j in range(i+1):
            c[j][i]=c[i][j]=sum(map(int.__mul__,x,a[j]))
    return c
def norm(a):return max(sum(map(abs,x)) for x in a)
def caps(m,U,T):
    g=[[m*T[max(i,j)][min(i,j)]-x*y for j,y in enumerate(U)] for i,x in enumerate(U)]
    h=square(g);k=square(h)
    r=norm(h);s=norm(k)
    H=sum(v*v for row in k for v in row)
    check(0<H<=1<<758,'trace8 width')
    check(norm(g)<=2**94 and r<=2**188 and s<=2**376,'matrix width')
    return H
def verify_bound(K,c,t,m):
    # Recover the exact strict upward root from integer comparisons alone.
    check(K>2*UNIT and c>0 and t>=0 and m>0,'guard')
    J=37973**2*32-10**10
    num=J*UNIT**2
    den=32*(10**10*K*K-num)
    check(den>0,'radius denominator')
    h=isqrt(num*PPB*PPB//den)+1
    check((h-1)**2*den<=num*PPB*PPB<h*h*den,'radius ceiling')
    delta=F(121*t*UNIT*5*K,(m<<24)*c*(5*K-6*UNIT))
    check(0<=delta<1,'lost mass')
    cost=F(257*h+PPB,256*PPB)+F(1,2**30)
    val=(cost+delta)/(1-delta)
    ppb=1+(val.numerator*PPB-1)//val.denominator
    check((ppb<=LIM)==(10*val<=1),'threshold')
    return ppb

def source(folder,seed,L):
    b=(folder/f'{seed}.{L}.json').read_bytes()
    obj=json.loads(b,object_pairs_hook=unique)
    check(obj['seed']==seed and obj['L']==L and obj['F']==14,'scope')
    cursor=4096
    for row in obj['blocks']:
        check(all(type(v) is int if k!='pass10' else type(v) is bool for k,v in row.items()),'types')
        check(row['lo']==cursor<=row['weak']<=row['hi']<=SEEDS[seed],'partition')
        check(row['loss40']>=0 and min(row['center_micro'],row['H'],row['endpoint_mass'])>0,'positive')
        cursor=row['hi']+1
    check(cursor==SEEDS[seed]+1,'coverage')
    return obj['blocks'],sha(b)
class Reader:
    def __init__(self,folder,seed,L):
        self.L=L;self.rows,self.pin=source(folder,seed,L)
        self.U=[0]*64;self.T=[[0]*(i+1) for i in range(64)]
        self.m=self.t=self.exact=self.index=self.credit=self.retained=0
        self.maxH=0
        self.trace=hashlib.sha256()
    def add(self,n,j,g,v):
        # Round in the h class BEFORE applying the anchor factor.
        shift=self.L*g+2*abs(self.L)
        check(0<=shift<=8,'shift')
        atom=1<<(128+14+j-60)
        w=(atom>>128)<<shift
        if w:
            check(atom<<shift==w<<128,'retained exactness')
            self.retained+=1;self.m+=w
            for i,y in enumerate(v):
                z=w*y
                self.U[i]+=z;a=self.T[i]
                for h in range(i+1):a[h]+=z*v[h]
        else:
            self.t+=(1+((atom-1)>>104))<<shift
            self.exact+=atom<<shift
        m=self.m;t=self.t
        check(m<=n<<22 and (0<=self.exact<=t<<104) and ((t<<104)-self.exact)<(n<<112) and t<=(n<<31),'mass or tail')
        if n<4096:return
        r=self.rows[self.index]
        u=sum(y*y for y in self.U)
        check(m>0 and r['lo']<=n<=r['hi'],'position')
        if n==r['lo']:
            self.witnesses=[None]*3
        for i,(a,b) in enumerate(((u,m),(u,256*m*m),(-t,m))):
            old=self.witnesses[i]
            if old==None or a*old[1]<b*old[0]:self.witnesses[i]=(a,b,n)
        K=r['K_micro'];C=r['center_micro'];H=r['H'];M=r['endpoint_mass']
        check((u*M*UNIT**2)**8>=(K**2*m)**8*H,'per-prefix K')
        check(u*UNIT**2>=C**2*256*m*m,'per-prefix center')
        check(t<<16<=r['loss40']*m,'per-prefix rounded debit')
        self.trace.update(f'{n},{m},{u},{t},{self.exact},{self.index}\n'.encode())
        if n!=r['hi']:return
        check(m==M,'endpoint mass')
        cc=caps(m,self.U,self.T)
        check(H==cc,'trace eighth power')
        self.maxH=max(self.maxH,H.bit_length())
        cap=isqrt(isqrt(isqrt(H-1)))+1
        check((cap-1)**8<H<=cap**8,'eighth root')
        (a,b,j),(x,y,_),(debt,tm,_)=self.witnesses
        check(j==r['weak'] and a*M*UNIT**2<(K+1)**2*b*cap,'K witness')
        check(x*UNIT**2<(C+1)**2*y,'center floor')
        check((r['loss40']-1)*tm<-debt*(1<<16)<=r['loss40']*tm,'debit maximum')
        ppb=verify_bound(K,C,r['loss40'],1<<16)
        check(ppb==r['upper_ppb'] and r['pass10']==(ppb<=LIM),'whole-cell gate')
        if ppb<=LIM:self.credit+=1+n-r['lo']
        self.index+=1
    def finish(self,end):
        check(self.index==len(self.rows),'unverified endpoint')
        return dict(L=self.L,ledger_sha256=self.pin,trace_sha256=self.trace.hexdigest(),blocks=self.index,
            retained=self.retained,omitted=end-self.retained,max_H_bits=self.maxH,
            minimum_K_micro=min(r['K_micro'] for r in self.rows),
            minimum_center_micro=min(r['center_micro'] for r in self.rows),
            max_omitted_to_retained_bound=str(max(F(r['loss40'],1<<40) for r in self.rows)),
            certified=self.credit,held=end-4095-self.credit,
            max_certified_ppb=max(r['upper_ppb'] for r in self.rows if r['pass10']),
            max_all_ppb=max(r['upper_ppb'] for r in self.rows))
def run(folder,out):
    streams=[]
    for seed,end in SEEDS.items():
        readers=[Reader(folder,seed,L) for L in range(-2,3)]
        h=hashlib.sha256()
        bins=[[0,0,0] for _ in range(5)]
        for n,(j,b,v) in enumerate(raw(seed),1):
            check(sum(map(abs,b))==4 and max(map(abs,b))==1 and max(map(abs,v))<=16,'domain')
            h.update(bytes(t+64 for t in [j]+b+v))
            g=sum(b)//2
            p=60-j
            if p<=14:
                bins[g+2][0]+=1<<(14-p)
                bins[g+2][1]+=p<<(14-p)
            else:
                bins[g+2][2]+=1<<max(0,38-p)
            for a in readers:a.add(n,j,g,v)
        if seed==2412036:check(h.hexdigest()=='b2d7db4f8837698f5a35aed221cec5cbe03ef80d18ee296dd0654a77352f2e16','v2.4 identity')
        stats=[r.finish(end) for r in readers]
        hist=[0]*6
        for n in range(4096,end+1):
            hist[sum(next(q['pass10'] for q in r.rows if n<=q['hi']) for r in readers)]+=1
        guards=[]
        for g,(mass,key,tail) in enumerate(bins,-2):
            # Nonnegative majorants at the last row bound every earlier prefix.
            moment=max(16*mass,16*key)
            scatter=256*mass
            check(max(moment,scatter)<2**31 and tail<2**64,'storage width')
            guards.append(dict(h=g,mass=mass,key_guard_sum=key,tail_q24=tail,
                               abs_moment=moment,abs_scatter=scatter))
        for r in readers:
            l=r.L
            ms=sum(m<<(l*g+2*abs(l)) for g,(m,k,t) in enumerate(bins,-2))
            ts=sum(t<<(l*g+2*abs(l)) for g,(m,k,t) in enumerate(bins,-2))
            check(ms==r.m and ts==r.t,'synthesis')
        streams.append(dict(seed=seed,end=end,stream_sha256=h.hexdigest(),ledgers=stats,guards=guards,
                    prefix_count_by_number_of_passing_anchors=hist))
        print(seed,hist,flush=True)
    totals={k:sum(w[k] for s in streams for w in s['ledgers']) for k in ['blocks','certified','held']}
    check(totals['certified']+totals['held']==5*sum(z-4095 for z in SEEDS.values()),'totals')
    obj=dict(streams=streams,totals=totals)
    with out.open('x') as f:json.dump(obj,f,indent=2,sort_keys=True);f.write('\n')
    print(totals)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
