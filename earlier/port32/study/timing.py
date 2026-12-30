"""Controlled host measurements. Instrumented resident Python. No production rate inference."""
from pathlib import Path
import sys,platform,statistics,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
from freeze import check,get
import device
from math import ceil
SCHEDULE=('HTight','P','S23','S31','E23','E31','D344','Pack3','U9','G9','L9','A9','U13','MixU','Mix','Tab32')
def percentile(v,p):
    return sorted(v)[ceil(len(v)*p/100)-1]
def table(t):
    old=meter.table() if t in BASE or t.startswith('E')else b''
    return old if t in BASE else device.tables({t},old)[t]
def seal_one(t,raw,m,tab):
    if t in BASE:return baseline_seal(raw,m,(t,))[0][t]
    return device.build(t,raw,m,tab)
def query_one(t,tab,d,raw,q,m,b):
    return run_base(t,tab,raw,q,m,b) if t in BASE else device.read(t,d,q,m,b)
def measure(prospective,out,reps=3):
    out.mkdir()
    check()
    seed=bytes.fromhex(get('seed.json')['hex'])
    inputs=list(data('blind',seed))
    ledger=rows(prospective/'ledger.csv')
    index={(r['name'],int(r['q']),r['method']):r for r in ledger}
    need(len(index)==20736 and len(inputs)==192,'workload')
    times=[];cold=[]; tables={}
    for t in SCHEDULE:
        cpu=time.process_time_ns()
        begin=clock();tables[t]=table(t);end=clock()
        cold.append(dict(method=t,elapsed=end-begin,cpu=time.process_time_ns()-cpu,bytes=len(tables[t]),digest=digest(tables[t])))
    save(out/'rom.csv',cold)
    ref=clock()
    for rep in range(reps):
        for i in range(len(inputs)):
            # A fixed permutation each repetition. Only one query at a time.
            p,n,f,m,raw,qs,reuse=inputs[(i*85+rep*71)%192]
            h=(i+rep*5)%len(SCHEDULE)
            for pos,t in enumerate(SCHEDULE[h:]+SCHEDULE[:h]):
                tab=tables[t]
                cost=time.process_time_ns()
                begin=clock()
                b=seal_one(t,raw,m,tab)
                end=clock();cpu=time.process_time_ns()-cost
                vals=[(0,0,begin,end,cpu,'SEALED',0)]
                decisions=[]
                for j,q in enumerate(qs):
                    cost=time.process_time_ns()
                    begin=clock()
                    z=query_one(t,tab,tables,raw,q,m,b)
                    end=clock();cpu=time.process_time_ns()-cost
                    vals.append((j+1,q,begin,end,cpu,z.get('outcome',z['status']),z['credits']))
                    decisions.append(z)
                tid=digest(b)
                for q,z in zip(qs,decisions,strict=True):
                    old=index[n,q,t]
                    need(old['tree']==tid and old['words']==words(z['words']) and int(old['credits'])==z['credits'] and old['result']==z.get('outcome',z['status']),'timing mismatch')
                for j,q,begin,end,cpu,status,bill in vals:
                    times.append(dict(method=t,rep=rep,name=n,family=f,position=pos,index=j,q=q,reuse=reuse,submit=begin-ref,
                        completed=end-ref,elapsed=end-begin,cpu=cpu,queue=0,verdict=status,credits=bill))
        print('complete',rep+1,len(times),flush=True)
    stop=clock()
    save(out/'samples.csv',times)
    jwrite(out/'environment.json',dict(python=platform.python_version(),system=platform.system(),machine=platform.machine(),
        affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,ns_with_loop_and_cross_check=stop-ref,
        diagnostic='Instrumented CPython, serial, resident. 192 streams. No service queue, pressure injection or eviction trial.',repeats=reps))
    aggregate(times,out)
def aggregate(times,out):
    results=[]
    for t in SCHEDULE:
        r=[x for x in times if x['method']==t]
        for mode in ('full','prefix'):
            x=[a for a in r if a['index'] and (mode=='full'or a['index']<=a['reuse'])]
            setup=[a['elapsed'] for a in r if not a['index']]
            q=[a['elapsed']for a in x]
            y=sum(a['verdict']=='YES'for a in x)
            trials=len(set(a['rep']for a in x))
            combo=sum(q)+sum(setup)
            results.append(dict(method=t,panel=mode,trials=trials,streams=len(set(a['name']for a in x)),calls=len(x),
              accurate=y,negative=sum(a['verdict']=='IMPOSSIBLE'for a in x),abstain=sum(a['verdict']=='HOLD'for a in x),
              seal_p50_ns=percentile(setup,50),seal_ns=sum(setup),read_ns=sum(q),combined_ns=combo,
              p50_ns=percentile(q,50),p95_ns=percentile(q,95),p99_ns=percentile(q,99),
              read_deliveries_s=round(y*1e9/sum(q),3),inclusive_deliveries_s=round(y*1e9/combo,3)))
    save(out/'summary.csv',results)
if __name__=='__main__':measure(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3])if len(sys.argv)>3 else 3)
