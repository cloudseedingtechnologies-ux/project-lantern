"""Meridian 1.2 grouped path. Corrected two-stage reserve plus input-derived directional signs."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import sign12 as witness
import hybrid as hy,compact as ck,reach
from spectrum import Meter,Stop,need,sha
def refine(op,p,a,b,f,ts,w,mask):
    fixes=[]
    words=list(w)
    for j,odd,exp,u,v,signed,bits in witness.proofs(p):
        if not mask&(1<<j):continue
        if op('NotEq',op('Mult',a,v),op('Mult',b,u)):continue
        ref=op('LShift',odd,op('Add',115+f,exp))
        if op('Gt',op('abs',op('Sub',ts[j],ref)),1):continue
        component=a if u else b
        unit=u if u else v
        plus=op('Gt',component,0)
        neg=op('Lt',signed,0)
        if plus and op('BitAnd',signed,1):neg=not neg
        if u and v:
            # |u|+|v|>=2. Each side of zero has at most eight legal radii.
            flags=(bits&255) if plus else (bits>>8)&255
            if op('NotEq',flags,0):
                r=op('FloorDiv',op('abs',component),unit)
                prefix=op('Sub',op('LShift',1,r),1)
                z=op('BitAnd',flags,prefix)
                for shift in (4,2,1):
                    other=op('RShift',z,shift)
                    # Parallel XOR expressed with costed operations of the inherited meter.
                    z=op('Sub',op('Add',z,other),op('LShift',op('BitAnd',z,other),1))
                if op('BitAnd',z,1):neg=not neg
        else:
            # A pure axis has modulus one. The fields are literal signed cutoffs.
            for i in (0,6,12):
                cut=witness.old.signed((bits>>i)&63,6)
                if not op('Eq',cut,0) and op('Gt',cut,0)==plus:
                    if op('GtE',op('abs',component),op('abs',cut)):neg=not neg
        if op('Eq',odd,0):z=32768 if neg else 0
        else:
            offset=ref if op('Eq',signed,0) else op('Add',ref,-3 if neg else 3)
            _,z,_=reach.scatter.round_word(op,op('abs',offset),offset,f,True,False)
        fixes.append((j,words[j],z,u,v,signed,bits))
        words[j]=z
        mask&=~(1<<j)
    return tuple(words),mask,tuple(fixes)
def direct(m,s,a,b):
    """No weights are needed when all four coordinates are proved constant on this line."""
    op=m.op
    ref=[None]*4;match=s.fixed
    for j,odd,exp,u,v,order,bits in witness.proofs(s.packet):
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
