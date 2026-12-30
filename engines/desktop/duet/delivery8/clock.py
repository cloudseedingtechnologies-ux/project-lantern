"""Observe process CPU and wall clocks, unmetered, with integrity checks after measurement."""
from pathlib import Path
import sys,platform,os,csv,gc
from time import perf_counter_ns as wall,process_time_ns as cpu
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'duet8'))
import duet, pin8 as lock
import wire,fold
from fold import need,pg
import timing
from run import NAMES,swift,branch,eager,bill,choice,sha,physical,dumps,read
BASE=NAMES+fold.NAMES+wire.NAMES
METHODS=BASE+duet.NAMES
def main(panel,base,candidates,compact,pairs,reps=15):
    seed=lock.check()
    rows=list(read(panel))
    need(len(rows)in (48,64),'timing set')
    expected={}
    for src in (base,candidates,compact):
        with (src/'ledger.csv').open()as f:
            for x in csv.DictReader(f):
                k=x['name'],x['raw'],x['method'],int(x['q'])
                need(k not in expected,'duplicate')
                expected[k]=x['tree'],x['result'],x['words']
    need(len(expected)==len(rows)*32*len(BASE),'parent rows')
    for x in csv.DictReader((pairs/'ledger.csv').open()):
        n,t,q=x['name'],x['raw'],int(x['q'])
        val=(x['tree'],x['result'],x['words'])
        need(val==expected[n,t,'EagerReuse',q],'prior equality')
        for m in duet.NAMES:expected[n,t,m,q]=val
    need(len(expected)==len(rows)*32*len(METHODS),'expected rows')
    samples=[];starts=[]
    def start(name):
        if name=='Swift':
            swift.make.cache_clear()
            swift.term.cache_clear()
        t=cpu()
        if name=='Swift':obj=swift.make()
        elif name=='Grid':obj=pg.build()
        else:obj=branch.compact.steps()
        return cpu()-t,obj
    for j in range(reps):
        seq=['Swift','Grid','Step']*2
        if j%2:seq.reverse()
        cost={}
        for t in seq[j%3:j%3+3]:
            cost[t],obj=start(t)
            if t=='Step':need(obj==branch._STEPS==eager._STEPS,'steps')
            elif t=='Grid':
                need(sha(obj)=='2c9bb376ad7f7032b96cbdeb0b073e36f20e612569fcfaea711942258f28a518','grid')
                pub=obj
            else:rom=obj
        starts.append(cost)
    def trial(m,idx,rep,pos):
        r,raw=rows[idx]
        result=[];ts=[];ws=[]
        target=m
        w0=wall()
        a=cpu()
        if m in duet.NAMES:
            packet=duet._start(raw,m,None if m=='DuetLocal'else pub)
            target='EagerReuse'
        elif m in wire.NAMES:packet=wire.seal(raw,m)
        elif m in fold.NAMES:packet=fold.seal(raw,m)
        elif m=='Swift':packet=swift.build(raw,rom)
        elif m=='EagerReuse':packet=eager.seal(raw)
        elif m=='Safe102':packet,target=choice.seal(raw)
        else:packet=branch.seal(raw,m)
        b=cpu()
        w1=wall()
        for q in r['queries']:
            if target in wire.NAMES:
                ans=branch._evaluate(*wire.box(packet,q,target,pub if target==wire.TABLE else None)[:3])
                value=(ans.outcome,ans.words)
            elif target in fold.NAMES:
                ans=branch._evaluate(*fold._box(packet,q,pub)[:3])
                value=(ans.outcome,ans.words)
            else:value=timing.ask(packet,q,target,rom)
            result.append(value)
            ts.append(cpu()-a)
            ws.append(wall()-w0)
        ph=sha(packet)
        for q,(y,v) in zip(r['queries'],result,strict=True):
            need(expected[r['name'],r['raw'],m,q]==(ph,y,physical.fmt(v)),'receipt')
        return dict(name=r['name'],family=r['family'],raw=r['raw'],rep=rep,position=pos,method=m,
                       setup_ns=b-a,wall_setup_ns=w1-w0,cumulative_ns=ts,wall_cumulative_ns=ws)
    for idx in (0,10,22,30,38,len(rows)-1):
        for m in METHODS:trial(m,idx,-1,-1)
    for j in range(reps):
        gc.collect()
        for i in range(len(rows)):
            idx=(i+7*j)%len(rows)
            k=(idx+j)%len(METHODS)
            order=METHODS[k:]+METHODS[:k]
            if idx%2:order=order[::-1]
            for pos,m in enumerate(order):samples.append(trial(m,idx,j,pos))
    print(dumps(dict(seed=seed,rounds=reps,warmup=[0,10,22,30,38,len(rows)-1],python=platform.python_version(),platform=platform.platform(),
                init=starts,affinity=sorted(os.sched_getaffinity(0)),clock='process_time_ns, perf_counter_ns',
                samples=samples)))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
