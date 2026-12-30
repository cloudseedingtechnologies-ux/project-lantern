"""Unscored transfer and setup tests. Serial CPython. No online rule changes."""
from pathlib import Path
import hashlib,csv,sys,json,time,os,gc,statistics,platform
from collections import Counter,defaultdict
M=Path(__file__).resolve().parent
sys.path.insert(0,str(M))
import mirror as b
from export import read,digest,need
import lens
def inputs(src,res):
    with(res/'builds.csv').open()as f:values={(r['panel'],r['name']):r['tree']for r in csv.DictReader(f)if r['method']=='Port32'}
    for p,n,_,_,raw,qs,repeat in read(src):
        yield p,n,raw,values.pop((p,n))
    need(not values,'input')
def check(src,res):
    methods=b.methods()
    table=lens.make();alt=methods['PairBytes'][1]
    measured=[]
    for p,n,raw,h in inputs(src,res):
        g=b.grouped(raw)
        need(g==b.raw_bins(raw),'group differences')
        mask=sum(1<<j for j in range(4)if not any(v[j+1]for k,v in g))
        low=b.beam.survey(g,table,mask);high=b.paired(g,mask,alt)
        if mask==15:need(low==high,'zero')
        else:b.same(low,high)
        for k,(fn,t)in methods.items():need(digest(fn(raw,t))==h,(k,p,n))
        measured.append(dict(panel=p,name=n,raw=digest(raw),packet=h,active=4-mask.bit_count(),
                        **b.price(g,mask!=15)))
    for k in (0,1,3,4,5,511,20479):
        raw=bytearray(20480);u=k//2*2;raw[u:u+2]=b'\xff\x7f'
        try:b.grouped(raw)
        except ValueError:pass
        else:raise ValueError('unvalidated row')
    return dict(readers=list(methods),rom=digest(alt),entries=len(measured),rows=measured)
def timeit(src,res,reps=5):
    init=time.process_time_ns()
    methods=b.methods()
    load=time.process_time_ns()-init
    inputs0=list(inputs(src,res))
    labels=list(methods)
    c=time.process_time_ns;w=time.perf_counter_ns
    times=[]
    for name,(fn,t)in methods.items():
        for row in inputs0[:4]:need(digest(fn(row[2],t))==row[3],'warm')
    for r in range(reps):
        gc.collect()
        for i,(panel,n,raw,h)in enumerate(inputs0):
            loc=(i+r)%len(labels)
            order=labels[loc:]+labels[:loc]
            if r%2:order=order[::-1]
            for pos,k in enumerate(order):
                fn,t=methods[k]
                start=w();a=c()
                p=fn(raw,t)
                cpu=c()-a;wall=w()-start
                need(digest(p)==h,('time',k,panel,n))
                times.append(dict(rep=r,method=k,panel=panel,name=n,cpu=cpu,wall=wall,pos=pos))
    total={k:[sum(r['cpu']for r in times if r['method']==k and r['rep']==i)for i in range(reps)]for k in labels}
    return dict(readers=labels,init_all_methods_with_rom_checks=load,ns=total,records=times,system=platform.system(),
              python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),timer='process_time_ns + perf_counter_ns')
if __name__=='__main__':
    op=sys.argv[1]
    if op=='check':summary=check(Path(sys.argv[2]),Path(sys.argv[3]))
    elif op=='time':summary=timeit(Path(sys.argv[2]),Path(sys.argv[3]),*map(int,sys.argv[4:]))
    else:raise ValueError('mode')
    print(json.dumps(summary,sort_keys=True,separators=(',',':')))
