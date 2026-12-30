"""Single-process instrumented host timings. Inputs and output checks excluded.
Rotate presentation order, repeat three times on every complete stream.
"""
from pathlib import Path
from collections import Counter
import csv,sys,runpy,json,os,time,gc,platform,statistics
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'trial.py'))
p,b,c,read,need,sha=(T[k]for k in 'p b c read need sha'.split())
C=p.C
core=b.make()
buf=C['r'].make()
halo=p.store.make()
carry=c.make()
def build(label,rows):
    if label=='Quartz':return b.build(rows,core)[0]
    if label=='Plus':return C['r'].build(rows,buf)[0]
    if label in ('Ridge','Wedge'):
        band,m=C['l'].build(rows,buf)
        ridge,meta=C['old'].extend(rows,buf,band,m)
        if label=='Ridge':return ridge
        return C['encode'].advance(rows,buf,ridge,'Every',True,'wedge')[0]
    if label=='Halo':return p.store.build(rows,halo)[0]
    if label=='Prism':return p.prism.build(rows,halo)[0]
    if label=='Carry':return c.build(rows,carry)[0]
    raise ValueError(label)
METHODS={
    'Quartz':(b.read,core,{}),'Plus':(C['r'].read,buf,{}),
    'Ridge':(C['old'].read,buf,{}),'Wedge':(C['decode'].read,buf,{}),
    'Halo':(p.visit.read,halo,{}),'Prism':(p.visit.read,halo,dict(jump=True,prism=True)),
    'Carry':(read.read,carry,{})}
def bench(which,src,reps=3):
    info=json.loads((src/'summary.json').read_bytes())
    need(info['key']==which and all(sha((src/k).read_bytes())==v for k,v in info['digests'].items()),'source')
    readers=list(METHODS)
    trials=[]
    runs=list(T['inputs'](which))
    with (src/'ledger.csv').open()as f:r=list(csv.DictReader(f))
    roots=[json.loads(row)for row in(src/'builds.jsonl').read_bytes().splitlines()]
    need(len(r)==544*len(runs)and len(roots)==len(runs),'query count')
    clock=time.process_time_ns;wall=time.perf_counter_ns
    def screen(i,method,rep,position,qs):
        name=runs[i][1];rows=runs[i][3]
        fn,rom,opt=METHODS[method]
        gc.collect()
        x=wall();a=clock()
        packet=build(method,rows)
        d=clock();u=wall()
        results=[fn(packet,rom,q,**opt)for q in qs]
        e=clock();v=wall()
        need(name==roots[i]['name']and sha(packet)==roots[i]['trees'][method],'seal '+method)
        for j,t in enumerate(results):
            row=r[i*544+j]
            need(qs[j]==(int(row['a']),int(row['b']))and name==row['name']and
                 row[method+'_vote']==t['outcome'] and row[method+'_actual']==p.s.words(t['words'])
                 and row[method+'_cost']==str(t['credits']),'reader replay '+method)
        return dict(name=name,method=method,round=rep,position=position,n=len(qs),
                    seal_cpu=d-a,read_cpu=e-d,seal_wall=u-x,read_wall=v-u)
    for j,k in enumerate(readers):screen(0,k,-1,j,runs[0][4][:8])
    for rep in range(reps):
        for i in range(len(runs)):
            offset=(i+3*rep)%len(readers)
            order=readers[offset:]+readers[:offset]
            if rep==1:order=order[::-1]
            for position,k in enumerate(order):
                trials.append(screen(i,k,rep,position,runs[i][4]))
            print(which,rep,i,flush=True,file=sys.stderr)
    return dict(panel=which,python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),
                unit='ns',repeats=reps,interpretation='CPU process and wall time. Same host, instrumented, warm ROM, Python. Excludes independent validation and generation.',rows=trials)
if __name__=='__main__':
    print(json.dumps(bench(sys.argv[1],Path(sys.argv[2]),*(map(int,sys.argv[3:]))),sort_keys=True,indent=2))
