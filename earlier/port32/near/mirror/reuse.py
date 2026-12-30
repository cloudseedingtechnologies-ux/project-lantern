"""Post-score amortization. Fixed ascending prefixes preserve all four drawn requests first.
Rotating test, medians over panels, compare recorded outputs after each timed turn.
"""
from pathlib import Path
import sys,os,platform,json,csv,time,gc,types
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'paired')]
from export import need,read,digest
def desktop():
    import joint as j,mirror as b
    old=j.d.tables(set(j.PRIOR),j.s.meter.table())
    tags=('MixU','Tab32','E31','Port32','Shelf32','Swift','PortBytes','PortHot','ShelfBytes','ShelfHot')
    mu=b.methods();pr=mu['PairBytes'][1];hot=b.decode(pr,True)
    def install(by):
        return types.FunctionType(b.beam.build.__code__,dict(b.beam.build.__globals__,raw_bins=b.grouped,
           survey=lambda g,buf,m:b.paired(g,m,buf,hot if by else None,by)))
    fast={'ShelfBytes':install(False),'ShelfHot':install(True)}
    aliases=dict(PortBytes='Port32',PortHot='Port32',ShelfBytes='Shelf32',ShelfHot='Shelf32')
    rom={k:j.r.rom(k)for k in ('Port32','Shelf32','Swift')}
    def seal(t,raw,m):
        if t in old:return j.d.build(t,raw,m,old[t])
        if t in fast:return fast[t](raw,pr,'Shelf32')
        if t in aliases:
            fn,buf=mu['PairBytes'if t=='PortBytes'else'SparseHot']
            return fn(raw,buf)
        return j.r.build(t,raw,rom[t])
    def visit(t,p,raw,q,m):
        if t in old:return j.d.read(t,old,q,m,p)
        if t in aliases:return j.r.read(aliases[t],p,pr,q)
        return j.r.read(t,p,rom[t],q)
    return tags,aliases,seal,visit
def legacy_methods():
    import legacy as a
    rom=a.a.meter.table()
    return ('S31','Astra13','Local13'),{},a.one,lambda t,p,raw,q,m:a.vote(t,p,rom,raw,q,m)
def test(src,res,variant,reps):
    receipt=json.loads((res/'receipt.json').read_bytes())
    need(receipt['files']['ledger.csv']==digest((res/'ledger.csv').read_bytes()),'integrity')
    with(res/'ledger.csv').open()as f:
        ref={(r['name'],r['method'],int(r['q'])):r for r in csv.DictReader(f)}
    inputs=list(read(src))
    clock=time.process_time_ns
    start=clock()
    labels,aliases,seal,visit={'D':desktop,'A':legacy_methods}[variant]()
    init=clock()-start
    def trial(i,t,r,pos):
        panel,name,_,m,raw,qs,_=inputs[i]
        a=clock()
        p=seal(t,raw,m)
        b=clock()
        results=[];ends=[];lo=0
        for n in (1,2,4,8,16,32):
            for q in qs[lo:n]:results.append(visit(t,p,raw,q,m))
            ends.append(clock()-b)
            lo=n
        h=digest(p)
        for q,v in zip(qs,results,strict=True):
            w=ref[name,aliases.get(t,t),q]
            need(w['tree']==h and w['result']==v.get('outcome',v['status'])
               and w['words']==' '.join('%04x'%x for x in v['words'])and int(w['credits'])==v['credits'],'comparison')
        return dict(name=name,method=t,rep=r,pos=pos,seal=b-a,reads=ends)
    for j,t in enumerate(labels):trial(0,t,-1,j)
    rows=[]
    for r in range(reps):
        gc.collect()
        for i in range(len(inputs)):
            pos=(i+3*r)%len(labels);order=labels[pos:]+labels[:pos]
            if r%2:order=order[::-1]
            for j,t in enumerate(order):rows.append(trial(i,t,r,j))
        print(variant,r,file=sys.stderr,flush=True)
    return dict(python=platform.python_version(),platform=platform.system(),init_group_ns=init,
                methods=labels,affinity=sorted(os.sched_getaffinity(0)),streams=len(inputs),rounds=reps,
                timer='process_time_ns',rows=rows)
if __name__=='__main__':
    print(json.dumps(test(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4])),sort_keys=True))
