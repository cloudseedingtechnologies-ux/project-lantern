"""Descriptive timing after the draw. No score selection, no hot table decoding.
Run from initialized scratch with numerical records available, direct output to a new file.
"""
from pathlib import Path
import time,sys,os,gc,csv,types,json,platform
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import reader as r
from reader import slim,trim,lens,mirror,port,need
import roster,export
PANELS={'trial':('adTrial','jtrial'),'Marked':('adMarked','jMarked'),'Again':('adAgain','jAgain'),
        'Higher':('adHigher','jHigher'),'Apex':('adApex','jApex')}
LABELS=('Shelf32','Round32','Beam32','Swift','Port32','Trim32','Sequential','Guarded','Extra338','Reserve')
C=time.process_time_ns
W=time.perf_counter_ns
def init():
    ticks={}
    def mark(k,f):
        a=C();p=f();ticks[k]=C()-a;return p
    base=mark('base',lens.make)
    pair=mark('pair_from_base',lambda:mirror.parity_rom(base))
    extra=mark('reserve_from_pair',lambda:r.table(pair))
    sw=mark('swift',lambda:roster.rom('Swift'))
    mirror.verify(base,pair)
    fast=mirror.adapted(lambda g,buf,m:mirror.paired(g,m,buf))
    beam=mirror.beam.build
    fastbeam=types.FunctionType(beam.__code__,dict(beam.__globals__,raw_bins=mirror.grouped,
                                                  survey=lambda g,buf,m:mirror.paired(g,m,buf)))
    def seal(t,raw):
        if t=='Swift':return roster.build(t,raw,sw)
        if t in roster.BEAM:return fastbeam(raw,pair,t)
        if t=='Port32':return fast(raw,pair)
        if t=='Trim32':return trim.build(raw,pair,True)
        if t in r.KINDS:return r.build(raw,extra if t=='Reserve'else pair,t)
        return slim.build(raw,pair)
    def visit(t,p,q):
        if t in roster.BEAM or t=='Port32':return roster.read(t,p,pair,q)
        if t=='Swift':return roster.read(t,p,sw,q)
        if t=='Trim32':return trim.read(p,pair,q)
        if t in r.KINDS:return r.read(p,extra if t=='Reserve'else pair,q,t)
        return slim.read(p,pair,q,guard=(t=='Guarded'))
    return ticks,seal,visit
def test(records,reps,panels):
    need(1<=reps<=11,'rounds')
    load,seal,visit=init()
    samples=[]
    for panel in panels:
        src,joint=PANELS[panel]
        expected={}
        for folder in [joint,'t'+panel,'r'+panel]:
            with(records/folder/'ledger.csv').open()as f:
                for w in csv.DictReader(f):
                    t=w.get('method','Trim32')
                    if t not in LABELS:continue
                    key=w['name'],int(w['q']),t
                    need(key not in expected,'key')
                    expected[key]=(w['raw'],w.get('tree',w.get('trim')),w.get('result',w.get('after')),w['words'],int(w['credits']))
        inputs=list(export.read(records/src))
        need(sum(len(x[5])for x in inputs)*len(LABELS)==len(expected),'scope')
        def one(i,t,rep,pos):
            _,name,_,_,raw,qs,_=inputs[i]
            a=W();u=C();p=seal(t,raw);v=C()
            answers=[visit(t,p,q)for q in qs]
            b=C();elapsed=W()-a
            crc=export.digest(p);src=export.digest(raw)
            for q,z in zip(qs,answers,strict=True):
                got=(src,crc,z.get('outcome',z['status']),' '.join('%04x'%x for x in z['words']),z['credits'])
                need(got==expected[name,q,t],(panel,name,q,t,got,expected[name,q,t]))
            return dict(panel=panel,method=t,rep=rep,pos=pos,name=name,queries=len(qs),seal=v-u,reads=b-v,total=b-u,wall=elapsed)
        for pos,t in enumerate(LABELS):one(0,t,-1,pos)
        for rep in range(reps):
            gc.collect()
            for i in range(len(inputs)):
                start=(3*rep+i)%len(LABELS)
                order=LABELS[start:]+LABELS[:start]
                if rep%2:order=order[::-1]
                for pos,t in enumerate(order):samples.append(one(i,t,rep,pos))
            print(panel,rep,file=sys.stderr,flush=True)
    return dict(panels=panels,records=len(samples),rounds=reps,init_group_ns=load,rows=samples,
        python=platform.python_version(),os=platform.system(),affinity=sorted(os.sched_getaffinity(0)),
        timer='process_time_ns for CPU, perf_counter_ns for wall',methods=LABELS)
if __name__=='__main__':
    print(json.dumps(test(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3:] or list(PANELS)),sort_keys=True,separators=(',',':')))
