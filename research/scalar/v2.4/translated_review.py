"""Retrospective comparison on scored rows, including containment and word tests."""
from pathlib import Path
import sys, json
B=Path(__file__).resolve().parent;sys.path.insert(0,str(B))
from compare import *
import local
def run(path):
    import csv
    with (B/'measured/ledger.csv').open()as f:idx={(x['panel'],x['name'],int(x['q'])):x for x in csv.DictReader(f)if x['method']=='A13'}
    rec=[];rom=meter.table()
    for panel,name,fam,m,rows,qs in inputs(json.loads((B/'draw24.json').read_bytes())['seed']):
        raw=wire(rows);t,_=build(raw,m);tr=local.seal(t,13)
        for q in qs:
            k=panel,name,q
            a=idx.pop(k);need(a['raw']==digest(raw),'raw')
            z=local.read(tr,rom,q,True);check(z,referee.reference(rows,q))
            word=' '.join('%04x'%v for v in z['words'])
            rec.append(dict(panel=panel,name=name,q=q,raw=a['raw'],tree=digest(tr),stage=z['reason'],credits=z['credits'],
                       visits=len(z['visits']),div=z['units']['FloorDiv'],words=word,changed=int(word!=a['words']),
                       upper=z['trace'][-1]['upper'] if word else ''))
    need(not idx,'missing');save(path,rec)
if __name__=='__main__':run(Path(sys.argv[1]))
