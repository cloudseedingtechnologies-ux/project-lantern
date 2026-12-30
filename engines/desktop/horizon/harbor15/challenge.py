"""Frozen draw adapter. No labels at reader interfaces."""
import sys,runpy,hashlib,json,lzma
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'harbor15'),str(ROOT/'horizon_fix')]
import lock15,grade
from spectrum import old,need,sha
from assay import dumps
def source():
    seed=bytes.fromhex(lock15.check())
    d=ROOT/'breakwater_blind'/'deliver'
    g=runpy.run_path(str(d/'generate.py'))
    inputs,answer,counts=runpy.run_path(str(d/'selftest.py'))['verify'](seed)
    return g['cases'](seed),dict(panel='breakwater',seed=seed.hex(),input=inputs,answers=answer,stats=counts)
def physical(cases,proof):
    h=hashlib.sha256();wires=set();ids=set();n=0
    for uid,family,raw,qs in cases:
        need(type(raw)is bytes and old.pack(old.unpack(raw))==raw and len(set(qs))==len(qs)==16,'wire')
        need(sha(raw)not in wires and uid not in ids,'duplicates')
        h.update(raw+bytes(k+16 for q in qs for k in q))
        ids.add(uid);wires.add(sha(raw));n+=len(qs)
        yield uid,'breakwater',uid,family,raw,[(a,b,None)for a,b in qs],None
    need(h.hexdigest()==proof['input']and(len(ids),n)==(24,384),'bound')
def main(out=None):
    cases,proof=source();f=physical(cases,proof)
    if out is None:
        for _ in f:pass
        print(dumps(proof));return
    grade.grade(f,Path(out),strict=True)
if __name__=='__main__':main(*sys.argv[1:])
