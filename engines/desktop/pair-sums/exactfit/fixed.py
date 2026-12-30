"""Frozen deliveries only. Desktop modules supply trusted arithmetic."""
from pathlib import Path
import os,sys,json,gzip,time,hashlib
from collections import Counter
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from guards import *
from intake import dump, save
from spectral import spectral_cap
clock=time.process_time
PINS={'adapt':'b47f5b12c9150cff1eadb24bbd9a46c06773ac1ad2bb13d8dd6289062306842d',
      'contrast':'fb06d939f3aa31d7ed2f2e804cdf112b02d5ab03fd55bac5bc20273ca4bf218f'}


def pinned(src):
    for n,pin in PINS.items():
        p=src/('v23/'+n+'.gz')
        need(sha(p.read_bytes())==pin,'proposal source '+n)


def j(x):
    return (json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode()


def refined(st):
    def op(M):return spectral_cap(M) if M else 0
    g=st.geo
    st.geo=Geometry(g.G,g.D,g.T,op(g.G),op(g.D),op(g.T))


def adjudicate(st,q,pivots,coef,kind):
    residual,moment=st.residual(q,pivots,coef)
    f=fit(st,q,residual,moment)
    if kind=='legacy':return legacy(st,q,f,q.Z)[0]
    return sharpen(st,q,f,q.Z,kind)


def rowkey(q):
    return [list(q.key),payload(q.Z)]


def finish(out,records,timing,proposals=None):
    need(len(records)==1728 and len({tuple(r['key']) for r in records})==1728,'coverage')
    raw=b''.join(j(r) for r in records)
    words=b''.join(bytes.fromhex(r['hex']) for r in records)
    save(out/'decisions.jsonl',raw)
    freq=Counter(r['status'] for r in records)
    terms=Counter(r['k'] for r in records)
    sums=dict(records=len(records),counts=dict(freq),sum_attempted=sum(r['cost'] for r in records),
              sum_final=sum(r['k'] for r in records),max_final=max(terms),proof_calls=sum(len(r['path']) for r in records),
              histogram={str(k):v for k,v in sorted(terms.items())},decisions_sha256=sha(raw),d64_sha256=sha(words))
    if proposals is not None:
        b=b''.join(j(line) for line in proposals)
        sums['proof_source_sha256']=sha(b)
        save(out/'proofs.jsonl.gz',gzip.compress(b,compresslevel=6,mtime=0))
    dump(out/'summary.json',sums)
    dump(out/'timing.json',timing)
    print(out.name,sums,flush=True)


def supplied(src,target,mode='legacy'):
    target.mkdir(mode=0o700)
    start=clock()
    pinned(src)
    records=[];blocks_cost=[]
    poly=coeffs(src)
    with gzip.open(src/'v23/adapt.gz','rb') as a, gzip.open(src/'v23/contrast.gz','rb') as c:
        for prefix,rows,asks in blocks('main'):
            s=clock();st=Bank(rows,poly);t=clock()
            if mode=='refined':refined(st)
            t1=clock()
            entries=list(st.queries(asks));t2=clock()
            short=[]
            for q in entries:
                key,name,ia,ta=json.loads(next(a))
                k,ic,tc=json.loads(next(c))
                need(k==key==list(q.key) and name=='mixed','proposal binding')
                indices,trials=(ic,tc) if st.sw else (ia,ta)
                need(len(indices)==len(set(indices))<=len(rows),'support')
                path=[];cost=0;last=0;status='HOLD'
                for order,(lim,L,co) in enumerate(trials):
                    if lim>320:break
                    need(lim==levels(len(rows))[order] and len(co)==L and last<=L<=min(lim,len(indices)),'prefix')
                    last=L;path.append(L);cost+=L
                    status=adjudicate(st,q,indices[:L],co,'legacy' if mode=='legacy' else 'resolvent')
                    if status!='HOLD':break
                key,vec=rowkey(q)
                entry=dict(key=key,hex=vec,cost=cost,path=path,k=last,status=status)
                records.append(entry);short.append(entry)
            for key,_,_ in asks:need(json.loads(next(a))[:2]==[list(key),'old'],'unused proposal order')
            end=clock()
            blocks_cost.append([prefix,t-s,t1-t,t2-t1,end-t2])
            print(prefix,dict(Counter(v['k'] for v in short)),sum(v['cost'] for v in short),flush=True)
        need(not a.read(1) and not c.read(1),'extra proposal rows')
    finish(target,records,dict(cpu_s=clock()-start,blocks=blocks_cost,mode=mode))


if __name__=='__main__':
    os.umask(0o077)
    supplied(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
