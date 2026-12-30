"""Serialized uninstrumented CPU measurements, including packing and unpacking.
The actual measured outputs must match the charged comparison. No recycled query data.
"""
from pathlib import Path
import sys,os,platform,time,gc
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run
from run import csv,read,swift,direct,need,branch,eager,bill,choice,NAMES,sha,physical,dumps
from time import perf_counter_ns as wall,process_time_ns as cpu
def ask(packet,q,which,rom):
    if which=='Swift':return direct(packet,rom,q)
    if which=='EagerReuse':
        i=(abs(q)-1)*512
        row=packet[i:i+512]
        p=256*(q>0)
        mask,mark=row[p:p+2]
        x=tuple(int.from_bytes(row[p+j:p+j+63],'little',signed=True)for j in (2,65,128,191))
        a=branch._evaluate(x,498 if mark else 102,mask)
    else:a=branch._evaluate(*branch._box(packet,q,which)[:3])
    return a.outcome,a.words
def main(folder,results,rounds=7):
    rows=list(read(folder))
    need(len(rows)==64,'timing set')
    expected={}
    with (results/'ledger.csv').open()as f:
        for x in csv.DictReader(f):
            k=x['name'],x['raw'],x['method'],int(x['q'])
            need(k not in expected,'duplicate')
            expected[k]=x['tree'],x['result'],x['words']
    need(len(expected)==len(rows)*32*5,'total')
    init=[]
    for _ in range(5):
        swift.make.cache_clear()
        swift.term.cache_clear()
        a=cpu()
        rom=swift.make()
        b=cpu()
        t=branch.compact.steps()
        c=cpu()
        need(t==branch._STEPS==eager._STEPS,'initialization')
        init.append([b-a,c-b])
    samples=[]
    def one(m,idx,rep,pos):
        r,raw=rows[idx]
        result=[]
        ts=[];ws=[]
        target=m
        w0=wall()
        a=cpu()
        if m=='Swift':packet=swift.build(raw,rom)
        elif m=='EagerReuse':packet=eager.seal(raw)
        elif m=='Safe102':packet,target=choice.seal(raw)
        else:packet=branch.seal(raw,m)
        b=cpu()
        w1=wall()
        for q in r['queries']:
            value=ask(packet,q,target,rom)
            result.append(value)
            ts.append(cpu()-a)
            ws.append(wall()-w0)
        ph=sha(packet)
        for q,(y,v) in zip(r['queries'],result,strict=True):
            need(expected[r['name'],r['raw'],m,q]==(ph,y,physical.fmt(v)),'receipt')
        return dict(name=r['name'],family=r['family'],raw=r['raw'],rep=rep,position=pos,method=m,
                       setup_ns=b-a,wall_setup_ns=w1-w0,cumulative_ns=ts,wall_cumulative_ns=ws)
    for idx in (0,29,35,36,51):
        for m in NAMES:one(m,idx,-1,-1)
    for j in range(rounds):
        gc.collect()
        for i in range(len(rows)):
            idx=(i+11*j)%len(rows)
            k=(i+j)%5
            methods=NAMES[k:]+NAMES[:k]
            if j%2:methods=methods[::-1]
            for pos,m in enumerate(methods):samples.append(one(m,idx,j,pos))
    print(dumps(dict(rounds=rounds,warmup=['00','29','35','36','51'],python=platform.python_version(),platform=platform.platform(),
                init_labels=['Swift','Q656_16_steps'],initialization_ns=init,affinity=sorted(os.sched_getaffinity(0)),
                clock='process_time_ns, perf_counter_ns',samples=samples)))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
