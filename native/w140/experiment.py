import ctypes as ct
from pathlib import Path
import sys,os,itertools,csv,json
import numpy as np
from fractions import Fraction as F
from receipt_audit import audit
sys.path.insert(0,str(Path('vendor').resolve()))
from reference import ref
from inputs import samples
build=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
dest.mkdir(exist_ok=True,parents=True)
lib=ct.CDLL(str(build/'bridge.so'))
v=ct.c_void_p;i=ct.c_int;d=ct.c_double
lib.plan.argtypes=[i,i,v,v,v,v,v,v]
lib.seal.argtypes=[i,v,v];lib.seal.restype=v
lib.lengths.argtypes=[v,v];lib.lengths.restype=None
lib.timed.argtypes=[v,i,v,d,d,i,i];lib.timed.restype=ct.c_longlong
lib.release.argtypes=[v];lib.release.restype=None
lib.run.argtypes=[v,i,v,d,d,i,v,v]
def ck(x,tag):
    if not x:raise ValueError(tag)
def put(path,rows):
    with (dest/path).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def ptr(x):return x.ctypes.data
def route(pk,q,t,ratio,m):
    q=np.ascontiguousarray(q,'f4')
    log=np.zeros(1308,'i4');y=np.zeros(q.shape,'f8')
    rc=lib.run(pk,len(q),ptr(q),t,ratio,m,ptr(log),ptr(y))
    ck(rc==0,(m,rc))
    ck(np.all(log[2:6]<=log[6:10]) and np.isfinite(y).all(),'rescue')
    return log,y
def archived(quick=False,shift=False):
    os.chdir('vendor')
    rows=[];frontier=[]
    for idx,(label,k,x,q) in enumerate(samples()):
        k=np.ascontiguousarray(k);x=np.ascontiguousarray(x)
        pk=lib.seal(len(k),ptr(k),ptr(x));ck(pk,label)
        sizes=np.zeros(29,np.int32);lib.lengths(pk,ptr(sizes))
        inc=sizes[1:].reshape(4,7)[:,2:]
        if shift:q=np.ascontiguousarray(q*[0.,.25,2.,8.][idx%4],dtype='f4')
        truth=None if quick else [ref(k.astype(float),x.astype(float),a.astype(float)) for a in q]
        try:
            for t in (.05,.10,.15):
                policies=[('carbon',.78,0),('four',.78,1),('ratio_only',1/(1+t),0),('joint',1/(1+t),1),('slack',1/(1+t),5),('scout_carbon',1/(1+t),4),('scout_slack',1/(1+t),6),('block_only',1/(1+t),7),('scout_block',1/(1+t),8),('oracle',.78,3)]
                results={}
                for name,r,m in policies:
                    log,y=route(pk,q,t,r,m)
                    if name=='carbon':
                        z,yy=route(pk,q,t,r,2)
                        ck(np.array_equal(log,z) and np.array_equal(y,yy),'hook drift')
                    if name=='oracle':ck(log[10]==1296 and log[11]>0,'oracle incomplete')
                    maxrel=0.
                    if truth is not None:
                        for output,enclosure in zip(y,truth):
                            err=sum(max(abs(F(float(u))-l),abs(F(float(u))-h))**2 for u,(l,h) in zip(output,enclosure))
                            den=sum(0 if l<=0<=h else min(l*l,h*h) for l,h in enclosure)
                            ck(den>0 and err<=F(str(t))**2*den,(name,label,t,'tolerance'))
                            maxrel=max(maxrel,float(err/den)**.5)
                    results[name]=int(log[0])
                    rows.append(dict(sample=label,query_scale=[0,.25,2,8][idx%4] if shift else 1,tau=t,heads=len(q),policy=name,bytes=int(log[0]),rescues=int(log[1]),
                        first_bits=' '.join(map(str,log[2:6])),final_bits=' '.join(map(str,log[6:10])),
                        feasible_states=int(log[11]) if m==3 else '',max_relative_error_upper_display=f'{maxrel:.9g}' if truth else ''))
                charges=log[12:]
                lattice=np.array(list(itertools.product([0,4,6,8,12,16],repeat=4)))
                ck((charges>=0).sum()==log[11],'grid')
                overhead=results['oracle']-int(charges[charges>=0].min())*1024
                lev=np.array([0,4,6,8,12,16]);prefix=np.searchsorted(lev,lattice)
                page_sizes=np.column_stack([np.zeros(4,dtype=int),np.cumsum(inc,axis=1)])
                requested=page_sizes[np.arange(4),prefix]
                ck(np.array_equal(requested.sum(1)[charges>=0],charges[charges>=0]*1024),'packet lengths')
                # Incremental V only. First model keeps each page's adjacent 2 KiB
                # increments together, caches the block across rounds and charges it once.
                paired=((requested+4095)//4096).sum(1)
                unpaired=np.column_stack([np.zeros(4,dtype=int),np.cumsum((inc+4095)//4096,axis=1)])[np.arange(4),prefix].sum(1)
                low=999
                for units in sorted(set(int(c) for c in charges if c>=0)):
                    win=np.flatnonzero(charges==units)
                    z=win[np.argmin(paired[win])]
                    if int(paired[z])>=low:continue
                    low=int(paired[z])
                    frontier.append(dict(sample=label,tau=t,logical_bytes=overhead+1024*units,
                        V_paired_blocks=low,levels_bits=' '.join(map(str,lattice[z]))))
                for row in rows[-len(policies):]:
                    start=list(map(int,row['first_bits'].split()))
                    final=list(map(int,row['final_bits'].split()))
                    descendants=(charges>=0)&(lattice>=start).all(1)
                    floor=overhead+1024*int(charges[descendants].min())
                    rank=int(charges[(lattice==final).all(1)][0])
                    ck(rank>=0 and row['bytes']==overhead+1024*rank and results['oracle']<=floor<=row['bytes'],'decomposition')
                    fi=np.flatnonzero((lattice==final).all(1))[0]
                    row['V_paired_blocks']=int(paired[fi]);row['V_separate_blocks']=int(unpaired[fi])
                    row['V_paired_floor']=int(paired[charges>=0].min())
                    row['V_separate_floor']=int(unpaired[charges>=0].min())
                    row['prefix_gap']=floor-results['oracle']
                    row['continuation_gap']=row['bytes']-floor
                ck(results['oracle']==min(results.values()),(label,results))
        finally:lib.release(pk)
    os.chdir('..')
    put('shift.csv' if shift else 'archive.csv',rows)
    put('shift_frontier.csv' if shift else 'frontier.csv',frontier)
    def seq(mode):return [r for r in rows if r['policy']==mode]
    data={}
    for mode,_,_ in policies:
        rr=seq(mode)
        dif=[x['bytes']-b['bytes'] for x,b in zip(rr,seq('carbon'))]
        gap=[x['bytes']-b['bytes'] for x,b in zip(rr,seq('oracle'))]
        data[mode]=dict(bytes=sum(r['bytes'] for r in rr),fewer=sum(u<0 for u in dif),more=sum(u>0 for u in dif),
             worst_extra=max(dif),rescues=sum(r['rescues'] for r in rr),oracle_matches=gap.count(0),gap=sum(gap),prefix_gap=sum(r['prefix_gap'] for r in rr),continuation_gap=sum(r['continuation_gap'] for r in rr),
             paired_blocks=sum(r['V_paired_blocks'] for r in rr),separate_blocks=sum(r['V_separate_blocks'] for r in rr),
             paired_hits=sum(r['V_paired_floor']==r['V_paired_blocks'] for r in rr),paired_min=sum(r['V_paired_floor'] for r in rr),separate_min=sum(r['V_separate_floor'] for r in rr),
             max_rel_display=max((float(r['max_relative_error_upper_display']) for r in rr),default=0) if not quick else None)
    if not shift:ck(data['carbon']['bytes']==4896256,data)
    print(data,flush=True)
    return data
if __name__=='__main__' and '--quick' in sys.argv:archived(True);sys.exit()
def numeric():
    rng=np.random.default_rng(139)
    states=np.array(list(itertools.product(range(6),repeat=4)),np.int32)
    ix=np.arange(4)
    cost=np.array([0,4,6,8,12,16],np.int32)
    failed=[]; challenges=[];result={}
    def choose(C,b,lo,ex,method):
        A=np.ascontiguousarray(C,'f8');B=np.ascontiguousarray(b,'f8')
        lo=np.ascontiguousarray(lo,'i4');ex=np.ascontiguousarray(ex,'i4')
        z=np.empty(4,'i4');stats=np.zeros(2,'i4')
        ret=lib.plan(method,len(b),ptr(A),ptr(B),ptr(lo),ptr(ex),ptr(z),ptr(stats))
        ck(ret==0,(ret,A,b))
        return z,stats
    for seed,count in [(139,400),(140,2000),(617,400)]:
        rng=np.random.default_rng(seed); was=[];hits=0;ext=0;hist={}
        for trial in range(count):
            H=1+2*(trial%2) if seed!=617 else (1,3,8,16)[trial%4]
            C=rng.integers(0,1024,(H,4,6));C[:,:,-1]=0
            if trial%3:C=np.maximum.accumulate(C[:,:,::-1],axis=2)[:,:,::-1].copy()
            b=rng.integers(1,2000,H)
            lo=np.zeros(4,'i4');ex=lo.copy()
            if seed==617:
                lo=rng.integers(0,6,4);ex=rng.integers(0,2,4)
                b[0]=0 if trial%5==0 else b[0]
            costs=np.tile(cost,(4,1));costs[:,5]-=ex*4
            feas=(states>=lo).all(1)&(sum(C[:,j,states[:,j]] for j in range(4))<=b[:,None]).all(0)
            vals=costs[ix,states].sum(1);vals[~feas]=999
            opt=vals.min();witness=states[np.argmin(vals)]
            z,stats=choose(C,b,lo,ex,1)
            ck(np.array_equal(z,witness),('tie/order',seed,trial,z,witness))
            hits+=1;ext+=int(stats[1])
            a,_=choose(C,b,lo,ex,0)
            ck((a>=lo).all() and (C[:,ix,a].sum(1)<=b).all(),'base feasibility')
            loss=int(costs[ix,a].sum()-opt);was.append(loss)
            if loss:
                dist=(states!=a).sum(1)
                ham=int(dist[vals==opt].min());hist[ham]=hist.get(ham,0)+1
                radius=int(dist[vals<opt+loss].min())
                if seed==139 or (radius==4 and len(challenges)<4):
                    record=dict(seed=seed,trial_zero_based=trial,H=H,C=C.tolist(),b=b.tolist(),lo=lo.tolist(),ex=ex.tolist(),v65=a.tolist(),witness=z.tolist(),optimal_cost=int(opt),excess=loss,nearest_optimum=ham,nearest_improvement=radius)
                    (failed if seed==139 else challenges).append(record)
        result[str(seed)]=dict(cases=count,carbon_optimal=was.count(0),four_optimal=hits,carbon_mean_excess=sum(was)/count,carbon_max_excess=max(was),nearest_optimal_hist=hist,boundary_refinements=ext)
    ck(len(failed)==12 and all(x['nearest_optimum']==3 for x in failed),'139 mismatch')
    (dest/'misses.json').write_text(json.dumps(failed+challenges,indent=1)+'\n')
    # Exact Python integers in common 2^-1074 units. Cases include ties, one-ULP
    # near misses, subnormals, large exponent spreads and finite maxima.
    def units(x):
        n,d=float(x).as_integer_ratio()
        return n*((1<<1074)//d)
    rng=np.random.default_rng(14001)
    for t in range(100):
        H=1+(t%3); C=np.zeros((H,4,6));b=np.zeros(H)
        for h in range(H):
            u=[np.nextafter(0.,1.),2.**-1022,1.,2.**970,np.finfo(float).max][(t+h)%5]
            b[h]=u
            v=np.array([0.,u,np.nextafter(u,0.),u/4,u/2,np.nextafter(0.,1.),2.**-1000,1.,np.finfo(float).max])
            C[h,:,:5]=rng.choice(v,(4,5))
            C[h,:,0]=[u,np.nextafter(0.,1.),0.,0.]
        z,_=choose(C,b,[0]*4,[0]*4,1)
        A=[[[units(x) for x in row] for row in head] for head in C]
        cap=list(map(units,b))
        truth=min((sum(int(cost[j]) for j in r),r) for r in itertools.product(range(6),repeat=4)
                  if all(sum(A[h][p][r[p]] for p in range(4))<=cap[h] for h in range(H)))
        ck(tuple(z)==truth[1],('dyadic',t))
    result['fractional_exact']=100
    print(result,flush=True)
    return result
if __name__=='__main__':
    report=dict(storage=audit(dest),synthetic=numeric(),archive=archived(),shift=archived(shift=True))
    (dest/'results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
