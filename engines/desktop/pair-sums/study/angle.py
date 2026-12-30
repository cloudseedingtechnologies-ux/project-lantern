"""Exploratory follow-up. Apply direction tests to replacement proofs as well as originals.
This program consumes no historical label or evaluation result. It is outside the frozen four.
"""
import sys,os,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from receiver import *
from pair_sum import quality
P=200

def strong(st,x,f,Z,e,log):
    if quality(st,x,f,Z,P):return True
    n=st.n;un=f.units;D=x.D;g=st.side
    k=(P*P-1)*S
    term=16*P**2*n
    B=[k*y-term*un*D*z for y,z in zip(f.hat,Z)]
    b=sq(B)
    rad=isqrt((16*P*n*un*(D-n*E))**2*sq(Z))
    M=un*n*E*ceilroot(sq([k*v-term*z for v,z in zip(st.U,Z)]))
    tail=k*un*ceilroot((n*E)**2*st.geo.L)
    lo=rad-M-tail
    if lo<0:return False
    log['direction_attempts']+=1
    term1=[quad(B,G) for G in g.cov]
    h=k*sum(ceilroot(q*t) for q,t in zip(e,term1,strict=True))
    if b+2*h+(k*f.rem)**2<=lo**2:
        log['direction_shortcut']+=1
        return True
    if len(e)==1:
        t=sq([dot(r,B) for r in g.cov[0]])
        if upper_sq(b,k*ceilroot(e[0]),g.L[0],term1[0],t)<=lo**2:
            log['rational_shortcut']+=1
            return True
    return False

def step(st,x,data,f,e):
    if data['original']=='HOLD':data['original']=secondary(st,x,f,x.Z,e,2)[0]
    if data['original']=='PASS':
        data.update(method='old',hex=payload(x.Z))
    elif data['original']=='MISS':
        for c in (P*P,P*P-1):
            z=tuple(cast(c*v,16*P*P*st.n*x.D*f.units) for v in f.hat)
            if strong(st,x,f,z,e,data):
                need(z!=x.Z and secondary(st,x,f,z,e,2)[0]=='PASS','primary cross-check')
                data.update(method='mean' if c==P*P else 'tilt',hex=payload(z))
                break
    return data['hex'] is not None

def begin(st,x):
    data=dict(original='HOLD',method='HOLD',hex=None,code_bytes=0,
              direction_attempts=0,direction_shortcut=0,rational_shortcut=0)
    eq=exact_group(st,x)
    if eq and eq!='no_exact':
        z,mode,h,size=finish_exact(x,eq)
        if h and z=='MISS':need(verdict(readhex(h),eq[0],eq[1],P)=='PASS','exact')
        data.update(original=z,method=mode,hex=h,code_bytes=size)
        return data,None,None
    _,_,base=base_stats(st,x)
    old=ball(st,x,base,x.Z)
    if old=='PASS':
        data.update(original='PASS',method='old',hex=payload(x.Z))
        return data,None,None
    data.update(original=old,code_bytes=st.side.nbytes+(len(st.side.deltas) if eq=='no_exact' else 0))
    expanded=tuple(map(st.side.expand,st.side.codes))
    f,e=regional(st,x,x.R,x.Vq,expanded)
    step(st,x,data,f,e)
    return data,expanded,f

def commit(st,x,s,expanded,ids,hist):
    need(type(ids)==list and type(hist)==list and len(set(ids))==len(ids)<=256,'support')
    prev=0
    for k,w in hist:
        need(type(k)==int and prev<k<=len(ids) and len(w)==k and s['hex'] is None,'prefix')
        f,e=regional(st,x,*st.residual(x,ids[:k],w),expanded)
        step(st,x,s,f,e)
        prev=k
    need(prev==len(ids),'trailing search')

def launch(src,out,ref=None,scope='all'):
    if ref is None:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from angle_search import Pilot
    out.mkdir(mode=0o700)
    poly=coeffs(src)
    witness=iter(map(json.loads,gzip.decompress(ref.read_bytes()).splitlines())) if ref else None
    trial=[];trace=[];states=[];timers=[]
    for prefix,rows,qs in corpus(scope,SEED_PATH):
        t0=time.process_time_ns()
        st=table(rows,poly,'precision')
        meta=identity(st);meta['arm']='angular';meta['seal']=phash(['angular',P,meta['seal']])
        states.append(dict(key=prefix,**meta))
        t1=time.process_time_ns()
        solver=Pilot(st) if ref is None else None
        for x,(_,u,d) in zip(st.queries(qs),qs,strict=True):
            uid=query_identity(meta['seal'],x,u,d)
            s,expanded,f=begin(st,x)
            s['initial']=s['original']
            if ref:
                tag,ids,hist=next(witness);need(tag==uid,'query binding')
                if ids and st.columns is None:standard_columns(st)
                commit(st,x,s,expanded,ids,hist)
            elif not s['hex'] and f is not None:
                ids,hist=solver.generate(x,s,expanded,f)
            else:ids=[];hist=[]
            trace.append([uid,ids,hist])
            if s['hex']:readhex(s['hex'])
            trial.append(dict(key=x.key,id=uid,seal=meta['seal'],old_hex=payload(x.Z),**s,
                              terms=len(ids),attempted=sum(k for k,w in hist),rungs=len(hist)))
        timers.append(dict(key=prefix,seal=t1-t0,
                           answers=time.process_time_ns()-t1,stats=dict(solver.cost) if solver else {}))
    raw=jlines(trace)
    if ref:need(next(witness,None) is None and raw==gzip.decompress(ref.read_bytes()),'unused evidence')
    save(out/'witness.jsonl.gz',gzip.compress(raw,mtime=0))
    save(out/'states.jsonl',jlines(states));save(out/'decisions.jsonl',jlines(trial))
    dump(out/'timing.json',timers)
    print('angular',len(trial),Counter(t['method'] for t in trial),max(t['terms'] for t in trial))
if __name__=='__main__':
    os.umask(0o077);launch(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
