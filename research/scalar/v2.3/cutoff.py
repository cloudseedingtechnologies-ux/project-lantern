"""Unscored design diagnostic. Whole support sweep. S unchanged, no tuning."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sparse2 import *
def material(k,family):
    keys=[0]if k==1 else [j*256//(k-1)-128 for j in range(k)]
    a=[(keys[i%k],128,-128,64,-64) for i in range(1024)]
    if family=='constant':return a+a
    return a+[(h,-w,-x,-y,-z) for h,w,x,y,z in a]
def review():
    rows=[];rom=meter.table()
    for k in range(1,37):
        for family in ['zero','constant']:
            r=material(k,family);raw=wire(r)
            for m in [6,7]:
                t,occ=build(raw,m);s=repack(t,occ)
                need(occ==k and verify(t,s,m,r) and ind.check(r,m,t),'cutoff map')
                for q in [1,-3,11,-16]:
                    ref=referee.reference(r,q)
                    a=evaluate(rom,t,m,q,'P');b=reader(rom,s,m,q)
                    for z in [a,b]:audit(z,ref)
                    need(a['status']==b['status'],'same status')
                    rows.append(dict(keys=k,family=family,m=m,q=q,raw=digest(raw),P=a['credits'],S=b['credits'],
                               P_stage=a['reason'],S_stage=b['reason'],P_minus_S=a['credits']-b['credits'],
                               changed=int(a['words']!=b['words']),yes=int(bool(b['words']))))
    return rows
if __name__=='__main__':save(Path(sys.argv[1]),review())
