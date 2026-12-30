"""Post hoc, separate from the four frozen arms. Use the same 1/200 replacement
budget as the primary with Precision's quantized residual. All controls unchanged.
"""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from receiver import *
def separate(src,out,scope='all',witness=None):
    out.mkdir(mode=0o700)
    poly=coeffs(src);trials=[];certs=[];proofs=[];times=[]
    ref=iter(map(json.loads,gzip.decompress(witness.read_bytes()).splitlines())) if witness else None
    for k,rows,qs in corpus(scope,SEED_PATH):
        t0=time.process_time_ns()
        st=table(rows,poly,'precision')
        st.target=200
        t1=time.process_time_ns()
        meta=identity(st);meta['seal']=phash(['precision200',meta['seal'],200]);meta['arm']='precision200'
        t2=time.process_time_ns()
        solver=Proposer(st) if ref is None else None
        records,w=trial(st,qs,meta['seal'],solver,ref)
        t3=time.process_time_ns()
        trials+=records;proofs+=w
        certs.append(dict(key=k,**meta))
        times.append(dict(key=k,seal_ns=t1-t0,fingerprint_ns=t2-t1,
                        trial_ns=t3-t2,**(solver.cost if solver else {})))
    if ref:need(next(ref,None) is None and gzip.decompress(witness.read_bytes())==jlines(proofs),'proof drift')
    save(out/'decisions.jsonl',jlines(trials));save(out/'states.jsonl',jlines(certs))
    save(out/'witness.jsonl.gz',gzip.compress(jlines(proofs),mtime=0));dump(out/'timing.json',times)
    print('post hoc',len(trials),Counter(t['method'] for t in trials),'peak',max(t['terms'] for t in trials))
if __name__=='__main__':
    os.umask(0o077)
    separate(Path(sys.argv[1]),Path(sys.argv[2]),witness=Path(sys.argv[3]) if len(sys.argv)>3 else None)
