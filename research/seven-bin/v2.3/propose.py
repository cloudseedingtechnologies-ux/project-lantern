"""Untrusted numerical proposals only. The pure-integer checker accepts any coefficients."""
import sys,os
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[v]='1'
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s, numpy as np
import scipy.linalg as la
import gzip,json,time
def run(v22,dest):
    s.load(v22)
    with gzip.GzipFile(filename=str(dest),mode='xb',compresslevel=5,mtime=0) as file:
        for bank,qs in s.blocks():
            n=len(bank.hist);cols=len(bank.Z)
            f=np.zeros((n,cols),dtype=np.float64)
            for i,(a,b) in enumerate(bank.hist):
                for j,w in s.addr(a,b,bank.slots).items():f[i,j]=w
            weights=np.sqrt(list(bank.hist.values()))
            scales=np.asarray(s.scales()[:cols],dtype=np.float64)
            f*=weights[:,None]/scales
            target=np.array([item[-1] for k,item in qs],dtype=np.float64).T*weights[:,None]
            def put(a):file.write((json.dumps(a,separators=(',',':'))+'\n').encode())
            for arm,end in [('mixed',cols),('old',s.BASE)]:
                q,r,p=la.qr(f[:,:end],mode='economic',pivoting=True,check_finite=True)
                rank=int(np.sum(abs(r.diagonal())>1.e-9))
                pivots=[int(x) for x in p[:rank]]
                put([list(qs[0][0][:3]),arm,n,rank,pivots])
                y=q.T@target
                for level in s.levels(n):
                    k=min(level,rank)
                    co=la.solve_triangular(r[:k,:k],y[:k,:])/scales[p[:k],None] if k else np.empty((0,len(qs)))
                    # Shift right 35 bits before saving. Integer checker charges every rounding.
                    co=np.rint(co/2**35)
                    s.need(abs(co).max(initial=0)<2**62,'range')
                    put([level,co.astype('int64').T.tolist()])
                print(qs[0][0][:3],arm,n,rank,sum(x>=s.BASE for x in pivots),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
