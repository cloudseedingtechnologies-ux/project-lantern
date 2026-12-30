"""Reserved synthetic inputs for the new weighted method, no answer data."""
from pathlib import Path
import sys,random,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from latent import rows,queries,need
def third():
    specs=json.loads((ROOT/'weighted/challenge.json').read_bytes())
    need(len(specs)==24 and len({x['seed'] for x in specs})==24,'seed list')
    for spec in specs:
        h=spec['rows'];seed=spec['seed']
        items=[(*r,m) for r,m in zip(rows(2,seed,spec['transfer'])[:h],spec['masses'],strict=True)]
        for order in ('original','permuted'):
            if order=='permuted':random.Random(spec['permutation']).shuffle(items)
            head=(order,seed,h)
            yield head,list(items),list(queries(head,spec['query']))
