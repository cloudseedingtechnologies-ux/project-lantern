"""Replace one feature at a time. The scalar search cannot grant a verdict."""
import sys,os,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import lantern as L
from angle_search import Pilot,PathSolver,Hint,np
from weighted_search import WeightedPilot
from scipy.linalg import solve_triangular
import itertools
def initialize(st,x):
    from mass import begin_mass
    if st.arm=='weighted4':
        b,e,f=begin_mass(st,x);solver=WeightedPilot(st)
    else:
        b,e,f=L.begin(st,x);solver=Pilot(st)
    L.need(not b['hex'] and e is not None and len(st.side.cov)==1,'need a single unresolved block')
    solver.prepare(e)
    return solver,b,e,f
def seed(plan,x,limit):
    sr=PathSolver(plan,x,limit,True)
    while sr.add():pass
    return sr.ids
def make_matrix(plan):
    return plan.raw.toarray()-np.outer(plan.v,plan.u)
def fit(X,chosen,y):
    z=X[chosen].T
    Q,R=np.linalg.qr(z,mode='reduced')
    if np.min(np.abs(np.diag(R)))<1.e-9:return
    t=Q.T@y
    res=y-Q@t
    inv=solve_triangular(R,np.eye(len(t)),check_finite=False)
    dual=inv@Q.T
    n=np.linalg.norm(dual,axis=1)
    return Q,R,t,res,inv@t,dual/n[:,None],n
def moves(X,chosen,sol):
    Q,R,t,res,coeff,dual,scale=sol
    # Coordinates along each deletion's unit direction.
    theta=coeff/scale
    cross=X@dual.T
    sqden=np.maximum(0.,np.einsum('ij,ij->i',X,X)-np.sum((X@Q)**2,axis=1))
    available=sqden[:,None]+cross**2
    score=((X@res)[:,None]+cross*theta[None,:])**2/np.maximum(1.e-15,available)-theta[None,:]**2
    score[available<1e-11]=-np.inf
    score[chosen,:]=-np.inf
    k=int(np.argmax(score));j,i=divmod(k,len(chosen))
    return float(score[j,i]),i,j
def integer(plan,ids,c):
    z=np.rint(c*plan.scale[ids]*(1<<50))
    if not (np.isfinite(z).all() and max(abs(z))<1<<62):return
    return [int(plan.cols[k]) for k in ids],[int(t) for t in z]
def grade(st,x,b,e,p,w):
    f,a=L.regional(st,x,*st.residual(x,p,w),e)
    t=b.copy()
    L.step(st,x,t,f,a)
    return t
def solve(st,x,k=128,tries=35):
    solver,b,e,f=initialize(st,x)
    plan=solver.plan
    ids=seed(plan,x,k);X=make_matrix(plan)
    y=plan.inputs(x)[0];seen=[];tests=0
    for step in range(tries+1):
        facts=fit(X,ids,y)
        if facts is None:break
        Q,r,t,res,c,dual,scale=facts
        margin=np.linalg.norm(res)
        if seen and margin>=seen[-1][-1]*(1-1.e-10):break
        seen.append([step,len(ids),float(margin)])
        pc=integer(plan,ids,c)
        if pc:
            outcome=grade(st,x,b,e,*pc);tests+=1
            if outcome['hex']:
                return *pc,outcome,seen,tests
        gain,i,j=moves(X,ids,facts)
        if gain<=max(1.e-34,margin**2*1.e-10):break
        ids[i]=j
    return None,None,None,seen,tests
