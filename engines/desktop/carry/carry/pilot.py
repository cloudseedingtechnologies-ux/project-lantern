"""Single-address diagnostics on known difficult examples only."""
import sys,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import centers672 as seal,reader_v1,bill
import panel as p
import witness
from centers672 import need
def test(rows,name,qs):
    r=seal.make();z,x=p.b.build(rows,p.b.make())
    pk,m=seal.extend(rows,r,z)
    boxes=bill.R['layout'](rows,z,pk,r)
    for q in qs:
        tx=p.s.oracle.reference(rows,q)
        bill.R['verify_truth'](tx,boxes[q])
        v=reader_v1.read(pk,r,q)
        bill.verify(boxes[q],q,pk,v)
        p.C['clean']('Carry',tx,v)
        print(name,q,tx.feasibility,v['outcome'],v['credits'],m['tails'],m['bits'],m['route'],m['extra_estimate'],flush=True)
if __name__=='__main__':
    for pane,n,t,rows,qs,target in p.inputs('blind'):
        if t in ('zenith','prism','sieve'):test(rows,n,target[:2])
    for n,rows,x in witness.examples():test(rows,n,((x,0),(-x,0)))
