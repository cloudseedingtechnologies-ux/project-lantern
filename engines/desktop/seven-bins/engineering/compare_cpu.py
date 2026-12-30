"""Post-study CPU observation on the original 112 + 28 from C + all 20 stress controls.
Sample chosen by key, no filtering by outcomes. Equal bank, time every call including abstentions.
"""
import json,gzip,os,sys,random,statistics,platform,hashlib
from pathlib import Path
from collections import Counter
from time import process_time_ns as cpu,perf_counter_ns as wall
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"scripts")]
import timing,trial,lean_cpu,series
from intake import need,dump,sha

def get(p):
    a=[(s,k,t,rows,b) for s,k,t,b,rows,res in timing.select(p)]
    q=p/"third"
    trial.pin(q/"RAW")
    with (q/"raw.jsonl").open() as f:
        choice=set(sorted((json.loads(s)[0] for s in f),key=lambda k:sha(b'budget-study'+bytes.fromhex(k)))[:28])
    with (q/"inputs.jsonl").open() as f:
        for k,_,_,t,rows,_ in map(json.loads,f):
            if k in choice:
                a.append(("third",k,t,rows,trial.stream.build(rows)))
    for lab in ("requests","pairs"):
        for record in map(json.loads,gzip.open(R/("stress/"+lab+".jsonl.gz"))):
            rows=record["rows"]
            a.append((lab,record["key"],record["T"],rows,trial.stream.build(rows)))
    need(len(set(s[1] for s in a))==len(a)==160,"sample")
    random.Random(98444).shuffle(a)
    return a

def observe(src,panels,dst,selector=get,extra=None):
    sample=selector(panels)
    old,init=timing.load(src)
    rom=series.provision()
    need(rom==(R/"scripts/series.bin").read_bytes(),"image")
    stages={
       "v29":old["astra"],"patched":old["patched"],"wide":old["wide"],
       "series":lambda b,t:series.decide(b,t,rom),
       "lean":lambda b,t:lean_cpu.decide(b,t,rom),
       "reference":old["reference"]}
    counts={k:Counter() for k in stages}
    raw=[]
    banks=[]
    for name,key,t,rows,b in sample:
        need(trial.key(t,rows)==key and lean_cpu.build(rows)==b,"bank")
        results={k:f(b,t) for k,f in stages.items()}
        need(results["lean"]==results["series"],"all fields")
        for k,a in results.items():
            if k=="reference":
                status="YES" if a["feasible"] else "NO"
            else:
                status=a[1]
                if status=="YES":
                    if list(a[0])!=results["reference"]["words"]:
                        need(timing.truth.ref.solve(b,t,a[0])["delivered_pass"],"delivery")
                    else:need(results["reference"]["feasible"],"delivery")
                if status=="NO":
                    need(not results["reference"]["feasible"],"exclusion")
            counts[k][status]+=1
        banks.append((b,t))
        raw.append((rows,t))
    def run_order(methods,args,repeats):
        order=list(methods)
        log=[]
        for p in range(repeats):
            for j in range(len(order)):
                for k in order[j:]+order[:j]:
                    fn=methods[k]
                    v0=wall()
                    t0=cpu()
                    for x,y in args:v=fn(x,y)
                    t1=cpu()
                    v1=wall()
                    log.append([p,j,k,t1-t0,v1-v0])
        return dict(raw=log,ns_per_call={k:[int(statistics.median(r[i] for r in log if r[2]==k)/len(args))
               for i in [3,4]] for k in order})
    prep=[]
    for k,f in init+[("series",series.provision)]:
        t0=cpu()
        for i in range(16):a=f()
        prep.append([k,len(a),(cpu()-t0)//16])
    query=run_order(stages,banks,1)
    build=run_order(dict(checked=lambda a,t:trial.stream.build(a),folded=lambda a,t:lean_cpu.build(a)),raw,2)
    # Include build and query in a single measured loop. Two policies share the faster builder.
    total=run_order(dict(v29=lambda a,t:stages["v29"](lean_cpu.build(a),t),
        series=lambda a,t:stages["series"](trial.stream.build(a),t),
        lean=lambda a,t:stages["lean"](lean_cpu.build(a),t)),raw,1)
    out=dict(python=platform.python_version(),machine=platform.machine(),cpu_affinity=len(os.sched_getaffinity(0)),
        requests=len(raw),records=sum(len(v[0]) for v in raw),tokens=sum(c for rows,t in raw for _,_,_,c in rows),
        zero_words=sum(not(x&32767) for rows,t in raw for a,j,w,c in rows for x in w),
        small=sum(series.route(t) is not None for rows,t in raw),sample=[[name,key] for name,key,*q in sample],
        outcomes=counts,prepare=prep,query=query,build=build,combined=total,
        timing_units="ns. Raw order repeat, rotation, name, process CPU ns, elapsed ns. Summary CPU and wall median of batch means. Preparation is image bytes and mean CPU over 16.",
        scope="Warm inputs. No IO, no accelerated decoding, no preexisting-state update. Every measured construction rebuilds a bank from pre-parsed rows with checks. Full stream count includes run-length groups. Single core shared Cloud, no native performance claim.")
    if extra:out["sensitivity"]=extra
    dump(dst,out)
    print(json.dumps({k:out[k]["ns_per_call"] for k in ["query","build","combined"]}))
if __name__=="__main__":
    os.umask(0o077)
    observe(*(Path(z).resolve() for z in sys.argv[1:]))
