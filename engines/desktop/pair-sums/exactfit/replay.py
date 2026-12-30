"""Verify a fresh selector's proofs using only the Python standard library.

Usage: python3 -IBS replay.py ../sources tilt240
One optional final directory stores a receipt. It must not already exist.
"""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed import *

D64='b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074'
ORIGINAL='b2b0b7d9ac25614a9caef1a564dca7f5effcc843b926cb7ed699e39110854259'

def verify_one(st,q,packaged,limit):
    key,ids,attempts=packaged
    need(j(key)==j(list(q.key)),'proof key')
    need(type(ids)==type(attempts)==list and len(ids)<=limit and len(attempts)<=len(ids),'proof shape')
    status=adjudicate(st,q,[],[],'resolvent')
    path=[0]
    for k,co in attempts:
        need(status=='HOLD','proof after terminal outcome')
        need(type(k)==int and path[-1]<k<=len(ids) and type(co)==list and len(co)==k,'rung order')
        status=adjudicate(st,q,ids[:k],co,'resolvent')
        path.append(k)
    need(path[-1]==len(ids),'unaccounted pivots')
    return dict(key=key,hex=payload(q.Z),k=path[-1],cost=sum(path),path=path,status=status)

def check_bytes(raw,archived,declared_hash):
    need(sha(raw)==declared_hash and raw==archived,'decision bytes')

def replay(src,run,limit=240):
    start=clock()
    data=gzip.decompress((run/'proofs.jsonl.gz').read_bytes())
    summary=json.loads((run/'summary.json').read_bytes())
    need(sha(data)==summary['proof_source_sha256'],'proof stream')
    docs=[json.loads(line) for line in data.splitlines()]
    need(b''.join(j(x)for x in docs)==data and len(docs)==1728,'canonical proof count')
    records=[]
    poly=coeffs(src)
    for batch,rs,asks in blocks('main'):
        st=Bank(rs,poly)
        refined(st)
        for q in st.queries(asks):
            records.append(verify_one(st,q,docs[len(records)],limit))
    raw=b''.join(j(r) for r in records)
    need(len(records)==1728 and len({tuple(r['key']) for r in records})==1728,'key coverage')
    check_bytes(raw,(run/'decisions.jsonl').read_bytes(),summary['decisions_sha256'])
    words=sha(b''.join(bytes.fromhex(r['hex']) for r in records))
    need(words==summary['d64_sha256']==D64,'BF16 words')
    stats=dict(records=len(records),sum_attempted=sum(r['cost']for r in records),
               sum_final=sum(r['k']for r in records),max_final=max(r['k'] for r in records),
               proof_calls=sum(len(r['path'])for r in records),counts=dict(Counter(r['status'] for r in records)))
    for k,v in stats.items():need(summary[k]==v,'summary '+k)
    need(stats['counts']=={'PASS':1678,'MISS':50},'strict coverage')
    # Load the forward baseline only after every proposed outcome is decided.
    baseline=(Path(__file__).resolve().parent/'legacy'/'decisions.jsonl').read_bytes()
    need(sha(baseline)==ORIGINAL,'baseline pin')
    previous=[json.loads(r) for r in baseline.splitlines()]
    for old,new in zip(previous,records,strict=True):
        need(all(old[k]==new[k]for k in ('key','hex','status')),'row disagreement')
    return dict(stats,exact_decision_sha256=sha(raw),proof_source_sha256=sha(data),d64_sha256=words,
                baseline_records_sha256=sha(baseline),disagreements=0,limit=limit,
                python=sys.version.split()[0],cpu_s=clock()-start)

if __name__=='__main__':
    os.umask(0o077)
    ans=replay(Path(sys.argv[1]),Path(sys.argv[2]))
    print(j(ans).decode(),end='')
    if len(sys.argv)==4:
        out=Path(sys.argv[3])
        out.mkdir(mode=0o700)
        dump(out/'receipt.json',ans)
