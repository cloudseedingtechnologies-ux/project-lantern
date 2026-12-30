"""Paired host cost using the actual metered Python calls. No result is selected by a clock."""
import gc,sys,os,lzma,json,platform
from pathlib import Path
from time import process_time_ns as cpu,perf_counter_ns as wall
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'meridian12'))
import reader12 as x,fast
from assay import tag
from assay import need,fmt,dumps,listing,sha,get
f=x.hy.sp
def warm():
    times={}
    for key,fn in [('dense',f.initialize),('grouped',x.hy.spectrum.public)]:
        c=cpu();t=wall();fn();times[key]=(cpu()-c,wall()-t)
    return times

def load(a,b):
    need(listing(a)==get(a/'receipt.json')['files']and listing(b)==get(b/'receipt.json')['files'],'inventory')
    need(sha((a/'receipt.json').read_bytes())==get(b/'receipt.json')['parent'],'link')
    out=[]
    with lzma.open(a/'wires.xz')as w,lzma.open(a/'ledger.jsonl.xz','rt')as old,lzma.open(b/'calls.jsonl.xz','rt')as new:
        for left,right in zip(map(json.loads,(a/'streams.jsonl').read_text().splitlines()),
                              map(json.loads,(b/'streams.jsonl').read_text().splitlines()),strict=True):
            raw=w.read(20480)
            need(sha(raw)==left['raw']==right['raw'],'wire')
            qs=[];expected=[]
            for i in range(1,left['planner']['horizon']+1):
                r=json.loads(next(old));p=json.loads(next(new))
                need((r['id'],r['index'],r['q'])==(p['id'],i,p['q']),'join')
                qs.append(tuple(r['q']))
                expected.append((r['results']['Split'],r['results']['Split'],p['Horner'],p[right['route']]))
            base=left['setup']['Split']['packet']
            codes=(base,base,right['horner']['packet'],right['binding']['packet'])
            out.append((left['id'],raw,right['route'],qs,expected,codes))
        need(not w.read() and not old.read()and not new.read(),'extra')
    return out
def main(a,b,count):
    batches=load(a,b)
    warmup=warm()
    methods=(('Rapid',x.make,fast.ask),
       ('MirrorLive',lambda raw,n:x.hy.live.prepare_wire(raw,sp=f),f.ask),
       ('Horner',lambda raw,n:x.facet_horner.prepare(raw),x.facet_read.ask),
       ('Horizon12',x.make,x.ask))
    def timed(i,j,rep,pos):
        uid,raw,route,qs,expected,codes=batches[i]
        method,build,ask=methods[j]
        times=[];latency=[];results=[]
        gc.collect()
        t=wall();c=cpu()
        plan=build(raw,len(qs))
        times.append(cpu()-c);latency.append(wall()-t)
        for q in qs:
            t=wall();c=cpu()
            r=ask(plan,*q)
            times.append(cpu()-c);latency.append(wall()-t)
            results.append(r)
        need(codes[j or 3]==sha((plan.state if j in (0,3) else plan).packet),'timed packet')
        for record,z in zip(expected,results,strict=True):
            t=record[j or 3]
            if j!=1:need(tag(z)==t['trace'],'timed full trace')
            need((t['w'],t['y'],t['v'])==(fmt(z['words']),z['decision'],z['credits']),'timed result')
        return dict(id=uid,method=method,route=route,round=rep,position=pos,cpu_ns=times,wall_ns=latency)
    for i in (0,len(batches)-1):
        for j in range(4):timed(i,j,-1,-1)
    for rep in range(count):
        for m in range(len(batches)):
            i=m if rep%2==0 else len(batches)-1-m
            for pos in range(4):
                print(dumps(timed(i,(i+rep+pos)%4,rep,pos)),flush=True)
            print(rep,i,file=sys.stderr,flush=True)
    print(dumps(dict(source=get(b/'receipt.json')['parent'],reader=sha((b/'receipt.json').read_bytes()),
        rounds=count,cpu=platform.processor(),affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity')else None,
        initialized=warmup,python=platform.python_version(),platform=platform.platform())))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
