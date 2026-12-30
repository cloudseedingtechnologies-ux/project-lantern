"""Horizon 1.2. One receipt, one branch, one batch size known before queries."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'meridian12'))
import arc
from arc import hy,ck,need,sha
sys.path.insert(0,str(ROOT/'dense_accuracy/deliver'))
import wide,facet_read,facet,facet_horner

def make(raw,H):
    early,fee,reads=hy.prefix(raw,H)
    probe=fee
    if not early:
        items,light,bill=ck.screening(raw)
        fee+=bill;reads+=ck.RAW
        if ck.eligible(len(items),light,H):
            s=ck.finish(raw,items,light,bill)
            ev,_=arc.witness.prepare(s)
            reads+=512*((s.used+511)//512)+ev.public_reads
            return hy.Plan('Horizon12',H,'Arc12',s.raw,ev.seal,fee+s.extra+ev.fee,reads,False,probe)
        del items
    t=facet_horner.prepare(raw)
    need(t.mode=='Horner' and t.raw==sha(raw),'dense source')
    return hy.Plan('Horizon12',H,'Horner',t.raw,t,fee+t.setup,reads+t.reads,early,probe)
def receipt(r):
    need(type(r)is hy.Plan and r.policy=='Horizon12','seal')
    return dict(version='Horizon1.2.0',policy=r.policy,length=r.horizon,route=r.route,
        raw=r.raw,packet=sha(r.state.packet))
def receive(raw,H,packet,pin):
    need(type(packet)is bytes and type(pin)is dict and type(pin.get('length'))is int,'pin')
    obj=make(raw,H)
    need(receipt(obj)==pin and packet==obj.state.packet,'different packet or source')
    return obj
def ask(r,a,b,cap=ck.CAP):
    need(type(r)is hy.Plan and r.policy=='Horizon12' and type(cap)is int and 0<=cap<=ck.CAP and
        type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'call')
    if r.route=='Arc12':return arc.compact_call(r.state,a,b,cap)
    need(r.route=='Horner' and r.state.mode=='Horner','dense policy')
    return facet_read.ask(r.state,a,b,cap)
def response(r,a,b,cap=ck.CAP):
    return dict(binding=receipt(r),query=[a,b],cap=cap,**ask(r,a,b,cap))
def verify(raw,H,packet,pin,a,b,cap,record):
    # The caller supplies a trusted source and request independently of the record.
    r=receive(raw,H,packet,pin)
    expected=response(r,a,b,cap)
    import json
    def canonical(x):
        return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
    need(canonical(expected)==canonical(record),'replay mismatch')
    return expected
