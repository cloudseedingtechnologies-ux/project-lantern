"""Rotate CPU baselines on the same intact 72-call streams. Timing is variable."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
from pathlib import Path
import sys,time,gc,resource,statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from direct import *
from batch import read
from sum_search import Search
from delta import np,scipy
from receiver import table,trial,score,Proposer
NAMES=('primary','precision','keep','quick','raw_keep','raw_new')
K=(('initial','coherent',512),('initial','signed',512),('plain','paired',512),
   ('two_cell','paired',512),('original',23301,512),('original',23303,512))
clock=time.process_time_ns
def run_once(arm,rs,qs,poly):
    # Equal output envelope. Serialize a key and full BF16 words. All query parameters
    # are supplied. Materialization of the historical records and digest is separate.
    t0=clock()
    if arm=='primary':st=create(rs,poly,'base',200)
    elif arm.startswith('raw'):st=Raw(rs,poly)
    else:st=table(rs,poly,arm)
    t1=clock()
    if arm=='primary':
        proposer=Search(st,256)
        def ask(x):
            r=start(st,x)
            ids,p=proposer.propose(x,r)
            return [x.key,r['hex']]
        deliveries=[ask(x) for x in st.queries(qs)]
    elif arm.startswith('raw'):
        deliveries=[[x['key'],x['hex']] for x in st.run(qs,retain=arm=='raw_keep')]
    else:
        solver=Proposer(st)
        deliveries=[[x.key,score(st,x,solver,{})[2]] for x in st.queries(qs)]
    t2=clock()
    digest=phash(deliveries);t3=clock()
    return dict(preparation=t1-t0,answer=t2-t1,digest=t3-t2,total=t3-t0,
                sha256=digest,refusals=sum(x[-1] is None for x in deliveries))
def benchmark(src,records,raw,out,reps=3):
    out.mkdir(mode=0o700)
    poly=coeffs(src)
    streams={k:(rs,qs) for k,rs,qs in corpus('known',None) if k in K}
    expected={}
    for name in NAMES:
        records0=read(raw/(name+'.jsonl') if name.startswith('raw') else records/name/'decisions.jsonl')
        for k in K:
            items=[[v['key'],v['hex']] for v in records0 if tuple(v['key'][:3])==k]
            need(len(items)==72,'expected trials')
            expected[name,k]=phash(items)
    # Time the import-independent complete shared score/axis tables and private lookup expansion.
    start_time=clock()
    expgrid.cache_clear();tangent.cache_clear()
    _=[expgrid(x) for x in range(-768,769)]
    _=[tangent(x) for x in range(-64,65)]
    common=clock()-start_time
    front=clock()
    for b in (2,3):lut(b)
    quick_prep=clock()-front
    from half import decode_group
    front=clock()
    for b in (3,4):decode_group(b)
    keep_prep=clock()-front
    times=[]
    for repeat in range(reps):
        for idx,k in enumerate(K):
            rs,qs=streams[k]
            roll=(2*repeat+idx)%len(NAMES)
            for arm in NAMES[roll:]+NAMES[:roll]:
                gc.collect()
                elapsed=time.perf_counter_ns()
                v=run_once(arm,rs,qs,poly)
                wall=time.perf_counter_ns()-elapsed
                need(expected[arm,k]==v['sha256'] and v['refusals']==0,'timed answer drift '+arm)
                times.append(dict(repeat=repeat,stream=k,arm=arm,wall=wall,**v))
            print('finished',repeat,k,flush=True)
        dump(out/('trial-%02d.json'%repeat),times[-len(K)*len(NAMES):])
    med={}
    for name in NAMES:
        rows=[x for x in times if x['arm']==name]
        bystream={}
        for key in K:
            bystream['/'.join(map(str,key))]={col:statistics.median(t[col] for t in rows if t['stream']==key)
                for col in ('preparation','answer','digest','total','wall')}
        group={col:[sum(t[col] for t in rows if t['repeat']==r) for r in range(reps)]
               for col in ('preparation','answer','digest','total','wall')}
        med[name]=dict(stream_median_ns=bystream,whole_suite_ns=group,
                       whole_suite_median_ns={k:statistics.median(v) for k,v in group.items()})
    dump(out/'benchmark.json',dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
          reps=reps,streams=K,calls_per_repeat=len(K)*72,timing='process nanoseconds plus wall per run',
          tables_ns=dict(expgrid_and_tangent=common,quick=quick_prep,keep_or_precision=keep_prep),
          high_water_all_arms_linux_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          results=med,all_deliveries_matched=True))
if __name__=='__main__':
    os.umask(0o077);benchmark(*map(Path,sys.argv[1:5]))
