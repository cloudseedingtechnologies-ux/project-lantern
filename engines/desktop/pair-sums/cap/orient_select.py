"""Explore directional proof selection. No label or raw V access."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from alternatives import *
def problem(st,x):
    obj,start,expand,f=initialize(st,x);plan=obj.plan
    y=plan.inputs(x)[0]
    # Map normalized dictionary directions to the residual block via already
    # stored moment data. Coordinates in column(j) include n times the mass scale.
    mass=getattr(st.side,'B',1)
    Y=np.stack([obj.column(int(j)) for j in plan.cols])
    Y*=(plan.scale/(st.n*math.sqrt(mass)))[:,None]
    t=np.asarray([L.K*v-1600*st.n*f.units*x.D*z for v,z in zip(f.hat,x.Z)],dtype=float)
    t/=np.linalg.norm(t)
    geom=obj.A
    B=Y@t/math.sqrt(t@geom@t)
    return obj,start,expand,f,plan,y,B,geom,Y,t
def force(plan,y,B,sign,limit=128,balance=1.,start=None):
    # Modified Gram-Schmidt against the previous axes.
    den2=np.ones(len(B))
    r=y.copy();u=B.copy();alpha=1.0
    used=np.zeros(len(B),dtype=bool)
    Q=np.empty((len(y),limit),order='F')
    tri=np.zeros((limit,limit))
    ids=[];zg=[];zy=[]
    for k in range(limit):
        h=np.maximum(den2,1e-13)**.5
        corr=plan.av(r)
        a=np.clip(corr/(h*np.linalg.norm(r)),-1.,1.)
        b=np.clip(u/(h*np.sqrt(max(1e-17,alpha))),-1.,1.)
        b=np.clip(balance*b,-1.,1.)
        scores=1-sign*a*b-np.sqrt((1-a*a)*(1-b*b))
        scores[used | (den2<1e-12)]=-1.
        j=int(np.argmax(scores)) if not start or k>=len(start) else start[k]
        used[j]=True
        left,right=plan.raw.indptr[j:j+2]
        z=(-plan.v[j])*plan.u
        z[plan.raw.indices[left:right]]+=plan.raw.data[left:right]
        q=Q[:,:k]
        h0=q.T@z;z-=q@h0;h1=q.T@z;z-=q@h1
        norm=np.linalg.norm(z)
        if norm<1e-7:break
        z/=norm;Q[:,k]=z
        tri[:k,k]=h0+h1;tri[k,k]=norm
        ga=float(u[j]/norm);ya=float(r@z)
        ids.append(j);zg.append(ga);zy.append(ya)
        r-=z*ya
        alpha-=ga*ga
        L.need(alpha>=-1e-7,'unit vector out of range')
        v=plan.av(z)
        den2-=v*v
        u-=ga*v
    return ids,tri,np.array(zy),np.array(zg),r
def variants(state,x,limit=128):
    obj,b,e,f,p,y,v,G,Y,t=state
    for balance in (1.,.55,1.6):
        for sign in (1,-1):
            ids,T,yy,gg,r=force(p,y,v,sign,limit,balance)
            k=len(ids)
            scale=np.linalg.norm(r)/math.sqrt(max(1e-20,1-gg@gg))
            for tilt in (1.,.75,.5,0.,.25,1.25):
                c=np.linalg.solve(T[:k,:k],yy-sign*tilt*scale*gg)
                pc=integer(p,ids,c)
                if pc:
                    z=grade(obj.st,x,b,e,*pc)
                    yield pc,z,[balance,sign,tilt],len(ids)
def solve(st,x,k=128):
    state=problem(st,x)
    stats=[]
    for pc,z,opt,w in variants(state,x,k):
        stats.append([*opt,z['original']])
        if z['hex']:return *pc,z,stats
    return None,None,None,stats
