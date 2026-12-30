"""Optional orthogonal split of centered errors. Same answer. Pair consecutive equal-mass rows."""
import sys,json,gzip,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,certify as cf,verify_adaptive as va
from sketch import S,E,need,root
def cap(G):
    A=[[G[max(i,j)][min(i,j)] for j in range(64)] for i in range(64)]
    tr=sum(row[i] for i,row in enumerate(A))
    for _ in range(3):
        A=[[sum(x*y for x,y in zip(c,d)) for c in A] for d in A]
    k=max(sum(map(abs,w)) for w in A)
    return min(tr,root(root(root(k))))
def bank_class():
    class Paired(s.Bank):
        def __init__(self):
            super().__init__()
            self.D=[[0]*(i+1) for i in range(64)]
            self.prev=None
            self.tally=0
        def append(self,a,b,v,mult):
            super().append(a,b,v,mult)
            self.tally+=1
            if self.prev is None:self.prev=(v,mult);return
            prev,m=self.prev;self.prev=None
            need(m==mult,'unequal mass')
            d=[t-z for t,z in zip(v,prev)]
            for i,t in enumerate(d):
                if t:
                    row=self.D[i]
                    for j in range(i+1):row[j]+=t*d[j]*m
    return Paired
def split(st,ctx):
    need(st.prev is None and st.tally==len(st.hist),'pair ordering or repeated key requires unsplit route')
    n,_,G=ctx
    D=[[x*n for x in row] for row in st.D]
    T=[[2*x-y for x,y in zip(row,minus)] for row,minus in zip(G,D)]
    LD,LT=cap(D),cap(T)
    return D,T,LD,LT
def eval_split(ctx,mul,st,cols,Z,R,target,piv,co,spl):
    # Reuse exact coefficient and packing checks, including the basic gate.
    base=va.eval_one(ctx,mul,st,cols,Z,R,target,piv,co)
    n=ctx[0];D,T,LD,LT=spl
    res=list(R);enc=0
    for j,w in zip(piv,co):
        enc+=st.Z[j]*w
        for idx,x in cols[j]:res[idx]-=w*x<<35
    _,*h=s.moments(enc);y,bar,rhs=target
    a0=sum(x*t for x,t in zip(res,mul))
    B=[b+v*a0+(99*S*n*w<<35) for b,v,w in zip(y,bar,h)]
    b2=sum(v*v for v in B)
    d2=n*sum(m*(x-y)**2 for m,x,y in zip(mul[::2],res[::2],res[1::2]))
    t2=2*base[-1]-d2
    err=root(2*(n*E)**2)
    dm=root(d2)+err;tm=root(t2)+err
    cross=dm*root(cf.quad(B,D))+tm*root(cf.quad(B,T))
    mag=dm*root(LD)+tm*root(LT)
    upper=root(4*b2+4*99*S*cross+(99*S*mag)**2)
    return [int(base[0] or 2*rhs>=upper),int(2*rhs>=upper),base[0],max(2*base[-2],2*rhs-upper)]
def run(v22,witness,dest,make=False):
    s.load(v22)
    s.Bank=bank_class()
    if make:
        import adaptive as ad
        import numpy as np
        from scipy.sparse import csr_matrix
        fp=gzip.GzipFile(filename=str(witness),mode='xb',mtime=0,compresslevel=6)
    else:
        fp=gzip.open(witness,'rt')
        dest.mkdir(mode=0o700,exist_ok=False)
        out=(dest/'contrast.jsonl').open('x')
    for st,entries in s.blocks():
        ctx,mul,cases=cf.context(st,entries);cols=va.columns(st);n=len(mul)
        spl=split(st,ctx)
        ratio=spl[-1]/max(1,spl[-2])
        if make:
            w=np.sqrt(mul)
            # Penalize the sum mode weakly only when its covariance is small.
            factor=max(0.001,min(1.,math.sqrt(ratio)))
            def orient(a):
                d=a[...,::2]-a[...,1::2]
                t=(a[...,::2]+a[...,1::2])*factor
                return np.concatenate((d,t),axis=-1)
            F=np.zeros((len(cols),n))
            for i,row in enumerate(cols):
                for j,z in row:F[i,j]=z
            F=orient(F*w)
            sc=1./np.maximum(np.linalg.norm(F,axis=1),1.e-80)
            F*=sc[:,None]
            X=F,csr_matrix(F),sc
        for key,Z,R,target in cases:
            if make:
                gs=None;trial=[]
            else:
                row,indices,trial=json.loads(next(fp))
                need(row==list(key) and len(indices)==len(set(indices)) and all(type(t)==int and 0<=t<len(cols) for t in indices),'pairing')
            path=[];prev=0
            for ix,k in enumerate(va.levels(n)):
                if make:
                    if k:
                        if gs is None:gs=ad.Greedy(X,np.ones(n),orient(np.array(R,dtype='float64')*w))
                        piv,weights=gs.fit(k)
                    else:piv=[];weights=[]
                    trial.append([k,len(piv),weights])
                else:
                    lim,length,weights=trial[ix]
                    need(lim==k and prev<=length<=k and length<=len(indices),'level')
                    piv=indices[:length];prev=length
                info=eval_split(ctx,mul,st,cols,Z,R,target,piv,weights,spl)
                path.append([len(piv),sum(x>=s.BASE for x in piv),*info[:3]])
                if info[0] or len(piv)<k:break
            if make:fp.write((json.dumps([key,piv,trial],separators=(',',':'))+'\n').encode())
            else:
                need(len(trial)==len(path) and len(piv)==len(indices),'steps')
                out.write(json.dumps([key,''.join(map(s.hexword,Z)),n,path,str(info[3])],separators=(',',':'))+'\n')
        print(cases[0][0][:3],round(ratio,6),flush=True)
    if not make:
        out.close();need(not fp.read(1),'end')
    fp.close()
if __name__=='__main__':run(*map(Path,sys.argv[1:4]),make=sys.argv[3]=='MAKE')
