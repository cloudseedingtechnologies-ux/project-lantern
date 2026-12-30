"""Three rotated CPU experiments. Time real kernel calls, no ledger lookup in the timed path."""
from pathlib import Path
import sys,json,hashlib,csv,platform,time,statistics,io,gzip,tracemalloc
from collections import defaultdict,Counter
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import core as L,adapt as A,meter32 as M
from core import h,need,C,S,B,T
from time import process_time_ns as tick,perf_counter_ns as wall
strategies={'none':None,'flat':(),'fixed8':(8,),'three':(8,16,32),'six':C.SIZES}
def once(raw,qs,m,p,mem=False):
    if mem:tracemalloc.start()
    t=wall();a=tick()
    need(L.branch.compact.steps()==L.branch._STEPS,'init')
    b=tick()
    u=hashlib.sha256(raw).digest()
    pk=L.seal(raw,m)
    cache=A.Flat(u,1,'flat',m) if p!='none' else None
    c=tick()
    answered=[];kernel=calls=0
    def reader(q):
        nonlocal kernel,calls
        z=tick()
        r=L.result(pk,m,q)
        kernel+=tick()-z;calls+=1
        return r
    for q in qs:
        ans=reader(q) if cache is None else cache.step(q,reader)[0]
        answered.append(ans)
    d=tick()
    stats=(0,)*9;chosen=None
    if cache:
        chosen,stats=A.choose(cache,m,u,strategies[p],p!='fixed8')
    e=tick();elapsed=wall()-t
    peak=0
    if mem:peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
    if chosen:
        grid=A.decode(chosen) if stats[0]==0 else chosen.all()
        need(grid==dict(zip(qs,answered,strict=True)),'receipt')
    digest=h(chosen.image+chosen.root) if chosen else ''
    return answered,[calls,b-a,c-b,kernel,d-c-kernel,e-d,e-a,elapsed,peak,*stats,digest]
cols='rep name family raw method order horizon policy calls init setup reader loop export cpu elapsed python_peak width length reads writes hash_bytes hashes trials buffers live digest'.split()
def timing(dest):
    M.pins();labels=M.truth()
    cases=list(L.cases())
    arms=[(m,p)for m in L.methods for p in strategies]
    dest.mkdir()
    def event(w,record,j,r,m,p,mode,qs,mem=False):
        name,fam,raw,order=record;u=h(raw)
        arr,a=once(raw,qs,m,p,mem)
        need(arr==[labels[u,q] for q in qs],('wrong',m,p,name))
        w.writerow([r,name,fam,u,m,mode,len(qs),p,*a])
    # Unscored warm-up uses an excluded dev stream.
    dev=next(L.cases(bytes(32)))
    for m,p in arms:once(dev[2],dev[3][:4],m,p)
    path=dest/'observations.csv.gz'
    with gzip.open(path,'wt',newline='')as fh:
        w=csv.writer(fh,lineterminator='\n');w.writerow(cols)
        for rep in range(3):
            for j,record in enumerate(cases if rep!=1 else cases[::-1]):
                order=record[3]
                sched=L.schedules(order)+[('draw',order[:n]) for n in (1,4,16)]
                for k,(mode,qs) in enumerate(sched):
                    a=(7*j+2*k+5*rep)%len(arms)
                    for m,p in arms[a:]+arms[:a]:
                        event(w,record,j,rep,m,p,mode,qs)
            print('pass',rep+1,flush=True)
    with (dest/'peaks.csv').open('x',newline='')as fh:
        w=csv.writer(fh,lineterminator='\n');w.writerow(cols)
        for record in cases[::8]:
            for m,p in arms:event(w,record,0,-1,m,p,'draw',record[3],True)
    data=dict(version=sys.version,platform=platform.platform(),sha256=h(gzip.decompress(path.read_bytes())),units='nanoseconds or bytes',rounds=3)
    (dest/'env.json').write_bytes(M.dump(data))
def aggregate():
    path=R/'timings';b=gzip.decompress((path/'observations.csv.gz').read_bytes())
    need(h(b)==json.loads((path/'env.json').read_bytes())['sha256'],'timing')
    samples=set();ids={};z=defaultdict(Counter);peak=Counter()
    for a in csv.DictReader((path/'peaks.csv').read_text().splitlines()):
        t=a['method'],a['policy']
        peak[t]=max(peak[t],int(a['python_peak']))
    for a in csv.DictReader(b.decode().splitlines()):
        m,p=a['method'],a['policy'];r=int(a['rep'])
        k=(m,p,a['order'],int(a['horizon']))
        row=k+(a['raw'],)
        need(row+(r,)not in samples and 0<=r<3,'duplicate')
        samples.add(row+(r,))
        values=tuple(a[x]for x in ['digest','length','width','calls','trials','reads','writes','buffers'])
        need(ids.setdefault(row,values)==values,'unstable')
        need(int(a['cpu'])==sum(int(a[x])for x in ['init','setup','reader','loop','export']),'timer')
        z[k,r].update({x:int(a[x])for x in ['init','setup','reader','loop','export','cpu','elapsed','calls','length']})
    need(len(samples)==30240 and len(z)==315,'coverage')
    out=[]
    for m,p,o,n in sorted({k for k,r in z}):
        k=m,p,o,n
        row=dict(method=m,policy=p,order=o,horizon=n,computed=z[k,0]['calls'],wire=z[k,0]['length'],peak_12_draw32=peak[m,p] if o=='draw' and n==32 else '')
        for q in ('cpu','elapsed','init','setup','reader','loop','export'):
            f=sorted(z[k,r][q]for r in range(3));row[q+'_median_ns']=f[1]
            if q=='cpu':row.update(min_cpu_ns=f[0],max_cpu_ns=f[2])
        out.append(row)
    return M.table(out)
if __name__=='__main__':
    if sys.argv[1:2]==['--clock']:timing(Path(sys.argv[2]))
    else:M.commit({'times.csv':aggregate()})
