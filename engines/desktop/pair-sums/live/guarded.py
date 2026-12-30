"""Bounded fresh proposals. Retain the original research runs unchanged."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'cap'),str(ROOT)]
from bounded import pilot,L,begin_mass,need,sized_call,restore,LIMIT

def initial(st,m,qs):
    if m['arm']!='precision200':
        t,steps,_=pilot(st,m,qs)
        return t,steps
    # Constrain the solver itself. Never pull an out-of-range proposal.
    from delta import Delta
    plan=None
    def clipped(x):
        nonlocal plan
        if plan is None:
            L.standard_columns(st);plan=Delta(st)
        yield from plan.propose(x.R,LIMIT,(4,12,32,64,96,128),ols=True)
    return L.trial(st,qs,m['seal'],clipped,None)

def eligibility(st,x):
    start,expanded,f=(begin_mass if st.arm=='weighted4' else L.begin)(st,x)
    if start['hex'] is not None or f is None:return 'no directional fit'
    B=[L.K*v-1600*st.n*f.units*x.D*z for v,z in zip(f.hat,x.Z,strict=True)]
    if not any(B):return 'zero orientation'
    if len(st.side.cov)!=1:return 'multiple blocks'
    if L.quad(B,st.side.cov[0])<=0:return 'zero variance'
    if not st.side.paired:return 'no pair basis'
    if len(st.pairs)<LIMIT+1:return 'small basis'
    return 'try'
def extra_for(st,x):
    reason=eligibility(st,x)
    if reason!='try':return [],reason
    from joint import improve,problem,make_matrix,force,integer,grade,fit,seed,moves,np
    from numpy.linalg import LinAlgError
    attempts=[]
    # A numerical search failure changes availability only. An invalid integer
    # transcript must still raise. No delivery depends on a float comparison.
    try:
        with np.errstate(invalid='raise',divide='raise',over='raise'):
            state=problem(st,x)
            obj,b,e,f,p,y,d,G,_,t=state
            def accept(ids,coeff):
                cert=integer(p,ids,coeff)
                if not cert:return False
                attempts.append(list(cert))
                return grade(st,x,b,e,*cert)['hex'] is not None
            if b['original']!='MISS':
                for sign,balance in [(1,1.),(-1,.55)]:
                    ids,T,yy,g,r=force(p,y,d,sign,LIMIT,balance)
                    k=len(ids)
                    if not k:continue
                    scale=np.linalg.norm(r)/max(1e-20,1-g@g)**.5
                    if accept(ids,np.linalg.solve(T[:k,:k],yy-sign*scale*g)):
                        return attempts,'direction'
                if len(seed(p,x,LIMIT))==LIMIT:
                    for desc,cert,z in improve(st,x,state,cycles=8,weights=(1.,.875)):
                        attempts.append(list(cert))
                        if z['hex'] is not None:return attempts,'joint'
            X=make_matrix(p);ids=seed(p,x,LIMIT)
            if not ids:return attempts,'empty fit'
            for step in range(4):
                facts=fit(X,ids,y)
                if facts is None:break
                if accept(ids,facts[4]):return attempts,'exchange'
                if step==3:break
                gain,i,j=moves(X,ids,facts)
                if gain<=1e-34:break
                ids[i]=j
    except (FloatingPointError,ZeroDivisionError,LinAlgError):
        return attempts,'numerical stop'
    return attempts,'search stop'
def generate(st,m,qs):
    first,proof=initial(st,m,qs)
    trials=[];reasons=[]
    if m['arm']!='precision200':
        for q,row in zip(qs,first,strict=True):
            if row['hex'] is not None:continue
            fits,why=extra_for(st,next(st.queries([q])))
            trials.append([row['id'],fits]);reasons.append(why)
    return [proof,trials],reasons
def check(st,m,qs,packet):
    need(type(packet) is list and len(packet)==2,'proof packet')
    first,attempts=packet
    need(type(first) is list and type(attempts) is list,'initial proof and attempts')
    extra=[]
    for uid,items in attempts:
        need(type(items) is list and len(items)<=24,'retry count')
        extra.append(dict(id=uid,work={},fits=[['retry',ids,w] for ids,w in items]))
    final,selected,usage=restore(st,m,qs,first,extra)
    out,proof=sized_call(st,m,qs,selected)
    need(L.canonical(out)==L.canonical(final) and L.canonical(selected)==L.canonical(proof),'selected proof disagreement')
    return final,selected,usage
