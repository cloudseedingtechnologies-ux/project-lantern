"""Dispatch by the number of residual covariance blocks at seal time.
New stress recipes and an optional independent reproposal on the development data.
"""
import sys,os,time,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'study'))
from angle import *
def scenarios():
    for rec in json.loads((ROOT/'confirm/streams.json').read_bytes()):
        name=rec['kind'];count=rec['n'];seed=rec['row_seed']
        idx=FAMILIES.index(name) if name in ('signed','coherent') else 2
        base=rows(idx,seed,name in ('dominant','tiers'))[:count]
        def mass(i):
            if name=='dominant' and i<2:return 256
            if name=='tiers' and i<4:return 64 if i<2 else 8
            if name=='imbalanced' and i==0:return 2
            return 1
        weighted=[(*r,mass(i)) for i,r in enumerate(base)]
        for tag in ('original','permuted'):
            if tag=='permuted':random.Random(rec['shuffle']).shuffle(weighted)
            prefix=(tag,seed,count)
            yield prefix,list(weighted),list(queries(prefix,rec['offset']))
def mark(st):
    meta=identity(st)
    direct=len(st.side.cov)==1
    if direct:
        meta.update(arm='angular',seal=phash(['angular',200,meta['seal']]))
    else:
        st.target=200
        meta.update(arm='precision200',seal=phash(['precision200',meta['seal'],200]))
    return direct,meta
def one(st,asks,seal,solver,ref):
    data=[];trace=[]
    for x,(key,u,d) in zip(st.queries(asks),asks,strict=True):
        uid=query_identity(seal,x,u,d)
        need(key==x.key,'key')
        s,expanded,f=begin(st,x);s['initial']=s['original']
        if ref is not None:
            tag,ids,hist=next(ref);need(tag==uid,'witness binding')
            if ids and st.columns is None:standard_columns(st)
            commit(st,x,s,expanded,ids,hist)
        elif not s['hex'] and f is not None:
            ids,hist=solver.generate(x,s,expanded,f)
        else:ids=[];hist=[]
        if s['hex']:readhex(s['hex'])
        need((s['method']=='HOLD')==(s['hex'] is None),'missing answer')
        data.append(dict(key=key,id=uid,seal=seal,old_hex=payload(x.Z),**s,
                         terms=len(ids),attempted=sum(k for k,_ in hist),rungs=len(hist)))
        trace.append([uid,ids,hist])
    return data,trace
def go(src,out,ref=None,development=False):
    if ref is None:
        from angle_search import Pilot
    out.mkdir(mode=0o700)
    poly=coeffs(src)
    base=iter(map(json.loads,gzip.decompress(ref.read_bytes()).splitlines())) if ref is not None else None
    details=[];traces=[];timer=[];preparation=[]
    inputs=corpus('all',ROOT/'receipts/extension.json') if development else scenarios()
    for prefix,rs,qs in inputs:
        t0=time.process_time_ns()
        st=table(rs,poly,'precision')
        direct,meta=mark(st)
        preparation.append(dict(key=prefix,**meta))
        solver=None if ref is not None else (Pilot(st) if direct else Proposer(st))
        receiver=one if direct else trial
        t1=time.process_time_ns()
        test,w=receiver(st,qs,meta['seal'],solver,base)
        t2=time.process_time_ns()
        details.extend(test);traces.extend(w)
        timer.append(dict(key=prefix,seal_ns=t1-t0,answer_ns=t2-t1,proposer=dict(solver.cost) if solver else {}))
    raw=jlines(traces)
    if ref is not None:need(next(base,None) is None and raw==gzip.decompress(ref.read_bytes()),'trailing / altered witness')
    save(out/'states.jsonl',jlines(preparation));save(out/'decisions.jsonl',jlines(details))
    save(out/'witness.jsonl.gz',gzip.compress(raw,mtime=0));dump(out/'timing.json',timer)
    dump(out/'decision_lock.json',dict(decisions=sha(jlines(details)),witness_uncompressed=sha(raw),
                                     states=sha(jlines(preparation)),records=len(details)))
    print(len(details),Counter(t['method'] for t in details),max(t['terms'] for t in details))
if __name__=='__main__':
    import argparse
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--ref',type=Path)
    p.add_argument('--development',action='store_true')
    args=p.parse_args()
    go(args.sources,args.out,args.ref,args.development)
