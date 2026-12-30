"""Exploratory Ripple 1.3.1. One screen and one server path per declared stream."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import wave64 as beam,fast
from wave64 import base,Meter,Stop,F,need,hy,ck,reach,sc,sha
import arc
CAP=ck.CAP
def choose(op,n,p,count,bins):
    # Once the total number of projections is large and the high path
    # cannot fit, omit all block counting.
    probe=op('LtE',p,800)
    if probe:
        slots=[0]*65
        distinct=0
        for s,_ in bins:
            h=op('RShift',s,6)+32
            if op('Eq',slots[h],0):
                slots[h]=1
                distinct=op('Add',distinct,1)
        a=op('Mult',7,n)
        b=op('Mult',op('Sub',op('Mult',6,count),1),p)
        c=op('Add',1900,op('Mult',op('Add',op('Mult',34,count),1),distinct))
        high=op('Add',op('Add',a,b),c)
        if op('LtE',high,CAP):
            common=op('Add',900,op('Mult',op('Add',4,op('Mult',3,count)),p))
            two=op('Add',high,common)
            if op('LtE',two,CAP):
                both=op('Add',two,op('Mult',20,p))
                if op('LtE',both,CAP):return (105,F),True,both
                return (105,F),False,two
            return (F,),False,high
    return (348,),False,7*n+12*p+4700+(2*p+65 if probe else 0)

def snap(op,z):
    return op('LShift',op('RShift',op('Add',z,sc.TINY[348]),348),348)
def midweight(bank,i):
    if i not in bank.entries:
        z=bank.block(i,63*i,63)
        bank.entries[i]=int.from_bytes(z[1:],'little')
    return bank.entries[i]
def medium(op,bins,bank,active,fixed):
    hit=[True,False,False,False,False]
    bank.start(348)
    parts={}
    for s,row in bins:
        j=op('RShift',s,6)
        w=midweight(bank,op('BitAnd',s,63)+65)
        if j not in parts:parts[j]=[0]*5
        v=parts[j]
        for k in active:
            n=row[k]
            if not hit[k]:
                if op('Eq',n,0):continue
                hit[k]=True
            v[k]=op('Add',v[k],op('Mult',n,w))
    t=[0]*5
    for j,row in parts.items():
        u=midweight(bank,j+32)
        for k in active:t[k]=op('Add',t[k],op('RShift',op('Mult',row[k],u),488))
    if not any(hit[1:]):return (348,tuple(t),(0,)*4,tuple(hit[1:]),'YES',(0,)*4,'zero',0),len(parts)
    a=sc.centers(op,t,348)
    vals=tuple(snap(op,v) if fixed&(1<<j) else v for j,v in enumerate(a))
    guard=[u and not fixed&(1<<j)for j,u in enumerate(hit[1:])]
    y,w,status,risk=sc.decide(op,vals,348,guard,True)
    return (348,tuple(t),vals,tuple(hit[1:]),y,w,status,int(risk)),len(parts)
def stage(op,bins,policy,bank,f,fixed,fastmode):
    t,hit=(fast.sums if fastmode else sc.sums)(op,bins,bank,f,policy)
    if not any(hit):
        return (f,tuple(t),(0,)*4,tuple(hit),'YES',(0,)*4,'zero',0)
    vals=sc.centers(op,t,f)
    guard=[k and not fixed&(1<<j)for j,k in enumerate(hit)]
    y,w,why,risk=sc.decide(op,vals,f,guard,True)
    return f,tuple(t),vals,tuple(hit),y,w,why,int(risk)
def core(s,a,b,cap,accelerated):
    m=Meter(cap)
    op=m.op
    if (s.packet[7]>>3)or s.fixed==15:
        try:t=arc.direct(m,s,a,b)
        except Stop:return arc.short(m,())
        need(m.credits<=320,'constant')
        if t is not None:return arc.short(m,t)
    need(m.credits<=101,'prefix')
    old=reach.spec.Reader(reach.spec.public(),m)
    extra=beam.Factors(beam.public(),m)
    x=dict(prefix=m.credits,direct=False,zero_prefix=False,stages=[],attempts=0,plan=(),bins=0,
           classes=[],proved_contact=False,can_prove=False,blocks=0,margin=None,gate=0,
           extra=0,fixes=(),deferred=False,reserve=CAP)
    try:
        active=[0]+[i+1 for i,t in enumerate(s.counts)if op('NotEq',t,0)]
        need(len(active)>=2,'zero shortcut')
        bins=(fast.project if accelerated else sc.project)(op,s.packet,s.n,a,b,old)
        p=len(bins)
        x['bins']=p
        levels,cross,upper=choose(op,s.n,p,len(active),bins)
        need(upper<=CAP,'reserve')
        x.update(plan=levels,can_prove=cross,reserve=upper)
        policy=sc.classes(op,s.counts,p,True)
        x['classes']=policy
        for f in levels:
            if f==F:
                t,hit,blocks=beam.grouped(op,bins,extra,active)
                q=m.credits
                centers,y,w,why,risk,G=beam.decide(op,t,hit,s.fixed)
                x.update(blocks=blocks,margin=G,gate=m.credits-q)
                need(x['gate']<=800,'gate')
                rec=(f,t,centers,hit,y,w,why,risk)
            elif f==348:
                rec,blocks=medium(op,bins,old,active,s.fixed)
                x['blocks']=blocks
                _,_,centers,_,y,w,_,risk=rec
            else:
                rec=stage(op,bins,policy,old,f,s.fixed,accelerated)
                _,_,centers,_,y,w,_,risk=rec
            x['stages'].append(rec);x['attempts']+=1
            if f==levels[-1]:break
            if y!='HOLD':
                if not risk:break
                if cross and all(sc.constant(op,bins,j)for j in range(4)if risk&(1<<j)):
                    x['proved_contact']=True
                    risk=0
                    break
        need(m.credits<=upper,'schedule')
        if risk and s.packet[7]>>3:
            q=m.credits
            if op('Gt',q,23976):x['deferred']=True
            else:
                w,risk,x['fixes']=arc.refine(op,s.packet,a,b,f,centers,w,risk)
            x['extra']=m.credits-q
            need(x['extra']<=600,'repair')
            x['reserve']=min(CAP,upper+600)
        # Exact proportionality at a still-doubtful midpoint gives an exact tie.
        # A proportional constant is a multiple of 2^-18 in value units.
        # Never derive the result by rounding the approximated folded product twice.
        exact=[]
        if risk and f in (F,348):
            limit=op('Sub',24456,op('Mult',5,p))
            for j,c in enumerate(centers):
                if not (risk&(1<<j)):continue
                if op('Gt',m.credits,limit):break
                if sc.constant(op,bins,j):
                    if f==348:c=snap(op,c)
                    z=sc.round_word(op,op('abs',c),c,f,True,False)[1]
                    exact.append((j,w[j],z))
                    w=w[:j]+(z,)+w[j+1:]
                    risk&=~(1<<j)
            x['reserve']=CAP
        x['exact']=tuple(exact)
    except Stop:
        y,w,risk='HOLD',(),0
        x.update(stages=[],fixes=(),exact=(),margin=None,reserve=CAP)
    need(m.credits<=cap and m.credits<=x['reserve'] and m.width<=1023 and m.mul_width<=511 and x['attempts']<=2,'quota')
    need((y=='YES'and len(w)==4)or (y in ('HOLD','IMPOSSIBLE')and not w and not risk),'result')
    return dict(decision=y,words=w,uncertain=risk,credits=m.credits,visits=(s.used+511)//512,
        public_reads=old.size+extra.size,loads=old.count+extra.count,width=m.width,mult=m.mul_width,denied=m.denied,
        units=dict(m.units),**x)

def make(raw,H):
    r=base.make(raw,H)
    return r._replace(policy='Ripple131',route='Ripple' if r.route=='Arc12'else 'Horner')
def receipt(r):
    need(type(r)is hy.Plan and r.policy=='Ripple131','policy')
    return dict(version='Ripple1.3.1',policy=r.policy,length=r.horizon,route=r.route,raw=r.raw,packet=sha(r.state.packet))
def canonical(t):
    return json.dumps(t,sort_keys=True,separators=(',',':'),allow_nan=False)
def receive(raw,H,packet,pin):
    need(type(packet)is bytes and type(pin)is dict,'types')
    r=make(raw,H)
    need(packet==r.state.packet and canonical(receipt(r))==canonical(pin),'binding')
    return r
def ask(r,a,b,cap=CAP,rapid=False):
    need(type(r)is hy.Plan and r.policy=='Ripple131'and type(cap)is int and 0<=cap<=CAP and
        type(rapid)is bool and type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'call')
    if r.route=='Ripple':return core(r.state,a,b,cap,rapid and cap==CAP)
    need(r.route=='Horner'and r.state.mode=='Horner','route')
    return base.facet_read.ask(r.state,a,b,cap)
def response(r,a,b,cap=CAP):
    return dict(binding=receipt(r),query=[a,b],cap=cap,**ask(r,a,b,cap))
def verify(raw,H,packet,pin,a,b,cap,record):
    r=receive(raw,H,packet,pin)
    z=response(r,a,b,cap)
    need(canonical(record)==canonical(z),'call identity or result')
    return z
