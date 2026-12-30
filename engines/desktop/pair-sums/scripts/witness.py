"""Run untrusted proposed columns through the guards without reading dense votes."""
import time, gzip, json, sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import need,sha,save,dump
from guards import *

def item(st,query,choice,cap=320,all_variants=True):
    piv,attempts=choice
    need(len(piv)==len(set(piv))<=len(st.m) and attempts,'selection')
    status={};cost=0;terms=0;prev=0;last=0;trials=[]
    frozen=payload(query.Z)
    def take(name,answer,word,k,slot,role,extra=None):
        if name in status:return
        status[name]=dict(status=answer,terms=k,cap=slot,cumulative=cost,role=role,hex=word,**(extra or {}))
    for t,(slot,L,co) in enumerate(attempts):
        if slot>cap:break
        need(slot==levels(len(st.m))[t] and len(co)==L and prev<=L<=min(slot,len(piv)),'step')
        prev=L;cost+=L;last=slot
        res,Vf=st.residual(query,piv[:L],co);f=fit(st,query,res,Vf)
        b,g=legacy(st,query,f,query.Z)
        if b!='HOLD':take('old',b,frozen,L,slot,'old',dict(gap=str(g) if b=='MISS' else ''))
        if b=='PASS':take('direct','PASS',frozen,L,slot,'old')
        if 'direct' not in status:
            a,z=try_replacement(st,query,f,'legacy',(100,))
            if a:take('direct','PASS',payload(z),L,slot,'mean')
        if all_variants:
            # Test early stopping on the unchanged D64 payload, independent of
            # the separate policy returning the first valid candidate.
            if 'new' not in status or 'blend' not in status:
                verdict=sharpen(st,query,f,query.Z,'resolvent')
                if verdict=='HOLD':verdict=b
                if verdict!='HOLD':take('new',verdict,frozen,L,slot,'old')
                if verdict=='PASS':take('blend','PASS',frozen,L,slot,'old')
                if 'blend' not in status:
                    a,z=try_replacement(st,query,f,'resolvent')
                    if a:take('blend','PASS',payload(z),L,slot,'mean' if a==100 else 'tilted')
        if all(q in status for q in (['old','direct','new','blend'] if all_variants else ['old','direct'])):break
    for name in (['old','direct','new','blend'] if all_variants else ['old','direct']):
        if name not in status:take(name,'HOLD',None,prev,last,'unresolved')
    return dict(key=query.key,old_hex=frozen,paired=st.sw,results=status)
def jlines(rows):
    return b''.join((json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode() for v in rows)
def run(base,target,kind):
    poly=coeffs(base)
    main=kind=='main'
    inputs=('adapt','contrast') if main else ('extra_mixed','extra_split')
    results=[];stats=[]
    with gzip.open(base/('v23/'+inputs[0]+'.gz'),'rt') as ma, gzip.open(base/('v23/'+inputs[1]+'.gz'),'rt') as sp:
        for k,rs,asks in blocks(kind):
            t0=time.process_time();st=Bank(rs,poly);t1=time.process_time()
            for query in st.queries(asks):
                ka,arm,p1,b1=json.loads(next(ma));kb,p2,b2=json.loads(next(sp))
                need(ka==kb==list(query.key) and arm=='mixed','route order')
                choice=(p2,b2) if st.sw else (p1,b1)
                results.append(item(st,query,choice))
            if main:
                for key,_,_ in asks:
                    x=json.loads(next(ma));need(x[:2]==[list(key),'old'],'unused controls')
            stats.append(dict(key=k,bank_cpu=t1-t0,query_cpu=time.process_time()-t1))
            print(k,st.sw,len(results),flush=True)
        need(not ma.read(1) and not sp.read(1),'trailing witnesses')
    target.mkdir(mode=0o700)
    save(target/'decisions.jsonl',jlines(results));dump(target/'timing.json',stats)
    print(kind,sha(b''.join(bytes.fromhex(v['old_hex']) for v in results)))
if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
