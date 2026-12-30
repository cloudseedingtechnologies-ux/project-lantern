"""Source-only signed contact certificate for already supported small-axis Shore/Ripple plans.

Run prepare() only on the trusted matching base constructor output. Use receive()
for supplied packet bytes. Query and verdict data are never inputs to preparation.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stripe_core as c
need=c.need;sha=c.sha
CAP=24576
HEADROOM=512
VERSION='Stripe1.0'
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def prepare(obj,engine='Shore'):
    """Return (trusted plan, setup receipt). This adapter handles small-axis grouped plans only."""
    r,_,policy=c.BANKS[engine]
    need(type(obj)is r.hy.Plan and obj.policy==policy and obj.route==engine,'base plan')
    need(obj.state.light<=8,'small-axis only')
    s,bill=c.make_relation(obj.state,engine)
    z=obj._replace(policy=VERSION+'-'+engine,state=s,
                   setup=obj.setup+bill['fee'],reads=obj.reads+bill['public_reads']+bill['source_reads'])
    return z,bill
def make(raw,H,engine='Shore'):
    return prepare(c.BANKS[engine][0].make(raw,H),engine)[0]
def base(obj):
    need(type(obj)is c.shore.hy.Plan and obj.route in c.BANKS and obj.policy==VERSION+'-'+obj.route,'policy')
    r,_,policy=c.BANKS[obj.route]
    return r,obj._replace(policy=policy)
def receipt(obj):
    base(obj)
    return dict(version=VERSION,policy=obj.policy,length=obj.horizon,route=obj.route,raw=obj.raw,
                packet=sha(obj.state.packet))
def receive(raw,H,packet,pin,engine='Shore'):
    need(type(packet)is bytes and type(pin)is dict,'packet/pin')
    z=make(raw,H,engine)
    need(z.state.packet==packet and canonical(receipt(z))==canonical(pin),'source or packet mismatch')
    return z

def symbol(op,side,tick):
    state,changes=side
    for t,u in changes:
        if op('Lt',tick,t):break
        state=u
    return state

def correction(op,certificate,a,b,f,centers,words,risk):
    """A sign is useful only at a contact independently identified by the live stage."""
    swap,table=certificate
    if swap:a,b=b,a
    if op('NotEq',op('abs',b),1):return words,risk,()
    tick=op('Add',a,15)
    out=list(words);fix=[]
    for j,(odd,e,sides)in table.items():
        if not risk&(1<<j):continue
        target=op('LShift',odd,op('Add',115+f,e))
        if op('Gt',op('abs',op('Sub',centers[j],target)),1):continue
        s=symbol(op,sides[b],tick)
        if op('Eq',s,c.UNKNOWN):continue
        if op('Eq',odd,0):
            z=32768 if op('Lt',s,0)else 0
        else:
            v=op('Add',target,op('Mult',3,s))
            z=c.shore.sc.round_word(op,op('abs',v),v,f,True,False)[1]
        fix.append((j,out[j],z,odd,e,s))
        out[j]=z
        risk&=~(1<<j)
    return tuple(out),risk,tuple(fix)

def ask(obj,a,b,cap=CAP,rapid=False):
    r,old=base(obj)
    t=r.ask(old,a,b,cap,rapid)
    t.update(stripe=(),stripe_fee=0,stripe_deferred=False)
    # Structural no-work exits. Same guard for full and reduced customer caps.
    if not t['uncertain'] or c.data_end(obj.state.packet)==obj.state.used:return t
    if t['credits']==CAP:
        t['stripe_deferred']=True
        return t
    m=r.Meter(cap-t['credits'])
    try:
        if m.op('Gt',t['credits'],CAP-HEADROOM):
            t['stripe_deferred']=True
        else:
            f,_,centers,*_=t['stages'][-1]
            result=correction(m.op,c.decode(obj.state),a,b,f,centers,t['words'],t['uncertain'])
            t['words'],t['uncertain'],t['stripe']=result
    except r.Stop:
        t.update(decision='HOLD',words=(),uncertain=0,denied=m.denied,stages=[],
                 fixes=(),exact=(),stripe=(),margin=None)
    need(m.credits<=HEADROOM,'post price')
    t['stripe_fee']=m.credits
    t['credits']+=m.credits
    t['reserve']=min(CAP,t['reserve']+HEADROOM)
    t['width']=max(t['width'],m.width)
    t['mult']=max(t['mult'],m.mul_width)
    for k,v in m.units.items():t['units'][k]+=v
    need(t['credits']<=min(cap,t['reserve'])and t['width']<=1023 and t['mult']<=511,'query bill')
    return t
def response(obj,a,b,cap=CAP):
    return dict(binding=receipt(obj),query=[a,b],cap=cap,**ask(obj,a,b,cap))
def verify(raw,H,packet,pin,a,b,cap,record,engine='Shore'):
    obj=receive(raw,H,packet,pin,engine)
    v=response(obj,a,b,cap)
    need(canonical(record)==canonical(v),'wrong call or result')
    return v
