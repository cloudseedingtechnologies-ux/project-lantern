"""Optional floating scheduler for pair_sum. Only integer decisions are authoritative."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'exactfit'))
from propose import Plan,PathSolver
import numpy as np
from pair_sum import *

class Schedule:
    def __init__(self,solver,sr,x):
        self.sr=sr;self.solver=solver;self.e=solver.account
        st=solver.st
        idx=st.side;self.un=idx.units
        self.threshold=(.955 if st.target==10 else
             (.994*(9.9/st.target-.039))**2)
        self.U=np.asarray(x.Z,dtype='float64')
        self.radius=160.*st.n*x.D*math.sqrt(sq(x.Z))
        if not self.radius:return
        self.U=self.U/np.linalg.norm(self.U)
        h,_=idx.estimate(st,x.R,x.Vq)
        self.e['proposal_delta_sweeps']+=int(idx.paired)
        self.b=np.array([(K*v-1600*idx.units*st.n*x.D*z)/(self.radius*self.un)
                     for v,z in zip(h.hat,x.Z)])
        self.c0=K*C*math.sqrt(st.n)/(self.un*self.radius)
        self.factor=K*C/(self.un*self.radius)
        self.G=solver.float_gram
        self.L=idx.L[0]
        self.Y=np.empty((sr.lim,64));self.next=0
        self.e['peak_schedule_bytes']=max(self.e['peak_schedule_bytes'],self.Y.nbytes+self.G.nbytes)
    def approx(self,b,c,strict,allow):
        self.e['directional_tries']+=1
        b2=b@b;extra=self.L*c*c
        gb=self.G@b
        m=max(0.,b@gb)
        h=c*math.sqrt(m)
        # Refuse to request an early strict proof unless a new output is plausible too.
        alt=self.U+.1*b
        if ((strict or b2-h>1.00001*math.sqrt(b2)) and
                extra<self.threshold*(alt@alt)):return True
        if strict:return False
        if b2+2*h+extra<.99999:return True
        if not allow or not c or not m:return False
        m2=gb@gb;d=math.sqrt(m)
        for _ in range(3):
            den=self.L*c+d
            if b2+c*den+c*(m*d+c*m2)/(den*d)<.99999:return True
            d=math.sqrt(max(0.,m2+(self.L*m-m2)*(d/den)**2)/self.L)
            if not d:break
        return False
    def test(self,strict):
        if not self.radius:return False,None
        sr=self.sr;length=len(sr.ids)
        v=np.linalg.norm(sr.t)
        c=v*self.c0
        if c*math.sqrt(self.L)>1.7 and not self.next:return False,None
        # Re-express only the already-selected moment columns in the QR basis.
        while self.next<length:
            k=self.next
            y=self.solver.column(sr.piv[k])*(self.factor*sr.plan.scale[sr.ids[k]])
            y-=sr.rr[:k,k]@self.Y[:k]
            y/=sr.rr[k,k]
            self.Y[k]=y;self.b+=sr.y[k]*y
            self.e['moment_projection_products']+=64*k
            self.next+=1
        if self.approx(self.b,c,strict,True):return True,None
        if strict:return False,None
        y=self.Y[:length];angle=y@self.b;norm=np.linalg.norm(angle)
        if not norm:return False,None
        angle/=norm;step=y.T@angle
        sign=1. if self.b@self.b>1 else -1.
        self.e['tilt_projection_products']+=128*length
        for w in (.375,.75,1.125):
            scale=w*v*sign
            if self.approx(self.b+scale*step,c*math.sqrt(1+w*w),False,True):
                return True,scale*angle
        return False,None

class Search:
    def __init__(self,st,limit):
        self.st=st;self.limit=limit;self.plan=None;self.cache={};self.account=Counter()
    def column(self,j):
        a=self.st
        self.account['moment_reads']+=1
        if j not in self.cache:
            mass,*u=unpack(a.blobs[j],65)
            if not a.side.paired:arr=[a.n*v-mass*t for v,t in zip(u,a.U)]
            else:
                arr=[2*a.n*v for v in u]
                for i,x in a.columns[j]:
                    k,d=self.idx[i]
                    if d:arr[k]-=a.n*a.m[i]*x*d
            self.cache[j]=np.asarray(arr,dtype='float64')
        return self.cache[j]
    def prepare(self):
        st=self.st
        if st.columns is None:standard_columns(st)
        # Zero sum-mode weight is correct because the pair sum is known exactly.
        # The ordinary branch uses the full centered metric.
        ctx=SimpleNamespace(m=st.m,sw=st.side.paired,
            geo=Geometry([],[],[],st.geo.L,st.geo.LD,0),pairs=st.pairs,columns=st.columns,n=st.n)
        self.plan=Plan(ctx,True)
        self.float_gram=np.asarray(st.side.cov[0],dtype='float64')
        self.account['dictionary_bytes']=self.plan.nbytes
        if st.side.paired:
            self.account['proposal_delta_sweeps']+=1
            self.idx=[None]*len(st.m)
            for (i,j),d in zip(st.pairs,st.side.deltas,strict=True):
                self.idx[i]=self.idx[j]=((d-1)%64,1 if 0<d<=64 else -1 if d>64 else 0)
    def propose(self,x,state):
        if state['hex'] is not None or state['kind']!='bounded':return [],[]
        if self.plan is None:self.prepare()
        sr=PathSolver(self.plan,x,self.limit,True);steps=[]
        trig=Schedule(self,sr,x)
        for k in range(sr.lim):
            done=not sr.add()
            if done and (not sr.ids or (steps and steps[-1][0]==len(sr.ids))):break
            ready,step=trig.test(state['original']=='MISS')
            if not ready and not done and len(sr.ids)<sr.lim:continue
            co=sr.coeffs(step);steps.append([len(co),co])
            self.account['tilted_proofs']+=int(step is not None)
            grade(self.st,x,state,*self.st.residual(x,sr.piv,co))
            if state['hex'] is not None or done:break
        self.account['peak_scratch_bytes']=max(self.account['peak_scratch_bytes'],sr.nbytes)
        self.account['scored_dictionaries']+=sr.score_calls
        self.account['fitted_queries']+=1
        self.account['columns_scored']+=sr.score_calls*len(self.plan.cols)
        self.account['sparse_products']+=(sr.score_calls+sr.denom_calls)*int(self.plan.raw.nnz)
        self.account['pivot_count']+=len(sr.ids)
        self.account['collinear_skips']+=sr.skips
        return sr.piv,steps
    def tally(self):
        return dict(self.account,distinct_moments=len(self.cache))
