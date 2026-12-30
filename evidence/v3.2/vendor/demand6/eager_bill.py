"""Numerical read of a validated signed packet, with paid signed-zero postprocess."""
from charge_gate import Meter,Stop,_factor,_ordinary,_fallback
def measure(packet,q,cap=24576):
    if len(packet)!=15872 or type(q)is not int or not 1<=abs(q)<=16 or type(cap)is not int or not 0<=cap<=24576:
        raise ValueError('domain')
    p=(abs(q)-1)*512
    row=packet[p:p+512]
    i=256*(q>0)
    mask,marked=row[i:i+2]
    x=tuple(int.from_bytes(row[j:j+63],'little',signed=True) for j in range(i+2,i+254,63))
    m=Meter(cap)
    n=1
    F=498 if marked else 102
    route='factor' if marked else 'ordinary'
    w=()
    core=0
    try:
        v,w=(_factor if marked else _ordinary)(x,mask,m.op)
        if v=='MORE':
            n=2
            v,w,route=_fallback(x,F,mask,m.op)
        core=m.credits
        if v=='YES':
            z=[]
            for a,b in zip(w,x,strict=True):
                if m.op('Eq',a,0) and m.op('Lt',b,0):a=m.op('Add',a,32768)
                z.append(a)
            w=tuple(z)
    except Stop:
        route='budget'
        w=()
        v='HOLD'
    return dict(outcome=v,words=w,credits=m.credits,units=dict(m.units),denied=m.denied,box=(x,F,mask),
                route=route,stage='sealed',pages=1,attempts=n,rom_bytes=0,pre=0,core=core,
                peak_result=m.width,peak_multiplier=m.mul_width)
