"""A common CPU comparison for two development workloads and six policies.
Use pre-parsed rows and warm banks. Check all decisions and observed word changes.
"""
from pathlib import Path
import json,os,sys,statistics,platform
from time import process_time_ns as cpu,perf_counter_ns as wall
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"engineering"),str(R/"scripts"),str(R/"post")]
import lazy,quick,compare_cpu as cc,density,timing,fast_center as full,centered as c,trial
from truth import ref,dump,sha,need
def main(src,panels,dest):
    old,_=timing.load(src)
    image=c.provision()
    qrom=quick.provision()
    need(qrom==(H/"quick.bin").read_bytes() and image==(R/"scripts/series.bin").read_bytes(),"images")
    methods={"v29":old["astra"],"adaptive":old["reference"],
        "fast":lambda b,t:full.decide(b,t,image),
        "gate":lambda b,t:quick.decide(b,t,image,qrom)[1],
        "filtered":lambda b,t:lazy.decide(b,t,image,qrom)[1],
        "eager":lambda b,t:lazy.decide(b,t,image,qrom,True)[1]}
    reg={}
    for tag,fn in (("historical",cc.get),("density",density.dense)):
        panel=fn(panels)
        keys=[k for name,k,t,s,b in panel]
        base=json.loads((R/"evidence/recorded"/("compare-python3.json" if tag=="historical" else "dense-python3.json")).read_bytes())
        need(keys==[s[1] for s in base["sample"]],"sample consistency")
        events=Counter()
        outcomes={k:Counter() for k in methods}
        for _,key,t,rows,b in panel:
            need(full.build(rows)==b and key==trial.key(t,rows),"identity")
            results={k:f(b,t) for k,f in methods.items()}
            r=results["adaptive"]
            for k,p in results.items():
                if k=="adaptive":
                    outcomes[k]["YES" if r["feasible"] else "NO"]+=1
                    continue
                outcomes[k][p[1]]+=1
                if p[1]=="YES":need(ref.solve(b,t,p[0])["delivered_pass"],"actual delivery")
                if p[1]=="NO":need(not r["feasible"],"exclusion")
            route,z=quick.decide(b,t,image,qrom)
            events[route]+=1
            need(results["filtered"]==results["eager"] and results["filtered"][:2]==results["fast"][:2],"agreement")
            if route=="quick":
                events["boundary_work"]+=int(bool(results["filtered"][-1]))
                events["filtered_recovered"]+=int(z[0]!=results["filtered"][0])
            events["changed_nearest_vectors"]+=int(tuple(r["words"])!=z[0])
            if route=="quick":events["guard_open"]+=int(not z[2])
            else:need(z==results["fast"],"ordinary trace")
        def timed(build):
            data=[(rows if build else b,t) for _,_,t,rows,b in panel]
            order=list(methods)
            log=[]
            for j in range(len(order)):
                for k in order[j:]+order[:j]:
                    fn=methods[k]
                    w=wall()
                    u=cpu()
                    if build:
                        for v,t in data:a=fn(full.build(v),t)
                    else:
                        for v,t in data:a=fn(v,t)
                    u=cpu()-u
                    w=wall()-w
                    log.append([j,k,u,w])
            return dict(raw_rotation_name_cpu_wall_ns=log,median_cpu_wall_ns={k:[int(statistics.median(row[i] for row in log if row[1]==k)/len(data)) for i in (2,3)] for k in order})
        reg[tag]=dict(requests=len(keys),key_sequence_sha256=sha(''.join(keys).encode()),events=events,
             outcomes=outcomes,query=timed(False),combined=timed(True))
        print(tag,dict(events),reg[tag]["query"]["median_cpu_wall_ns"],reg[tag]["combined"]["median_cpu_wall_ns"],flush=True)
    init=cpu()
    for _ in range(200):quick.provision()
    cost=(cpu()-init)//200
    dump(dest,dict(results=reg,python=platform.python_version(),platform=platform.machine(),
         mean_extra_provision_cpu_ns=cost,affinity_count=len(os.sched_getaffinity(0)),
         scope="Existing development sample. No hardware claim. Parse, IO and model excluded. Every call counted."))
if __name__=="__main__":
    os.umask(0o077)
    main(*(Path(z).resolve() for z in sys.argv[1:]))
