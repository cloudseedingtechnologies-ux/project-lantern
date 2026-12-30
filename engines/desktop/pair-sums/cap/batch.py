"""New proposals on every stream. No old decision files or oracle import."""
import os,sys,time,json,gzip,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'cap'),str(ROOT/'integration')]
from bounded import generate,restore,L,need,sized_call
from assemble import portfolio
def series(scope):
    if scope=='prior':
        for label,items,_ in portfolio():
            for head,rs,qs in items:yield label,head,rs,qs
    elif scope=='further':
        for j in range(24):
            seed=1988201+j;profile=j//8
            rs=L.rows(2,seed,False)
            m=[1]*512
            if profile:
                rng=random.Random(20290212+j)
                for ix in rng.sample(range(512),[0,1,12][profile]):
                    m[ix]=rng.choice([2,3,4])
            it=[(*r,b) for r,b in zip(rs,m,strict=True)]
            for order in ('original','permuted'):
                head=(order,seed,512)
                if order=='permuted':random.Random(3939221+j).shuffle(it)
                yield ['equal','one','several'][profile],head,list(it),list(L.queries(head,72771+j))
    else:raise ValueError('scope')
def run(scope,out,propose):
    poly=L.coeffs(ROOT/'sources')
    if propose:
        out.mkdir(mode=0o700)
        incoming=None
    else:
        incoming=iter(map(json.loads,gzip.decompress((out/'proofs.jsonl.gz').read_bytes()).splitlines()))
    trials=[];data=[];receipts=[];times=[];chosen=[];counts=[];n=0
    for label,key,rs,qs in series(scope):
        t0=time.process_time_ns()
        st,meta=L.seal(rs,poly);t1=time.process_time_ns()
        if propose:
            traces,extra,stats=generate(st,meta,qs)
        else:
            entry=next(incoming)
            need(entry[0]==list(key),'stream order')
            traces,extra=entry[1:];stats=None
        t2=time.process_time_ns()
        final,selected,usage=restore(st,meta,qs,traces,extra)
        # Verify the emitted proofs alone, independent of the attempts.
        alt,raw=sized_call(st,meta,qs,selected)
        need(L.canonical(alt)==L.canonical(final) and L.canonical(raw)==L.canonical(selected),'selection')
        t3=time.process_time_ns()
        trials.append([key,traces,extra])
        data.extend(dict(panel=label,arm=meta['arm'],**v) for v in final)
        chosen.extend(selected);counts.extend(usage)
        receipts.append(dict(panel=label,key=key,**meta))
        times.append(dict(key=key,prep=t1-t0,propose=t2-t1,verify=t3-t2,work=stats,extended=len(extra)))
        n+=len(extra)
        if len(trials)%8==0:print(scope,len(trials),len(data),'cumulative searches',n,flush=True)
    need(len(data)==(12096 if scope=='prior' else 3456),'incomplete')
    if not propose:need(next(incoming,None) is None,'unexpected stream')
    def save(name,a):
        if propose:
            payload=gzip.compress(a,mtime=0) if name.endswith('.gz') else a
            L.save(out/name,payload)
        check=(out/name).read_bytes()
        need((gzip.decompress(check) if name.endswith('.gz') else check)==a,'changed '+name)
        return L.sha(a)
    h={k:save(k,L.jlines(v)) for k,v in [('proofs.jsonl.gz',trials),('selected.jsonl.gz',chosen),
               ('decisions.jsonl.gz',data),('usage.jsonl.gz',counts),('states.jsonl',receipts)]}
    summary=dict(n=len(data),retries=n,streams=len(trials),limit=128,scope=scope,uncompressed=h)
    save('lock.json',(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
    if propose:L.dump(out/'timing.json',times)
    print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    if len(sys.argv)==2:run(sys.argv[1],ROOT/'cap'/sys.argv[1],False)
    elif len(sys.argv)==4 and sys.argv[2]=='--propose':run(sys.argv[1],Path(sys.argv[3]),True)
    else:raise SystemExit('batch.py {prior,further} [--propose NEW_DIRECTORY]')
