"""One arithmetic attempt for Carry after the packet has passed a full seal check."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from centers672 import need,h
import visit
def read(pkt,rom,q,cap=24576):
    a,b=h.atlas['_query'](q)
    need(type(cap)is int and 0<=cap<=24576 and len(rom)==69649 and len(pkt)==15872,'arguments')
    m=h.M.Meter(cap,rom)
    f=m.fn;exec(visit.KERNEL,f.__dict__)
    trace=[];visits=[];attempts=0;traffic=0;negative=None;op=m.op
    def done(label,reason,words=()):
        return dict(status='YES'if words else'HOLD',outcome=label,reason=reason,words=words,
                visits=visits,rom_bytes=traffic,opens=[],attempts=attempts,trace=trace,
                negative=negative,units=m.t,credits=m.cost,denied=m.denied)
    try:
        m.tick('rom');traffic=2
        start=2*((a+16)*33+b+16)
        p,t=rom[start:start+2]
        need(1<=p<=31 and t<18,'page')
        page,j=divmod((p-1)*18+t,46);visits.append(page+1)
        rec=pkt[512*page:512*(page+1)]
        k=11*j;tag=rec[k+10];v=int.from_bytes(rec[k:k+10],'little')
        codes=tuple((v>>(20*i))&1048575 for i in range(4))
        if op('Gt',tag,15):
            need(16<=tag<=61 and 4<=rec[506]<=64,'marker')
            ident=int.from_bytes(rec[507:509],'little')+tag-16
            w=rec[506]
            F=op('min',496,op('Add',op('Mult',8,w),12))
            per=op('FloorDiv',128,w)
            page=12+ident//per;k=4*w*(ident%per)
            need(page<31 and k+4*w<=512,'pointer')
            visits.append(page+1)
            data=pkt[512*page:512*(page+1)]
            X=[]
            for i,low in enumerate(codes):
                high=int.from_bytes(data[k+i*w:k+(i+1)*w],'little',signed=True)
                X.append(op('Add',op('LShift',high,20),low))
            radius=2;mask=0;name='carry'
        else:
            X,radius=f.compact(codes);F=4;mask=tag;name='header'
        attempts=1
        words,ok,terms=f.positive(X,F,radius,mask)
        trace.append(dict(action=name,centers=tuple(X),fraction=F,radius=radius,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return done('YES',name,words)
        need(mask!=15,'zero')
        rejected=f.negative(terms,F,radius)
        negative=dict(rule='tiny_or_distance',impossible=rejected,cost=m.cost)
        trace[-1]['negative']=negative
        if rejected:return done('IMPOSSIBLE',name)
        return done('HOLD','uncertain')
    except h.M.Halt:return done('HOLD','budget')
