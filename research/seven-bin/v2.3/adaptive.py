"""Untrusted adaptive search. Only verify_adaptive.py may grant credit."""
import os,sys,gzip,json
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from scipy.linalg import solve_triangular
from scipy.sparse import csr_matrix
import sketch as s,certify as cf
import verify_adaptive as va

class Greedy:
    def __init__(self,F,w,r):
        self.F=F
        self.vec=np.asarray(r,dtype='float64')*w/float(s.C)
        n=len(w)
        self.Q=np.zeros((n,n),order='F')
        self.R=np.zeros((n,n),order='F')
        self.blocked=np.zeros(F[0].shape[0],dtype=bool)
        self.pivots=[]
        self.response=np.zeros(n)
    def fit(self,k):
        F,Ft,sc=self.F
        n=len(self.pivots)
        while n<k:
            scores=np.abs(Ft@self.vec)
            scores[self.blocked]=0.
            j=int(np.argmax(scores))
            if scores[j]<1.e-14:break
            self.blocked[j]=True
            a=F[j].copy();L=self.Q[:,:n]
            u=L.T@a;a-=L@u
            extra=L.T@a;a-=L@extra
            norm=np.linalg.norm(a)
            if norm<=1.e-10:continue
            self.R[:n,n]=u+extra
            self.R[n,n]=norm
            a/=norm;self.Q[:,n]=a
            t=np.dot(a,self.vec);self.vec-=t*a;self.response[n]=t
            self.pivots.append(j);n+=1
        x=solve_triangular(self.R[:n,:n],self.response[:n])
        a=np.rint(x*sc[self.pivots]*2**50)
        s.need(np.isfinite(a).all() and abs(a).max(initial=0)<2**62,'solve')
        return self.pivots.copy(),a.astype('int64').tolist()

def run(v22,out,arms):
    s.load(v22)
    with gzip.GzipFile(filename=str(out),mode='xb',compresslevel=5,mtime=0) as h:
        for st,entries in s.blocks():
            ctx,mul,cases=cf.context(st,entries)
            cols=va.columns(st)
            n=len(mul)
            w=np.sqrt(mul)
            F=np.zeros((len(cols),n))
            for i,row in enumerate(cols):
                for t,c in row:F[i,t]=c
            F*=w
            sc=1./np.maximum(np.linalg.norm(F,axis=1),1.e-80)
            F*=sc[:,None]
            hist={}
            for arm in arms:
                end=len(cols) if arm=='mixed' else s.BASE
                X=F[:end],csr_matrix(F[:end]),sc
                for key,Z,R,target in cases:
                    gs=None;trial=[]
                    for k in va.levels(n):
                        if k:
                            if gs is None:gs=Greedy(X,w,R)
                            pivots,weights=gs.fit(k)
                        else:pivots=[];weights=[]
                        trial.append([k,len(pivots),weights])
                        info=va.eval_one(ctx,mul,st,cols,Z,R,target,pivots,weights)
                        if info[0] or len(pivots)<k:break
                    h.write((json.dumps([key,arm,pivots,trial],separators=(',',':'))+'\n').encode())
                    hist[arm, bool(info[0]),k]=hist.get((arm,bool(info[0]),k),0)+1
            print(entries[0][0][:3],hist,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
