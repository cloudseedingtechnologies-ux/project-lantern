"""Independent, forward-only proposal generator for the original 1728 fixed queries.

The approximate QR search never decides a result. Exact-prefix replay is separate.
"""
import os,sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed import *
import numpy as np
import scipy
from scipy.sparse import csr_matrix
from scipy.linalg import solve_triangular
from trigger import Trigger
from tilt import TiltTrigger
from caps import fused

class Plan:
    def __init__(self,st,center=True,mirror=False):
        n=len(st.m)
        self.w=np.sqrt(st.m)
        self.pair=st.sw
        self.mean=center
        self.n=st.n
        self.limit=n
        if self.pair:
            self.i,self.j=map(np.array,zip(*st.pairs))
            self.factor=math.sqrt(st.geo.LT/st.geo.LD)
            if mirror:self.factor=max(.001,min(1.,self.factor))
            self.L=st.geo.LD
            self.u=np.zeros(n)
            self.u[n//2:]=self.w[self.i]*math.sqrt(2/st.n)
            if self.factor==0:
                self.limit=n//2
                self.u=self.u[:n//2]
        else:
            self.u=self.w/math.sqrt(st.n)
            self.L=st.geo.L
        # Elide any all-zero columns. Keep their true moment identities.
        sparse=[(j,c) for j,c in enumerate(st.columns) if c]
        raw=np.zeros((len(sparse),n))
        for j,(_,column) in enumerate(sparse):
            for i,v in column:raw[j,i]=v
        raw=self.orient(raw)
        v=raw@self.u if center else np.zeros(len(sparse))
        normsq=np.einsum('ij,ij->i',raw,raw)
        den=np.linalg.norm(raw,axis=1) if mirror else np.sqrt(np.maximum(0,normsq-v*v))
        ids=np.flatnonzero(den>1.e-7*np.sqrt(normsq))
        self.cols=np.array([sparse[k][0] for k in ids])
        self.scale=1/den[ids]
        self.v=v[ids]*self.scale
        self.raw=csr_matrix(raw[ids]*self.scale[:,None])
        self.nbytes=sum(a.nbytes for a in [self.cols,self.v,self.scale,self.u,self.w,self.raw.data,self.raw.indices,self.raw.indptr])
        if self.pair:self.nbytes+=self.i.nbytes+self.j.nbytes
    def orient(self,x):
        x=x*self.w
        if not self.pair:return x
        delta=x[...,self.i]-x[...,self.j]
        if not self.factor:return delta
        return np.concatenate((delta,self.factor*(x[...,self.i]+x[...,self.j])),axis=-1)
    def av(self,x):
        return self.raw.dot(x)-self.v*np.dot(self.u,x)
    def inputs(self,query):
        # Same center as used on every dictionary column.
        v=self.orient(np.asarray(query.R,dtype='float64')/C)
        if self.mean:v-=self.u*np.dot(v,self.u)
        radius=160*self.n*query.D*math.sqrt(sq(query.Z))
        c=K*C*math.sqrt(self.n*self.L)/max(1.,radius)
        return v,c
    def uncertainty(self,t,c):
        if not self.pair:return c*np.linalg.norm(t)
        if not self.factor:return c*.5*np.linalg.norm(t)
        mid=len(t)//2
        return c*.5*(np.linalg.norm(t[:mid])+np.linalg.norm(t[mid:]))

class PathSolver:
    def __init__(self,plan,q,limit,ols=True):
        self.plan=plan
        self.t,self.c=plan.inputs(q)
        self.ols=ols
        self.ids=[];self.piv=[];self.score_calls=0;self.denom_calls=0;self.skips=0
        self.lim=min(plan.limit,limit)
        self.den2=np.ones(len(plan.v))
        self.blocked=np.zeros(len(plan.v),dtype=bool)
        self.Q=np.empty((len(self.t),self.lim),order='F')
        self.rr=np.zeros((self.lim,self.lim),order='F')
        self.y=np.empty(self.lim)
        self.nbytes=sum(p.nbytes for p in (self.Q,self.rr,self.y,self.blocked,self.den2,self.t))
    def uncertainty(self):
        return self.plan.uncertainty(self.t,self.c)
    def add(self):
        k=len(self.ids)
        if k>=self.lim:return False
        plan=self.plan
        v=plan.av(self.t)
        self.score_calls+=1
        s=v*v
        if self.ols:
            s/=np.maximum(self.den2,1e-16)
            s[self.den2<=1e-16]=0
        s[self.blocked]=0
        while True:
            j=int(np.argmax(s))
            if s[j] <1.e-28:return False
            self.blocked[j]=True
            start,end=plan.raw.indptr[j:j+2]
            x=(-plan.v[j])*plan.u
            x[plan.raw.indices[start:end]]+=plan.raw.data[start:end]
            cols=self.Q[:,:k]
            a=cols.T@x
            x-=cols@a
            b=cols.T@x
            x-=cols@b
            w=np.linalg.norm(x)
            if w>1.e-9:break
            self.skips+=1;s[j]=0
        self.rr[:k,k]=a+b;self.rr[k,k]=w
        x/=w
        self.Q[:,k]=x
        self.y[k]=np.dot(self.t,x)
        self.t-=x*self.y[k]
        self.ids.append(j);self.piv.append(int(plan.cols[j]))
        if self.ols:
            u=plan.av(x);self.den2-=u*u;self.denom_calls+=1
        return True
    def coeffs(self,step=None):
        n=len(self.ids)
        z0=self.y[:n] if step is None else self.y[:n]+step
        x=solve_triangular(self.rr[:n,:n],z0,check_finite=False)
        z=np.rint(x*self.plan.scale[self.ids]*(1<<50))
        need(np.isfinite(z).all() and np.max(np.abs(z),initial=0)<(1<<62),'coefficient bound')
        return [int(i) for i in z]

def attempt(st,plan,q,start_status,opt,account,cache):
    proof=[];piv=[];status=start_status
    zero=status!='HOLD'
    if not zero:
        s0=clock();sr=PathSolver(plan,q,opt['limit'],opt['ols']);t=clock()
        account['search_s']+=t-s0
        account['peak_scratch_bytes']=max(sr.nbytes,account['peak_scratch_bytes'])
        cls=TiltTrigger if opt.get('tilt') else Trigger
        trig=cls(st,sr,q,cache,account) if opt.get('trigger') else None
        target=opt['threshold']
        events=opt.get('rungs',None)
        for level in range(1,sr.lim+1):
            done=not sr.add()
            if done and len(sr.ids)==(proof[-1][0] if proof else 0):break
            step=None
            if not done and (level<sr.lim or opt.get('tilt')):
                if trig is not None:
                    ready=trig.predicted(opt.get('pad',1.e-5))
                    if not ready and level<sr.lim:continue
                    step=getattr(trig,'step',None)
                    if step is not None:account['tilted_proofs']+=1
                elif events is not None:
                    if level not in events:continue
                elif sr.uncertainty()>target:continue
            co=sr.coeffs(step);piv=sr.piv
            proof.append([len(piv),co])
            t2=clock();account['search_s']+=t2-t
            status=adjudicate(st,q,piv,co,opt.get('guard','resolvent'))
            t=clock();account['proof_s']+=t-t2
            if status!='HOLD' or done:break
            target=min(target,sr.uncertainty())*opt['decay']
        else:pass
        if done:account['exhausted']+=1
        account.update(dict(pivots=len(piv),score_matvecs=sr.score_calls,deflation_matvecs=sr.denom_calls,
                            collinear_skipped=sr.skips,triangular_solves=len(proof)))
    key,hexword=rowkey(q)
    path=[0]+[l for l,c in proof]
    return dict(key=key,hex=hexword,status=status,k=path[-1],cost=sum(path),path=path),[key,piv,proof]

def run(src,out,opt,only=None):
    out.mkdir(mode=0o700)
    start=clock()
    records=[];proofs=[];times=[];total=Counter()
    poly=coeffs(src)
    for prefix,rs,asks in blocks('main'):
        if only and prefix not in only:continue
        t0=clock();st=(fused if opt.get('fused') else Bank)(rs,poly);t1=clock()
        if opt['refined'] and not opt.get('fused'):refined(st)
        t2=clock()
        queries=list(st.queries(asks));t3=clock()
        starts=[adjudicate(st,q,[],[],opt.get('guard','resolvent')) for q in queries]
        t4=clock()
        plan=Plan(st,opt['center'],opt.get('mirror',False)) if 'HOLD' in starts else None
        t5=clock();count=Counter();cache={}
        local=dict(opt,ols=(not st.sw and len(st.m)>240)) if opt.get('hybrid') else opt
        for q,zero in zip(queries,starts,strict=True):
            r,w=attempt(st,plan,q,zero,local,count,cache)
            records.append(r);proofs.append(w)
        t6=clock()
        if plan:
            count['sparse_entries']=int(plan.raw.nnz)
            count['sparse_columns']=int(plan.raw.shape[0])
            count['sparse_bytes']=int(plan.nbytes)
            count['matvec_entries']=(count['score_matvecs']+count['deflation_matvecs'])*count['sparse_entries']
        count.update(dict(base_seal_s=t1-t0,refine_s=t2-t1,base_queries_s=t3-t2,zero_proofs_s=t4-t3,
                          dictionary_s=t5-t4,total_s=t6-t0))
        times.append([prefix,dict(count)])
        total.update(count)
        print(prefix,'max',max(r['k'] for r in records[-72:]),'sum',sum(r['cost'] for r in records[-72:]),
              dict(Counter(r['status'] for r in records[-72:])),flush=True)
    log=dict(options=opt,python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
             timing=times,tally=dict(total),cpu_s=clock()-start)
    if only:
        dump(out/'partial.json',records);dump(out/'log.json',log)
    else:finish(out,records,log,proofs)


def policy(kind):
    settings=dict(ols='omp' not in kind,refined=True,limit=320,center='uncentered' not in kind,threshold=.84,decay=.35)
    if 'coarse' in kind:settings['rungs']=[4,16,48,112,208,288,320]
    if 'old' in kind:settings['rungs']=list(LADDER)
    if 'trigger' in kind:settings.update(trigger=True,pad=1.e-5,limit=272)
    if 'tilt' in kind:settings.update(trigger=True,tilt=True,pad=1.e-5,limit=240)
    if kind=='mirror':settings.update(ols=False,refined=False,center=False,mirror=True,rungs=list(LADDER),guard='legacy')
    if 'fused' in kind:settings.update(fused=True)
    if 'hybrid' in kind:settings.update(hybrid=True)
    return settings


if __name__=='__main__':
    os.umask(0o077)
    only=[('plain','signed',512),('plain','paired',512),('initial','paired',512)] if 'hard' in sys.argv[3] else None
    run(Path(sys.argv[1]),Path(sys.argv[2]),policy(sys.argv[3]),only)
