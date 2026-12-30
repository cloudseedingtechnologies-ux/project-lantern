"""Alternative proposal. Full pivoted QR on the paired moment differences.
Float arithmetic suggests columns. Only interpolate.proof authorizes a result."""
import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run
import interpolate as ref
import numpy as np
from scipy.linalg import qr, solve_triangular
def plan(L,st):
    ref.need(ref.available(st),'paired')
    if st.columns is None:L.standard_columns(st)
    n=len(st.pairs)
    A=np.zeros((n,6489),dtype=np.float64,order='F')
    w={i:(k,1) for k,(i,j) in enumerate(st.pairs)}
    w.update({j:(k,-1) for k,(i,j) in enumerate(st.pairs)})
    for slot,col in enumerate(st.columns):
        for i,v in col:
            k,sgn=w[i];A[k,slot]+=sgn*v
    info=dict(features=A.shape[1],physical_nonzeros=sum(map(len,st.columns)),
        difference_nonzeros=int(np.count_nonzero(A)),matrix_bytes=A.nbytes,blocks=[n])
    del w
    # Unit columns would give very small columns the same priority. Prefer
    # somewhat larger pivots to keep integer coefficients representable.
    scales=np.sqrt(np.maximum(1.,np.linalg.norm(A,axis=0)))
    A/=scales
    (h,tau),R,piv=qr(A,mode='raw',overwrite_a=True,pivoting=True,check_finite=True)
    r=R[:,:n].copy()
    rank=int(np.count_nonzero(abs(np.diag(r))>1e-9))
    info.update(rank_covered=rank,remaining=n-rank)
    # Apply reflectors without materializing the remaining 6489 columns of Q.
    return (np.tril(h[:,:n],-1)+np.eye(n),tau,r,piv[:n],scales[piv[:n]]),None,info
def propose(st,x,info):
    if info[2]['remaining']:return None,'incomplete basis'
    v,tau,R,s,c=info[0]
    y=np.array([(x.R[i]-x.R[j])/(1<<35) for i,j in st.pairs])
    for i,t in enumerate(tau):
        w=v[i:,i];y[i:]-=w*(t*(w@y[i:]))
    a=solve_triangular(R,y)/c
    if not np.isfinite(a).all():return None,'non-finite proposal'
    ids=[];co=[]
    for j,z in zip(s,a,strict=True):
        t=round(float(z))
        if t:ids.append(int(j));co.append(t)
    return [ids,co],'complete'
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('python3 -IB pivot.py VERIFIED_RELEASE NEW_DIRECTORY')
    run.q.plan=plan;run.q.propose=propose
    run.compute(*map(Path,sys.argv[1:]))
