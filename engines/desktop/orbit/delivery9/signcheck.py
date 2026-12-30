"""Replay the sign extension from all earlier and both new cohorts. No candidate retuning."""
from pathlib import Path
from collections import Counter
import sys,os
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'orbit9')]
from negative_zero import read,correct,sw,sp
from assay import r,oracle,need,sha,get,dumps,tag,fmt,numeric
from archive import cohort
from panel import fresh
def sources(a,b):
    for extension,doc in ((False,a),(True,b)):
        for name,group,_,family,rows,qs,refs,_,_ in fresh(extension,doc):
            yield group,name,rows,[(q,tuple(v['words']),v['verdict'],None)for q,v in zip(qs,refs,strict=True)]
    for panel,name,family,rows,calls in cohort.cases():
        yield 'past',panel+'-'+name,rows,[((v['a'],v['b']),tuple(v['nearest']),v['feasible'],v)for v in calls]
def control():
    terms=[-3,-2,-1,0]
    out,m=correct((0,0,0,0),terms,2,100)
    need(out==(32768,0,0,0),'strict only')
    for k in range(m.credits):
        z,n=correct((0,0,0,0),terms,2,k)
        need(n.denied and not z,'partial correction')
    return m.credits
def run(a,b):
    tests=control()
    bills={};changes=[];evidence=[]
    for group,name,rows,data in sources(a,b):
        raw=sp.pack(rows);s=r.prepare(raw)
        session=sp.prepare_wire(raw)
        key=sha(session.packet)
        heads=bills.setdefault(group,Counter())
        ev=[]
        for (x,y),k,truth,prior in data:
            z=read(session,x,y)
            original=prior or sp.ask(session,x,y)
            need(z['decision']==original['decision'] and z['original']==tuple(original['words']) and
                 z['credits']==original['credits']+z['extra'] and not z['denied'] and z['credits']<=24576 and
                 z['public']==original['public_reads'] and z['visits']==original['visits'],'old route')
            before=z['original'];w=z['words'];is_new=before!=w
            need(numeric(w)==numeric(before),'value change')
            if is_new:
                need(z['decision']=='YES'and all(w1==w2 or (w1==0 and w2==32768 and u==32768)
                      for w1,w2,u in zip(before,w,k,strict=True)),'new sign')
                ref=oracle.reference(rows,(x,y))
                need(ref.closest==k and ref.check(w)[0]=='PASS','actual')
                changes.append([group,name,s.raw_sha,x,y,fmt(before),fmt(w),fmt(k),not s.plan,z['extra']])
                need(read(session,x,y,z['credits'])==z,'exact cap')
                for c in (0,z['credits']-1):
                    t=read(session,x,y,c)
                    need(t['denied'] and not t['words'] and t['decision']=='HOLD','short cap')
                tests+=2
            heads['calls']+=1
            heads['changes']+=is_new
            heads['extra']+=z['extra']
            heads['charge']=max(heads['charge'],z['credits'])
            heads['numeric']+=bool(w)and numeric(k)!=numeric(w)
            heads['sign']+=bool(w)and k!=w and numeric(k)==numeric(w)
            heads['fallback_calls']+=not s.plan
            if not s.plan:
                heads['fallback_changes']+=is_new
                heads['fallback_extra']+=z['extra']
                heads['fallback_residual']+=bool(w)and k!=w
            ev.append((x,y,z))
        evidence.append([group,name,s.raw_sha,key,len(ev),tag(ev)])
        print('checked',group,name,file=sys.stderr,flush=True)
    need(sum(v['calls']for v in bills.values())==62651,'scope')
    return dict(totals=bills,changed=changes,digests=evidence,negative_caps=tests)
if __name__=='__main__':print(dumps(run(get(Path(sys.argv[1])),get(Path(sys.argv[2])))))
