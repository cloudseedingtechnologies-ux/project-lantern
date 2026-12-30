"""Retrospective optimization probe. Inspect earlier cases before committing the radial policy."""
from pathlib import Path
import sys,json,lzma
from collections import Counter
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian11'))
import reader11 as x
from spectrum import need,sha
def run(p):
    C=Counter()
    with lzma.open(p/'wires.xz')as w,lzma.open(p/'ledger.jsonl.xz','rt')as f:
        for s in map(json.loads,(p/'streams.jsonl').read_text().splitlines()):
            raw=w.read(20480);need(sha(raw)==s['raw'],'wire')
            k=x.ck.make(raw)
            sub=Counter()
            if k:
                ev,notes=x.witness.prepare(k)
                C.update([m[3]for m in notes])
                C['fee']+=ev.fee
                C['old']+=s['witness']['fee']
                C[ev.status]+=1
            for _ in range(s['planner']['horizon']):
                r=json.loads(next(f))
                if not k or not r['results']['Lift']['risk']:continue
                z=x.compact_call(ev.seal,*r['q'])
                expected=tuple(int(i,16)for i in r['nearest'].split())
                sub['unresolved']+=bool(z['uncertain'])
                sub['yes']+=z['decision']=='YES'
                sub['diff']+=z['words']!=expected
                sub['proved']+=not z['uncertain']
                if z['uncertain']:print('...',s['id'],r['q'],r['ties'],z['uncertain'])
                need(not any(a!=b and not(z['uncertain']&(1<<i))for i,(a,b)in enumerate(zip(z['words'],expected,strict=True))),'false proof')
            if k:
                if sub['yes'] or ev.fee>500000:
                    print(s['id'],ev.fee,s['witness']['fee'],ev.status,dict(sub),notes[:5],flush=True)
                C.update(sub)
    print('TOTAL',p.name,dict(C),flush=True)
for p in sys.argv[1:]:run(Path(p))
