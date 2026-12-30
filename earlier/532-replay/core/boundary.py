"""Regression for input validation plus exact q* scale on the larger grid."""
import sys,json,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'core'))
from gram import split
from many import need,active,generate
from focus import focus
unsafe=[(1,1,(1,),0)]
for scale in (0,-1,False,0.5):
    for run in (lambda:split(unsafe,scale),lambda:focus(unsafe,2,scale)):
        try:run()
        except ValueError:continue
        raise ValueError('invalid scale not rejected')
need(not split(unsafe,1),'unit scale')
checked=0
with (root/'results'/'many.csv').open() as f:
    for row in csv.DictReader(f):
        p=[active(int(row['A']))]+generate(int(row['n']),row['kind'],int(row['seed']))
        need(split(p,3<<40)==bool(int(row['old'])),'exact grid q')
        checked+=1
print(json.dumps(dict(invalid_scales_rejected=8,exact_old_checked=checked),indent=2))
