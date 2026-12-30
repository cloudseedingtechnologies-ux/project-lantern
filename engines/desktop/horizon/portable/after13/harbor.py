"""Harbor. Post-Valley repair, separate from frozen 1.3.1.
Prepare from raw bytes and the announced batch length. Choose exactly one bank.
"""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'after13'),str(ROOT/'stripe_study/deliver')]
import crest,stripe
import anchor as tidesign
import slope as slant
from crest import ck,hy,arc,S,shore,ripple,need,sha
VERSION='Harbor-post-1'
ENGINES={'Shore':(shore,'Horizon131'),'Ripple':(ripple,'Ripple131')}
CAP=24576
def build(raw,H,engine='Shore',eager=False):
    need(engine in ENGINES and type(eager)is bool,'policy')
    early,fee,reads=hy.prefix(raw,H)
    policy=VERSION+('-Full-' if eager else '-Pruned-')+engine
    probe=fee
    if not early:
        items,light,bill=ck.screening(raw)
        fee+=bill;reads+=ck.RAW
        if ck.eligible(len(items),light,H):
            s=ck.finish(raw,items,light,bill);del items
            ev,notes=S.prepare(s)
            reads+=512*((s.used+511)//512)+ev.public_reads
            fees=s.extra
            t,ray=tidesign.extra(s,ev,notes)
            reads+=ray['reads'];cost=ray['total']
            # Structural route choice retained with the packet's descriptor.
            # The charged dispatch uses exact grouped support and active lanes.
            meter=crest.Meter(100)
            op=meter.op
            rel=None;afford=None
            if op('NotEq',s.fixed,15):
                if not eager:
                    k=1
                    for val in s.counts:
                        if op('NotEq',val,0):k=op('Add',k,1)
                    # Upper bound for the high-only plan at the worst possible P <= J.
                    if engine=='Shore':
                        slope=op('Add',op('Mult',6,k),4)
                        ub=op('Add',op('Add',op('Mult',slope,s.n),2900),op('Mult',578,k))
                        afford=op('LtE',ub,CAP)
                    else:
                        slope=op('Add',op('Mult',6,k),6)
                        blocks=op('Mult',65,op('Add',op('Mult',34,k),1))
                        ub=op('Add',op('Add',op('Mult',slope,s.n),1900),blocks)
                        afford=op('LtE',s.n,800)and op('LtE',ub,CAP)
                if eager or not afford:
                    t,rel=slant.make_relation(t,engine,op('Sub',crest.LIMIT,cost))
                    reads+=rel['source_reads']+rel['public_reads']
                    cost+=rel['fee']
            need(cost<=crest.LIMIT and t.used<=7680,'supplement')
            fee+=fees+cost+meter.credits
            r=hy.Plan(policy,H,engine,s.raw,t,fee,reads,False,probe)
            return r,dict(crest=ray,stripe=rel,supplement=cost,setup=fee,reads=reads,
                          high_sufficient=afford,dispatch=meter.credits,packet=t.digest,used=t.used,
                          prior=ev.seal.digest,first=ev.fee,relation=t.used-s.used)
        del items
    t=shore.base.facet_horner.prepare(raw)
    return hy.Plan(policy,H,'Horner',t.raw,t,fee+t.setup,reads+t.reads,early,probe),None
def make(raw,H,engine='Shore',eager=False):
    return build(raw,H,engine,eager)[0]
def unpack(r):
    need(type(r)is hy.Plan and type(r.policy)is str,'policy')
    v,label,engine=r.policy.rsplit('-',2)
    need(v==VERSION and label in ('Full','Pruned')and engine in ENGINES and r.route in (engine,'Horner'),'route')
    return engine,label=='Full'
def receipt(r):
    unpack(r)
    return dict(version=VERSION,policy=r.policy,length=r.horizon,route=r.route,raw=r.raw,packet=sha(r.state.packet))
def receive(raw,H,packet,pin,engine='Shore',eager=False):
    need(type(packet)is bytes and type(pin)is dict,'data')
    r=make(raw,H,engine,eager)
    need(packet==r.state.packet and stripe.canonical(pin)==stripe.canonical(receipt(r)),'binding')
    return r
def ask(r,a,b,cap=CAP):
    engine,eager=unpack(r)
    if r.route==engine and stripe.c.data_end(r.state.packet)<r.state.used:
        return slant.ask(r._replace(policy=stripe.VERSION+'-'+engine),a,b,cap)
    lib,policy=ENGINES[engine]
    return lib.ask(r._replace(policy=policy),a,b,cap)
def response(r,a,b,cap=CAP):
    return dict(binding=receipt(r),query=[a,b],cap=cap,**ask(r,a,b,cap))
def verify(raw,H,packet,pin,a,b,cap,record,engine='Shore',eager=False):
    r=receive(raw,H,packet,pin,engine,eager)
    ans=response(r,a,b,cap)
    need(stripe.canonical(ans)==stripe.canonical(record),'unbound call')
    return ans
