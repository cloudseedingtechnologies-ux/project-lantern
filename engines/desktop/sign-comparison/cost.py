"""Development timings and all-call counts. Give the base extraction then its replay's v29 directory.
Example: python3 -IBS cost.py ../Lantern-Desktop-Seven-Bins-v1.0.0 ../quick/v29
"""
from pathlib import Path
import json,csv,lzma,sys,os,random,statistics,platform
from time import process_time_ns as cpu,perf_counter_ns as wall
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'engineering'),str(BASE/'scripts'),str(BASE/'post')]
import check as ck
from check import need,digest,series,expanded,centered,trial
import timing,lean_cpu,fast_center,moment

def workloads():
    with lzma.open(HERE/'records/physical.jsonl.xz') as f:
        panel=[(p[-1][0][0],p[3],p[4]) for p in map(json.loads,f)]
    need(len(panel)==168,'probe count')
    random.Random(343515).shuffle(panel)
    yield 'edges',panel
    d=defaultdict(list)
    for r in csv.DictReader((HERE/'records/E.csv').open()):
        d[r['group']].append(r['key'])
    use=set()
    for group in sorted(d):
        use.update(sorted(d[group],key=lambda k:digest(b'E-timing-before-integration'+bytes.fromhex(k)))[:12])
    panel=[]
    for k,_,_,t,rows,_ in ck.rows('inputs'):
        if k in use:panel.append((k,t,rows))
    need(len(panel)==len(use)==96,'sample selection')
    random.Random(343516).shuffle(panel)
    yield 'E_sample',panel

def measure(methods,args,build):
    log=[]
    order=list(methods)
    for j in range(len(order)):
        for k in order[j:]+order[:j]:
            fn=methods[k]
            t0=wall()
            u0=cpu()
            if build:
                for _,t,r,_ in args:res=fn(lean_cpu.build(r),t)
            else:
                for _,t,_,b in args:res=fn(b,t)
            du=cpu()-u0
            dt=wall()-t0
            log.append([j,k,du,dt])
    return dict(raw_rotation_method_cpu_wall_ns=log,
          medians_ns={k:[int(statistics.median(x[i] for x in log if x[1]==k)/len(args))
                         for i in (2,3)] for k in order})

def main():
    v29=Path(sys.argv[2]).resolve()
    ck.check(v29/'SHA256SUMS',v29)
    alt,_=timing.load(v29)
    rom=moment.provision()
    need(rom==(BASE/'scripts/series.bin').read_bytes(),'image')
    methods={'v29':alt['astra'],'adaptive':alt['reference']}
    for name,obj in [('signed',series),('expanded',expanded),('centered',centered),
                     ('moment',moment),('fast_center',fast_center)]:
        methods[name]=lambda bank,t,o=obj:o.decide(bank,t,rom)
    out={}
    for tag,selected in workloads():
        counts=defaultdict(Counter)
        args=[]
        for key,t,data in selected:
            bank=lean_cpu.build(data)
            need(key==trial.key(t,data) and bank==trial.stream.build(data),'identity')
            res={k:fn(bank,t) for k,fn in methods.items()}
            need(res['centered']==res['fast_center'],'optimized equivalence')
            truth=res['adaptive']
            correct='YES' if truth['feasible'] else 'NO'
            for name,r in res.items():
                if name=='adaptive':
                    counts[name][correct]+=1
                    continue
                need(r[1]=='HOLD' or r[1]==correct,'truth')
                if list(r[0])!=truth['words']:
                    if r[1]=='YES':need(timing.truth.ref.solve(bank,t,r[0])['delivered_pass'],'actual')
                counts[name][r[1]]+=1
            args.append((key,t,data,bank))
        # Time each full rotation of these reference routines, including every HOLD.
        q=measure(methods,args,False)
        both=measure({k:methods[k] for k in ('v29','adaptive','expanded','centered','moment','fast_center')},args,True)
        prep=[]
        for j in range(6):
            u=cpu()
            for _,_,data,_ in args:b=lean_cpu.build(data)
            prep.append((cpu()-u)//len(args))
        out[tag]=dict(count=len(selected),counts=counts,query=q,combined=both,builder_samples_cpu_ns=prep,
                      keys=[x[0] for x in args])
    start=cpu()
    for _ in range(40):moment.provision()
    print(json.dumps(dict(python=platform.python_version(),arch=platform.machine(),cores=len(os.sched_getaffinity(0)),
        results=out,shared_rom_build_cpu_ns=(cpu()-start)//40,
        note='Median of rotated batch means per request. Parse and disk excluded. No actual model or fallback.',
        script=digest(Path(__file__).read_bytes())),indent=2,sort_keys=True))
if __name__=='__main__':main()
