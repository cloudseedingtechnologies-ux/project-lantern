"""Trace equivalence, not just decision agreement. Compare all eligible grouped calls."""
from pathlib import Path
from collections import Counter
import json,lzma,hashlib,sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian12'))
import fast
from fast import x
from assay import need,tag,get,listing,sha,dumps
def test(a,b):
    f,z=map(get,[a/'receipt.json',b/'receipt.json'])
    need(listing(a)==f['files']and listing(b)==z['files']and
        sha((a/'receipt.json').read_bytes())==z['parent'],'inventory')
    count=Counter()
    h=hashlib.sha256()
    with lzma.open(a/'wires.xz')as w,lzma.open(b/'calls.jsonl.xz','rt')as rows:
        for m in map(json.loads,(b/'streams.jsonl').read_text().splitlines()):
            raw=w.read(20480)
            need(sha(raw)==m['raw'],'source')
            s=x.ck.make(raw)
            if s:
                s=x.arc.witness.prepare(s)[0].seal
                need(s.digest==m['grouped']['packet'],'binding')
            num=m['binding']['length']
            for i in range(1,num+1):
                rec=json.loads(next(rows))
                need((rec['id'],rec['i'])==(m['id'],i)and('Arc12'in rec)==bool(s),'join')
                if s is None:continue
                t=rec['Arc12']
                r=fast.compact_call(s,*rec['q'])
                q=tag(r)
                if q!=t['trace']:
                    p=x.arc.compact_call(s,*rec['q'])
                    raise ValueError((m['id'],rec['q'],tag(p)==t['trace'],{k:(r[k],p[k])for k in r if r[k]!=p[k]}))
                count['grouped']+=1
                count['primary']+=m['route']=='Arc12'
                count['direct']+=r['direct']
                for stage in r['stages']:count['F'+str(stage[0])]+=1
                if 'cuts'in t and (i==1 or i==num or i==num//2):
                    need(fast.compact_call(s,*rec['q'],t['v'])==r,'paid')
                    for cap,c,v in t['cuts']:
                        o=fast.compact_call(s,*rec['q'],cap)
                        need((o['credits'],o['denied'],o['decision'],o['words'],o['stages'])==(c,v,'HOLD',(),[]),'denial')
                        count['cut']+=1
                h.update(bytes.fromhex(q))
        need(not w.read()and not rows.read(),'length')
    print(dumps(dict(input=z['parent'],trace=h.hexdigest(),counts=count)),flush=True)
if __name__=='__main__':
    it=iter(map(Path,sys.argv[1:]))
    for d in it:test(d,next(it))
