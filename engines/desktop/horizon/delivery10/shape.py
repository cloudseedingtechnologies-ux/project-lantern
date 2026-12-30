"""Post commitment study of certificate coverage independent of request scores."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian11'))
import reader11 as x
sys.path.insert(0,str(R/'delivery10'))
import new_panel as p
from spectrum import old,sha
for key in sys.argv[1:]:
    i=['reserve','radial'].index(key)
    which=['scoped_roll','radial_hold'][i]
    seed=bytes.fromhex(p.pin.check()[i])
    g,doc=p.audit(which,seed)
    for uid,_,_,family,raw,_,_ in p.cases(which,seed,g,doc):
        s=x.ck.make(raw)
        if s is None:continue
        ev,notes=x.witness.prepare(s)
        print(uid,family,s.n,ev.fee,ev.status,','.join('%s/%s'%(z[0],z[3]) for z in notes),[(q[0],*q[5:]) for q in ev.proofs if q[5]],flush=True)
