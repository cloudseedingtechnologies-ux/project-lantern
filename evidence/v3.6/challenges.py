"""Known old offers or one deterministic fresh sequence, no selection on targets."""
import json,hashlib,csv
from pathlib import Path
from functools import lru_cache
R=Path(__file__).resolve().parent
OLD=('dev','new1','new2','new3')
NEW=('A','B')
def source(p):
    if p in OLD:return R/'previous'/('parent/paired'if p=='dev'else 'fresh/'+p)
    return R/'fresh'/('new'+str(1+NEW.index(p)))
def original(p,profile):
    name='targets'if p=='dev'else p
    rows=csv.DictReader((R/'previous'/'targets'/(name+'.csv')).read_text().splitlines())
    return [(int(a['t']),int(a['addr']))for a in rows if a['trace']==profile]
@lru_cache(maxsize=2)
def order(p):
    d=json.loads((R/'fresh/draw.json').read_bytes())
    seed=bytes.fromhex(d['seeds'][NEW.index(p)])
    ret=[]
    for cycle in range(81):
        dom=b'EE36-permutation\0'+seed+bytes([cycle])
        ret.extend(sorted(range(3072),key=lambda x:hashlib.sha256(dom+x.to_bytes(2,'big')).digest()))
    return ret
def trace(p,profile):
    if p in OLD:return original(p,profile)
    n=dict(test12=12,test16=16,main80=80,spill81=81,safe81=81)[profile]*3072
    return [(2*i+(i//384 if profile=='safe81' else 0),x)for i,x in enumerate(order(p)[:n])]
def jobs():
    for p in OLD:
        for t in ('regular','fast','flood','hot'):
            for b in ('batch64','stream384'):yield p,t,b,1,2
    for p in NEW:
        for t in ('test12','test16','main80','spill81','safe81'):
            yield p,t,'stream384',1,2
            if t in ('test12','test16'):yield p,t,'batch64',1,2
        yield p,'test16','stream384',5,2
        yield p,'test12','stream384',1,3
