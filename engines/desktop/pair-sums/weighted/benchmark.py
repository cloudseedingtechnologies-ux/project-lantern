"""Four-rotation CPU comparison of full streams including incomplete results."""
import sys,os
for t in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[t]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mass import *
from route import one,mark
from angle_search import Pilot,np
from weighted_search import WeightedPilot
from direct import Raw
from delta import scipy
from statistics import median
import resource,gc
from collections import defaultdict
import judge
clock=time.process_time_ns
names=('prior','sum','four','raw')
def execute(poly,arm,rs,qs):
    t0=clock()
    if arm=='raw':
        st=Raw(rs,poly)
    elif arm=='prior':
        st=table(rs,poly,'precision')
        is_directional,meta=mark(st)
        need(is_directional,'unexpected groups')
    else:
        st=prepare(rs,poly,0 if arm=='sum' else 4)
        meta=binding(st)
    t1=clock()
    if arm=='raw':
        obs=list(st.run(qs))
    elif arm=='prior':
        obs,_=one(st,qs,meta['seal'],Pilot(st),None)
    else:obs,_,_=block(st,qs,meta)
    t2=clock()
    common=[[v['key'],v['old_hex'],v['original'],v['hex']] for v in obs]
    digest=phash(common)
    t3=clock()
    return dict(build=t1-t0,calls=t2-t1,hash=t3-t2,full=t3-t0,sha256=digest,holds=sum(e[-1] is None for e in common)),common
def benchmark(src,out):
    poly=coeffs(src)
    sample={k:(rs,qs) for k,rs,qs in panels('imbalance') if k[0]=='original'}
    need(len(sample)==4,'suite changed')
    paths={'prior':'confirm/new','sum':'weighted/repair0','four':'weighted/repair4'}
    expected={}
    for arm,path in paths.items():
        data=list(map(json.loads,(ROOT/path/'decisions.jsonl').read_bytes().splitlines()))
        for key in sample:
            rules=[[v['key'],v['old_hex'],v['original'],v['hex']] for v in data if tuple(v['key'][:3])==key]
            need(len(rules)==72,'missing records')
            expected[key,arm]=phash(rules)
    # A full independent reference comparison for the value-scanning baseline.
    pg=judge.poly_grid(judge.files_from(ROOT/'drive')['v22/poly.json'])
    raw_original=Counter()
    for _,key,values,queries in judge.panels('imbalance'):
        if key not in sample:continue
        answers=list(Raw(sample[key][0],poly).run(sample[key][1]))
        for t,x in zip(answers,queries,strict=True):
            data,h=judge.problem(values,x,pg)
            b=judge.summed(data);a=judge.judge(b,h);r=judge.judge(b,t['hex'])
            need(t['old_hex']==h and a['status']==('FAIL' if t['original']=='MISS' else 'PASS'),'base')
            need(r['status']=='PASS' and ((t['hex']==h)==(a['status']=='PASS')),'new')
            if t['hex']!=h:need(r['upper_ppq']*200<=10**15,'target')
            raw_original[t['original']]+=1
        expected[key,'raw']=phash([[v['key'],v['old_hex'],v['original'],v['hex']] for v in answers])
    start=clock();expgrid.cache_clear();tangent.cache_clear()
    [expgrid(i) for i in range(-768,769)];[tangent(i) for i in range(-64,65)]
    common=clock()-start
    start=clock();decode_group.cache_clear();decode_group(4)
    packed4=clock()-start
    start=clock();decode_group(3);packed3=clock()-start
    hist=[]
    for rep in range(4):
        for i,(key,(rs,qs)) in enumerate(sample.items()):
            shift=(rep+i)%4
            for arm in names[shift:]+names[:shift]:
                gc.collect()
                start=time.perf_counter_ns()
                stats,_=execute(poly,arm,rs,qs)
                wall=time.perf_counter_ns()-start
                need(stats['sha256']==expected[key,arm],'answer drift')
                hist.append(dict(arm=arm,key=key,rep=rep,wall=wall,**stats))
        print('finished',rep,flush=True)
    summary={}
    for arm in names:
        a=[t for t in hist if t['arm']==arm]
        trials={k:[sum(t[k] for t in a if t['rep']==j) for j in range(4)] for k in ('full','build','calls','hash','holds','wall')}
        summary[arm]=dict(totals=trials,median={k:median(v) for k,v in trials.items()})
    dump(out,dict(cpu='process_time_ns',wall='perf_counter_ns',python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
        queries=288,streams=list(sample),rotations=4,all_digests_matched=True,raw_original=dict(raw_original),
        setup_ns=dict(shared=common,prior=packed3,four=packed4),results=summary,
        high_water_all_arms_linux_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,runs=hist))
if __name__=='__main__':
    os.umask(0o077);benchmark(Path(sys.argv[1]),Path(sys.argv[2]))
