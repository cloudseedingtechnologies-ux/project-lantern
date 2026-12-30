"""Meridian. Corrected two-stage reserve plus input-derived directional signs."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import witness
import hybrid as hy,compact as ck,reach
from spectrum import Meter,Stop,need,sha
def refine(op,p,a,b,f,ts,w,mask):
    fixes=[]
    words=list(w)
    for j,odd,exp,u,v,signed,c,d in witness.proofs(p):
        if not mask&(1<<j):continue
        if op('NotEq',op('Mult',a,v),op('Mult',b,u)):continue
        ref=op('LShift',odd,op('Add',115+f,exp))
        if op('Gt',op('abs',op('Sub',ts[j],ref)),1):continue
        component=a if u else b
        unit=u if u else v
        plus=op('Gt',component,0)
        neg=op('Lt',signed,0)
        if plus and op('BitAnd',signed,1):neg=not neg
        for cut in (c,d):
            if not op('Eq',cut,0) and op('Gt',cut,0)==plus:
                if op('GtE',op('abs',component),op('Mult',unit,op('abs',cut))):neg=not neg
        if op('Eq',odd,0):z=32768 if neg else 0
        else:
            offset=ref if op('Eq',signed,0) else op('Add',ref,-3 if neg else 3)
            _,z,_=reach.scatter.round_word(op,op('abs',offset),offset,f,True,False)
        fixes.append((j,words[j],z,u,v,signed,c,d))
        words[j]=z
        mask&=~(1<<j)
    return tuple(words),mask,tuple(fixes)
def direct(m,s,a,b):
    """No weights are needed when all four coordinates are proved constant on this line."""
    op=m.op
    ref=[None]*4;match=s.fixed
    for j,odd,exp,u,v,order,c,d in witness.proofs(s.packet):
        if not op('Eq',order,0):continue
        if op('Eq',op('Mult',a,v),op('Mult',b,u)):
            ref[j]=op('LShift',odd,exp)
            match|=1<<j
    if not op('Eq',match,15):return None
    _,_,p=next(ck.decode(s.packet))
    out=[]
    for i,z in enumerate(ref):
        if z is None:
            if op('Eq',p[i+1],0):
                out.append(0)
                continue
            z=op('FloorDiv',op('LShift',p[i+1],11),p[0])
        # All values are now exactly z / 2^18. Scale by 2^133 at F105.
        t=op('LShift',z,220)
        out.append(reach.scatter.round_word(op,op('abs',t),t,105,True,False)[1])
    return tuple(out)

def short(m,w):
    return dict(decision='YES' if w else 'HOLD',words=w,uncertain=0,credits=m.credits,visits=1,
        public_reads=0,loads=0,width=m.width,mult=m.mul_width,denied=m.denied,units=dict(m.units),
        reserve=320,stages=[],attempts=int(bool(w)),classes=[],bins=0,zero_prefix=False,plan=(),
        proved_contact=bool(w),fixes=(),extra=m.credits,deferred=False,direct=True,prefix=m.credits)

def compact_call(s,a,b,cap=ck.CAP):
    need(type(s)is ck.Seal and type(cap)is int and 0<=cap<=ck.CAP and
        type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'call')
    # Only a structural header and witness count are read before testing this branch.
    m=Meter(cap)
    if (s.packet[7]>>3) or s.fixed==15:
        try:t=direct(m,s,a,b)
        except Stop:return short(m,())
        need(m.credits<=320,'direct')
        if t is not None:return short(m,t)
        need(m.credits<=101,'missed prefix')
    z=staged(s,a,b,cap,m)
    z.update(prefix=m.credits,direct=False)
    return z
def staged(s,a,b,cap,pre):
    r=reach.ask(s,a,b,'Lift',cap-pre.credits)
    r['credits']+=pre.credits
    for k,v in pre.units.items():r['units'][k]+=v
    r['width']=max(r['width'],pre.width)
    r['mult']=max(r['mult'],pre.mul_width)
    r.update(fixes=(),extra=0,deferred=False)
    count=s.packet[7]>>3
    if not count or not r['uncertain']:return r
    # A fixed scheduling guard compares the live meter to the public ceiling.
    # Never change this choice when checking an undercut user cap.
    m=Meter(cap-r['credits'])
    try:
        if m.op('Gt',r['credits'],23976):r['deferred']=True
        else:
            f,_,x,*_=r['stages'][-1]
            result=refine(m.op,s.packet,a,b,f,x,r['words'],r['uncertain'])
            r['words'],r['uncertain'],r['fixes']=result
    except Stop:
        r.update(decision='HOLD',words=(),stages=[],denied=m.denied,fixes=(),uncertain=0)
    need(m.credits<=600,'direction proof price')
    r['extra']=m.credits
    r['credits']+=m.credits
    r['reserve']=min(ck.CAP,r['reserve']+600)
    r['width']=max(m.width,r['width'])
    r['mult']=max(m.mul_width,r['mult'])
    for k,v in m.units.items():r['units'][k]+=v
    need(r['credits']<=cap,'budget')
    return r

def make(raw,H):
    early,probe,reads=hy.prefix(raw,H)
    fee=probe
    if not early:
        items,light,bill=ck.screening(raw)
        fee+=bill;reads+=ck.RAW
        if ck.eligible(len(items),light,H):
            s=ck.finish(raw,items,light,bill)
            ev,_=witness.prepare(s)
            reads+=512*((s.used+511)//512)+ev.public_reads
            return hy.Plan('Meridian',H,'Arc',s.raw,ev.seal,fee+s.extra+ev.fee,reads,False,probe)
        del items
    t=hy.live.prepare_wire(raw,sp=hy.sp)
    z=hy.live.describe(t,sp=hy.sp)
    return hy.Plan('Meridian',H,'Checked',sha(raw),t,fee+z['setup'],reads+z['raw_reads']+z['public_reads'],early,probe)
def receipt(r):
    need(type(r)is hy.Plan and r.policy=='Meridian','record')
    return dict(version='Meridian1.1.0',policy=r.policy,length=r.horizon,route=r.route,raw=r.raw,packet=sha(r.state.packet))
def receive(raw,H,packet,pin):
    need(type(packet)is bytes and type(pin)is dict and type(pin.get('length'))is int,'pin')
    t=make(raw,H)
    need(receipt(t)==pin and packet==t.state.packet,'different source or binding')
    return t
def ask(r,a,b,cap=ck.CAP):
    need(type(r)is hy.Plan and r.policy=='Meridian' and type(cap)is int and 0<=cap<=ck.CAP and
        type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'call')
    if r.route=='Arc':return compact_call(r.state,a,b,cap)
    need(r.route=='Checked','policy')
    return hy.checked(r.state,a,b,cap)
