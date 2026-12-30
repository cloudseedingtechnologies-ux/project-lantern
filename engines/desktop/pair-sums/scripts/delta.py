"""Untrusted support search on scalar keys only. Coded opposite pairs require
only the difference projections. No labels, no raw values, no reference inputs.
"""
import os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact import *
from search import OrderedFit,np,scipy,csr_matrix,solve_triangular
from witness import save,dump,jlines
import gzip

class Delta(OrderedFit):
    def __init__(self,st):
        width=len(st.keys)
        A=np.zeros((len(st.columns),width))
        for j,t in enumerate(st.columns):
            for i,a in t:A[j,i]=a
        self.paired=st.side.paired
        self.w=np.asarray(st.m,dtype='float64')
        self.n=st.n
        if self.paired:
            self.x,self.y=map(np.array,zip(*st.pairs))
        self.table=self.planes(A)
        raw=np.linalg.norm(self.table,axis=1)
        self.inverse=1/np.maximum(raw,1.e-80)
        self.table*=self.inverse[:,None]
        self.sparse=csr_matrix(self.table)
    def planes(self,x):
        if self.paired:return (x[...,self.x]-x[...,self.y])*self.w[self.x]
        return (x-(x@self.w/self.n)[...,None])*np.sqrt(self.w)
    def propose(self,r,limit,rungs,ols=False):
        resid=self.planes(np.asarray(r,dtype='float64'))/float(C)
        goal_max=min(len(resid),limit)
        selected=[];Q=np.zeros((len(resid),goal_max),order='F')
        tri=np.zeros((goal_max,goal_max),order='F')
        inactive=np.zeros(len(self.table),dtype=bool);response=np.zeros(goal_max)
        den=np.ones(len(self.table))
        self.searches=0
        for goal in sorted(set(min(x,goal_max) for x in rungs)):
            while len(selected)<goal:
                self.searches+=1
                dots=np.abs(self.sparse.dot(resid));dots[inactive]=0
                if ols:
                    dots[den<=1.e-14]=0
                    dots/=np.sqrt(np.maximum(1.e-14,den))
                j=int(dots.argmax())
                if dots[j]<1.e-14:break
                inactive[j]=True
                l=len(selected);q=Q[:,:l];v=self.table[j].copy()
                z=q.T@v;v-=q@z;zz=q.T@v;v-=q@zz
                scale=np.linalg.norm(v)
                if scale<=1.e-10:continue
                tri[:l,l]=z+zz;tri[l,l]=scale;Q[:,l]=v/scale
                if ols:den-=self.sparse.dot(Q[:,l])**2
                response[l]=np.dot(Q[:,l],resid)
                resid-=Q[:,l]*response[l];selected.append(j)
            count=len(selected)
            w=solve_triangular(tri[:count,:count],response[:count]) if count else np.zeros(0)
            quant=np.rint(w*self.inverse[selected]*(1<<50))
            need(np.isfinite(quant).all() and max(np.abs(quant),default=0)<1<<62,'proposal coefficient')
            yield goal,selected.copy(),[int(x) for x in quant]
            if count<goal:break

def sweep(src,out):
    out.mkdir(mode=0o700);poly=coeffs(src)
    for k,rs,qs in itertools.chain(blocks('main'),blocks('sensitivity')):
        if k[0]=='permuted':continue
        st=Bank(rs,poly,'canonical','top',Small)
        st.geo=refine(st.geo);reduce_geo(st)
        data=list(st.queries(qs));opt=None
        stats=[];items=[];proofs=[]
        for x in data:
            rec=route(st,x)
            if rec['old']!='HOLD':continue
            cap=len(st.pairs) if st.side.paired else len(st.m)
            if opt is None:opt=Delta(st)
            history=[]
            for cnt,piv,co in opt.propose(x.R,cap,(2,4,8,16,24,32,48,64,80,96,112,128,160,192,224,256,320,384,448,512)):
                res,v=st.residual(x,piv,co)
                a=dot(res,st.m);a2=st.n*sum(m*d*d for m,d in zip(st.m,res))-a*a
                hat=[st.n*y+a*u for y,u in zip(v,st.U)]
                f=Bundle(*st.side.adjust(st,res,a,a2,hat))
                proof=ball(st,x,f,x.Z)
                history.append((cnt,len(co),co))
                if proof!='HOLD':break
            items.append(dict(key=x.key,terms=len(piv),proof=proof,side_cost=len(history)+1,tot=sum(t[1] for t in history)))
            proofs.append([x.key,piv,history])
        name='_'.join(map(str,k))
        save(out/(name+'.jsonl'),jlines(items))
        raw=b''.join((json.dumps(p,separators=(',',':'))+'\n').encode() for p in proofs)
        save(out/(name+'.gz'),gzip.compress(raw,mtime=0))
        print(k,[(d['terms'],d['proof']) for d in items],flush=True)

if __name__=='__main__':sweep(Path(sys.argv[1]),Path(sys.argv[2]))
