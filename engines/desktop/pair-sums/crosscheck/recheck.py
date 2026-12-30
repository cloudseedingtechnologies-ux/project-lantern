"""Independent CPU review of the frozen pair-sum arm. Data blocks and spectral cap shared.
No import of bank, receiver, solver, oracle, or other decision code. All inputs read-only.
"""
import argparse, bisect, collections, functools, gzip, hashlib, itertools, json, math, struct, sys
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'proof')]
from latent import blocks
from spectral import spectral_cap
PINS={
  'states.jsonl':'6877ef773967447218c3307b5db978b945d973088057f14af4d08a207597bdb9',
  'witness.jsonl':'be255ab7f42689c0021efee90bbb34b793536612b8f6d797f186528253d5158e',
  'decisions.jsonl':'c0b7dde41095ffe6aa2d14bb9d82bb8460f1bcfe53ed0af0731661c8c9ac9e0b',
  'extension.json':'a013f5a1b2556210d117490a3a0bde39644c234ae994d9f62e9a7da0358f570c',
  'poly.json':'7c0d7ca025af113a381b60e1b8f2f6c72247cc8217d4b3cdf345e517c462f783'
}
S=2**133
P0=200
NC=6489
WIDTH=64
Z0=(0,)*64
BF=[f if e==0 else (128+f)*2**(e-1) for e in range(255) for f in range(128)]
BFIDX={x:i for i,x in enumerate(BF)}

def need(c,msg):
    if not c:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def seal(d):return sha(encode(d))
def pin(p,kind):
    val=p.read_bytes()
    if p.suffix=='.gz':val=gzip.decompress(val)
    need(sha(val)==PINS[kind],kind+' input pin')
    return val
def dot(a,b):return sum(map(int.__mul__,a,b))
def ss(a):return sum(x*x for x in a)
def up(a):return math.isqrt(a-1)+1 if a else 0
def ceilroots(a):return up(math.ceil(a))
def rn(p,q):
    need(q>0,'bad quotient')
    a=abs(p)*S
    k=bisect.bisect_left(BF,-(-a//q))
    need(k<len(BF),'BF16 overflow')
    if k and ((BF[k]+BF[k-1])*q>2*a or ((BF[k]+BF[k-1])*q==2*a and k%2)):
        k-=1
    return -BF[k] if p<0 else BF[k]
def words(z):
    need(len(z)==64,'coordinate count')
    return struct.pack('>64H',*((32768 if x<0 else 0)+BFIDX[abs(x)] for x in z)).hex()

def exponential(degree,shift):
    """Exact factorial common denominator and geometric absolute tail for |tick|<=768."""
    m=math.factorial(degree)*256**degree
    a=[m//(math.factorial(j)*256**j) for j in range(degree+1)]
    table={}
    for t in range(-768,769):
        y=sum(k*t**j for j,k in enumerate(a))
        table[t]=(y<<shift)//m
    e=1+math.ceil(F((1<<shift)*3**(degree+1)*(degree+2),math.factorial(degree+1)*(degree-1)))
    need(table[-768]>e and all(table[t]<table[t+1] for t in range(-768,768)),'score grid')
    return table,e
P,E=exponential(30,85)
DENSE,ED=exponential(72,168)
need(E==3206557 and ED==2,'Taylor allowance')

@functools.lru_cache(None)
def bump(t):
    a=F(t,64)
    y=sum(a**j/math.factorial(j) for j in range(2,39))
    err=abs(a)**39*F(40,39*math.factorial(39))
    u,v=(math.floor((y+t)*2**20) for t in (-err,err))
    need(u==v,'axis ambiguity')
    return u

# Pack signed coefficients with a final bias before conversion to independent lanes.
@functools.lru_cache(None)
def bias(bits):
    return sum(1<<(bits*(j+1)-1) for j in range(64))
def packet(v,bits):
    need(len(v)==64,'vector')
    return sum(x<<(bits*j) for j,x in enumerate(v))
def unpack(v,bits):
    step=bits//8
    raw=(v+bias(bits)).to_bytes(64*step,'little')
    mid=1<<(bits-1)
    return tuple(int.from_bytes(raw[j:j+step],'little')-mid for j in range(0,len(raw),step))
def gram(v,m,n):
    # n<=1024, |v_ij|<=32. Signed lanes of 40 bits cover each product sum.
    cols=list(zip(*v));ww=[packet(row,40)*c for row,c in zip(v,m,strict=True)]
    return [[n*t for t in unpack(dot(ww,b),40)] for b in cols]

PSD=set()
def positive_upper(A,H):
    """Check H I - A is positive semidefinite by exact symmetric elimination."""
    key=seal([A,H])
    if key in PSD:return
    B=[[(H if i==j else 0)-x for j,x in enumerate(r)] for i,r in enumerate(A)]
    prev=1
    for i,r in enumerate(B):
        pivot=r[i]
        if pivot==0:
            need(not any(r[i:]),'zero pivot coupling')
            continue
        need(pivot>0,'invalid eigenvalue limit')
        for j in range(i+1,64):
            row=B[j];t=r[j]
            for k in range(j,64):
                row[k],rem=divmod(pivot*row[k]-t*r[k],prev)
                need(not rem,'inexact Bareiss reduction')
        prev=pivot
    PSD.add(key)

def match(v,m):
    # Exhaustive integer radius-one pairs. Early exit when a partial cost exceeds one.
    groups={}
    for i,c in enumerate(m):groups.setdefault(c,[]).append(i)
    pairs=[]
    for ids in groups.values():
        need(len(ids)%2==0,'mass partition')
        near=[]
        if len(set(v[j] for j in ids))==len(ids):
            for j,i in itertools.combinations(ids,2):
                value=0
                for a,b in zip(v[j],v[i]):
                    value+=(a+b)**2
                    if value>1:break
                if value<=1:near.append((value,j,i))
        seen=set();chosen=[]
        for _,i,j in sorted(near):
            if i not in seen and j not in seen:
                chosen.append((i,j));seen.update((i,j))
        if len(seen)==len(ids):pairs.extend(chosen)
        else:pairs.extend(zip(ids[::2],ids[1::2]))
    need(sorted(j for p in pairs for j in p)==list(range(len(m))),'partition')
    return pairs

def powers(a,d):
    x,y,z=a
    return [x**i*y**j*z**k for i in range(d+1) for j in range(d-i+1) for k in range(d-i-j+1)]

def lift(a,b):
    """Sparse feature indices for one physical row. Outer monomial first."""
    for i,v in enumerate(powers(a,6)):
        if v:yield i,v
    axes=[]
    for j,x in b:
        axes.append((j,x))
        axes.append((j+(61 if x>0 else 122),abs(x)*(2 if abs(x)==4 else 1)))
    for i,v in enumerate(powers(a,4)):
        if v:
            for j,z in axes:yield 84+183*i+j,v*z

def signed(x,width):return x.to_bytes(width,'little',signed=True)
def desc(b):return [len(b),sha(b)]

class Stream:
    def __init__(self,key,rows,poly):
        rows=sorted(rows,key=lambda r:(r[2],r[:2],r[3]))
        self.key=key
        m=self.m=[r[3] for r in rows];n=self.n=sum(m)
        self.keys=[(a,[(j,x) for j,x in enumerate(b) if x]) for a,b,v,w in rows]
        v=self.v=[r[2] for r in rows]
        self.poly=poly
        need(0<len(v)<=512 and n<=1024 and all(0<w<=1024 for w in m),'row domain')
        need(all(max(map(abs,t))<=16 for t in v),'value bounds')
        U=self.U=[dot(col,m) for col in zip(*v)]
        self.absU=[dot(list(map(abs,col)),m) for col in zip(*v)]
        w=self.w=[packet(t,128)*a for t,a in zip(v,m)]
        self.wide=[packet(t,224)*a for t,a in zip(v,m)]
        moments=[0]*NC
        col=self.cols=[[] for _ in range(NC)]
        for ix,((a,b),z,t) in enumerate(zip(self.keys,w,m,strict=True)):
            need(len(a)==3 and max(map(abs,a))<=8 and sum(abs(x) for j,x in b)<=4,'key domain')
            word=(z<<128)+t
            for j,x in lift(a,b):
                col[j].append((ix,x));moments[j]+=x*word
        self.moments=moments
        pair=match(v,m)
        self.G0=G=[[z-U[i]*U[j] for j,z in enumerate(row)] for i,row in enumerate(gram(v,m,n))]
        dif=[[a-b for a,b in zip(v[i],v[j])] for i,j in pair]
        D=gram(dif,[m[i] for i,j in pair],n)
        T=[[2*a-b for a,b in zip(r,s)] for r,s in zip(G,D)]
        L,Ld,Lt=[spectral_cap(r) for r in (G,D,T)]
        self.L0=L
        positive_upper(G,L)
        switch=Ld>0 and 100*Lt<=Ld
        sums=[[x+y for x,y in zip(v[i],v[j])] for i,j in pair]
        use=self.paired=switch and all(ss(x)<=1 for x in sums)
        self.pairs=pair if use else []
        self.sums=sums if use else []
        if use:positive_upper(D,Ld)
        self.H=D if use else G
        self.L=Ld if use else L
        self.units=2 if use else 1
        self.width=len(pair) if use else 0
        codes=bytes(sum((j+1+64*(x<0)) for j,x in enumerate(row) if x) for row in self.sums)
        self.deltas=[(i,j,next(((k,x) for k,x in enumerate(z) if x),None))
                     for (i,j),z in zip(self.pairs,self.sums,strict=True)]
        scalar=[n,len(m),len(self.pairs),int(switch),int(use),0,self.units,L,Lt,Ld,1,self.L]
        data=dict(
          histogram=desc(b''.join(struct.pack('<3bHB',*a,c,len(b))+b''.join(struct.pack('<Bb',j,x) for j,x in b)
                         for (a,b),c in zip(self.keys,m))),
          pairs=desc(b''.join(struct.pack('<HH',*p) for p in self.pairs)),
          control=desc(struct.pack('<12q64i',*scalar,*U)),
          coded=desc(codes),residual_matrix=desc(b''),mixed_slot_ids=desc(b''),
          Gram=desc(b''.join(struct.pack('<'+'i'*(i+1),*r[:i+1]) for i,r in enumerate(self.H))))
        h=hashlib.sha256()
        for word in moments:h.update(signed(word,1040))
        data['D64']=[1040*NC,h.hexdigest()]
        self.seal=seal(['base_sum',data,P0])
        self.meta=dict(arm='base_sum',bits=0,entries=len(codes),key=key,matrix_count=1,multiplicity=n,
            ordered_components=data,paired=use,physical_rows=len(v),seal=self.seal,slots=0,target=P0,units=self.units)
        self.tracked={}
    def moment(self,j):
        if j not in self.tracked:
            x=self.moments[j];m=x%(1<<128)
            if m>=1<<127:m-=1<<128
            need(m==sum(self.m[i]*v for i,v in self.cols[j]),'moment mass')
            self.tracked[j]=unpack((x-m)>>128,128)
        return self.tracked[j]
    @functools.lru_cache(maxsize=256)
    def polyvalue(self,t,x):
        return tuple(sum(c*x**j*32**(d-j) for j,c in enumerate(self.poly[t,d])) for d in (6,4))
    def query(self,key,u,d):
        return Request(self,key,u,d)

class Request:
    def __init__(self,st,key,u,d):
        self.key=key;self.st=st
        t,g=key[-2:]
        need(t in (1,2) and sum(map(abs,u))<=4*t and max(map(abs,d))<=4 and g in (0,1,2,4,8,16),'query bounds')
        axes=[g*y for y in d]
        linear=[k*32768 for k in axes]
        plus=[bump(x) for x in axes]
        minus=[bump(-x) for x in axes]
        q=[];ticks=[]
        for a,b in st.keys:
            r=dot(a,u)
            ticks.append(8*r+sum(axes[j]*x for j,x in b))
            hi,lo=st.polyvalue(t,r)
            correction=sum(x*linear[j]+(plus[j] if x>0 else minus[j])*abs(x)*(2 if abs(x)==4 else 1) for j,x in b)
            q.append((hi<<23)+(lo<<10)*correction)
        need(max(map(abs,ticks))<=768 and 16*dot(list(map(abs,q)),st.m)<1<<127,'base ranges')
        self.ticks=ticks;self.P=[P[k] for k in ticks]
        self.D=dot(self.P,st.m)
        self.q=q;self.qm=dot(q,st.m)
        need(self.D>st.n*E and self.qm>0,'denominator')
        self.R=[p-v for p,v in zip(self.P,q)]
        self.N=unpack(dot(st.w,q),128)
        self.Z=tuple(rn(a,16*self.qm) for a in self.N)
        self.old=words(self.Z)
        self.uid=seal([st.seal,key,u,d,self.qm,self.D,self.old])
    def fitted(self,idx,co):
        a=self.st
        if not idx:return self.R,self.N
        fit=[0]*len(a.m);out=list(self.N)
        for j,w in zip(idx,co,strict=True):
            for i,x in a.cols[j]:fit[i]+=w*x
            if w:
                for l,t in enumerate(a.moment(j)):out[l]+=w*t<<35
        need(16*dot(list(map(abs,fit)),a.m)<1<<127,'fitted range')
        direct=unpack(dot(a.w,fit),128)
        need(all((s+(v<<35))==y for s,v,y in zip(self.N,direct,out,strict=True)),'moment contraction')
        return [s-(t<<35) for s,t in zip(self.R,fit)],out

def mv(A,x):return [dot(r,x) for r in A]

def norm_info(x,f,z,p):
    a=x.st;d=a.units;n=a.n
    mean,energy=f
    # Orthogonal projection of the unknown weight error, and its common offset.
    K=(p*p-1)*S;scale=16*p*p*n;ne=E*n
    center=[K*y-scale*d*x.D*w for y,w in zip(mean,z,strict=True)]
    bias=up(ss(K*y-scale*w for y,w in zip(a.U,z,strict=True)))*ne*d
    common=K*d*up(ne*ne*a.L0)
    r=(16*p*n*d)**2*ss(z)
    lo=math.isqrt(r*(x.D-ne)**2)-common-bias
    hi=up(r*(x.D+ne)**2)+common+bias
    loss=K*up(a.L*energy)
    return center,lo,hi,loss,K

def strict_sum(a,b,c):
    # a > sqrt(b)+sqrt(c) exactly.
    return a>0 and a*a>b+c and (a*a-b-c)**2>4*b*c

def original_test(x,f,z):
    B,lo,hi,loss,K=norm_info(x,f,z,10)
    energy=f[1];G=x.st.H;L=x.st.L
    b=ss(B)
    if lo>=loss+up(b):return 'PASS',0,'radius'
    if up(b)>hi+loss:return 'MISS',0,'radius'
    g=mv(G,B)
    h=dot(B,g);h2=ss(g)
    need(0<=h2<=L*h and 0<=h<=L*b and h*h<=h2*b,'moment inequalities')
    penalty=K*up(h*energy)
    if lo>=0 and b+2*penalty+loss*loss<=lo*lo:return 'PASS',1,'direction'
    if b>penalty and (b-penalty)**2>b*hi**2:return 'MISS',1,'direction'
    c=up(energy)*K
    if lo>=0:
        if b+2*c*up(h)+c*c*L<=lo*lo:return 'PASS',2,'ellipsoid'
        if h and c:
            t=up(h)
            for _ in range(3):
                y=L+F(t,c)
                # Use a rational resolvent, including all exact divisions.
                upper=b+y*c*c+h/y+h2/(y*(y-L))
                if upper<=lo*lo:return 'PASS',2,'rational'
                t=ceilroots((h2+(L*h-h2)*((y-L)/y)**2)/L)
    if strict_sum(b,c*c*h,b*hi*hi):return 'MISS',2,'support'
    if c:
        for t in (0,up(h)):
            # Build the separating vector directly. Only the third spectral
            # moment is relaxed. Check the relaxation explicitly.
            weight=c*L+t
            d=[weight*u-c*v for u,v in zip(B,g)]
            q=dot(d,mv(G,d))
            cap=weight*weight*h-2*weight*c*h2+c*c*L*h2
            need(0<=q<=cap,'dual direction')
            if strict_sum(dot(B,d),c*c*cap,ss(d)*hi*hi):return 'MISS',2,'dual'
    return 'HOLD',2,'unresolved'

def quality_bound(x,f,z):
    B,lo,hi,loss,k=norm_info(x,f,z,P0)
    margin=lo-loss-up(ss(B))
    # The narrow sufficient test is against the actual rounded output words.
    return margin,math.isqrt((16*P0*x.st.n*x.st.units*x.D)**2*ss(z))

def proof_data(x,idx,co):
    a=x.st;m=a.m;n=a.n
    r,Vf=x.fitted(idx,co)
    if a.paired:
        # Re-express the center from the known pair sums. Derive the omitted
        # vector separately from the signed difference of the two values.
        q=0
        v=[2*n*t for t in Vf]
        for i,j,cell in a.deltas:
            q+=n*m[i]*(r[i]-r[j])**2
            if cell is not None:
                k,t=cell
                v[k]+=n*m[i]*(r[i]+r[j])*t
    else:
        bias=dot(r,m)
        q=n*sum(y*y*w for y,w in zip(r,m))-bias*bias
        v=[n*z+bias*u for z,u in zip(Vf,a.U)]
    need(q>=0,'energy')
    return v,q

def validate_witness(x,w):
    uid,ids,trials=w
    need(uid==x.uid,'query tag')
    need(type(ids)==list and type(trials)==list and
         len(ids)==len(set(ids))<=min(256,len(x.st.m)) and
         all(type(t)==int and 0<=t<NC for t in ids),'support')
    last=0
    for k,co in trials:
        need(type(k)==int and type(co)==list and last<k<=len(ids) and len(co)==k and
             all(type(v)==int and abs(v)<2**62 for v in co),'coefficients')
        last=k
    need(last==len(ids),'missing support proof')
    return ids,trials

def reconstruct(x,w):
    a=x.st
    idx,trials=validate_witness(x,w)
    # A property of these frozen inputs. If a future release adds an exact
    # shortcut, stop here and require an explicit review of its decisions.
    need(min(x.ticks)<max(x.ticks),'unexpected constant shortcut')
    need(not a.paired or any(x.ticks[i]!=x.ticks[j] for i,j in a.pairs),'unexpected cancellation shortcut')
    first='HOLD';method='HOLD';delivery=None;status='HOLD';meta={}
    grams=rescues=0
    for k,co in [[0,[]],*trials]:
        need(delivery is None,'extra trial after delivery')
        f=proof_data(x,idx[:k],co)
        if status=='HOLD':
            status,stage,reason=original_test(x,f,x.Z)
            grams+=stage>0;rescues+=stage==2
            if status!='HOLD':
                meta.update(proof=reason,at=k)
        if status=='PASS':method='old';delivery=x.Z
        elif status=='MISS':
            for t in (P0**2,P0**2-1):
                z=tuple(rn(t*y,16*P0**2*a.units*a.n*x.D) for y in f[0])
                margin,rad=quality_bound(x,f,z)
                if margin<0:continue
                repeat,stage,why=original_test(x,f,z)
                grams+=stage>0;rescues+=stage==2
                need(repeat=='PASS' and z!=x.Z and rad>0,'replacement check')
                meta.update(quality_margin_ppq=(margin*10**15)//rad,recheck=why)
                delivery=z;method='moment_mean' if t==P0**2 else 'moment_tilted'
                break
        if not k:first=status;early=delivery is not None
    need(delivery is not None and status!='HOLD','incomplete evidence')
    sweeps=(1+len(trials))*int(a.paired)
    doc=dict(original=status,method=method,hex=words(delivery),initial=first,kind='bounded',
             gram_tests=grams,rescue_tests=rescues,delta_sweeps=sweeps,key=x.key,id=x.uid,
             seal=a.seal,old_hex=x.old,pre=first,terms=len(idx),attempted=sum(k for k,_ in trials),
             slots_used=0,rungs=len(trials),cost_at_base=early,code_bytes=a.width,code_passes=sweeps,scratch_vector_bytes=0)
    return doc,meta,delivery

class DenseBox:
    """An additional 72-term reference for the selected, already fixed outputs."""
    def __init__(self,x):
        a=x.st
        p=[DENSE[t] for t in x.ticks]
        self.D=dot(a.m,p);self.errD=a.n*ED
        need(self.D>self.errD and 16*self.D<1<<223,'dense domain')
        wide=unpack(dot(a.wide,p),224)
        self.N=[v*S for v in wide]
        self.errN=[u*S*ED for u in a.absU]
        self.vlow=ss(max(0,abs(y)-e) for y,e in zip(self.N,self.errN))
        self.vhigh=ss(abs(y)+e for y,e in zip(self.N,self.errN))
        need(self.vlow>0,'zero ambiguity')
    def check(self,z,t):
        miss_min=miss_max=0
        for y,w,f in zip(self.N,z,self.errN,strict=True):
            g=abs(y-16*self.D*w)
            d=f+16*self.errD*abs(w)
            miss_min+=max(0,g-d)**2
            miss_max+=(g+d)**2
        lo=math.isqrt((miss_min*10**30)//self.vhigh)
        hi=ceilroots(F(miss_max*10**30,self.vlow))
        need(lo<=hi and hi-lo<=1,'reference precision')
        status='PASS' if t*t*miss_max<=self.vlow else 'MISS' if t*t*miss_min>self.vhigh else 'HOLD'
        return status,lo,hi

def same(doc,line):
    need(encode(doc)+b'\n'==line,'record byte disagreement')
def mutated(x,w,doc,z,box,cases):
    def reject(name,test):
        try:test()
        except ValueError:cases.add(name);return
        raise ValueError('undetected '+name)
    uid,ids,trials=w
    reject('wrong input binding',lambda:reconstruct(x,['0'*64,ids,trials]))
    reject('missing support',lambda:reconstruct(x,[uid,ids,[]]))
    reject('repeated feature',lambda:reconstruct(x,[uid,ids+[ids[0]],trials]))
    reject('invalid width',lambda:reconstruct(x,[uid,ids,[[len(ids),[2**62]*len(ids)]]]))
    def changed_support():
        r,_,_=reconstruct(x,[uid,ids,[[len(ids),[0]*len(ids)]]])
        same(r,encode(doc)+b'\n')
    reject('zeroed fitted correction',changed_support)
    for field,repl in [('old_hex','0000'*64),('original','PASS'),('seal','0'*64),
                        ('hex',doc['hex'][:-4]+format(int(doc['hex'][-4:],16)^1,'04x')),('code_passes',-1)]:
        fake=dict(doc);fake[field]=repl
        reject('changed '+field,lambda:same(doc,encode(fake)+b'\n'))
    # This extra candidate is a negative control, never an alternative delivery.
    bad=tuple(rn(y*99,100*S) for y in z)
    need(box.check(bad,10)[0]=='PASS' and box.check(bad,P0)[0]=='MISS','threshold separation')
    f=proof_data(x,ids,trials[-1][1])
    need(quality_bound(x,f,bad)[0]<0,'stronger bound control')
    cases.add('would pass 10 percent only')

def verify(src,where,ext,optional,verbose):
    poly={(c['radius'],c['degree']):c['coefficients_Q32'] for c in json.loads(pin(src/'v22/poly.json','poly.json'))['polynomials']}
    seeds=json.loads(pin(ext,'extension.json'))
    witness=iter(pin(where/'witness.jsonl.gz','witness.jsonl').splitlines(keepends=True))
    # Compare with the original, fixed references only after each proof and
    # dense verdict have been computed. No archived outcome selects a route.
    summaries=iter(pin(where/'states.jsonl','states.jsonl').splitlines(keepends=True))
    decision=iter(pin(where/'decisions.jsonl','decisions.jsonl').splitlines(keepends=True))
    counts=collections.Counter();chains=collections.Counter()
    steps=collections.defaultdict(collections.Counter);matches={};unique=set()
    ids=set();mutants=set()
    peak={'old':(-1,()),'replacement':(-1,())};minmargin=(10**50,())
    oldrange=(10**50,());digest=hashlib.sha256()
    seen_pairs=0
    for group,extra in [('main',None),('sensitivity',None),('extension',seeds)]:
        for label,rs,qs in blocks(group,extra):
            st=Stream(label,rs,poly)
            same(st.meta,next(summaries))
            counts['streams']+=1;counts['paired_streams']+=int(st.paired)
            for key,u,d in qs:
                x=st.query(key,u,d)
                trace_raw=next(witness);w=json.loads(trace_raw)
                same(w,trace_raw)
                doc,meta,z=reconstruct(x,w)
                box=DenseBox(x)
                status,lo,hi=box.check(x.Z,10)
                need(status==doc['original'],'original dense disagreement')
                changed=z!=x.Z
                need(changed==(status=='MISS'),'retention')
                p=P0 if changed else 10
                state,l,h=box.check(z,p)
                need(state=='PASS','dense delivery disagreement')
                same(doc,next(decision))
                if not mutants and changed and w[1]:
                    mutated(x,w,doc,z,box,mutants)
                need(x.uid not in ids,'duplicate tag');ids.add(x.uid)
                canon=key if group=='main' else key[1:]
                signature=seal([st.seal,key[1:],u,d,x.qm,x.D,x.old,w[1:],meta,doc['hex'],lo,hi,l,h])
                counts['route_records']+=1
                counts['nonempty_witnesses']+=int(bool(w[1]))
                counts['trials_including_zero']+=1+len(w[2])
                counts['support_sum']+=len(w[1])
                counts['peak']=max(counts['peak'],len(w[1]))
                counts['replacement_records']+=int(changed)
                counts['paired_records']+=int(st.paired)
                if group!='main' and key[0]=='permuted':
                    need(matches.pop(canon)==signature,'order disagreement')
                    seen_pairs+=1
                else:
                    need(canon not in unique,'duplicate physical query')
                    unique.add(canon)
                    if group!='main':matches[canon]=signature
                    stats=steps[group];stats['queries']+=1
                    stats['supports']+=int(bool(w[1]));stats['peak']=max(stats['peak'],len(w[1]))
                    stats['terms']+=len(w[1])
                    stats[doc['method']]+=1
                    chains[status+'_'+meta['proof']]+=1
                    role='replacement' if changed else 'old'
                    peak[role]=max(peak[role],(h,key))
                    if changed:
                        need(meta.get('recheck') and meta['quality_margin_ppq']>=0,'missing quality')
                        minmargin=min(minmargin,(meta['quality_margin_ppq'],key))
                        oldrange=min(oldrange,(lo,key))
                row=dict(key=key,id=x.uid,original=status,old_ppq=[lo,hi],final_ppq=[l,h],threshold_den=p,
                         proof_terms=len(w[1]),method=doc['method'],order_check=signature,**meta)
                b=encode(row)+b'\n'
                digest.update(b)
                if optional:optional.write(b)
            st.polyvalue.cache_clear()
            if verbose:print(label,counts['route_records'],file=sys.stderr,flush=True)
    need(next(witness,None) is None and next(summaries,None) is None and next(decision,None) is None,'trailing evidence')
    need(not matches and seen_pairs==1152 and len(unique)==2880 and len(ids)==4032,'coverage')
    need(sum(chains[k] for k in chains if k.startswith('MISS_'))==119,'unique replacements')
    need(len(mutants)>=11,'negative controls')
    return dict(status='PASS',input_sha256=PINS,records=counts,distinct_queries=len(unique),cross_order_pairs=seen_pairs,
                cohorts=steps,unique_proof_decisions=chains,highest_delivery_upper_ppq=peak,
                minimum_replacement_radius_slack_ppq=minmargin,lowest_original_miss_lower_ppq=oldrange,
                row_report_sha256=digest.hexdigest(),distinct_exact_psd_checks=len(PSD),
                dense_reference=dict(degree=72,shift=168,maximum_integer_weight_error=ED,disagreements=0),
                rejections=sorted(mutants),shared_code=['latent.blocks','spectral.spectral_cap'])

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sources',type=Path,nargs='?',default=ROOT/'sources')
    cli.add_argument('evidence',type=Path,nargs='?',default=ROOT/'decisions/primary')
    cli.add_argument('seeds',type=Path,nargs='?',default=ROOT/'receipts/extension.json')
    cli.add_argument('--rows',type=Path,help='optional new gzip JSONL report, never overwritten')
    cli.add_argument('--verbose',action='store_true')
    opt=cli.parse_args()
    if opt.rows:
        with opt.rows.open('xb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as fp:
            record=verify(opt.sources,opt.evidence,opt.seeds,fp,opt.verbose)
    else:record=verify(opt.sources,opt.evidence,opt.seeds,None,opt.verbose)
    print(json.dumps(record,sort_keys=True,indent=2))

