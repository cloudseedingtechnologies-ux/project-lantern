"""Retrospective comparison of signed-zero convention including construction."""
from pathlib import Path
import sys,json,csv,time,gc,os,platform
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import signed_gate as zero_gate
from grade_side import e,relay,side,factor,digest,read,need,fmt
labels=['Side102','Zero102']
def run(source,old,new,repeat=5):
    rows=list(read(source))
    expected={}
    for path in (old,new):
        for r in e.load(path/'ledger.csv'):
            t=r['method']
            if t in labels:
                k=t,r['panel'],r['name'],r['raw'],int(r['q'])
                need(k not in expected,'duplicate')
                expected[k]=r['tree'],r['result'],r['words'],int(r['credits'])
    need(len(expected)==2*sum(len(item[5]) for item in rows),'keys')
    c=time.process_time_ns;w=time.perf_counter_ns
    def standard(raw):return side.SideReceiver(raw).packet
    def signed(raw):return zero_gate.zero.SignedReceiver(raw).packet
    def plain(p,q):return factor.read(p,b'',q)
    def runone(j,s,rep,pos):
        label=labels[j]
        build,query=(signed,zero_gate.read)if j else(standard,plain)
        panel,name,cat,_,raw,queries,_=s
        start=w();a=c();pk=build(raw);b=c()
        results=[query(pk,q)for q in queries]
        last=c();end=w()
        ph=digest(pk);h=digest(raw)
        for q,z in zip(queries,results,strict=True):
            need((ph,z['outcome'],fmt(z['words']),z['credits'])==expected[label,panel,name,h,q],'outcome')
        return dict(panel=panel,method=label,rep=rep,pos=pos,family=cat,name=name,raw=h,queries=len(queries),
              seal=b-a,query=last-b,total=last-a,wall=end-start)
    for j in (0,1):runone(j,rows[0],-1,j)
    samples=[]
    for r in range(repeat):
        gc.collect()
        for i,s in enumerate(rows):
            for k in range(2):samples.append(runone((r+i+k)%2,s,r,k))
    return dict(streams=len(rows),rounds=repeat,methods=labels,clock='process_time_ns and perf_counter_ns',
          platform=platform.system(),python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),init_group_ns=0,samples=samples)
if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,separators=(',',':')))
