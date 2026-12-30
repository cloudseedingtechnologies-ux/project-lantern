"""Optional local benchmark. Include prep, query work and a full-data baseline."""
from pathlib import Path
from statistics import median
from time import process_time_ns as now
from itertools import permutations
import os,sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import evaluate, A, D, R, E, K, need

def table(rs,st):
    labels,rows=D.F.exact(rs,st)
    return [(key,m,tuple(v)) for (key,m),v in zip(labels,rows,strict=True)]

def direct(st,q,r,tab):
    if r['hex'] is not None:return 'prior',r['hex']
    box=K.box(tab,q)
    sign=E.grade(box,R.readhex(r['old_hex']),10)
    if sign=='PASS':return 'retained',r['old_hex']
    if sign=='MISS':
        z=E.exact_round(box)
        if z and E.grade(box,z,200)=='PASS' and E.grade(box,z,10)=='PASS':
            return 'replaced',R.payload(z)
    return 'HOLD',None

def run():
    _,samples=evaluate()
    paths={'dictionary':(D.seal,D.answer),'conditional':(A.seal,A.answer),
           'raw_key_totals':(table,direct)}
    trials=[];inventory={m:[] for m in paths}
    for run in range(12):
        sums={m:dict(delivered=0,prep_ns=0,answer_ns=0,total_ns=0) for m in paths}
        for i,(rs,st,qs,old,prev,new) in enumerate(samples):
            order=list(permutations(paths))[(i+run)%6];outputs={}
            for m in order:
                prepare,answer=paths[m]
                start=now()
                packet=prepare(rs,st)
                mid=now()
                results=[answer(st,q,t,packet)[1] for q,t in zip(qs,old,strict=True)]
                end=now()
                if m!='raw_key_totals':
                    need(packet==(new if m=='conditional' else prev),'packet mismatch')
                if not run:
                    inventory[m].append(len(packet)*(128 if m=='raw_key_totals' else 1))
                d=sums[m];d['delivered']+=sum(y is not None for y in results)
                d['prep_ns']+=mid-start;d['answer_ns']+=end-mid;d['total_ns']+=end-start
                outputs[m]=results
            for x,y,z in zip(*outputs.values(),strict=True):
                need(len({a for a in (x,y,z) if a})==1,'word mismatch')
        need([sums[m]['delivered'] for m in paths]==[130,142,142],'coverage')
        trials.append(sums)
    stats={}
    for m in paths:
        stats[m]=dict(median_ns={k:median(d[m][k] for d in trials)
            for k in ('prep_ns','answer_ns','total_ns')},bytes=[min(inventory[m]),max(inventory[m])],
            stream_sum=sum(inventory[m]),range_ns=[f(d[m]['total_ns'] for d in trials) for f in (min,max)])
    print(json.dumps(dict(python=sys.version.split()[0],clock='process_time_ns',
                         stats=stats,rounds=trials,bytes=inventory),sort_keys=True,indent=2))

if __name__=='__main__':
    os.umask(0o077)
    run()
