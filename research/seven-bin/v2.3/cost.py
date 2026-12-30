"""Post-hoc work accounting. Trial counts and sizes describe exact checks, not processor timings."""
from collections import defaultdict
from pathlib import Path
import sys,json
root=Path(sys.argv[1])
def lines(p):
    with p.open() as f:yield from map(json.loads,f)
cost=defaultdict(lambda:defaultdict(int))
for primary,alt,lbl in zip(lines(root/'route.jsonl'), lines(root/'split/contrast.jsonl'),lines(Path(sys.argv[2])),strict=True):
    k,v,n,p=primary
    if k!=alt[0] or k!=lbl['key'] or v!=alt[1]:raise ArithmeticError('join')
    trial=alt[3] if p['split_preferred'] else p['mixed'][0]
    group='kept' if lbl['gate'] else 'recover' if trial[-1][2] else 'refused'
    for b in [0,16,32,64,96,128,160,192,256,320,512]:
        run=[x for x in trial if x[0]<=b]
        row=cost[group,b]
        row['calls']+=1;row['accepted']+=run[-1][2]
        row['scalar_keys']+=n;row['final_terms']+=run[-1][0]
        row['trials']+=len(run);row['sum_terms_over_trials']+=sum(x[0] for x in run)
        row['max_final']=max(row['max_final'],run[-1][0])
        row['at_full_support']+=int(n==run[-1][0])
keys=list(cost['kept',0])
print('cohort,cap,'+','.join(keys))
for (k,b),r in sorted(cost.items()):print(k,b,*[r[u] for u in keys],sep=',')
