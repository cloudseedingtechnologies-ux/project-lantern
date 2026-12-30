"""Serial timing of direct public tables, without credit metering or reference work."""
from collections import Counter
from pathlib import Path
from statistics import median
from types import FunctionType
import csv,gc,json,os,platform,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stride import branch, need, initialize, B, MASK, UNIT, encode, read
from inputs import read as streams

cpu=time.process_time_ns
wall=time.perf_counter_ns


def step(x,u,v):
    h,l=x
    z=h*u+((h*v+l*u+((l*v)>>328))>>328)
    return z>>328,z&MASK


def emit(inc):
    u,v=inc>>328,inc&MASK
    x=(u,v)
    a=bytearray()
    for _ in range(255):
        x=step(x,u,v)
        a.extend(encode(x))
    return bytes(a)


def private_box(array):
    # Local binding for one query magnitude. No state changes during an ask.
    def high(inc,neg,rows):
        u,v=inc>>328,inc&MASK
        powers=[]
        if array:
            for key,row in rows:
                t=256-key if neg else key
                powers.append((UNIT,(u,v))[t] if t<2 else read(array,t-2))
        else:
            end=256-rows[0][0] if neg else rows[-1][0]
            p=[UNIT,(u,v)]
            for t in range(2,end+1):
                p.append(step(p[-1],u,v))
            powers=[p[256-k if neg else k]for k,row in rows]
        hi=[0]*5
        lo=[0]*5
        for (h,l),(_,r) in zip(powers,rows,strict=True):
            for j,s in enumerate(r):
                hi[j]=hi[j]+h*s
                lo[j]=lo[j]+l*s
        return tuple((a<<328)+b for a,b in zip(hi,lo,strict=True))
    env=dict(vars(branch),_high=high)
    env['_refine']=FunctionType(branch._refine.__code__,env)
    return FunctionType(branch._box.__code__,env)


def build(n):
    steps=branch.compact.steps()
    if n==0:
        return [branch._box]*16
    return [private_box(emit(t)if i<n else None)for i,t in enumerate(steps)]


def sample(n,data,expected):
    values=[]
    gc.collect()
    c0=cpu()
    w0=wall()
    readers=build(n)
    c1=cpu()
    for s,b in data:
        ct=cpu()
        packet=branch.seal(b)
        c2=cpu()
        rows=[]
        for q in s['queries']:
            a=cpu()
            x,F,mask,stage,pages=readers[abs(q)-1](packet,q,'Branch102')
            answer=branch._evaluate(x,F,mask)
            elapsed=cpu()-a
            rows.append((q,stage,answer,elapsed))
        values.append((s['raw'],c2-ct,rows))
    stop=cpu()
    duration=wall()-w0
    out=Counter()
    h={1:0,2:0,4:0,8:0,16:0,32:0}
    for raw,setup,rows in values:
        out['seal_ns']+=setup
        subtotal=setup
        for j,(q,stage,answer,elapsed) in enumerate(rows,1):
            k=expected[raw,q]
            need((k['result'],k['words'],k['stage'])==(answer.outcome,' '.join('%04x'%v for v in answer.words),stage),'output')
            out['online_ns']+=elapsed
            if stage in ('marked','refined'):
                out['high_ns']+=elapsed
                out['high_calls']+=1
            subtotal+=elapsed
            if j in h:h[j]+=subtotal
    return dict(arm='First'+str(n)if n else 'Frozen',startup_ns=c1-c0,cold_cpu_ns=stop-c0,cold_wall_ns=duration,
             ordered_cold_ns={str(k):v+c1-c0 for k,v in h.items()},**out)


def benchmark(root):
    data=list(streams(root/'new'))
    with (root/'scoreB'/'ledger.csv').open(newline='')as f:
        expected={(r['raw'],int(r['q'])):r for r in csv.DictReader(f)if r['method']=='Branch102'}
    need(len(data)==64 and len(expected)==2048,'coverage')
    for n in [2,3]:
        direct=tuple(emit(t)if i<n else b''for i,t in enumerate(branch._STEPS))
        need(direct==initialize('First'+str(n)).arrays,'unmetered generation')
    order=[0,2,3]
    for n in order:sample(n,data[:6],expected)
    rows=[]
    for r in range(9):
        arms=order[r%3:]+order[:r%3]
        if r&1:arms.reverse()
        for n in arms:
            v=sample(n,data,expected)
            need(v['high_calls']==84,'high')
            rows.append(dict(round=r,**v))
    return dict(rows=rows,python=platform.python_version(),platform=platform.platform(),
                cpus=sorted(os.sched_getaffinity(0)),clock='process_time_ns, perf_counter_ns')


if __name__=='__main__':
    print(json.dumps(benchmark(Path(sys.argv[1])),indent=2,sort_keys=True))
