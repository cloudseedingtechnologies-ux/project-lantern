"""Read already reverified live and shared receipts and check one sufficient guard."""
from fractions import Fraction as F
from pathlib import Path
import json,sys
def need(b):
    if not b:raise ArithmeticError('guard')
j=F(37973,100000)**2-F(1,32)
k=F(21,5);u=F(9,100)
need(j/(k*k-32*j)<u*u)
d=F(121,2**14)/(3*(1-F(6,5)/k))
ceiling=(u+(1+u)/256+F(1,2**30)+d)/(1-d)
need(ceiling<F(1,10))
need((21**16<<758).bit_length()<=829 and (5**16<<752).bit_length()<=829)
result=dict(joint_J=str(j),pre=str(u),delta=str(d),relative_cap=str(ceiling),unsigned_comparison_bits=829)
for key,path in zip(('live','shared'),sys.argv[1:3],strict=True):
    streams=json.loads(Path(path).read_text())['streams']
    need([s['seed'] for s in streams]==[2412036,2512211,2512212])
    for s in streams:need([p['L'] for p in s['ledgers']]==list(range(-2,3)))
    rows=[p for s in streams for p in s['ledgers']]
    q=dict(K_floor=min(r['minimum_K_micro'] for r in rows),center_floor=min(r['minimum_center_micro'] for r in rows),
           lost_max=str(max(F(r['max_omitted_to_retained_bound']) for r in rows)),count=sum(r['certified'] for r in rows))
    need(q['K_floor']>=4200000 and q['center_floor']>=3000000 and F(q['lost_max'])<=F(1,2**14) and q['count']==430095)
    result[key]=q
print(json.dumps(result,sort_keys=True,indent=2))
