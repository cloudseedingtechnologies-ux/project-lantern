"""Time three exact codecs on the same legal synthetic 65,536-token states.
Descriptive one-thread process CPU clocks, with no machine-independent speed claim.
"""
import json
import sys
import random
from itertools import permutations
from statistics import median
from time import process_time_ns
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from packed_bank import expand,need,pack,unpack,SIZE
from state_test import PLACES,M,B,RESERVE,raw,read,suffix,short

SEED = 9738610
CYCLES = 4


def baseline(state):
    expand(state)
    n,status,bins=state
    chunks=[n.to_bytes(3,'little'),bytes([status])]
    for row in bins:
        chunks.append(row[0].to_bytes(21,'little'))
        chunks.extend(x.to_bytes(37,'little',signed=True) for x in row[1:])
    return b''.join(chunks)


def reverse(buf):
    need(type(buf) is bytes and len(buf)==16727,'length')
    rows=[]
    for i in range(4,16727,2389):
        mass=int.from_bytes(buf[i:i+21],'little')
        nums=(int.from_bytes(buf[k:k+37],'little',signed=True) for k in range(i+21,i+2389,37))
        rows.append((mass,*nums))
    state=(int.from_bytes(buf[:3],'little'),buf[3],tuple(rows))
    expand(state)
    return state


def dense_states():
    rng=random.Random(SEED)
    def half():
        return tuple((rng.randrange((m+67)*M,(m+134)*M),*(
           rng.randint(-m*B,m*B-RESERVE) for _ in range(64))) for m in PLACES)
    data=[]
    # Mixed full- and low-magnitude resultant states, all realizable per README §2.
    for i in range(4):
        start=half()
        end=suffix(start,(31*i+7)%64,(-1)**i) if i%2 else half()
        data.append(read(raw(start)+raw(end)))
    return data


def benchmark():
    methods=['byte','mixed','shift']
    sizes={'byte':16727,**SIZE}
    states=dense_states()
    jobs={}
    def make(method):
        encode=baseline if method=='byte' else lambda st:pack(st,method)
        decode=reverse if method=='byte' else lambda fr:unpack(fr,method)
        frames=[encode(x) for x in states]
        need([decode(x) for x in frames]==states and all(
            len(f)==sizes[method] for f in frames),'warmup')
        return encode,decode,frames
    for name in methods:jobs[name]=make(name)
    timings={name:dict(pack=[],unpack=[]) for name in methods}
    for order in permutations(methods):
        for name in order:
            en,de,frames=jobs[name]
            for op,fn,src,expected in [('pack',en,states,frames),('unpack',de,frames,states)]:
                ns=0
                for _ in range(CYCLES):
                    t0=process_time_ns()
                    out=[fn(x) for x in src]
                    ns+=process_time_ns()-t0
                    need(out==expected,'repeat')
                timings[name][op].append(round(ns/(CYCLES*len(states))))
    return dict(clock='process_time_ns',python=sys.version.split()[0],seed=SEED,
        states_sha256=short(states),frames_per_batch=len(states)*CYCLES,
        batches=6,logical_bytes=sizes,samples_ns_per_frame=timings,
        medians_ns_per_frame={m:{k:median(v) for k,v in t.items()} for m,t in timings.items()})


if __name__=='__main__':
    print(json.dumps(benchmark(),sort_keys=True,indent=2))
