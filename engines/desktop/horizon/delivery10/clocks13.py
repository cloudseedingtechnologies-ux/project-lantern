"""Paired host cost using the actual metered Python calls. No result is selected by a clock."""
import gc,sys,os,lzma,json,platform
from pathlib import Path
from time import process_time_ns as cpu,perf_counter_ns as wall
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'horizon13'))
import turbo
from turbo import base as x
from assay import tag
from assay import need,fmt,dumps,listing,sha,get
f=x.hy.sp
def warm():
    times={}
    for key,fn in [('dense',f.initialize),('grouped',x.hy.spectrum.public),('shore',turbo.shore.beam.public),('ripple',turbo.ripple.beam.public)]:
        c=cpu();t=wall();fn();times[key]=(cpu()-c,wall()-t)
    return times

def load(a,b,c,d):
    ps=a,b,c,d
    digest=lambda p:sha((p/'receipt.json').read_bytes())
    for p in ps:need(listing(p)==get(p/'receipt.json')['files'],'inventory')
    need(digest(a)==get(b/'receipt.json')['parent'],'link')
    for p in (c,d):need(get(p/'receipt.json')['sources']==[digest(a),digest(b)],'parents')
    out=[]
    def rows(p):return map(json.loads,(p/'streams.jsonl').read_text().splitlines())
    def calls(p,f='calls'):return lzma.open(p/(f+'.jsonl.xz'),'rt')
    with lzma.open(a/'wires.xz')as w,calls(a,'ledger')as old,calls(b)as new,calls(c)as q,calls(d)as r:
        for left,right,primary,alt in zip(*map(rows,ps),strict=True):
            raw=w.read(20480)
            need(sha(raw)==left['raw']==right['raw']==primary['raw']==alt['raw'],'wire')
            qs=[];expected=[]
            for i in range(1,left['planner']['horizon']+1):
                t,p,g,h=[json.loads(next(y))for y in (old,new,q,r)]
                need((t['id'],t['index'],t['q'])==(p['id'],i,p['q'])==(g['id'],g['i'],g['q'])==(h['id'],h['i'],h['q']),'join')
                qs.append(tuple(t['q']))
                expected.append((g[primary['route']],t['results']['Split'],p['Horner'],h[alt['route']]))
            codes=(primary['binding']['packet'],left['setup']['Split']['packet'],right['horner']['packet'],alt['binding']['packet'])
            out.append((left['id'],raw,primary['route'],qs,expected,codes))
        need(not w.read()and not any(z.read()for z in (old,new,q,r)),'extra')
    return out
def main(a,b,c,d,count):
    batches=load(a,b,c,d)
    warmup=warm()
    methods=(('Shore',turbo.Shore.make,turbo.Shore.ask),
       ('MirrorLive',lambda raw,n:x.hy.live.prepare_wire(raw,sp=f),f.ask),
       ('Horner',lambda raw,n:x.facet_horner.prepare(raw),x.facet_read.ask),
       ('Ripple',turbo.Ripple.make,turbo.Ripple.ask))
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
        need(codes[j]==sha((plan.state if j in (0,3) else plan).packet),'timed packet')
        for record,z in zip(expected,results,strict=True):
            t=record[j]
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
        shore=sha((c/'receipt.json').read_bytes()),ripple=sha((d/'receipt.json').read_bytes()),rounds=count,cpu=platform.processor(),affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity')else None,
        initialized=warmup,python=platform.python_version(),platform=platform.platform())))
if __name__=='__main__':main(*map(Path,sys.argv[1:5]),int(sys.argv[5]))
