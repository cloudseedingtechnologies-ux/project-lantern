"""Floating hints for projected unequal masses. The integer receiver has no dependency on this file."""
import sys,math
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1]/'study')]
from angle_search import Hint,Plan,PathSolver,np,Pilot
from mass import *

class Center(Plan):
    def __init__(self,st):
        h=st.side
        self.unit=np.asarray(h.d,dtype='float64')/math.sqrt(h.B)
        ctx=SimpleNamespace(m=[m*m for m in st.m],n=st.n,sw=True,columns=st.columns,
                            pairs=st.pairs,geo=Geometry([],[],[],0,max(1,h.L[0]),0))
        super().__init__(ctx)
        self.limit=len(st.pairs)-int(any(h.d))
    def orient(self,x):
        self.u=self.unit
        return super().orient(x)

class WeightedPilot(Pilot):
    def prepare(self,expanded):
        st=self.st;h=st.side
        standard_columns(st)
        self.plan=Center(st)
        self.cost['sparse_bytes']=self.plan.nbytes
        self.A=np.asarray(h.cov[0],dtype='float64')
        self.L=h.L[0]
        self.expanded=expanded
        self.cost['expanded_feature_cache_bytes']=len(expanded)*1024
    def column(self,j):
        st=self.st
        self.cost['feature_visits']+=1
        if j not in self.cache:
            r=[0]*len(st.keys)
            for i,x in st.columns[j]:r[i]=-x
            self.cost['scalar_product_terms']+=len(st.columns[j])
            self.cost['pair_products']+=len(st.pairs)
            _,*v=unpack(st.blobs[j],65)
            col,_=st.side.calc(st,r,[st.n*u for u in v],self.expanded)
            self.cache[j]=np.array(col,dtype='float64')
        return self.cache[j]
    def generate(self,x,s,expanded,f):
        if self.plan is None:self.prepare(expanded)
        sr=PathSolver(self.plan,x,256,True)
        hint=Hint(self,sr,x,f)
        if hint.radius:hint.c0*=math.sqrt(self.st.side.B)
        history=[]
        for k in range(sr.lim):
            done=not sr.add()
            if done and (not sr.ids or (history and history[-1][0]==len(sr.ids))):break
            ready,inc=hint.test(s['original']=='MISS')
            if not ready and not done and len(sr.ids)<sr.lim:continue
            weights=sr.coeffs(inc)
            history.append([len(weights),weights])
            q,e=regional(self.st,x,*self.st.residual(x,sr.piv,weights),expanded)
            if step(self.st,x,s,q,e) or done:break
        self.cost['pivots']+=len(sr.ids)
        self.cost['dictionary_visits']+=sr.score_calls+sr.denom_calls
        self.cost['sparse_products']+=(sr.score_calls+sr.denom_calls)*int(self.plan.raw.nnz)
        self.cost['peak_search_bytes']=max(self.cost['peak_search_bytes'],sr.nbytes)
        self.cost['cached_features']=len(self.cache)
        return sr.piv,history
