"""Development only on the previously frozen direction panel."""
from pathlib import Path
import sys,runpy,hashlib
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import store,visit
C=runpy.run_path(str(ROOT/'direction/campaign.py'))
V=runpy.run_path(str(ROOT/'halo_review/verify.py'))
def run():
    buf=store.make()
    print('ROM',hashlib.sha256(buf).hexdigest(),flush=True)
    for _,name,family,rows,queries,targets in C['inputs']('fresh'):
        z,setup=store.b.build(rows,store.b.make())
        out,m=store.extend(rows,buf,z)
        h,m0=store.extend(rows,buf,z,'Direct')
        store.need(h==out,'setup mismatch')
        boxes=V['layout'](rows,z,out,buf)
        hist=Counter()
        for q in targets:
            w=visit.read(out,buf,q)
            ref=C['s'].oracle.reference(rows,q)
            C['clean']('halo',ref,w)
            V['verify_truth'](ref,boxes[q])
            hist[w['outcome']]+=1
            if q==targets[0] and name==next(iter(('d00_arc',))):print(w,flush=True)
        print(name,m['tails'],m['bits'],setup['credits'],m['extra_estimate'],m0['extra_estimate'],dict(sorted(hist.items())),flush=True)
if __name__=='__main__':run()
