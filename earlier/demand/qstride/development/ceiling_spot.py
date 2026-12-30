"""Exercise the independent synthetic near-ceiling cases. Optional sibling audit required."""
from pathlib import Path
import sys
Q=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(Q),str(Q.parent/'demand_ceiling')]
import reader,ceilings,common as C, stride as S
arms=['Tail','First2','First3','Mixed','Uniform6','Common']
pool={n:reader.Program(n)for n in arms}
for name,raw in ceilings.panel():
    if name not in ('above','below'):continue
    packet=S.branch.seal(raw)
    for q in (1,-1):
        old=S.bill.charged(packet,q,'Branch102')
        rates={}
        for method,obj in pool.items():
            ask=obj.bind(raw,packet)
            y=ask(q)
            assert y['words']==old['words']and y['box']==old['box']and y['outcome']==old['outcome']=='YES'
            assert y==ask(q,y['credits'])
            for price in (0,y['credits']-1):
                short=ask(q,price)
                assert short['outcome']=='HOLD'and not short['words']
            rates[method]=y['credits']
        print(name,q,'%04x'%old['words'][0],old['credits'],rates)
