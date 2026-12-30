"""Post-draw sign correction. Retain the old gate and charge every extra comparison.
Use the signed center and radius already decoded for the original proof.
"""
from pathlib import Path
import sys,json,collections
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'orbit9'))
import switch as sw,reader
from powers import Meter,Stop,need
sp=sw.split
def correct(words,x,radius,cap):
    need(len(x)==len(words)==4 and type(radius)is int and radius>=0,'shape')
    m=Meter(cap);op=m.op
    out=[]
    try:
        for w,t in zip(words,x,strict=True):
            if op('Eq',w,0)and op('Lt',op('Add',t,radius),0):
                w=op('Add',w,32768)
            out.append(w)
    except Stop:return (),m
    return tuple(out),m
def read(state,a,b,cap=24576):
    # The original controlling meter and all original word choices remain in force.
    p=sp._visit.read(state.packet,state.rom,(a,b),cap)
    y=p['outcome'];words=tuple(p['words'])
    base=p['credits']
    m=Meter(cap-base)
    if y=='YES':
        trace,=p['trace']
        words,m=correct(words,trace['centers'],trace['radius'],cap-base)
        if m.denied:y='HOLD'
    need(base+m.credits<=cap,'account')
    return dict(decision=y,words=words,credits=base+m.credits,original=tuple(p['words'])if not m.denied else (),
        extra=m.credits,denied=bool(p['denied']or m.denied),public=p['rom_bytes'],visits=len(p['visits']))
def ask(record,a,b,cap=24576):
    need(type(record)is sw.Record,'record')
    if record.route=='Orbit':return sw.ask(record,a,b,cap)
    need(record.route=='Split','route')
    return read(record.state,a,b,cap)
