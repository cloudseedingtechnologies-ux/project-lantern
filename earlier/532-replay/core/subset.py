from pathlib import Path
import sys,json,csv
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'core'))
from many import generate,active,need
from focus import focus
groups=defaultdict(Counter)
with (base/'results'/'many.csv').open() as f:
    for row in csv.DictReader(f):
        case=[active(int(row['A']))]+generate(int(row['n']),row['kind'],int(row['seed']))
        flags={str(j):focus(case,j) for j in (0,2,3,6)}
        need(flags['0']==bool(int(row['old'])),'base')
        need(list(flags.values())==sorted(flags.values()),'monotonicity')
        need(row['safe']=='1' or not any(flags.values()),'false pass')
        for key in [row['group'],row['group']+'_'+row['n']]:groups[key].update(dict(n=1,**flags))
print(json.dumps(groups,indent=2,sort_keys=True))
