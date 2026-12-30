"""Counterbalanced setup-only comparison for identical paired outputs."""
from pathlib import Path
from statistics import median
from time import process_time_ns
import sys,json,platform,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compact,paired,indexed,benchmark
from finite import need


def ranked(rom):
    # Separate optimized little-endian baseline. Packed pair is structural.
    indices=memoryview(rom)[:4096].cast('H')
    mask=(1<<256)-1
    for m in range(16):
        out=[]
        for j in range(m,2048,16):
            start=4096+(indices[j]<<6)
            x=int.from_bytes(rom[start:start+64],'little')
            out.append((x&mask,x>>256))
        yield m+1,tuple(out)


def run():
    need(sys.byteorder=='little','ranked baseline requires little-endian host')
    rom=benchmark.paired_bytes()
    steps=compact.checked(rom[65280:66608])
    methods=dict(legacy=lambda:benchmark.legacy(rom,True),packed=lambda:ranked(rom),
                 signed_then_paired=lambda:benchmark.as_pairs(compact.rows()),
                 paired_zero=paired.pairs,indexed_zero=indexed.pairs,indexed_supplied=lambda:indexed.pairs(steps))
    for chunk in zip(*(f() for f in methods.values()),strict=True):need(all(y==chunk[0]for y in chunk),'outputs')
    order=list(methods)
    records={k:[]for k in methods}
    reps=20
    for cycle in range(24):
        for k in order:
            f=methods[k]
            t=process_time_ns()
            for _ in range(reps):benchmark.run(f)
            delta=process_time_ns()-t
            records[k].append(delta//reps)
        order=order[1:]+order[:1]
    return dict(python=platform.python_version(),platform=sys.platform,machine=platform.machine(),
                affinity=sorted(os.sched_getaffinity(0)),nice=os.nice(0),status='PASS',
                repetitions=reps,cycles=24,median_ns={k:median(v)for k,v in records.items()},process_ns=records)


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
