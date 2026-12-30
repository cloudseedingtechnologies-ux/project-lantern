"""Separate acquisition. Never prespecify a speedup. No treatment of credits as time."""
from pathlib import Path
import csv,json,lzma,sys,platform,time,os,gc
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from export import read,need,digest
def bench(src,results,kind,turns=3):
    receipt=json.loads((results/'receipt.json').read_bytes())
    need(all(digest((results/k).read_bytes())==h for k,h in receipt['files'].items()),'timed ledger')
    need(all(digest((src/k).read_bytes())==h for k,h in receipt['inputs'].items()),'inputs')
    with (results/'ledger.csv').open()as f:
        expected={(v['panel'],v['name'],int(v['q']),v['method']):v for v in csv.DictReader(f)}
    clock=time.process_time_ns;wall=time.perf_counter_ns
    data=list(read(src));t0=clock()
    if kind=='A':
        import legacy as a
        labels=list(a.MAIN)
        rom=a.a.meter.table()
        def build(t,raw,m):return a.one(t,raw,m)
        def reader(t,p,raw,q,m):return a.vote(t,p,rom,raw,q,m)
    elif kind=='D':
        import joint as d
        labels=['P',*d.PRIOR,*d.r.NEW]
        rom=d.s.meter.table()
        tabs=d.d.tables(set(d.PRIOR),rom)
        rtab={k:d.r.rom(k)for k in d.r.NEW}
        def build(t,raw,m):
            if t=='P':return d.s.a.build(raw,m)[0]
            if t in d.PRIOR:return d.d.build(t,raw,m,tabs[t])
            return d.r.build(t,raw,rtab[t])
        def reader(t,p,raw,q,m):
            if t=='P':return d.s.run_base('P',rom,raw,q,m,p)
            if t in d.PRIOR:return d.d.read(t,tabs,q,m,p)
            return d.r.read(t,p,rtab[t],q)
    else:raise ValueError('mode')
    setup=clock()-t0
    def measure(i,t,rep,pos):
        panel,n,fam,m,raw,qs,reuse=data[i]
        w=wall();a=clock()
        p=build(t,raw,m)
        b=clock();v=wall()
        z=[reader(t,p,raw,q,m)for q in qs]
        c=clock();u=wall()
        h=digest(p)
        for q,r in zip(qs,z):
            x=expected[panel,n,q,t]
            need(x['tree']==h and x['words']==' '.join('%04x'%v for v in r['words'])and
              x['result']==r.get('outcome',r['status'])and int(x['credits'])==r['credits'],'replay')
        return dict(panel=panel,name=n,method=t,rep=rep,pos=pos,n=len(qs),
                 seal_cpu=b-a,read_cpu=c-b,seal_wall=v-w,read_wall=u-v)
    results=[]
    for j,t in enumerate(labels):measure(0,t,-1,j)
    for rep in range(turns):
        gc.collect()
        for i in range(len(data)):
            start=(i+rep*3)%len(labels)
            order=labels[start:]+labels[:start]
            if rep&1:order=order[::-1]
            for j,t in enumerate(order):results.append(measure(i,t,rep,j))
    return dict(status='PASS',cohort=kind,unit='ns',python=platform.python_version(),system=platform.system(),
          affinity=sorted(os.sched_getaffinity(0)),rows=results,rounds=turns,streams=len(data),methods=labels,
          queries=sum(len(x[5])for x in data),init_including_imports=setup)
if __name__=='__main__':
    print(json.dumps(bench(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],*map(int,sys.argv[4:])),sort_keys=True))
