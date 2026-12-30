"""Recompute a difficult PASS and an independent MISS, then challenge proof binding."""
import sys,os,json,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import *

def controls(src,run):
    rows=[json.loads(x)for x in (run/'decisions.jsonl').read_bytes().splitlines()]
    proof=[json.loads(x)for x in gzip.decompress((run/'proofs.jsonl.gz').read_bytes()).splitlines()]
    result={}
    def rejected(name,st,q,doc):
        try:verify_one(st,q,doc,240)
        except ValueError as exc:result[name]=str(exc)
        else:raise AssertionError(name)
    poly=coeffs(src)
    targets={tuple(max((r for r in rows if r['status']==s),key=lambda r:r['k'])['key']):s for s in ('PASS','MISS')}
    for pref,rs,asks in blocks('main'):
        if pref not in {k[:3] for k in targets}:continue
        st=Bank(rs,poly)
        refined(st)
        for q in st.queries(asks):
            if q.key not in targets:continue
            k=next(i for i,r in enumerate(rows)if tuple(r['key'])==q.key)
            key,ids,attempt=proof[k]
            record=verify_one(st,q,proof[k],240)
            need(record==rows[k] and record['status']==targets[q.key] and len(attempt)==1,'positive')
            tag=record['status']
            result['original_'+tag]=dict(key=key,terms=len(ids))
            length,co=attempt[0]
            unproved=verify_one(st,q,[key,[],[]],240)
            zeros=verify_one(st,q,[key,ids,[[length,[0]*length]]],240)
            need(unproved['status']==zeros['status']=='HOLD','missing and zero proofs must abstain')
            result['missing_'+tag]=result['zero_'+tag]='HOLD'
            rejected('duplicated_'+tag,st,q,[key,[ids[0],*ids[:-1]],attempt])
            rejected('wrong_key_'+tag,st,q,[key[:-1]+[False],ids,attempt])
            rejected('unaccounted_'+tag,st,q,[key,ids,[]])
            rejected('oversized_'+tag,st,q,[key,ids,[[length,[1<<62,*co[1:]]]]])
            rejected('wrong_length_'+tag,st,q,[key,ids,[[length,co[1:]]]])
            rejected('after_terminal_'+tag,st,q,[key,ids,attempt+attempt])
            corrupted=dict(record)
            raw=bytearray.fromhex(corrupted['hex'])
            raw[1]^=1
            corrupted['hex']=raw.hex()
            try:check_bytes(j(record),j(corrupted),sha(j(corrupted)))
            except ValueError as exc:result['word_'+tag]=str(exc)
            else:raise AssertionError('all words must replay')
    need(len(result)==20,'coverage')
    return result

if __name__=='__main__':
    os.umask(0o077)
    r=controls(Path(sys.argv[1]),Path(sys.argv[2]))
    print(j(r).decode(),end='')
    if len(sys.argv)==4:dump(Path(sys.argv[3]),r)
