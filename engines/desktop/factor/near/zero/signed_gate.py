"""Metered signed output, with the attempted numerical gate fully charged."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;N=H.parent
sys.path[:0]=[str(H),str(N/'midpoint'),str(N/'factor')]
from grade_side import side,factor,grades,relay
import zero102 as zero
def read(tree,q,cap=24576):
    u=factor.read(tree,b'',q,cap)
    if u['outcome']!='YES':
        return u
    m=factor.meter.Meter(cap,b'')
    m.t=u['units'].copy()
    m.cost=u['credits']
    x=u['trace'][0]['centers']
    out=[]
    try:
        for word,h in zip(u['words'],x,strict=True):
            if m.op('Eq',word,0) and m.op('Lt',h,0):
                word=m.op('Add',word,32768)
            out.append(word)
        u.update(words=tuple(out),signed_cost=m.cost-u['credits'])
    except factor.meter.Halt:
        u.update(outcome='HOLD',status='HOLD',words=(),reason='budget',denied=m.denied)
    u.update(units=m.t,credits=m.cost)
    return u
