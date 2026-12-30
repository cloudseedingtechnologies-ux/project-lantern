"""Untrusted QR proposal reconstruction for Cobalt's sensitivity comparison only.
This optional tool writes a new witness and never edits the producer's archive.
"""
import os, sys, json, time, gzip
from pathlib import Path
for e in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[e]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import scipy
from scipy.sparse import csr_matrix
from scipy.linalg import solve_triangular
from guards import *
from intake import need,save,dump

class OrderedFit:
    def __init__(self,st):
        h=len(st.keys)
        cols=np.zeros((len(st.columns),h),dtype='float64')
        for k,column in enumerate(st.columns):
            for i,a in column:cols[k,i]=a
        self.x,self.y=map(np.array,zip(*st.pairs))
        self.factor=max(.001,math.sqrt(st.geo.LT/st.geo.LD))
        self.w=np.sqrt(st.m)
        self.table=self.planes(cols)
        self.inverse=1/np.maximum(np.linalg.norm(self.table,axis=1),1.e-80)
        self.table*=self.inverse[:,None]
        self.sparse=csr_matrix(self.table)
    def planes(self,x):
        x=x*self.w
        return np.concatenate((x[...,self.x]-x[...,self.y],self.factor*(x[...,self.x]+x[...,self.y])),axis=-1)
    def propose(self,r,limit):
        # Greedy normalized correlation, modified residual with a twice-projected new vector.
        t=self.planes(np.asarray(r,dtype='float64'))/float(C)
        chosen=[];Q=np.zeros((len(r),limit),order='F');tri=np.zeros((limit,limit),order='F')
        inactive=np.zeros(len(self.table),dtype=bool);response=np.zeros(limit)
        for goal in levels(len(r)):
            if goal>limit:break
            while len(chosen)<goal:
                dots=np.abs(self.sparse.dot(t));dots[inactive]=0
                j=int(dots.argmax())
                if dots[j]<1.e-14:break
                inactive[j]=True
                l=len(chosen);q=Q[:,:l];v=self.table[j].copy()
                z=q.T@v;v-=q@z;zz=q.T@v;v-=q@zz
                scale=np.linalg.norm(v)
                if scale<=1.e-10:continue
                tri[:l,l]=z+zz;tri[l,l]=scale
                Q[:,l]=v/scale
                response[l]=np.dot(Q[:,l],t);t-=Q[:,l]*response[l];chosen.append(j)
            count=len(chosen)
            w=solve_triangular(tri[:count,:count],response[:count]) if count else np.zeros(0)
            quant=np.rint(w*self.inverse[chosen]*(1<<50))
            need(np.isfinite(quant).all() and abs(quant).max(initial=0)<1<<62,'proposal coefficient')
            yield goal,chosen.copy(),[int(x) for x in quant]
            if count<goal:break

def generate(src,target):
    target.mkdir(mode=0o700)
    poly=coeffs(src)
    records=[];timing=[]
    for key,rows,asks in blocks('sensitivity'):
        # Construct and compare both physical orders, including full input identity.
        start=time.process_time()
        st=Bank(rows,poly,'cobalt','top')
        need(st.sw,'cohort scope')
        bank_time=time.process_time()
        solver=OrderedFit(st)
        index_time=time.process_time()
        for query in st.queries(asks):
            attempts=[]
            for slot,pivots,co in solver.propose(query.R,128):
                r,v=st.residual(query,pivots,co)
                f=fit(st,query,r,v)
                answer=legacy(st,query,f,query.Z)[0]
                attempts.append([slot,len(pivots),co])
                # Benchmark original and early exit paths separately in the receiver.
                if answer=='PASS':break
            records.append([query.key,pivots,attempts])
        timing.append([key,bank_time-start,index_time-bank_time,time.process_time()-index_time])
        print(key,len(records),flush=True)
    raw=b''.join((json.dumps(line,separators=(',',':'))+'\n').encode() for line in records)
    save(target/'cobalt_rebuilt.jsonl.gz',gzip.compress(raw,compresslevel=6,mtime=0))
    dump(target/'search_timing.json',dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,cpu_s=timing,content_sha256=sha(raw)))
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2]))
