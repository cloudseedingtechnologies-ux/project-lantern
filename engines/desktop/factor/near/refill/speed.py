"""Rotating, serialized descriptive CPU comparison, timing only seal and subsequent reads.
Reference outcomes checked outside timing. Excludes cold table initialization.
"""
from pathlib import Path
import sys,json,os,csv,time,platform,gc
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from compare import machine,read,digest,need,LABELS,OTHERS,fmt
def measure(src,dsts,labels,bind,reps):
    data=list(read(src))
    expected={}
    for dst in dsts:
        with (dst/'ledger.csv').open(newline='')as stream:
            for item in csv.DictReader(stream):
                if item['method']not in labels:continue
                k=item['raw'],int(item['q']),item['method']
                need(k not in expected,'dupe')
                expected[k]=(item['tree'],item['result'],item['words'],int(item['credits']))
    need(len(expected)==sum(len(v[5])for v in data)*len(labels),'keys')
    c=time.process_time_ns;w=time.perf_counter_ns
    a=c();seal,visit=bind();init=c()-a
    def call(row,t,rep,pos):
        p,n,cat,m,raw,qs,_=row
        start=w();a=c();pk=seal(t,raw);b=c()
        results=[visit(t,pk,q) for q in qs]
        last=c();end=w()
        tree=digest(pk);h=digest(raw)
        for q,z in zip(qs,results,strict=True):
            value=(tree,z.get('outcome',z['status']),fmt(z['words']),z['credits'])
            need(value==expected[h,q,t],(p,n,t,q,'outcome'))
        return dict(panel=p,method=t,rep=rep,pos=pos,family=cat,name=n,raw=h,queries=len(qs),seal=b-a,query=last-b,
                    total=last-a,wall=end-start)
    for i,t in enumerate(labels):call(data[0],t,-1,i)
    times=[]
    for rep in range(reps):
        gc.collect()
        for i,row in enumerate(data):
            start=(i+5*rep)%len(labels)
            seq=labels[start:]+labels[:start]
            if rep%2:seq=seq[::-1]
            for pos,t in enumerate(seq):times.append(call(row,t,rep,pos))
        print(rep,file=sys.stderr,flush=True)
    return dict(streams=len(data),rounds=reps,methods=labels,clock='process_time_ns and perf_counter_ns',platform=platform.system(),
        python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),init_group_ns=init,samples=times)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    suffix=sys.argv[2]
    x=measure(folder/('ad'+suffix),[folder/(t+suffix)for t in ('f','r','j')],LABELS+OTHERS,lambda:machine(True)[1:],5)
    print(json.dumps(x,sort_keys=True,separators=(',',':')))
