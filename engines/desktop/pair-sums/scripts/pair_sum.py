"""Exact, centered receiver retaining only a sum symbol per qualifying pair.
One active Gram, D64 dictionary and at most 64 mixed feature slots.
"""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from receiver import *
LIMIT=256

class SumIndex:
    """No coded value table. Delta 0 or signed unit. Otherwise store no deltas."""
    def __init__(self,vs,st):
        good=[delta_byte(vs[i],vs[j]) for i,j in st.pairs] if st.sw else []
        self.paired=bool(good) and None not in good
        self.deltas=bytes(good) if self.paired else b''
        self.bits=0;self.codes=()
        self.units=2 if self.paired else 1
        self.L=[st.geo.LD if self.paired else st.geo.L];self.cross=[]
        self.nbytes=len(self.deltas)
        self.cov=[st.geo.D if self.paired else st.geo.G]
    def estimate(self,st,res,Vf):
        n=st.n
        if self.paired:
            q=n*sum(st.m[i]*(res[i]-res[j])**2 for i,j in st.pairs)
            hat=[2*n*x for x in Vf]
            for (i,j),d in zip(st.pairs,self.deltas,strict=True):
                if d:hat[(d-1)%64]+=n*st.m[i]*(res[i]+res[j])*(1 if d<=64 else -1)
        else:
            a=dot(res,st.m)
            q=n*sum(m*x*x for m,x in zip(st.m,res))-a*a
            hat=[n*x+a*u for x,u in zip(Vf,st.U)]
        need(q>=0,'energy')
        return Bundle(hat,ceilroot(q*self.L[0]),self.units),[q]

def create(rs,poly,dictionary='top',target=10):
    st=Bank(rs,poly,'canonical',dictionary,side=SumIndex,upper=spectral_cap)
    need(type(target)==int and 10<=target<=200,'quality target')
    st.target=target
    st.arm='sum' if dictionary=='top' else 'base_sum'
    if not st.side.paired:st.pairs=[]
    reduce_geo(st)
    return st

def bind(st):
    # Per-coordinate magnitudes <=16 and n<=1024 imply diagonal bounds
    # n^2*256 for G and (n^2/2)*32^2 for the pair difference Gram.
    body=b''.join(scaled_int(a,4) for i,row in enumerate(st.side.cov[0]) for a in row[:i+1])
    slots=sorted(st.slots.items(),key=lambda p:p[1])
    spec=b''.join(bytes(coords) for coords,idx in slots)
    # Reuse the canonical state identity format with no residual matrix.
    saved=st.side.cov
    try:
        st.side.cov=None
        meta=identity(st)
    finally:st.side.cov=saved
    data=meta['ordered_components']
    data['Gram']=[len(body),sha(body)]
    data['mixed_slot_ids']=[len(spec),sha(spec)]
    meta.update(seal=phash([st.arm,data,st.target]),matrix_count=1,entries=len(st.side.deltas),slots=len(slots),target=st.target)
    return meta

def quality(st,x,f,z,p):
    """Certify the delivered rounded vector at 1/p by a separate sufficient test."""
    n=st.n;u=f.units;D=x.D
    k=(p*p-1)*S;v=16*p*p*n
    b=sq([k*t-v*u*D*w for t,w in zip(f.hat,z,strict=True)])
    # |sum e| multiplies u(k U - 16 p^2 n Z).
    m=n*E*u*ceilroot(sq([k*a-v*w for a,w in zip(st.U,z,strict=True)]))
    rad=isqrt((16*p*n*u*(D-n*E))**2*sq(z))
    rem=m+k*(f.rem+u*ceilroot((n*E)**2*st.geo.L))
    return rad>=rem and b<=(rad-rem)**2

def start(st,x):
    exact=exact_group(st,x)
    if exact and exact!='no_exact':
        old,role,h,_=finish_exact(x,exact)
        if h and old=='MISS' and verdict(readhex(h),exact[0],exact[1],st.target)!='PASS':role,h='HOLD',None
        return dict(original=old,method=role,hex=h,initial=old,kind=exact[2],gram_tests=0,rescue_tests=0,
                    delta_sweeps=int(exact[2]=='paired_zero'))
    state=dict(original='HOLD',method='HOLD',hex=None,kind='bounded',gram_tests=0,rescue_tests=0,
               delta_sweeps=int(exact=='no_exact'))
    grade(st,x,state,x.R,x.Vq)
    state['initial']=state['original']
    return state

def grade(st,x,state,r,Vf):
    need(state['hex'] is None,'extra proof after delivery')
    state['delta_sweeps']+=int(st.side.paired)
    f,e=st.side.estimate(st,r,Vf)
    def guard(z):
        z0,h=secondary(st,x,f,z,e,2)
        state['gram_tests']+=int(h>0);state['rescue_tests']+=int(h==2)
        return z0
    if state['original']=='HOLD':state['original']=guard(x.Z)
    if state['original']=='PASS':
        state.update(method='old',hex=payload(x.Z))
    elif state['original']=='MISS':
        if st.target!=10:
            p=st.target
            for a in (p*p,p*p-1):
                z=tuple(cast(a*v,16*p*p*st.n*x.D*f.units) for v in f.hat)
                if quality(st,x,f,z,p):
                    need(z!=x.Z and guard(z)=='PASS','strict recheck')
                    state.update(method='moment_mean' if a==p*p else 'moment_tilted',hex=payload(z))
                    break
            return
        for slope in (100,99):
            z=replace(st,x,f,slope)
            if guard(z)=='PASS':
                need(z!=x.Z,'negative delivery')
                state.update(method='moment_mean' if slope==100 else 'moment_tilted',hex=payload(z))
                break

def receive(st,x,state,ids,attempts,limit):
    need(type(ids) is list and type(attempts) is list and len(ids)==len(set(ids))<=min(limit,len(st.m)),
         'support count')
    last=0
    for k,co in attempts:
        need(type(k)==int and type(co) is list and len(co)==k and last<k<=len(ids),'rung')
        if st.columns is None:standard_columns(st)
        grade(st,x,state,*st.residual(x,ids[:k],co))
        last=k
    need(last==len(ids),'unreported search support')
    return state

def pipeline(src,out,scope,witness=None,limit=LIMIT,seeds=SEED_PATH,dictionary='top',target=10):
    out.mkdir(mode=0o700);poly=coeffs(src)
    where=iter(map(json.loads,gzip.decompress(witness.read_bytes()).splitlines())) if witness else None
    trials=[];proofs=[];certs=[];times=[]
    if where is None:from sum_search import Search
    for k,rows,qs in corpus(scope,seeds):
        t0=time.process_time_ns()
        st=create(rows,poly,dictionary,target)
        t1=time.process_time_ns()
        meta=bind(st);certs.append(dict(key=k,**meta))
        t2=time.process_time_ns()
        solver=Search(st,limit) if where is None else None
        for (key,u,d),x in zip(qs,st.queries(qs),strict=True):
            tag=query_identity(meta['seal'],x,u,d)
            state=start(st,x)
            status_at_zero=state['hex'] is not None
            if solver:
                ids,attempts=solver.propose(x,state)
            else:
                uid,ids,attempts=next(where)
                need(uid==tag,'input witness misbinding')
                receive(st,x,state,ids,attempts,limit)
            if state['hex']:readhex(state['hex'])
            proofs.append([tag,ids,attempts])
            trials.append(dict(key=key,id=tag,seal=meta['seal'],old_hex=payload(x.Z),pre=state['initial'],
                               terms=len(ids),attempted=sum(len(v) for _,v in attempts),
                               slots_used=sum(j>=6489 for j in ids),rungs=len(attempts),
                               cost_at_base=status_at_zero,code_bytes=len(st.side.deltas)*int(bool(state['delta_sweeps'])),code_passes=state['delta_sweeps'],
                               scratch_vector_bytes=0,**state))
        t3=time.process_time_ns()
        times.append(dict(key=k,seal_ns=t1-t0,fingerprint_ns=t2-t1,trial_ns=t3-t2,**(solver.tally() if solver else {})))
    raw=jlines(proofs)
    if witness:need(next(where,None) is None and raw==gzip.decompress(witness.read_bytes()),'unused proof rows')
    save(out/'decisions.jsonl',jlines(trials));save(out/'states.jsonl',jlines(certs))
    save(out/'witness.jsonl.gz',gzip.compress(raw,mtime=0))
    dump(out/'timing.json',times)
    for cohort in ('main','sensitivity','extension'):
        q=[x for x in trials if x['key'][0]!='permuted' and cohort==('main' if x['key'][0]!='original'
           else 'sensitivity' if x['key'][1]<24000 else 'extension')]
        if q:print(cohort,len(q),Counter(v['original'] for v in q),Counter(v['method'] for v in q),
                   'peak',max(v['terms'] for v in q),'total',sum(v['attempted'] for v in q),flush=True)
    print('sum',scope,sha(jlines(trials)),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    pipeline(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]) if len(sys.argv)>4 else None)
