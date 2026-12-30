"""Development fixture. Keep errors as well as all correct outcomes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import receiver as f
buf=f.c.make()
print(f.audit_precision(buf))
g,seed=f.s.matrix('blind')
for name,fam,physical,qs in g.generate(seed):
    r=f.reader.pack(physical)
    v,info=f.build('Early',r)
    print(name,info['route'],info['terms'],info['depth'],end=' ')
    for q in qs:
        z=f.read('Early',v,buf,q)
        ref=f.s.oracle.reference(physical,q)
        print(f.s.judge(z,ref)['verdict'][0],z['credits'],end=' ')
    print()
    if fam=='below_floor':break
