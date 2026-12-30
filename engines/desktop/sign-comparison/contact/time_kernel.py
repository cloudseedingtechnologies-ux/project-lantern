"""Input-balanced retrospective CPU comparison. Timing is never a pass criterion.
Run from the addendum as python3 -IBS contact/time_kernel.py BASE
"""
import sys,os,json,lzma,random,statistics,platform,time
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'post'),str(BASE/'scripts'),str(BASE/'engineering'),str(BASE/'independent')]
import audit,algebra,pressure,integral_reader,single,centered,referee,fast_center,lean_cpu
from audit import digest,js,need
def samples():
    data=json.loads((HERE/'pressure.json').read_bytes())
    d,p=pressure.source()
    saved=json.loads((HERE/'kernel.json').read_bytes())['records']
    fixed={r[0]:r[-1] for r in saved}
    cases=[]
    for r in data['records']:
        t,rows,code=pressure.generate(d,p,r['m'],r['mixed'])
        cases.append((r['key'],t,rows,fixed[r['key']]))
    new=HERE.parent/'panel/results'
    pick=[]
    with lzma.open(new/'inputs.jsonl.xz') as x,lzma.open(new/'raw.jsonl.xz') as y:
        for inp,res in zip(map(json.loads,x),map(json.loads,y),strict=True):
            key,_,i,t,rows,_=inp
            need(res[0]==key,'F id')
            pick.append((key,t,rows,res[2]['integral'][3]))
    pick=sorted(pick,key=lambda row:digest(b'Lantern-time-F'+bytes.fromhex(row[0])))[:96]
    return dict(pressure=cases,F_sample=pick)

def now():return time.process_time_ns(),time.perf_counter_ns()
def elapsed(t):
    u=now()
    return [x-y for x,y in zip(u,t)]
def main():
    if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,[min(os.sched_getaffinity(0))])
    d=now();mapping=audit.tables();map_time=elapsed(d)
    d=now();image=single.provision();base_time=elapsed(d)
    methods=dict(centered=lambda b,t:centered.decide(b,t,image),lift=lambda b,t:single.decide(b,t,image,mapping),
                 integral=lambda b,t:integral_reader.decide(b,t,image,mapping),
                 optimized=lambda b,t:fast_center.decide(b,t,image),adaptive=referee.solve)
    result={}
    for label,records in samples().items():
        random.Random(712933).shuffle(records)
        counts={k:Counter() for k in methods}
        queries=[]
        for key,t,rows,pin in records:
            need(digest(js([t,sorted(rows)]))==key,'key')
            b=lean_cpu.build(rows)
            need(b==referee.make_bank(rows),'bank')
            allres={k:f(b,t) for k,f in methods.items()}
            truth=allres.pop('adaptive')
            need(allres['centered']==allres['optimized'],'same baseline')
            need(digest(js(allres['integral']))==pin,'identical integral reader')
            target='YES' if truth['feasible'] else 'NO'
            counts['adaptive'][target]+=1
            for method,r in allres.items():
                counts[method][r[1]]+=1
                if r[1]=='YES':
                    need(truth['feasible'] and (list(r[0])==truth['words'] or referee.solve(b,t,r[0])['delivered_pass']),'accuracy')
                if r[1]=='NO':need(not truth['feasible'],'false exclusion')
            queries.append((b,t,rows))
        raw=[];n=len(queries)
        # One complete rotation of every method in each position, then reverse it.
        for cycle in range(2):
            for j in range(len(methods)):
                order=list(methods)[::1-2*cycle]
                order=order[j:]+order[:j]
                for stage in (['query','combined'] if (j+cycle)%2==0 else ['combined','query']):
                    for label2 in order:
                        fn=methods[label2]
                        d=now()
                        if stage=='query':
                            for b,t,rows in queries:r=fn(b,t)
                        else:
                            for _,t,rows in queries:r=fn(lean_cpu.build(rows),t)
                        raw.append([cycle,j,stage,label2,*elapsed(d)])
                d=now()
                for _,_,rows in queries:b=lean_cpu.build(rows)
                raw.append([cycle,j,'build','common',*elapsed(d)])
        ranges={}
        for stage in ('query','combined','build'):
            ranges[stage]={}
            for method in (methods if stage!='build' else ['common']):
                v=[r[-2]/n for r in raw if r[2:4]==[stage,method]]
                need(len(v)==10,'rotation')
                ranges[stage][method]=[round(min(v)),round(statistics.median(v)),round(max(v))]
        result[label]=dict(keys=[r[0] for r in records],count=n,decisions=counts,cpu_ns_per_call=ranges,raw=raw)
    print(json.dumps(dict(python=platform.python_version(),machine=platform.machine(),script=digest(Path(__file__).read_bytes()),
                    notes='Warm CPU time on shared Cloud. Median of 10 rotated batch means, min/median/max. All calls including abstentions. Common build on compressed rows. No fallback, parsing, I/O, GPU or model. Checked source and optimized source are separate.',
                    provision_cpu_wall_ns=dict(map=map_time,base=base_time),results=result),indent=2,sort_keys=True))
if __name__=='__main__':main()
