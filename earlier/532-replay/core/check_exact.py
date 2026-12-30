from pathlib import Path
import json,sys,csv
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'core'))
from exact import exact
from many import active,generate,need
from stress import generate as balanced
from structure import simplex
def run():
    stats=Counter()
    for row in json.loads((root/'results'/'stress.json').read_text())['rows']:
        n=row['n'];h=row['H']
        p=[(1,1,(0,)*64,h)]+[(0,1,v,0) for v in balanced(n,row['seed'])]
        answer=exact(p)
        need(answer['peak']==4*(row['maxnorm2']-h*h),'stress exact')
        ok=answer['verdict']=='PASS'
        stats.update(dict(stress=1,stress_pass=ok,stress_hold=not ok,
                     extra=ok and row['uppers']['4']>0))
    with (root/'results'/'many.csv').open() as f:
        for row in csv.DictReader(f):
            n=int(row['n'])
            p=[active(int(row['A']))]+generate(n,row['kind'],int(row['seed']))
            answer=exact(p)
            need((answer['verdict']=='PASS')==bool(int(row['safe'])),'gray exact')
            stats['many']+=1
            stats['sign_holds']+=('peak' not in answer)
    exact16=exact(simplex(16))
    need(exact16['peak']==0 and exact(simplex(16,-1))['peak']>0,'simplex')
    need(exact(simplex(64))==dict(verdict='HOLD',reason='cap'),'cap failure')
    # A fixed row and an empty set of uncertain masses must work too.
    need(exact([(1,1,(3,4),5)])['peak']==0,'fixed')
    return dict(verified=dict(stats),simplex16=exact16,cap64='HOLD')
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
