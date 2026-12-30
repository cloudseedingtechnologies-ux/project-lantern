"""Adapter for two independent challenges. Candidate receives raw packets and declared H only."""
from pathlib import Path
import sys,runpy,hashlib,lzma,json,struct
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian11'))
import pin
sys.path.insert(0,str(R/'horizon_fix'))
import grade
from spectrum import old,need,sha
from assay import dumps
def audit(which,seed):
    here=R/which/'deliver'
    t=runpy.run_path(str(here/'selftest.py'))
    g=runpy.run_path(str(here/'generate.py'))
    if which=='scoped_roll':
        receipt=t['check'](seed)
    else:
        doc,gs=t['audit'](seed)
        t['verify'](doc,gs)
        receipt=dict(seed=seed.hex(),rows=doc)
    return g,receipt
def cases(which,seed,g,doc):
    ids=set();wires=set()
    calls=0;h=hashlib.sha256()
    for uid,family,rows,qs in g['cases'](seed):
        raw=old.pack(rows)
        need(sha(raw)not in wires and uid not in ids,'duplicate')
        if which=='scoped_roll':
            h.update(uid.encode()+b'\0'+family.encode()+b'\0'+hashlib.sha256(raw).digest())
            for q in qs:h.update(struct.pack('bb',*q))
        else:
            x=doc['rows'][len(ids)]
            need((x['wire'],x['queries'],x['name'],x['family'])==(sha(raw),qs,uid,family),'case binding')
        ids.add(uid);wires.add(sha(raw));calls+=len(qs)
        yield uid,which,uid,family,raw,[(a,b,None)for a,b in qs],None
    if which=='scoped_roll':need(h.hexdigest()==doc['input_digest'] and (len(ids),calls)==(32,384),'inputs')
    else:need((len(ids),calls)==(24,260),'inputs')
def main(key,out=None):
    i=['reserve','radial'].index(key)
    which=['scoped_roll','radial_hold'][i]
    seed=bytes.fromhex(pin.check()[i])
    g,doc=audit(which,seed)
    if out is None:print(dumps(doc));return
    grade.grade(cases(which,seed,g,doc),Path(out),strict=True)
if __name__=='__main__':main(*sys.argv[1:])
