"""Local steady and request-cold timings. The independent oracle is offline."""
import sys,json,time,statistics,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from certified import Tables,Sealed,np,require
from compare import Dense
from synthetic import block,tail
from qualify import digest

clock=time.perf_counter_ns
MODES=('chunks','bits','full','dense')


def measure(mode,packets,receipts,share=True):
    # No reusable state between calls to measure. Inputs are already in memory.
    total_start=clock()
    tables=Tables('bits' if mode=='bits' else 'chunks') if mode!='dense' else None
    lookup=clock()-total_start
    seals=[];queries=[];records=[]
    storage=0
    for j,(name,qq,k,v) in enumerate(packets):
        for i,q in enumerate(qq):
            if i==0 or not share:
                start=clock()
                kv=Sealed(k,v,full=(mode=='full')) if tables else Dense(k,v)
                seals.append(clock()-start)
            start=clock()
            p=kv.evaluate(q,tables) if tables else kv.evaluate(q)
            queries.append(clock()-start)
            records.append((name+'_'+str(i),p))
            if not share and i+1<len(qq):del kv
        if tables:
            size=kv.k.nbytes+kv.v.nbytes+sum(x.nbytes for _,x in kv.limbs)
            if kv.K is not None:size+=kv.K.nbytes
        else:size=kv.k.nbytes+kv.v.nbytes+kv.K.nbytes+kv.V.nbytes
        storage=max(storage,size)
        del kv
    total=clock()-total_start
    for name,p in records:
        target=receipts[name]['methods'][mode]
        require(p['identity']==receipts[name]['input_words_sha256'] and
                p['result']==target['result'] and p['trial']==target['trial_bf16'],'timing mismatch')
        if tables:require(digest(p)==target['proof_sha256'],'proof mismatch')
    return dict(lookup=lookup,seal_each=seals,online_each=queries,elapsed=total,
                online=sum(queries),seals=sum(seals),largest_persistent_packet_arrays_bytes=storage)


def benchmark(reps=9):
    expected=json.loads((ROOT/'qualification.json').read_text())
    truth={r['id']:r for r in expected['records']}
    workloads={'seven':[block(i) for i in range(5)],'refusal':[tail()]}
    runs={k:{m:[] for m in MODES} for k in workloads}
    for i in range(reps+1):
        offs=i%len(MODES)
        for mode in MODES[offs:]+MODES[:offs]:
            for name,data in workloads.items():
                sample=measure(mode,data,truth)
                if i:runs[name][mode].append(sample)
    stats={}
    for name,trial in runs.items():
        stats[name]={}
        for mode,rows in trial.items():
            stats[name][mode]={}
            for k in ('lookup','online','seals','elapsed'):
                data=[r[k] for r in rows]
                stats[name][mode][k]=dict(median=round(statistics.median(data)/1e6,4),
                    low=round(min(data)/1e6,4),high=round(max(data)/1e6,4))
    return dict(timer='perf_counter_ns',cpu_threads=1,platform=platform.machine(),numpy=np.__version__,
        python=platform.python_version(),repetitions=reps,discarded_warmups=1,
        scope='Prepared in-memory input. New tables and K/V for every pass. Output and numerical proof constructed inside timer. Independent recheck and serialization outside timer.',
        stats_ms=stats,raw_ns=runs)


def reuse(reps=10):
    truth={r['id']:r for r in json.loads((ROOT/'qualification.json').read_text())['records']}
    data=[block(i) for i in range(5)]
    runs={'per_group':[],'per_head':[]}
    for i in range(reps+1):
        for label in (list(runs) if i%2 else list(runs)[::-1]):
            sample=measure('chunks',data,truth,share=(label=='per_group'))
            if i:runs[label].append(sample)
    return dict(lookup_included=True,discarded_warmups=1,raw_ns=runs,python=platform.python_version(),
                numpy=np.__version__,cpu_threads=1,
                median_ms={m:round(statistics.median(r['elapsed'] for r in rows)/1e6,4) for m,rows in runs.items()})


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--reuse']):raise SystemExit('bench.py [--reuse]')
    print(json.dumps(reuse() if sys.argv[1:] else benchmark(),sort_keys=True,indent=2))
