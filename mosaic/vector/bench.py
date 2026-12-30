"""Matched resident Python timings, including building pair couplings each call.
Usage: python3 -IBS bench.py /absent/results-directory
No submission deadlines, artificial service model, GPU or disk-read timing.
"""
import sys,csv,random,platform,time,json,gc
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from vector import fast,exact
from data import frozen,old,original,fresh
from heads import cases
seed=json.loads((root/'draw.json').read_bytes())['seed']
result=Path(sys.argv[1])
result.mkdir(exist_ok=False)
summary={'implementation':platform.python_implementation(),'python':platform.python_version(),
    'system':platform.system(),'architecture':platform.machine(),'units':'ms per resident cohort',
    'setup_excludes':'generating fixtures, loading and CSV writes', 'rounds':5,'sets':{}}
def quick(c,p):return fast(c,p)[0]
def exact_only(c,p):return exact(c,p)[0]
def staged(c,p):
    q,stage,m=fast(c,p)
    if stage!='unresolved':return q
    return exact_only(c,p)
methods={'old':old,'quick':quick,'exact':exact_only,'staged':staged,'corners':frozen['endpoints']}
runs=(result/'timing.csv').open('x',newline='')
tab=csv.writer(runs,lineterminator='\n')
tab.writerow('cohort round position method requests pass wall_ns cpu_ns'.split())
for a,panel in [('multi',[(c,p) for n,_,c,p in original() if n=='multi']),
                ('heads',[(c,p) for _,c,p,_ in cases()]),
                ('fresh',[(c,p) for _,c,p,_ in fresh(seed)])]:
    for f in methods.values():
        for c,p in panel[:24]:f(c,p)
    order=list(methods)
    times={k:[] for k in order}
    for r in range(5):
        for idx,k in enumerate(order[r:]+order[:r]):
            f=methods[k]
            gc.collect()
            start=time.perf_counter_ns()
            cpu=time.process_time_ns()
            count=sum(f(c,p) for c,p in panel)
            core=time.process_time_ns()-cpu
            wall=time.perf_counter_ns()-start
            tab.writerow((a,r,idx,k,len(panel),count,wall,core))
            times[k].append((wall/1e6,core/1e6,count))
    summary['sets'][a]={}
    for k,t in times.items():
        if len(set(v[2] for v in t))!=1:raise ValueError('unstable verdicts')
        summary['sets'][a][k]=dict(wall_ms=median(v[0] for v in t),cpu_ms=median(v[1] for v in t),passes=t[0][2],cases=len(panel))
    print(a,summary['sets'][a],flush=True)
runs.close()
(result/'timing.json').write_text(json.dumps(summary,indent=2)+'\n')

