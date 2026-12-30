"""Valley includes the exact zero vector at 10% equality. Its gate sign must be zero."""
from pathlib import Path
import json,hashlib,sys,lzma
from collections import Counter
def need(a):
    if not a:raise ValueError('external referee mismatch')
def run(d,p):
    proof=json.loads(p.read_bytes())
    ins=hashlib.sha256();ans=hashlib.sha256()
    c=Counter()
    with lzma.open(d/'wires.xz')as w,lzma.open(d/'ledger.jsonl.xz','rt')as rows:
        for m in map(json.loads,(d/'streams.jsonl').read_text().splitlines()):
            raw=w.read(20480);need(hashlib.sha256(raw).hexdigest()==m['raw'])
            ins.update(raw)
            for i in range(m['planner']['horizon']):
                r=json.loads(next(rows));need(r['id']==m['id']and r['index']==i+1)
                ins.update(bytes(x+16 for x in r['q']))
                yes=r['truth']=='POSSIBLE'
                # On this dataset equality is obtained by the structural zero vector.
                c['feasible'if yes else'excluded']+=1
                equal = r['zeros']==15
                need(not equal or yes and r['nearest']=='0000 0000 0000 0000')
                ans.update(bytes([1 if equal else 0 if yes else 2]))
                v=[int(x,16)for x in r['nearest'].split()]
                need(len(v)==4)
                ans.update(b''.join(v0.to_bytes(2,'little')for v0 in v))
                c['exact_zero']+=r['zeros'].bit_count()
                c['negative_underflow']+=v.count(0x8000)
                c['ties']+=r['ties'].bit_count()
        need(not w.read()and not rows.read())
    need((ins.hexdigest(),ans.hexdigest())==(proof['input'],proof['answers']))
    need(all(proof['stats'][k]==n for k,n in c.items()))
    return dict(comparisons=c,panel=proof['panel'],input=ins.hexdigest(),words_and_gate=ans.hexdigest())
if __name__=='__main__':
    it=iter(map(Path,sys.argv[1:]))
    for d in it:print(json.dumps(run(d,next(it)),sort_keys=True))
