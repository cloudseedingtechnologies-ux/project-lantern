"""Preregistered score collection. Keep machine timings out of byte comparisons."""
from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import json,lzma,csv,os,time,platform,math
from collections import Counter
import draw,referee,numeric,width
from pilot import *
from meter import table
CANDIDATES=(*METHODS,'A2','B0')
FILES=('MISSION.md','RULES.md','numeric.py','packed.py','meter.py','pilot.py','draw.py','score.py','referee.py','width.py','controls.py')
clock=time.perf_counter_ns
def dump(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def snapshot():
    return {k:digest((B/k).read_bytes()) for k in FILES}
class Plain:
    def __init__(self,cap,table):
        self.fn=numeric;self.t={};self.cost=0;self.denied=None;self.buf=table
    def fetch(self,k):
        i=17*(2048+k)
        return int.from_bytes(self.buf[i:i+17],'little')
def csvsave(path,data):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        w.writeheader();w.writerows(data)
def count(x):return int(bool(x))
def profile(methods,stream):
    i=stream%len(methods)
    return methods[i:]+methods[:i]
def valid(trace,ref):
    for s in trace:
        verdict,error=audit(ref,s['box'],s['words'],s['ok'])
        s.update(verdict=verdict,upper=error)
def run(seed,out):
    start=clock();out.mkdir()
    fast=[];stats=[];traces=[];banks=[];dense_rows=[]
    prep=clock();t=table();romtime=clock()-prep
    need(len(t)==69649,'rom')
    for ix,(name,family,m,rows,qs) in enumerate(draw.streams(seed)):
        raw=wire(rows);rawid=digest(raw);multi=digest(wire(sorted(rows)))
        base=dict(stream=name,family=family,block=ix//8,m=m,raw=rawid,multiset=multi)
        bufs={};trees={}
        for a in profile((*METHODS,'A2'),ix):
            stamp=clock();buf=build(raw,a,m);took=clock()-stamp
            trees[a]=digest(buf);bufs[a]=buf
            check_tree(raw,a,m,buf)
            fast.append(dict(stream=name,q=0,method=a,mode='build',ns=took))
        banks.append(dict(**base,**trees))
        trees['B0']=trees['B'];bufs['B0']=bufs['B']
        for j,q in enumerate(qs):
            ref=referee.reference(rows,q)
            rowid=dict(**base,q=q)
            pos=ix*4+j
            batch={}
            # Keep the dense ledger separate. Only charge it for a HOLD in the completion view.
            p0=clock();den=dense(t,raw,q);ns=clock()-p0
            v,e=audit(ref,den['box'],den['words'],den['status']=='YES')
            den['verdict']=v;den['upper']=e
            dense_rows.append(dict(**rowid,**den))
            fast.append(dict(stream=name,q=q,method='dense',mode='metered',ns=ns))
            for a in profile(CANDIDATES,pos):
                p0=clock();x=read(t,raw,q,a,m,bufs[a]);ns=clock()-p0
                fast.append(dict(stream=name,q=q,method=a,mode='metered',ns=ns))
                # Same selector with structural limits alone. No access to reference or measured results.
                p0=clock();u=read(t,raw,q,a,m,bufs[a],instrument=Plain);tu=clock()-p0
                fast.append(dict(stream=name,q=q,method=a,mode='structural_only',ns=tu))
                steps=x['trace'];free=u['trace']
                need(len(steps)>0 and len(free)>=len(steps),'missing root')
                for y,z in zip(steps,free):
                    need(all(y[k]==z[k] for k in ('action','node','box','words','ok')),'prefix')
                if x['reason']!='arithmetic_cap':
                    need(x['words']==u['words'] and x['reason']==u['reason'] and len(free)==len(steps),'unmetered mismatch')
                valid(steps,ref)
                more=free[len(steps):];valid(more,ref)
                success=x['status']=='YES';nr=len(x['visits']);no=len(x['opens'])
                root=steps[0];end=steps[-1]
                need(success==end['ok'] and (not success or end['words']==x['words']),'emission')
                batch[a]=x
                traces.append(dict(**rowid,method=a,tree=trees[a],event=x,extra_structural=more))
                bill=x['units'];newcost=x['credits']+(0 if success else den['credits'])
                stats.append(dict(stream=name,family=family,block=ix//8,m=m,q=q,method=a,
                    yes=count(success),stop=x['reason'],root=count(root['ok']),split=count(x['reason']=='split'),
                    open_win=count(x['reason']=='open'),structural=count(u['status']=='YES'),
                    nodes=nr,pages=no,gates=x['attempts'],completed=len(steps),cost=x['credits'],
                    div=bill['FloorDiv'],sqrt=bill['isqrt'],rom=bill['rom'],wide=bill['wide'],
                    bytes=nr*NODE+no*PAGE*ROW.size,rom_requested=17*bill['rom'],
                    first_correct=count(root['verdict']=='YES'),held_last_accurate=count(not success and end['verdict']=='YES'),
                    upper=end['upper'] if success else '',completion=count(success or den['status']=='YES'),
                    with_dense_cost=newcost,with_dense_bytes=nr*NODE+no*PAGE*ROW.size+(0 if success else len(raw)),
                    dense_cost=den['credits'],dense_yes=count(den['status']=='YES')))
        if (ix+1)%24==0:print('Scored',ix+1,'streams',flush=True)
    need(len(stats)==1920 and len(banks)==len(set(r['raw'] for r in banks))==96,'inventory')
    need(len({r['multiset'] for r in banks})==72,'expected permutations')
    for i in range(0,96,8):
        for x,y in [(3,4),(5,6)]:need(banks[i+x]['multiset']==banks[i+y]['multiset'],'paired')
    csvsave(out/'streams.csv',banks);csvsave(out/'requests.csv',stats)
    for name,items in [('trace',traces),('dense',dense_rows)]:
        blob=''.join(dump(r)+'\n' for r in items).encode()
        with lzma.open(out/(name+'.jsonl.xz'),'xb',preset=3) as w:w.write(blob)
    summary={}
    for a in CANDIDATES:
        rr=[r for r in stats if r['method']==a]
        summary[a]=dict(yes=sum(r['yes']for r in rr),intervals=sum(r['completed']for r in rr),
            stops=dict(Counter(r['stop'] for r in rr)),worst=max((r['upper']for r in rr if r['yes']),default=None))
    result=dict(rom=digest(t),seed=seed,source=snapshot(),summary=summary,
        dense_intervals=len(dense_rows),dense_yes=sum(d['status']=='YES'for d in dense_rows),
        additional_structural_intervals=sum(len(r['extra_structural']) for r in traces))
    (out/'score.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    elapsed=clock()-start
    csvsave(out/'local_timings.csv',fast)
    (out/'machine.json').write_text(dump(dict(ns=elapsed,table_ns=romtime,python=platform.python_version(),
        platform=platform.platform(),serial=True))+'\n')
    print(dump(summary),flush=True)
if __name__=='__main__':
    frozen=json.loads((B/'freeze.json').read_text());lock=json.loads((B/'draw.json').read_text())
    need(frozen==snapshot() and lock['freeze']==digest((B/'freeze.json').read_bytes()),'input freeze')
    run(lock['seed'],Path(sys.argv[1]))
