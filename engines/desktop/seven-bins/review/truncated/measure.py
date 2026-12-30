"""Offline, single-core, full-frame CPU comparisons. No inference or model replay."""
from pathlib import Path
import sys,os,json,gc,statistics,time,platform,tracemalloc
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fixtures as f
import truncated as t

OPS={'full':(f.base.pack,f.base.unpack),
     'single':(lambda st:t.pack(st,'single'),lambda b:t.unpack(b,'single')),
     'split':(lambda st:t.pack(st,'split'),lambda b:t.unpack(b,'split')),
     'shift':(lambda st:f.packed_bank.pack(st,'shift'),lambda b:f.packed_bank.unpack(b,'shift')),
     'mixed':(lambda st:f.packed_bank.pack(st,'mixed'),lambda b:f.packed_bank.unpack(b,'mixed'))}
BATCHES=3

def check(c):
    if not c:raise ArithmeticError('fixture or round trip')

def timed(panel):
    ref=sha256()
    samples={name:[] for name in OPS}
    for batch in range(BATCHES):
        for reps in samples.values():reps.append([])
        for j,st in enumerate(panel):
            names=list(OPS)
            offset=(j+batch)%len(names)
            for mode in names[offset:]+names[:offset]:
                enc,dec=OPS[mode]
                a=time.process_time_ns()
                buf=enc(st)
                b=time.process_time_ns()
                new=dec(buf)
                c=time.process_time_ns()
                check(st==new)
                if batch==0 and mode=='full':ref.update(buf)
                samples[mode][-1].append((b-a,c-b))
    summaries={}
    for name,series in samples.items():
        frames=list(zip(*series))
        encode=[statistics.median(x for x,y in group) for group in frames]
        decode=[statistics.median(y for x,y in group) for group in frames]
        summaries[name]=dict(pack_ns_median=statistics.median(encode),
                             unpack_ns_median=statistics.median(decode),
                             pack_ns_sum=sum(encode),unpack_ns_sum=sum(decode))
    return dict(frames=len(panel),base_sha256=ref.hexdigest(),summary=summaries,cpu_samples_ns=samples)

def traced(fn,x):
    gc.collect()
    tracemalloc.start(1)
    v=fn(x)
    live,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return v,peak

def measured(st):
    report={}
    for key,(enc,dec) in OPS.items():
        buf,p=traced(enc,st)
        result,q=traced(dec,buf)
        check(result==st)
        report[key]=dict(size=len(buf),pack_peak=p,unpack_peak=q)
    return report

def main():
    allowed=tuple(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else ()
    cpu=allowed[0] if len(allowed)==1 else None
    a=list(f.frame19());b=list(f.edge())
    for enc,dec in OPS.values():
        for i in (0,4):check(dec(enc(a[i]))==a[i])
    first=timed(a)
    check(first['base_sha256']==f.ORIGINAL)
    return dict(python=platform.python_version(),cpu=cpu,order='cyclic rotation per state and batch',
        batches=BATCHES,clock='process_time_ns',original=first,additional=timed(b),
        tracemalloc='Peak traced bytes per call after warmup, excluding input and including returned object.',
        original_65536=measured(a[11]),two_full_ranks=measured(f.summit(65536,32768)))
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
