"""Offline integer receiver for the D64 synthetic attention cohort.
Every state is sealed directly from the supplied stream. The query receiver
sees the stored moments and the charged codes, never the raw value array.
The optional floating proposal is external to the proof.
"""
import sys,os,time,json,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from half import *
from intake import sha,need,dump,save
from collections import Counter
from hashlib import sha256

LADDER_KEEP=(4,12,32,64,96,128,160,192,224,256)
ARMS=('quick','keep','precision')
SEED_PATH=Path('receipts/extension.json')
def canonical(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def scaled_int(v,nbytes):
    return v.to_bytes(nbytes,'little',signed=True)
def phash(data):return sha(canonical(data))

def table(rows,poly,arm):
    need(arm in ARMS,'unknown arm')
    make=Small if arm=='quick' else lambda v,s:Half(v,s,ordinary=3,paired=4,directional=True)
    st=Bank(rows,poly,'canonical','base',side=make,upper=spectral_cap)
    reduce_geo(st)
    st.arm=arm
    st.target=100 if arm=='precision' else 10
    return st

def identity(st):
    """Hash a canonical serialization. Derived sparse columns are not stored moments."""
    mode=st.side
    def pack_key(item,m):
        a,s=item
        need(len(s)<=4 and m<=1024,'scalar index')
        return struct.pack('<3bHB',*a,m,len(s))+b''.join(struct.pack('<Bb',j,t) for j,t in s)
    keys=b''.join(pack_key(x,m) for x,m in zip(st.keys,st.m,strict=True))
    pairs=b''.join(struct.pack('<HH',i,j) for i,j in st.pairs)
    dotbank=sha256()
    for v in st.blobs:dotbank.update(scaled_int(v,65*16))
    scalars=[st.n,len(st.m),len(st.pairs),int(st.sw),int(mode.paired),mode.bits,mode.units,
             st.geo.L,st.geo.LT,st.geo.LD,len(mode.L),*mode.L,*[x[-1] for x in mode.cross]]
    body=b''.join(scaled_int(v,8) for v in scalars)+b''.join(scaled_int(v,4) for v in st.U)
    codes=b''.join(mode.codes)+mode.deltas
    need(len(codes)==mode.nbytes,'code length')
    matrices=b''
    if mode.cov:
        # 4-bit half-centers have residual numerators at most 2. In a group
        # with at most 256 pairs the raw product sum fits a signed short.
        # An ordinary centered Gram with n<=1024 uses signed 32-bit words.
        w=2 if mode.paired else 4
        matrices=b''.join(scaled_int(c,w) for G in mode.cov for i,v in enumerate(G) for c in v[:i+1])
    pieces={'histogram':keys,'pairs':pairs,'control':body,'coded':codes,'residual_matrix':matrices}
    desc={k:[len(v),sha(v)] for k,v in pieces.items()}
    desc['D64']=[65*16*len(st.blobs),dotbank.hexdigest()]
    return dict(arm=st.arm,seal=phash([st.arm,desc]),ordered_components=desc,paired=mode.paired,
                units=mode.units,bits=mode.bits,entries=len(mode.codes),matrix_count=len(mode.cov or ()),
                physical_rows=len(st.m),multiplicity=st.n)
def query_identity(seal,x,u,d):
    return phash((seal,x.key,u,d,x.qmass,x.D,payload(x.Z)))
def verdict(z,top,den,p=10):
    # y = top/(16*den)
    lhs=p*p*sum((S*t-16*den*k)**2 for k,t in zip(z,top,strict=True))
    rhs=S*S*sq(top)
    return 'PASS' if lhs<=rhs else 'MISS'
@functools.lru_cache(None)
def monotone():
    p=[expgrid(i) for i in range(-768,769)]
    return all(x<y for x,y in zip(p,p[1:]))
def exact_group(st,x):
    if min(x.P)==max(x.P):
        need(monotone(),'Taylor grid not injective')
        return st.U,st.n,'constant_score',0
    if not st.side.paired:return None
    # An exact zero for equal-score pairs, with summed deltas zero per score.
    # Read only the delta bytes after all pair scores match.
    if not all(x.P[i]==x.P[j] for i,j in st.pairs):return None
    need(monotone(),'Taylor grid not injective')
    groups=Counter()
    for (i,j),d in zip(st.pairs,st.side.deltas,strict=True):
        if d:groups[x.P[i],(d-1)%64]+=st.m[i]*(1 if d<=64 else -1)
    if not any(groups.values()):return [0]*64,st.n,'paired_zero',len(st.side.deltas)
    return 'no_exact'
def finish_exact(x,group):
    v,n,kind,charge=group
    old=verdict(x.Z,v,n)
    z=x.Z if old=='PASS' else tuple(cast(a,16*n) for a in v)
    if verdict(z,v,n)!='PASS':return old,'HOLD',None,charge
    return old,('old' if old=='PASS' else kind),payload(z),charge

def score(st,x,proof_steps,detail):
    """proof_steps is a factory taking x. It is called only after a numerical HOLD."""
    mode=st.side
    level=0 if st.arm=='quick' else 2
    detail.update(terms=0,attempted=0,rungs=0,code_bytes=0,code_passes=0,gram_tests=0,
                  rescue_tests=0,scratch_vector_bytes=0,initial=None)
    exact=exact_group(st,x)
    if exact and exact!='no_exact':
        z,why,h,size=finish_exact(x,exact)
        detail.update(initial=z,pre=z,code_bytes=size,kind=exact[2])
        if h and z=='MISS' and verdict(readhex(h),exact[0],exact[1],getattr(st,'target',10))!='PASS':return z,'HOLD',None
        return z,why,h
    detail['kind']='bounded'
    if exact=='no_exact':detail['code_bytes']=len(mode.deltas)
    _,_,base=base_stats(st,x)
    old0=ball(st,x,base,x.Z)
    detail['pre']=old0
    if old0=='PASS':
        detail['initial']='PASS'
        return 'PASS','old',payload(x.Z)
    detail['code_bytes']+=mode.nbytes
    detail['code_passes']=1
    expanded=tuple(map(mode.expand,mode.codes))
    detail['scratch_vector_bytes']=len(expanded)*1024
    def test(g,e,t):
        a,used=secondary(st,x,g,t,e,level if e else 0)
        detail['gram_tests']+=int(used>0)
        detail['rescue_tests']+=int(used==2)
        return a
    first,energies=regional(st,x,x.R,x.Vq,expanded)
    old=test(first,energies,x.Z)
    need({old,old0}!={'PASS','MISS'},'disjoint original verdicts')
    if old=='HOLD':old=old0
    detail['initial']=old
    def high_accuracy(g,e):
        from pair_sum import quality
        p=st.target
        for a in (p*p,p*p-1):
            y=tuple(cast(a*v,16*p*p*st.n*x.D*g.units) for v in g.hat)
            if quality(st,x,g,y,p):
                need(test(g,e,y)=='PASS' and y!=x.Z,'quality guard inconsistency')
                return 'MISS','code_mean' if a==p*p else 'code_tilted',payload(y)
        return None
    precise=st.arm=='precision'
    if old=='MISS' and precise:
        answer=high_accuracy(first,energies)
        if answer:return answer
    if (old=='HOLD' and st.arm=='keep') or (old!='PASS' and precise):
        cap=min(len(st.pairs) if mode.paired else len(st.m),LADDER_KEEP[-1])
        expected=sorted(set(min(n,cap) for n in LADDER_KEEP))
        last=[]
        it=iter(proof_steps(x))
        for r,(slot,ids,co) in enumerate(it):
            need(r<len(expected) and type(slot) is int and slot==expected[r] and len(ids)==len(co)<=slot and
                 len(ids)>=len(last) and ids[:len(last)]==last,'invalid proposal ladder')
            last=list(ids)
            if st.columns is None:standard_columns(st)
            rr,v=st.residual(x,ids,co)
            detail['rungs']+=1;detail['attempted']+=len(co)
            detail['terms']=len(co);detail['code_passes']+=1
            g,e=regional(st,x,rr,v,expanded)
            if old=='HOLD':old=test(g,e,x.Z)
            if old=='MISS' and precise:
                answer=high_accuracy(g,e)
                if answer:return answer
            if old=='PASS' or (old=='MISS' and not precise) or len(co)<slot:break
        if old=='HOLD' or (old=='MISS' and precise):return old,'HOLD',None
    if old=='PASS':return old,'old',payload(x.Z)
    # Only quick may propose an alternative while the old vector is unknown.
    need(st.arm=='quick' or old=='MISS','replacement without a negative')
    for model,g,e in [('code',first,energies),('base',base,[])]:
        for slope in (100,99):
            answer=replace(st,x,g,slope)
            if test(g,e,answer)=='PASS':
                return old,model+('_mean' if slope==100 else '_tilted'),payload(answer)
    return old,'HOLD',None

class Proposer:
    def __init__(self,st):
        self.st=st;self.solver=None;self.cost=Counter()
    def __call__(self,x):
        if self.solver is None:
            from delta import Delta
            standard_columns(self.st)
            self.solver=Delta(self.st)
            s=self.solver
            self.cost.update(key_dictionaries=1,dictionary_bytes=sum(a.nbytes for a in
                (s.table,s.inverse,s.w,s.sparse.data,s.sparse.indices,s.sparse.indptr))+
                (s.x.nbytes+s.y.nbytes if s.paired else 0))
        d=self.solver
        used=0
        for slot,ids,co in d.propose(x.R,LADDER_KEEP[-1],LADDER_KEEP,ols=True):
            self.cost['scored_dictionaries']+=d.searches-used
            self.cost['columns_scored']+=(d.searches-used)*len(d.table)
            used=d.searches
            yield slot,ids,co

def trial(st,asks,seal,solver,read):
    rows=[];traces=[]
    for (key,u,d),x in zip(asks,st.queries(asks),strict=True):
        need(key==x.key,'question binding')
        uid=query_identity(seal,x,u,d)
        hist=[]
        def fetch(y):
            if solver is not None:source=solver(y)
            else:
                idx,steps=next(read)
                need(idx==uid,'witness and input mismatch')
                source=iter(steps)
            for slot,idxs,coeff in source:
                hist.append([slot,idxs,coeff])
                yield slot,idxs,coeff
        detail={}
        old,role,words=score(st,x,fetch,detail)
        if hist:traces.append([uid,hist])
        need((role=='HOLD')==(words is None),'missing delivery')
        if words:readhex(words)
        prior=payload(x.Z)
        need((old!='MISS' or words!=prior) and (old!='PASS' or words==prior),'frozen decision')
        rows.append(dict(key=x.key,id=uid,seal=seal,old_hex=prior,original=old,method=role,hex=words,**detail))
    return rows,traces

def corpus(scope,seeds):
    need(scope in ('known','extension','all'),'scope')
    if scope in ('known','all'):
        yield from blocks('main')
        yield from blocks('sensitivity')
    if scope in ('extension','all'):
        yield from blocks('extension',json.loads(Path(seeds).read_text()))
def run(source,out,scope,arm,witness=None,seeds=SEED_PATH):
    out.mkdir(mode=0o700)
    poly=coeffs(source)
    if witness:
        raw=gzip.decompress(witness.read_bytes())
        existing=iter(map(json.loads,raw.splitlines()))
    else:existing=None
    trials=[];certs=[];proofs=[];times=[]
    for k,rows,qs in corpus(scope,seeds):
        start=time.process_time_ns()
        st=table(rows,poly,arm)
        after=time.process_time_ns()
        meta=identity(st);t=time.process_time_ns()
        solver=Proposer(st) if existing is None else None
        records,w=trial(st,qs,meta['seal'],solver,existing)
        stop=time.process_time_ns()
        trials+=records;proofs+=w
        certs.append(dict(key=k,**meta))
        times.append(dict(key=k,seal_ns=after-start,fingerprint_ns=t-after,
                     trial_ns=stop-t,**(solver.cost if solver else {})))
    content=jlines(proofs)
    if witness is not None:need(next(existing,None) is None and content==raw,'incomplete or unconsumed proof')
    save(out/'decisions.jsonl',jlines(trials));save(out/'states.jsonl',jlines(certs))
    save(out/'witness.jsonl.gz',gzip.compress(content,mtime=0))
    dump(out/'timing.json',times)
    print(scope,arm,len(trials),'proofs',len(proofs),'delivery',Counter(t['method'] for t in trials),
          'original',Counter(t['original'] for t in trials),'sha',sha(jlines(trials)),flush=True)

if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4],
        Path(sys.argv[5]) if len(sys.argv)>5 else None)
