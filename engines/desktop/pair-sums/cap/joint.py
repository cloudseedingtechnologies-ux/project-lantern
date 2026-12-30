"""Post hoc one-column swaps for the directional objective. Floating proposals only."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cap'))
from orient_select import *

def update(X,ids,y,d,sign=-1,reg=0.):
    """Bounds in the normalized model. d contains every directional inner product."""
    Q,r,a,res,c,dual,scale=fit(X,ids,y)
    g=np.linalg.solve(r.T,d[ids])
    t=float(a@g)
    vx=float(res@res)
    vg=max(1e-15,1.-float(g@g))
    gamma=math.sqrt(vx/vg)
    # Keep the signed projection plus radius. A safety regularizer disfavours
    # using up most of the known value direction just to shrink its uncertainty.
    base=sign*t+math.sqrt(vx*(vg+reg))
    h=X@Q;j=X@dual.T
    # Removing coordinate i frees a unit direction along dual[i].
    off_x=c/scale
    off_g=np.linalg.solve(r,g)/scale
    new_x=(X@res)[:,None]+j*off_x
    new_g=(d-h@g)[:,None]+j*off_g
    n0=np.maximum(0.,np.einsum('ij,ij->i',X,X)-np.einsum('ij,ij->i',h,h))
    span=n0[:,None]+j*j
    inv=1./np.maximum(span,1e-15)
    projected=t-off_x*off_g+new_x*new_g*inv
    v1=np.maximum(0.,vx+off_x**2-new_x*new_x*inv)
    v2=np.maximum(0.,vg+off_g**2-new_g*new_g*inv)
    score=sign*projected+np.sqrt(v1*(v2+reg))
    score[ids,:]=np.inf
    score[span<1e-10]=np.inf
    b,i=divmod(int(np.argmin(score)),len(ids))
    return base-float(score[b,i]),b,i,r,a,g,gamma,vx,vg,base
def improve(st,x,state,balance=.75,reg=0.,sign=-1,cycles=24,verbose=False,weights=(1.,.875,.75,.625,.5,.375,.25,0.)):
    obj,b,e,f,plan,y,d,G,Y,t=state
    ids=force(plan,y,d,sign,128,balance)[0]
    X=make_matrix(plan)
    for step in range(cycles+1):
        gain,j,i,r,a,g,scale,vx,vg,base=update(X,ids,y,d,sign,reg)
        if verbose:print('phase',step,balance,reg,gain,base,math.sqrt(vx),math.sqrt(vg),flush=True)
        for w in weights:
            c=np.linalg.solve(r,a-sign*w*scale*g)
            pc=integer(plan,ids,c)
            if pc:
                check=grade(st,x,b,e,*pc)
                yield dict(step=step,tilt=w,balance=balance,reg=reg,sign=sign),pc,check
                if check['hex']:return
        if gain<=1e-12*max(1e-20,abs(base)):break
        ids[i]=j
if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'cap'))
    from batch import series,L
    import time,gzip
    records=map(L.json.loads,gzip.open(ROOT/'cap/further/decisions.jsonl.gz'))
    keys={tuple(r['key']) for r in records if r['hex'] is None and r['key'][0]=='original'}
    for label,head,rs,qs in series('further'):
        picked=[q for q in qs if q[0] in keys]
        if not picked:continue
        st,meta=L.seal(rs,L.coeffs(ROOT/'sources'))
        for x in st.queries(picked):
            print('input',x.key,flush=True)
            t0=time.process_time();state=problem(st,x)
            for bal,reg in [(.75,0.),(.8,.06),(.7,.3),(.55,0.),(.9,.1)]:
                tried=0
                for desc,pc,z in improve(st,x,state,bal,reg,verbose=True):
                    tried+=1
                    if z['hex']:
                        print('found',desc,z['method'],tried,time.process_time()-t0,flush=True)
                        break
                if z['hex']:break
