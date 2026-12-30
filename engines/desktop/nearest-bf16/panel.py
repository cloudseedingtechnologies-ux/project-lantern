"""Prospective synthetic panel. Propose into NEW_DIRECTORY or replay FILES.
python3 -IB panel.py RELEASE NEW_DIRECTORY --propose
python3 -IBS panel.py RELEASE FILES
"""
import os,sys,random,json,gzip,hashlib,time
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import nearest as n
from run import put,need,readbase,sha
def inputs(L):
    for j in range(24):
        seed=7131800+j
        size=[128,256,512][j//8]
        kind=j//2%4
        rows=L.rows(2,seed,kind in (1,3))[:size]
        m=[1]*size
        if kind==1:m[:2]=[128]*2
        if kind>=2:
            rd=random.Random(771302+j)
            for i in rd.sample(range(size),[1,12][kind-2]):m[i]=rd.randrange(2,6)
        base=[(*r,t) for r,t in zip(rows,m,strict=True)]
        for tag in ('original','permuted'):
            rs=base[:]
            if tag=='permuted':random.Random(914502+j).shuffle(rs)
            h=tag,seed,size
            yield h,rs,[q for q in L.queries(h,478011+j) if q[0][-1]==16]
def save(d,b,ts):
    out=d/'calls.jsonl.gz'
    with out.open('xb') as f:
        f.write(gzip.compress(b,mtime=0));f.flush();os.fsync(f.fileno())
    need(gzip.decompress(out.read_bytes())==b,'reread')
    put(d/'times.json',ts)
    put(d/'lock.json',dict(uncompressed=sha(b),builds=48,queries=576))
def series(base,d,proposal=False):
    L=readbase(base)
    poly=L.coeffs(base/'sources')
    need(not d.resolve().is_relative_to(base.resolve()),'separate scratch')
    if proposal:
        d.mkdir(mode=0o700)
    else:
        raw=gzip.decompress((d/'calls.jsonl.gz').read_bytes())
        need(json.loads((d/'lock.json').read_bytes())==dict(uncompressed=sha(raw),builds=48,queries=576),'commitment')
        supplied=iter(map(json.loads,raw.splitlines()))
    out=[];times=[];clock=time.process_time_ns;stats=Counter()
    for i,(h,rs,qs) in enumerate(inputs(L)):
        prior=None if proposal else next(supplied)
        tm=dict(head=h)
        def old():
            begin=clock();st,m=L.seal(rs,poly);draft=clock()
            ans,proof=L.ask(st,m,qs,prior['base_proof'] if prior else None)
            end=clock();tm.update(base_seal=draft-begin,base=end-draft)
            return m,ans,proof
        def one():
            begin=clock();st,m=L.seal(rs,poly);sealed=clock()
            info=n.plan(L,st) if proposal else None
            fixed=clock()
            proof=n.invent(L,st,m,qs,info) if proposal else prior['proof']
            built=clock();ans=n.check(L,st,m,qs,proof)
            end=clock();tm.update(new_seal=sealed-begin,qr=fixed-sealed,solve=built-fixed,verify=end-built,
                                plan=info[1][2] if info else None)
            return m,ans,proof
        if (i//2+i%2)%2==0:
            m,z,p=one();a,y,b=old()
        else:
            a,y,b=old();m,z,p=one()
        need(m==a and len(qs)==12,'identity')
        doc=dict(stream=h,meta=m,baseline=y,base_proof=b,outputs=z,proof=p)
        if prior:need(L.canonical(doc)==L.canonical(prior),'packet or word disagreement')
        out.append(doc);times.append(tm)
        stats.update(r['status'] for r in z)
        if (i+1)%8==0:print('checked',i+1,flush=True)
    need(len(out)==48,'seed count')
    blob=L.jlines(out)
    if proposal:save(d,blob,times)
    else:need(blob==raw and next(supplied,None) is None,'records')
    print(sha(blob),dict(stats),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!='--propose'):raise SystemExit(__doc__)
    series(Path(sys.argv[1]),Path(sys.argv[2]),len(sys.argv)==4)
