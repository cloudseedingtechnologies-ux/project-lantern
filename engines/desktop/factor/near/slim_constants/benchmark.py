"""CPU-only setup microbenchmark. No candidate workload or full attention timing."""
from statistics import median
from pathlib import Path
from time import process_time_ns
from hashlib import sha256
import os,sys,json,platform
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finite import POS,MAG,signed,need,H_PINS
import compact

def paired_bytes():
    ranks={x:i for i,x in enumerate(POS)}
    b=bytearray()
    for k in range(1,129):
        for m in MAG:
            b.extend(ranks[m*k].to_bytes(2,'little'))
    for t in POS:
        a,b0=signed(t)>>32,signed(-t)>>32
        b.extend((a+b0).to_bytes(32,'little'))
        b.extend((a-b0).to_bytes(32,'little'))
    steps=compact.steps()
    b.extend(compact.step_bytes())
    b.extend(bytes(69410-len(b)))
    b.extend((steps[0]>>176).to_bytes(61,'little'))
    b.extend(bytes(69649-len(b)))
    need(sha256(b).hexdigest()==H_PINS['paired'],'legacy input')
    return bytes(b)


def as_pairs(rows):
    for m,v in rows:
        yield m,tuple((v[128+k]+v[128-k],v[128+k]-v[128-k]) for k in range(1,129))


def legacy(rom,paired):
    for j in range(16):
        v=[] if paired else [1<<250]*257
        for k in range(1,129):
            i=32*(k-1)+2*j
            addr=4096+64*int.from_bytes(rom[i:i+2],'little')
            u=int.from_bytes(rom[addr:addr+32],'little')
            w=int.from_bytes(rom[addr+32:addr+64],'little')
            if paired:v.append((u,w))
            else:
                v[128+k]=(u+w)>>1
                v[128-k]=(u-w)>>1
        yield j+1,tuple(v)


def run(method):
    for m,v in method():pass
    return m


def profile(rom,paired,reps=24,rounds=15):
    def generated(flag):
        x=compact.rows(shared=flag)
        return as_pairs(x) if paired else x
    jobs={'legacy':lambda:legacy(rom,paired),'direct':lambda:generated(False),'shared':lambda:generated(True)}
    for a,b,c in zip(*(f() for f in jobs.values()),strict=True):need(a==b==c,'fair comparison')
    samples={k:[]for k in jobs}
    order=list(jobs)
    for _ in range(rounds):
        for k in order:
            job=jobs[k]
            start=process_time_ns()
            for i in range(reps):run(job)
            elapsed=process_time_ns()-start
            samples[k].append(elapsed//reps)
        order=order[1:]+order[:1]
    return dict(median_ns={k:median(v)for k,v in samples.items()},process_ns=samples,
                runs_per_round=reps,rotated_rounds=rounds)


if __name__=='__main__':
    rom=paired_bytes()
    result=dict(python=platform.python_version(),platform=sys.platform,machine=platform.machine(),
                affinity=sorted(os.sched_getaffinity(0)),nice=os.nice(0),
                signed=profile(rom,False),paired=profile(rom,True))
    print(json.dumps(result,sort_keys=True,indent=2))
