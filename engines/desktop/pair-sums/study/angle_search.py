"""Floating orientation and proof scheduler for the post hoc direction trial."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'exactfit'))
from propose import Plan,PathSolver,np
from angle import *
from sum_search import Schedule

class Hint(Schedule):
    def __init__(self,solver,sr,x,f):
        self.sr=sr;self.solver=solver;self.e=solver.cost
        st=solver.st;self.un=st.side.units
        self.radius=160.*st.n*x.D*math.sqrt(sq(x.Z))
        if not self.radius:return
        self.length=math.sqrt(sq(x.Z))/S
        self.U=np.array(x.Z,dtype='float64')
        self.U/=np.linalg.norm(self.U)
        self.b=np.array([(K*t-1600*self.un*st.n*x.D*z)/(self.radius*self.un) for t,z in zip(f.hat,x.Z)])
        self.factor=K*C/(self.un*self.radius)
        self.c0=self.factor*(st.n if st.side.paired else math.sqrt(st.n))
        self.G=solver.A
        self.L=solver.L
        self.Y=np.empty((sr.lim,64));self.next=0
    def predicted(self,b,c,p):
        self.e['hints']+=1
        b2=b@b;gb=self.G@b;t=max(0.,b@gb)
        if b2+c*c*self.L+2*c*math.sqrt(t)<=.99999:return True
        if not c or not t or not self.L:return False
        w=gb@gb
        d=math.sqrt(t)
        for _ in range(3):
            den=c*self.L+d
            if b2+c*den+c*(t*d+c*w)/(den*d)<.99999:return True
            d=math.sqrt(max(0.,(w+(self.L*t-w)*(d/den)**2)/self.L))
            if not d:break
        return False
    def approx(self,b,c,strict,allow):
        if not strict and self.predicted(b,c,10):return True
        n2=b@b
        if not strict and (n2<1 or n2-c*math.sqrt(max(0.,b@(self.G@b)))<=1.00001*math.sqrt(n2)):return False
        # Only request a strict+replacement packet when the replacement also looks feasible.
        y=(100*self.U+10*b)/99.
        factor=10*(P*P-1)/(99*P)
        if c*c*self.L*factor**2>1.05*(y@y):return False
        for a in (1.,1.-1./P**2):
            guess=a*y*self.length
            _,ix=np.frexp(guess)
            binary=np.ldexp(np.ones(64),np.maximum(-133,ix-8))
            Z=np.rint(guess/binary)*binary/self.length
            norm=np.linalg.norm(Z)
            if norm and self.predicted(((P*P-1)*y-P*P*Z)/(P*norm),c*factor/norm,P):
                return True
        return False

class Pilot:
    def __init__(self,st):
        self.st=st;self.plan=None;self.cost=Counter();self.cache={}
    def prepare(self,expanded):
        st=self.st
        standard_columns(st)
        h=st.side
        # Use m*difference for pairs, the centered sqrt(m) basis otherwise.
        w=[m*m for m in st.m] if h.paired else st.m[:]
        ctx=SimpleNamespace(n=sum(w),m=w,sw=h.paired,columns=st.columns,pairs=st.pairs,
                    geo=Geometry([],[],[],h.L[0],max(1,h.L[0]),0))
        self.plan=Plan(ctx)
        self.cost['sparse_bytes']=self.plan.nbytes
        self.A=sum(np.asarray(G,dtype='float64') for G in h.cov)
        self.L=sum(h.L)
        if h.paired:
            self.info=[0]*len(st.m)
            for (i,j),d,v in zip(st.pairs,h.deltas,expanded,strict=True):
                self.info[i]=v
                self.info[j]=((h.units if d<=64 else -h.units)<<(((d-1)%64)*128) if d else 0)-v
        else:self.info=expanded
        self.cost['expanded_feature_cache_bytes']=len(self.info)*1024
        H=unpack(sum(m*v for m,v in zip(st.m,self.info)),64)
        self.amend=[h.units*u-y for y,u in zip(H,st.U)]
    def column(self,j):
        st=self.st
        self.cost['feature_visits']+=1
        if j not in self.cache:
            a,*v=unpack(st.blobs[j],65)
            H=unpack(sum(st.m[i]*t*self.info[i] for i,t in st.columns[j]),64)
            self.cost['coded_row_lookups']+=len(st.columns[j])
            self.cache[j]=np.array([st.n*(st.side.units*u-w)-a*t for u,w,t in zip(v,H,self.amend)],dtype='float64')
        return self.cache[j]
    def generate(self,x,s,expanded,f):
        if self.plan is None:self.prepare(expanded)
        sr=PathSolver(self.plan,x,256,True)
        hint=Hint(self,sr,x,f)
        history=[]
        for k in range(sr.lim):
            done=not sr.add()
            if done and (not sr.ids or (history and history[-1][0]==len(sr.ids))):break
            ready,step0=hint.test(s['original']=='MISS')
            if not ready and not done and len(sr.ids)<sr.lim:continue
            weights=sr.coeffs(step0);history.append([len(weights),weights])
            q,e=regional(self.st,x,*self.st.residual(x,sr.piv,weights),expanded)
            if step(self.st,x,s,q,e) or done:break
        self.cost['pivots']+=len(sr.ids)
        self.cost['dictionary_visits']+=sr.score_calls+sr.denom_calls
        self.cost['sparse_products']+=(sr.score_calls+sr.denom_calls)*int(self.plan.raw.nnz)
        self.cost['peak_search_bytes']=max(self.cost['peak_search_bytes'],sr.nbytes)
        self.cost['cached_features']=len(self.cache)
        return sr.piv,history
