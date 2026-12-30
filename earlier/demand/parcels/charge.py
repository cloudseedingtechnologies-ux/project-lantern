"""Charge the Four layout with Demand's meter. A lower budget withholds all words."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import parcel,bill,branch
from bill import gate
def charged(packet,q,cap=24576):
    """Caller must first bind packet to raw rows, as in parcel.Four."""
    if type(cap)is not int or not 0<=cap<=24576 or type(q)is not int or not 1<=abs(q)<=16:raise ValueError('domain')
    if type(packet)is not bytes or len(packet)!=15872:raise ValueError('shape')
    m=gate.Meter(cap)
    d=bill.bind(m)
    stage='begin'
    route='budget'
    dec='HOLD'
    tries=pre=core=0
    w=()
    pages=1
    box=None
    try:
        x,F,mask,stage,pages=parcel.evaluate(packet,q,m.op,d)
        box=(x,F,mask);pre=m.credits
        route='factor'if F==498 else'ordinary'
        tries=1
        f=gate._factor if F==498 else gate._ordinary
        dec,w=f(x,mask,m.op)
        if dec=='MORE':
            tries=2
            dec,w,route=gate._fallback(x,F,mask,m.op)
        core=m.credits-pre
        if dec=='YES':
            out=[]
            for a,b in zip(w,x,strict=True):
                if m.op('Eq',a,0)and m.op('Lt',b,0):a=m.op('Add',a,32768)
                out.append(a)
            w=tuple(out)
    except gate.Stop:
        if stage=='begin' and m.credits:pages=(packet[0]&7)if(packet[1]&15)!=15 else 1
        dec='HOLD';w=();route='budget'
    parcel.need(m.credits==sum(m.units[k]*p for k,p in gate.PRICE.items()),'meter')
    return dict(outcome=dec,words=w,credits=m.credits,denied=m.denied,box=box,route=route,stage=stage,
                pages=pages,attempts=tries,rom_bytes=83*m.units['rom'],pre=pre,core=core,peak_result=m.width,peak_multiplier=m.mul_width)
def extra(packet):
    data,plans,pos=parcel.parse(packet,parcel.primitive)
    j=len(data);c=sum(map(len,plans))
    # For construction count lengths, active tests, widths for occupied entries,
    # both passes over target lists, their counts, and both top-bit probes.
    setup_bound=2*257+j+3*c+2
    pre=0 if packet[1]&15==15 else 257+j+2+sum(t!=128 for group in plans for t,l,r in group)
    return setup_bound,pre
