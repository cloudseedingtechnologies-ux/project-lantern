"""Standalone high-precision side of the direct parent checker.
Execute on raw bytes using only Python's standard library and ../identity.py.
"""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from identity import rows,exp_bounds,sq,need,sha
def check(raw):
    g=rows(raw)
    l=[0]*5;h=[0]*5
    for k,row in enumerate(g,-128):
        a,b=exp_bounds(k)
        for i,x in enumerate(row):
            l[i]+=min(a*x,b*x);h[i]+=max(a*x,b*x)
    d,e=l[0],h[0]
    lo=[min((u<<526)//d,(u<<526)//e)for u in l[1:]]
    hi=[max(-((-u<<526)//d),-((-u<<526)//e))for u in h[1:]]
    S=1<<400
    need(S//2<lo[0]<=hi[0]<S and all(-S//2<a<=b<S//2 for a,b in zip(lo[1:],hi[1:])),'unit nearest word')
    norms=[sq(a,b)for a,b in zip(lo,hi)]
    low=200*lo[0]*S-100*S*S-99*sum(b for a,b in norms)
    high=200*hi[0]*S-100*S*S-99*sum(a for a,b in norms)
    gap=[low>>440,-((-high)>>440)]
    need(gap[0]>0 or gap[1]<0,'strict signs')
    return dict(raw_sha256=sha(raw),margin_q360=gap,verdict='YES'if gap[0]>0 else'IMPOSSIBLE',
                coordinates_q400=list(map(list,zip(lo,hi))),nearest=[1,0,0,0])
if __name__=='__main__':
    result=[check((HERE/f'input{i}.raw').read_bytes())for i in range(2)]
    need({x['verdict']for x in result}=={'IMPOSSIBLE','YES'},'one of each')
    print(json.dumps(result,sort_keys=True,indent=2))
