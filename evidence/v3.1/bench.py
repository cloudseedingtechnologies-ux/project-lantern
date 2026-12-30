"""Live CPU qualification. No replay table in the measured loop. See COSTS.md for definitions."""
from pathlib import Path
import sys,csv,gzip,hashlib,json,platform,time,tracemalloc
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from study import E,C,ARMS,ORDERS,seq,B,T,need,Q
from time import process_time_ns as tick,perf_counter_ns as wall
def test(m,b,p,order,r,mem=False):
    panel,name,uid,raw,order0=r
    qs=seq(order,order0)
    if mem:tracemalloc.start()
    w0=wall();c0=tick()
    steps=E.branch.compact.steps()
    need(steps==E.branch._STEPS,'init')
    del steps
    t0=tick()
    key=hashlib.sha256(raw).digest()
    pk=E.pack(raw,m)
    if b:ca=C.Cache(key,b,p,m)
    t1=tick()
    result=[];elapsed=[];paid=0
    def call(q):
        nonlocal paid
        a=tick()
        v=E.run(pk,m,q)
        paid+=tick()-a
        return v
    for idx,q in enumerate(qs,1):
        result.append(ca.step(q,call)[0] if b else call(q))
        if idx in C.SIZES:elapsed.append(tick()-c0)
    cpu=tick()-c0;w=wall()-w0
    peak=0
    if mem:peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
    return result,[t0-c0,t1-t0,paid,cpu-(t1-c0)-paid,cpu,w,peak]+elapsed
def main(dest,rounds):
    dest.mkdir()
    truth=E.truth()
    items=list(E.inputs())
    arms=list(ARMS)+[(B,0,'none'),(T,0,'none')]
    stats={'python':sys.version,'platform':platform.platform(),'rounds':rounds,'clocks':'process_time_ns / perf_counter_ns'}
    def trial(row,x,mode,repeat,mem=False):
        p,n,u,raw,o=row;m,b,pol=x
        ret,ts=test(m,b,pol,mode,row,mem)
        need(ret==[truth[u][q] for q in seq(mode,o)],'live disagreement')
        return [p,n,m,b,pol,mode,repeat]+ts
    cols='panel name method b policy order rep init setup reader cache_and_loop cpu wall peak h1 h2 h4 h8 h16 h32'.split()
    with gzip.open(dest/'observations.csv.gz','wt',newline='')as f:
        a=csv.writer(f,lineterminator='\n');a.writerow(cols)
        for rep in range(rounds):
            for i,row in enumerate(items if rep%2==0 else items[::-1]):
                for j,mode in enumerate(ORDERS):
                    t=(i*7+j*4+rep*5)%len(arms)
                    for x in arms[t:]+arms[:t]:a.writerow(trial(row,x,mode,rep))
            print('pass',rep+1,flush=True)
    with (dest/'peaks.csv').open('x')as f:
        a=csv.writer(f,lineterminator='\n');a.writerow(cols)
        for row in items:
            if row[1] in ('demand00','demand34','demand42','fresh62'):
                for x in arms:a.writerow(trial(row,x,'draw',-1,True))
    stats['sha256']=E.h(gzip.decompress((dest/'observations.csv.gz').read_bytes()))
    (dest/'env.json').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]))
