"""Small deterministic development checks for this synthetic generator."""
from pathlib import Path
from runpy import run_path
from collections import Counter
from hashlib import sha256
import json

def checks():
    root=Path(__file__).resolve().parent
    mod=run_path(str(root/'generate.py'))
    proof=run_path(str(root/'verify.py'))
    need=proof['need']
    seed=bytes(range(32))
    doc=proof['audit'](seed)
    dig=sha256(json.dumps(doc,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    counts=Counter()
    marks=Counter()
    ranges=[]
    for t in doc['records']:
        ranges.append(t['sites'])
        for v in t['signature']:
            counts[v]+=1
        for v in t['annotated']:
            marks[v['verdict']]+=1
        if t['family']=='radial':
            s=[v['residual_sign']for v in t['annotated']]
            need(s[0]==-s[2]and s[1]==s[3],'scale reversal')
    need(marks==dict(POSSIBLE=92,IMPOSSIBLE=4),'partition')
    need(doc['below_2m481']==22 and doc['marked']==96,'contact sizes')
    rejected=0
    for bad in (None,[],bytes(31),bytes(33),bytearray(seed)):
        try:next(mod['cases'](bad))
        except ValueError:rejected+=1
    need(rejected==5,'bad seeds')
    t=next(item for item in mod['draw'](seed)if item[1]=='linear' and item[-1]['mode']=='mid')
    _,_,rows,_,desc=t
    row=list(rows[0])
    ix=2+desc['order'].index(0)
    row[ix]+=1 if row[ix]<128 else -1
    try:proof['project']([tuple(row)]+rows[1:],desc)
    except ValueError:rejected+=1
    need(rejected==6,'changed physical input')
    return dict(development_audit=dig,marked=marks,profile_signatures=counts,
                wires=doc['wires'],addresses=doc['addresses'],malformed_rejected=rejected,
                unique_normalized_projections=doc['projection_classes'],sites=[min(ranges),max(ranges)])

if __name__=='__main__':print(json.dumps(checks(),indent=2,sort_keys=True))
