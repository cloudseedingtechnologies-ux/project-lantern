"""128-term proof search and pure integer replay. Same sealed state and verifier."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'cap')]
import lantern as L
from mass import begin_mass
from intake import need
LIMIT=128
def sized_call(st,meta,qs,proof):
    out,trace=L.ask(st,meta,qs,proof)
    need(all(r['terms']<=LIMIT for r in out),'long certificate')
    return out,trace

def pilot(st,meta,qs):
    """Generate the first, clipped path using the original scalar score."""
    if meta['arm']=='precision200':
        engine=L.Proposer(st)
        def limited(x):
            for rung in engine(x):
                if rung[0]>LIMIT:break
                yield rung
        out,trace=L.trial(st,qs,meta['seal'],limited,None)
        return out,trace,dict(engine.cost)
    from weighted_search import WeightedPilot
    from angle_search import Pilot,PathSolver,Hint
    weighted=meta['arm']=='weighted4'
    engine=(WeightedPilot if weighted else Pilot)(st)
    trace=[]
    for x,(key,u,d) in zip(st.queries(qs),qs,strict=True):
        uid=L.query_identity(meta['seal'],x,u,d)
        s,expanded,f=(begin_mass if weighted else L.begin)(st,x)
        ids=[];hist=[]
        if not s['hex'] and f is not None:
            if engine.plan is None:engine.prepare(expanded)
            search=PathSolver(engine.plan,x,LIMIT,True)
            hint=Hint(engine,search,x,f)
            if weighted and hint.radius:hint.c0*=L.math.sqrt(st.side.B)
            for k in range(search.lim):
                done=not search.add()
                if done and (not search.ids or (hist and hist[-1][0]==len(search.ids))):break
                ready,inc=hint.test(s['original']=='MISS')
                if not ready and not done and len(search.ids)<search.lim:continue
                weights=search.coeffs(inc)
                hist.append([len(weights),weights])
                g,e=L.regional(st,x,*st.residual(x,search.piv,weights),expanded)
                if L.step(st,x,s,g,e) or done:break
            ids=search.piv
            engine.cost['pivots']+=len(ids)
            engine.cost['score_or_deflate']+=search.score_calls+search.denom_calls
        trace.append([uid,ids,hist])
    out,tr=sized_call(st,meta,qs,trace)
    return out,tr,dict(engine.cost)

def restore(st,meta,qs,trace,extra):
    """Verify every attempted integer proof on its bound query, including HOLDs."""
    primary,tr=sized_call(st,meta,qs,trace)
    bykey={t[0]:t for t in tr}
    need(len(bykey)==len(tr),'repeated proof')
    logs=iter(extra);final=[];usage=[]
    for q,r in zip(qs,primary,strict=True):
        used=r['attempted'];count=r['rungs'];winner='first'
        if r['hex'] is None and meta['arm']!='precision200':
            doc=next(logs)
            need(doc['id']==r['id'] and set(doc)=={'id','fits','work'},'retry identity')
            for test in doc['fits']:
                need(r['hex'] is None,'unused attempt after success')
                label,ids,w=test
                k=len(ids)
                need(0<k<=LIMIT and type(label) is str,'proof cap')
                new,tries=sized_call(st,meta,[q],[[r['id'],ids,[[k,w]]]])
                r=new[0];used+=k;count+=1
                bykey[r['id']]=tries[0];winner=label
        final.append(r)
        usage.append(dict(key=r['key'],id=r['id'],attempted=used,proof_count=count,winner=winner))
    need(next(logs,None) is None,'unused retries')
    selected=[bykey[t[0]] for t in tr]
    return final,selected,usage

def generate(st,meta,qs):
    from orient_select import problem,force,integer,fit,moves,seed,make_matrix,grade,np
    first,tr,costs=pilot(st,meta,qs)
    extra=[]
    if meta['arm']!='precision200' and any(row['hex'] is None for row in first):
        for q,row in zip(qs,first,strict=True):
            if row['hex'] is not None:continue
            x=next(st.queries([q]))
            obj,start,expanded,f,p,y,v,G,Y,t=problem(st,x)
            attempts=[];work=dict(scored_columns=len(p.cols),matrix_bytes=Y.nbytes,forces=0,exchanges=0)
            def test(method,ids,c):
                pc=integer(p,ids,c)
                if not pc:return False
                attempts.append([method,*pc])
                return grade(st,x,start,expanded,*pc)['hex'] is not None
            ok=False
            for sign,balance in ((1,1.),(-1,.55),(-1,1.),(1,.55)):
                if sign==1 and start['original']=='MISS':continue
                ids,T,yy,gg,r=force(p,y,v,sign,LIMIT,balance)
                work['forces']+=1
                k=len(ids)
                if not k:continue
                scale=np.linalg.norm(r)/max(1e-20,1-gg@gg)**.5
                for mult in (1.,.5,0.):
                    c=np.linalg.solve(T[:k,:k],yy-sign*mult*scale*gg)
                    if test('direction/%d/%s/%s'%(sign,balance,mult),ids,c):
                        ok=True;break
                if ok:break
            if not ok:
                X=make_matrix(p);ids=seed(p,x,LIMIT);prev=None
                work['matrix_bytes']+=X.nbytes
                for step in range(13):
                    facts=fit(X,ids,y)
                    if facts is None:break
                    margin=float(np.linalg.norm(facts[3]))
                    if prev is not None and margin>=prev*(1-1e-10):break
                    prev=margin
                    if test('exchange/%d'%step,ids,facts[4]):break
                    if step==12:break
                    gain,i,j=moves(X,ids,facts)
                    if gain<=max(1e-34,margin**2*1e-10):break
                    ids[i]=j;work['exchanges']+=1
            extra.append(dict(id=row['id'],fits=attempts,work=work))
    # All deliveries are read through the unchanged integer verifier. Search
    # metadata is for cost accounting and never enters the trusted decision.
    return tr,extra,costs
