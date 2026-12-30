"""Eight exact structural roots compete for seven slots. Public rows only."""
import sys,json
from pathlib import Path
from math import comb
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from public import audit,need,p,call,tree_for,bank

def eight():
    h={(0,0):1}
    for a,b in [(1,0),(0,1),(1,1),(1,-1),(2,1),(1,2),(1,-2),(2,-1)]:
        m=Counter(h)
        for (x,y),v in h.items():m[x+a,y+b]-=v
        h={k:v for k,v in m.items() if v}
    rows=[]
    for j in range(1+400//len(h)):
        for (x,y),v in h.items():
            rows.append((x-120+15*(j%8),y-114+16*(j//8),v,0,0,0))
    for j in range(15):
        z=(-1)**j*comb(14,j)
        while z:
            v=max(-128,min(128,z))
            rows.append((28+3*j,110-5*j,v,0,0,0))
            z-=v
    return p.pad(rows,False)

def run():
    q=(2,1)
    table=bank.make()
    rows=eight()
    out={}
    for t in audit.TAGS:
        tree,i=tree_for(t,rows,table)
        z=call(t,tree,table,q)
        audit.verify(t,tree,table,q,z)
        need(i['candidates']==8 and i['stored']==7 and z['redirect'] is None,'eighth direction')
        need(z['reason']=='box' and z['outcome']=='HOLD','unresolved physical control')
        for cap in [0,1,z['trace'][0]['cost'],z['credits']-1,z['credits']]:
            audit.verify(t,tree,table,q,call(t,tree,table,q,cap),cap)
        out[t]=dict(candidates=i['candidates'],stored=i['stored'],active=i['active'],
                    outcome=z['outcome'],reason=z['reason'],negative=z['negative'],
                    attempts=z['attempts'],credits=z['credits'],visits=z['visits'])
    return out
if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
