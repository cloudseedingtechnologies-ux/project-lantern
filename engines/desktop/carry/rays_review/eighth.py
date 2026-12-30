"""Eight exact structural roots compete for seven slots. Public rows only."""
import sys,json
from pathlib import Path
from math import comb
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from public import audit,need,p,call,tree_for,bank

def eight(order=14,multiplier=1):
    h={(0,0):1}
    for a,b in [(1,0),(0,1),(1,1),(1,-1),(2,1),(1,2),(1,-2),(2,-1)]:
        m=Counter(h)
        for (x,y),v in h.items():m[x+a,y+b]-=v
        h={k:v for k,v in m.items() if v}
    rows=[]
    for j in range(1+400//len(h)):
        for (x,y),v in h.items():
            rows.append((x-120+15*(j%8),y-114+16*(j//8),v,0,0,0))
    for j in range(order+1):
        z=multiplier*(-1)**j*comb(order,j)
        while z:
            v=max(-128,min(128,z))
            rows.append((28+3*j,110-5*j,v,0,0,0))
            z-=v
    return p.pad(rows,False)


def classify(rows,order,m):
    # In units of the smallest positive BF16. The entire order-eight
    # background vanishes under (2,1), as verified with grouped integers.
    from fractions import Fraction as F
    count=Counter()
    sums=Counter()
    for x,y,a,b,c,d in rows:
        need((b,c,d)==(0,0,0),'one channel')
        count[2*x+y]+=1
        sums[2*x+y]+=a
    need(sums==Counter({166+j:m*comb(order,j)*(-1)**j for j in range(order+1)}),'projection')
    def up(x):
        need(abs(x)<1,'Taylor range')
        return 1+x+x*x/(2*(1-abs(x)/3))
    low=sum(n*(1+F(t,512))for t,n in count.items())
    high=sum(n*up(F(t,512))for t,n in count.items())
    u=F(166,512)
    lo=(1<<126)*m*(1+u+u*u/2)/(high*512**order)
    hi=(1<<126)*m*up(u)/(low*511**order)
    if order==13:
        need(9*hi<20<11*lo,'feasible witness')
        verdict='YES'
        word=32770
    else:
        need(0<lo<=hi<F(1,2),'tiny witness')
        verdict='IMPOSSIBLE'
        word=None
    return dict(truth=verdict,word=word,lower=str(lo),upper=str(hi),
                lower_millionths=(lo*10**6)//1,upper_millionths=-((-hi*10**6)//1))

def run():
    q=(2,1)
    table=bank.make()
    out={}
    for order,m in ((14,1),(13,6)):
        rows=eight(order,m)
        truth=classify(rows,order,m)
        current=out[truth['truth']]=dict(truth=truth,order=order,multiplier=m,readers={})
        for t in audit.TAGS:
            tree,i=tree_for(t,rows,table)
            z=call(t,tree,table,q)
            audit.verify(t,tree,table,q,z)
            need(i['candidates']==8 and i['stored']==7 and z['redirect'] is None,'eighth direction')
            need(z['reason']=='box' and z['outcome']=='HOLD','unresolved physical control')
            for cap in [0,1,z['trace'][0]['cost'],z['credits']-1,z['credits']]:
                audit.verify(t,tree,table,q,call(t,tree,table,q,cap),cap)
            current['readers'][t]=dict(candidates=i['candidates'],stored=i['stored'],active=i['active'],
                        outcome=z['outcome'],reason=z['reason'],negative=z['negative'],
                        attempts=z['attempts'],credits=z['credits'],visits=z['visits'])
    return out
if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
