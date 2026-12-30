"""Exploratory paired cold clocks for the exact length selector. No shared seals."""
from pathlib import Path
import time,sys,csv,statistics as S,io
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from size_tree import L,A,select,need,B
from meter32 import truth,table
from hashlib import sha256
def clock():
    labels=truth()
    cases=list(L.cases())
    want={(r['raw'],r['order']):r for r in csv.DictReader((R/'snapshots.csv').read_text().splitlines()) if r['horizon']=='32'}
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('rep raw order policy cpu elapsed peak heap'.split())
    import tracemalloc
    k=0
    for rep in range(4):
        for j,(_,_,raw,order) in enumerate(cases):
            if rep==3 and j%8:continue
            for name,seq in L.schedules(order)[:2]:
                for i in range(3):
                    policy=['three','six','fold'][(i+rep+j)%3]
                    if rep==3:tracemalloc.start()
                    t=time.perf_counter_ns();c=time.process_time_ns()
                    need(L.branch.compact.steps()==L.branch._STEPS,'public')
                    u=sha256(raw).digest()
                    pk=L.seal(raw,L.S)
                    f=A.Flat(u,1,'flat',L.S)
                    def compute(q):return L.result(pk,L.S,q)
                    replies=[f.step(q,compute)[0]for q in seq]
                    a=select(f,u)[0] if policy=='fold' else A.choose(f,L.S,u,B if policy=='six'else (8,16,32))[0]
                    cpu=time.process_time_ns()-c;elapsed=time.perf_counter_ns()-t
                    heap,peak=tracemalloc.get_traced_memory() if rep==3 else (0,0)
                    if rep==3:tracemalloc.stop()
                    rawid=u.hex()
                    need(L.h(a.image+a.root)==want[rawid,name]['three_sha256' if policy=='three' else 'sha256'] and replies==[labels[rawid,q]for q in seq],'answer')
                    w.writerow([rep,rawid,name,policy,cpu,elapsed,peak,heap])
                    del f,pk,a,replies
def stats():
    obs=list(csv.DictReader((R/'paired-time.csv').read_text().splitlines()))
    ids=[L.h(raw) for _,_,raw,order in L.cases()]
    out=[]
    for order in ['draw','hot']:
        for policy in ['three','six','fold']:
            a=[x for x in obs if x['order']==order and x['policy']==policy]
            groups=[[x for x in a if int(x['rep'])==j]for j in range(4)]
            for j,s in enumerate(groups):need([v['raw']for v in s]==ids[::8 if j==3 else 1],'groups')
            cpu=[sum(int(x['cpu']) for x in s) for s in groups[:3]]
            wall=[sum(int(x['elapsed']) for x in s) for s in groups[:3]]
            out.append(dict(order=order,policy=policy,median_cpu_ns=S.median(cpu),min_ns=min(cpu),max_ns=max(cpu),
                wall_ns=S.median(wall),peak_12=max(int(x['peak'])for x in groups[3])))
    sys.stdout.buffer.write(table(out))
if __name__=='__main__':clock()if '--clock'in sys.argv else stats()
