from pathlib import Path
import sys,json
from collections import Counter
B=Path('prior').resolve();P=Path('../../pass25/work/unpack/parent').resolve()
sys.path[:0]=[str(Path('.').resolve()),str(B/'confirm'),str(B/'scalar'),str(P)]
import reader26 as x, reader25 as v, engine,panel,radii
from ref26 import Ref
rom=engine.meter.table()
c=Counter();M=('legacy','fixed','adaptive','radius','reuse','joint')
for fam,i,m,rows,qs in panel.panel(json.loads((B/'confirm/draw.json').read_bytes())['seed']):
    raw=engine.wire(rows); t=v.seal(engine.build(raw,m)[0],'weighted')
    ref=Ref(rows)
    for q in qs:
        old=v._read(t,rom,q)
        for k in M:
            z=old if k=='legacy' else x.read_checked(t,rom,q,k)
            r=ref.check(q,z)
            if k=='fixed' and z['words']!=old['words']:raise ValueError()
            c[fam,k,'cost']+=z['credits']; c[fam,k,z['reason']]+=1
for f in ('adjacent','duplex','strided','epsilon'):
 print(f,[[k]+[c[f,k,y]for y in ('cost','root','retry','detail','mixed','hold','tiny')]for k in M])

