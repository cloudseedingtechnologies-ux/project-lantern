"""High-gain panel, disjoint seeds. No score imports or past solutions."""
from pathlib import Path
from time import process_time_ns as now
import os,sys,random,json,gzip
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'live'
sys.path.insert(0,str(HERE))
from guarded import L,need,generate,check
def streams():
    for i in range(24):
        seed=4801251+i
        rows=L.rows(2,seed)
        rng=random.Random(8713211+i)
        m=[1]*512
        for a in rng.sample(range(512),(0,1,24)[i//8]):m[a]=rng.randint(2,5)
        rs=[(*r,w) for r,w in zip(rows,m,strict=True)]
        for tag in ('original','permuted'):
            head=tag,seed,512
            if tag=='permuted':random.Random(12731+i).shuffle(rs)
            yield head,list(rs),[q for q in L.queries(head,98271+i) if q[0][-1]==16]
def run(dest,propose):
    poly=L.coeffs(ROOT/'sources')
    if propose:dest.mkdir(mode=0o700)
    else:source=iter(map(json.loads,gzip.decompress((dest/'records.jsonl.gz').read_bytes()).splitlines()))
    output=[];times=[]
    for i,(head,rs,qs) in enumerate(streams()):
        prior=None if propose else next(source)
        t0=now();st,m=L.seal(rs,poly);t1=now()
        old=prior['wide_proof'] if prior else None
        a,tr=L.ask(st,m,qs,old);t2=now()
        # Build independently to avoid giving a free column cache to the second path.
        second,mm=L.seal(rs,poly);t3=now()
        need(m==mm,'different states')
        packet,runlog=generate(second,m,qs) if propose else (prior['bounded_proof'],None)
        t4=now();b,w,usage=check(second,m,qs,packet);t5=now()
        item=dict(key=head,meta=m,bounded=b,wide=a,bounded_proof=packet,selected=w,wide_proof=tr,usage=usage)
        if not propose:need(L.canonical(item)==L.canonical(prior),'recheck disagreement')
        output.append(item)
        times.append(dict(head=head,prep_wide=t1-t0,wide=t2-t1,prep_limited=t3-t2,
                     limited=t4-t3,recheck=t5-t4,methods=runlog))
        if i%8==7:print('streams',i+1,flush=True)
    need(len(output)==48 and (propose or next(source,None) is None),'coverage')
    raw=L.jlines(output);destfile=dest/'records.jsonl.gz'
    rec=dict(n=len(output),calls=sum(len(x['bounded']) for x in output),uncompressed=L.sha(raw))
    if propose:
        L.save(destfile,gzip.compress(raw,mtime=0));L.dump(dest/'timing.json',times);L.dump(dest/'lock.json',rec)
    need(gzip.decompress(destfile.read_bytes())==raw and json.loads((dest/'lock.json').read_bytes())==rec,'lock')
    print(json.dumps(rec,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    if len(sys.argv)==1:run(HERE/'test',False)
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]),True)
    else:raise SystemExit('sweep.py [--propose NEW_DIRECTORY]')
