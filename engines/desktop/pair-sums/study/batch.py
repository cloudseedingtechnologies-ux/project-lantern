"""Pin all inputs to the independent score. Refusals do not create outputs."""
from pathlib import Path
import sys,os,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from baseline import read,need,sha,save,dump,jlines
ARMS=('primary','precision','keep','quick')
FILES=('decisions.jsonl','states.jsonl','witness.jsonl.gz')
def batch(d,out):
    out.mkdir(mode=0o700)
    receipts={};variants=[];seq=None;tags={}
    for arm in ARMS:
        rows=read(d/arm/FILES[0])
        keys=[tuple(r['key']) for r in rows]
        need(len(keys)==len(set(keys))==4032,'gross coverage '+arm)
        need(seq is None or seq==keys,'identities')
        seq=keys
        hashes={k:sha(gzip.decompress((d/arm/k).read_bytes()) if k.endswith('.gz')
                       else (d/arm/k).read_bytes()) for k in FILES}
        need(len({t['id'] for t in rows})==len(rows),'query binding')
        for x in rows:
            k=tuple(x['key'])
            need(tags.setdefault(k,x['old_hex'])==x['old_hex'],'inconsistent D64')
            if x['hex']:
                variants.append(dict(key=k,variant=arm,hex=x['hex']))
            else:need(x['method']=='HOLD','delivery status')
        receipts[arm]=dict(identities=len(rows),refusals=sum(r['hex'] is None for r in rows),
                           content_hashes_uncompressed=hashes)
    data=jlines(variants)
    save(out/'candidates.jsonl',data)
    dump(out/'decision_lock.json',dict(arms=receipts,candidates_sha256=sha(data),
                                       key_sequence_sha256=sha(jlines(seq)),delivered=len(variants)))
    print('sealed',len(seq),len(variants),sha(data))
if __name__=='__main__':
    os.umask(0o077)
    batch(*map(Path,sys.argv[1:3]))
