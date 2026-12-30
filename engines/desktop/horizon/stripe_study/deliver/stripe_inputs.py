"""Pinned unsealed wire fixtures. No generator invocation and no labels passed to the readers."""
from pathlib import Path
import hashlib,lzma,json
ROOT=Path(__file__).resolve().parents[2]
PINS={'fsky':'917ed8405148f0156bf53fb4f963402a08e528741b6e3cfe1c99053a5fc48b0d',
      'qsky':'dc6fd5cc57ad606e12a7286164b80ab1bd18c84e079ca1783e009bc8bc2bd1c3',
      'rvsky':'0cbfca76c5e63da3aeb8877f58d1dc655e9d3843e2a126fbc7c68779e68eb5f8'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(t,msg):
    if not t:raise ValueError(msg)
def dump(z):return json.dumps(z,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def fetch(d):
    path=ROOT/'work'/d
    receipt=(path/'receipt.json').read_bytes()
    need(sha(receipt)==PINS[d],'receipt '+d)
    f=json.loads(receipt)
    for k,h in f['files'].items():need(sha((path/k).read_bytes())==h,'input '+k)
    return path
def records(d,f):return [json.loads(x)for x in lzma.open(d/f,'rt')]
def physical(raw):
    need(len(raw)==20480 and not any(raw[14336:]),'wire framing')
    out=[]
    for i in range(0,14336,7):
        v=int.from_bytes(raw[i:i+7],'little')
        r=tuple(((v>>(9*j))&511)-128 for j in range(6))
        need(v>>54==0 and max(r)<=128,'range')
        out.append(r)
    return out
def samples():
    d=fetch('fsky')
    wires=lzma.decompress((d/'wires.xz').read_bytes())
    info=[json.loads(l)for l in (d/'streams.jsonl').read_text().splitlines()]
    qs=records(d,'ledger.jsonl.xz')
    need(len(info)*20480==len(wires),'wire length')
    for i,v in enumerate(info):
        # Only use the coarse occupancy flag for scope. Recheck eligible wires directly.
        if v['compact']['light']>8:continue
        name=v['id']
        wire=wires[20480*i:20480*(i+1)]
        need(sha(wire)==v['raw'],'source')
        rows=physical(wire)
        dim=tuple(len({t[i]for t in rows})for i in range(2))
        need(min(dim)==v['compact']['light']and len(set(t[:2]for t in rows))<=1024,'scope')
        query=[tuple(t['q'])for t in qs if t['id']==name]
        yield name,wire,tuple(query)
def compare_inputs(label):
    k={'Shore':'qsky','Ripple':'rvsky'}[label]
    return {(v['id'],tuple(v['q'])):v[label] for v in records(fetch(k),'calls.jsonl.xz')}
