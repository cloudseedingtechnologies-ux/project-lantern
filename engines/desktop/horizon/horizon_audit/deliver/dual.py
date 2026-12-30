"""Two precision transitions with true projected ties. Independent of the source of the 77-fold controls."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a

def forced(n):
    rows=[]
    for i in range(512):
        s=-1910+7*(i%n)
        x,y=a.key(s)
        for j in range(4):
            t=(i==0 and j>=2)
            rows.append((x+t,y-15*t,64+(j==3),-65+(j==0),128 if j>=2 else -128,0))
    return rows

def run():
    records=[]
    for n in (239,290,470,511):
        rows=forced(n)
        s=a.compact.make(a.wire(rows))
        a.compactness(rows,s)
        e=a.moment.add(s)
        q=(15,1)
        bins=a.groups(rows,q)
        nearest,bounds,d=a.physical(bins)
        a.check(nearest==(0x3f00,0xbf02,0,0) and len(bins)==n and s.n==n+1,'physical')
        lift=a.reach.ask(s,*q)
        a.account(s,bins,q,'Lift',lift)
        a.trace(bins,lift,bounds,d)
        z=a.repair.ask(e.seal,*q);a.extra(e.seal,q,lift,z)
        a.check(z['words']==nearest and z['decision']=='YES','nearest')
        a.check(z['attempts']==(1 if n==239 else 2),'dual depth')
        a.check(z['proved_contact']==(n==239),'proportional')
        a.check(z['uncertain']==(0 if n==239 else 3),'contact mask')
        a.check(a.repair.ask(e.seal,*q,z['credits'])==z,'exact cap')
        for cap in (z['credits']-1,0):
            denial=a.repair.ask(e.seal,*q,cap)
            a.check(denial['decision']=='HOLD' and not denial['words'] and not denial['stages'] and denial['denied'],'cut')
        records.append(dict(raw=s.raw,sites=s.n,scores=n,nearest=a.brief(nearest),attempts=z['attempts'],
             stages=[x[0]for x in z['stages']],signed_ambiguity=z['uncertain'],credits=z['credits'],
             reserve=z['reserve'],certificate=z['proved_contact'],meter_cuts=2))
    print(json.dumps(records,sort_keys=True,indent=2))
if __name__=='__main__':run()
