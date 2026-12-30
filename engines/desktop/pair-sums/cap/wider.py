"""Direct comparison with the previously published 256-term combined rule.
These new streams were already opened for the independent 128-term experiment.
"""
import sys,os,gzip,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cap'))
from batch import series,L,need
def record(dest,fresh):
    if fresh:dest.mkdir(mode=0o700)
    else:old=iter(map(json.loads,gzip.decompress((dest/'proofs.jsonl.gz').read_bytes()).splitlines()))
    p=L.coeffs(ROOT/'sources')
    all_rows=[];selected=[];full=[];counts=[];cost=[];states=[]
    for label,key,rs,qs in series('further'):
        t0=time.process_time_ns()
        st,m=L.seal(rs,p);t1=time.process_time_ns()
        if fresh:ev=None
        else:
            k,ev=next(old)
            need(k==list(key),'stale stream')
        out,w=L.ask(st,m,qs,ev)
        t2=time.process_time_ns()
        states.append(dict(panel=label,key=key,**m))
        all_rows.extend(dict(panel=label,arm=m['arm'],**r) for r in out)
        selected.extend(w);full.append([key,w])
        counts.extend(dict(key=r['key'],id=r['id'],attempted=r['attempted'],proof_count=r['rungs'],winner='first') for r in out)
        cost.append(dict(key=key,seal=t1-t0,compute=t2-t1))
    need(len(all_rows)==3456 and (fresh or next(old,None) is None),'shape')
    def match(k,d):
        if fresh:L.save(dest/k,gzip.compress(d,mtime=0) if k.endswith('.gz') else d)
        data=(dest/k).read_bytes()
        need((gzip.decompress(data) if k.endswith('.gz') else data)==d,'mismatch')
        return L.sha(d)
    h={k:match(k,L.jlines(a)) for k,a in [('decisions.jsonl.gz',all_rows),('states.jsonl',states),
        ('selected.jsonl.gz',selected),('proofs.jsonl.gz',full),('usage.jsonl.gz',counts)]}
    lock=dict(n=len(all_rows),scope='further',limit=256,uncompressed=h)
    match('lock.json',(json.dumps(lock,sort_keys=True,indent=2)+'\n').encode())
    if fresh:L.dump(dest/'timing.json',cost)
    print(json.dumps(lock,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    if len(sys.argv)==1:record(ROOT/'cap/wider',False)
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':record(Path(sys.argv[2]),True)
    else:raise SystemExit('wider.py [--propose NEW_DIRECTORY]')
