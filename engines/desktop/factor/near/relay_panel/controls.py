"""Negative and positive pilot checks, isolated in memory and separate from any reader."""
import json,runpy,struct
from pathlib import Path
H=Path(__file__).resolve().parent
v=runpy.run_path(str(H/'verify.py'))
s=list(v['streams'](None))
g=[v['group'](raw) for name,label,raw,qs in s]
rows=v['run']()['rows']
checks=[]
def rejected(label,fn,reason):
    try:fn()
    except ArithmeticError as ex:
        if str(ex)!=reason:raise
        checks.append([label,reason])
    else:raise ValueError(label)
raw=bytearray(s[-1][2])
struct.pack_into('<h',raw,8,129)
rejected('tick outside model',lambda:v['group'](raw),'domain')
q=rows[0]['contact'][0]
row=rows[1]['targets'][q]
rows[1]['targets'][q]=rows[0]['targets'][q]
rejected('wrong side of endpoint paired',lambda:v['audit_rays'](rows),'designated endpoint')
rows[1]['targets'][q]=row
k=next(iter(g[30]))
delta=1 if g[30][k][1]<=0 else -1
g[30][k][1]+=delta
rejected('one-tick common-factor defect',lambda:v['audit_lifts'](rows,g),'rational-function identity')
g[30][k][1]-=delta
q=rows[32]['queries'][0]
z=next(a['targets'][q]for a in rows[32:35]if a['targets'][q]['midpoints']==3)
z['midpoints']-=1
rejected('missing exact tie',lambda:v['audit_neighbors'](rows),'exact ties')
z['midpoints']+=1
v['audit_rays'](rows)
v['audit_lifts'](rows,g)
v['audit_neighbors'](rows)
print(json.dumps(dict(status='PASS',rejected=checks,restored='PASS'),sort_keys=True))
