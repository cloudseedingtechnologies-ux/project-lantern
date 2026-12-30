"""Read cases from the sealed comparison ledgers and reproduce all three packets."""
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from demo import READERS,observe,digest,emit,need
base=here/'samples'
rows=[]
for case in json.loads((base/'truth.json').read_bytes()):
    name=case['name'];q=case['q']
    raw=(base/(name+'.bin')).read_bytes()
    need(digest(raw)==case['raw'],'input')
    out={}
    for m,reader in READERS.items():
        r=reader(raw)
        a=observe(r,q)
        ref=case['readers'][m]
        need(ref['packet']==digest(r.packet),'packet')
        need((ref['status'],ref['words'])==(a['status'],a['words']),'output')
        out[m]=a['words']
    need(a['status']==('YES' if case['feasible']=='POSSIBLE' else 'IMPOSSIBLE'),'verdict')
    need((a['words']==case['nearest'])if a['status']=='YES'else not a['words'],'signed word')
    rows.append(dict(name=name,q=q,status=a['status'],words=out))
emit(rows)
