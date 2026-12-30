"""Interleaved, CPU-only host timings for frozen and normalized readers."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median
from time import monotonic_ns,process_time_ns
import json
import os
import sys

HERE=Path(__file__).resolve().parent
h=run_path(str(HERE/"controls.py"))
variants={"all544":h["A"],"refine":h["B"]}


def call(fn,*args):
    c,w=process_time_ns(),monotonic_ns()
    result=fn(*args)
    return result,{"cpu_ns":process_time_ns()-c,"wall_ns":monotonic_ns()-w}


def serve(read,tree,buf,queries):
    return [read(tree,buf,q)for q in queries]


def need(ok,key):
    if not ok:
        raise ArithmeticError(key)


def run():
    pins=h["sources"]()
    rows=h["dense"]()
    queries=h["QUERIES"]
    buf,rom=call(h["B"]["make"])
    # Same public ROM. Warm both readers once before measuring batches.
    for name,v in variants.items():
        tr,_=v["build"](rows,buf)
        need(v["read"](tr,buf,queries[0])["status"]=="YES",name)
    trials={name:[] for name in variants}
    stable={}
    for i in range(4):
        order=list(variants)
        if i%2:
            order.reverse()
        for name in order:
            v=variants[name]
            (tree,s),sealing=call(v["build"],rows,buf)
            events,online=call(serve,v["read"],tree,buf,queries)
            labels=Counter(ev["outcome"] for ev in events)
            credits=[ev["credits"] for ev in events]
            need(labels=={"YES":544},labels)
            report={"tree_sha256":sha256(tree).hexdigest(),"setup_credits":s["credits"],
                    "online_credits":sum(credits),"peak_credits":max(credits),
                    "total_slots":sum(len(ev["visits"])for ev in events),
                    "ordered_words_sha256":sha256(repr([ev["words"] for ev in events]).encode()).hexdigest()}
            need(stable.setdefault(name,report)==report,"repeat consistency")
            trials[name].append(dict(position=order.index(name),seal=sealing,read_all=online))
            del events
    medians={name:{phase:{k:median(r[phase][k] for r in samples) for k in ("cpu_ns","wall_ns")}
         for phase in ("seal","read_all")} for name,samples in trials.items()}
    need(h["sources"]()==pins,"sources")
    pins["atlas_refine/timing.py"]=sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(dict(result="PASS",cpu_affinity=sorted(os.sched_getaffinity(0)),python=sys.version,
          trials=trials,medians=medians,shared_rom=rom,stable=stable,source_sha256=pins),
          indent=2,sort_keys=True))


if __name__=="__main__":
    run()
