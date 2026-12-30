"""Separate exact-debit CPython backend. Preserve reader modules and their state.
Uses scalar debits for every externally restricted budget. No new reader policy.
"""
from pathlib import Path
from types import SimpleNamespace
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import shore,ripple,fast
from fast import charge,clone
from shore import arc,ck,base,need,sc
S=arc.witness
ops=fast.reach.spec.power.T['OPS']
price=fast.price
class Meter(shore.Meter):
    """Faster path for one or two small operands. Original fallback for other arities."""
    def op(self,key,a,b=None,*more):
        if more:return super().op(key,a,b,*more)
        i=a.bit_length();j=0 if b is None else b.bit_length()
        k=key if key in price else 'Compare'
        c=self.credits+price[k]
        if c>self.cap:self.denied=k;raise shore.Stop
        self.credits=c;self.units[k]+=1
        n=i if i>j else j
        if key=='Mult':
            if i+j>511:self.debit('wide')
            if n>511:raise ArithmeticError('multiplier')
            if n>self.mul_width:self.mul_width=n
        elif n>511:self.debit('wide')
        u=ops[key](a)if b is None else ops[key](a,b)
        h=u.bit_length()
        if h>1023:raise ArithmeticError('result')
        if h>self.width:self.width=h
        return u

def polynomial(m,ss,u,v):
    op=m.op
    lo=2048;hi=-2048
    for x,y,r in ss:
        s=op('Add',op('Mult',x,u),op('Mult',y,v))
        lo=lo if op('Lt',lo,s)else s
        hi=op('max',hi,s)
    n=op('Add',op('Sub',hi,lo),1)
    if op('Eq',n,1):return (0,()),'identity'
    width=256 if op('LtE',n,1024)else 128 if op('LtE',n,2048)else 64
    limit=op('LShift',1,width-1)
    if n>m.cap-m.credits:
        # Only the reached prefix can be charged on a setup refusal.
        a=[op('Add',0,0)for _ in range(n)]
    else:
        a=[0]*n
        charge(m,Add=n)
    for x,y,r in ss:
        i=op('Sub',op('Add',op('Mult',x,u),op('Mult',y,v)),lo)
        a[i]=op('Add',a[i],r)
    if all(op('Eq',z,0)for z in a):return (0,()),'identity'
    for j in range(128):
        total=0
        if 3*n<=m.cap-m.credits:
            # All successful prefixes use fewer bits than the already charged limit.
            # A first overflowing prefix is below twice the limit. Every operation
            # costs one and remains narrow, including the failing width check.
            for i in range(n):
                total+=a[i]
                if abs(total)>=limit:
                    charge(m,Add=i+1,abs=i+1,Compare=i+1)
                    m.width=max(m.width,total.bit_length())
                    return None,'width'
                a[i]=total
            charge(m,Add=n,abs=n,Compare=n)
        else:
            for i in range(n):
                total=op('Add',total,a[i])
                if op('GtE',op('abs',total),limit):return None,'width'
                a[i]=total
        if op('Eq',total,0):
            n=op('Sub',n,1)
            continue
        if op('Lt',j,2):return None,'degree'
        positive=op('Gt',total,0)
        sign=j if positive else op('USub',j)
        l,h=(0,total) if positive else(total,0)
        if all(op('GtE',a[i],l)and op('LtE',a[i],h)for i in range(n)):
            return (sign,()),'abel'
        t=S.partition(m,a,n,u,v,1 if positive else -1)
        return ((sign,t),'radial'if t else'grid')if t is not None else(None,'uncertain')
    return None,'order'

prepare=clone(S.prepare,Meter=Meter,issue=clone(S.issue,polynomial=polynomial))
compact=SimpleNamespace(**(vars(ck)|dict(finish=clone(ck.finish,Meter=Meter))))
engine=clone(base.make,ck=compact,arc=SimpleNamespace(witness=SimpleNamespace(prepare=prepare)))

def grouped(reader,shift,op,bins,rom,active):
    mask=(1<<shift)-1
    offset=(1<<shift)+(2048>>shift)
    hit=[True,False,False,False,False]
    tests=slots=0;parts={}
    for s,row in bins:
        j=s>>shift
        u,v=rom.get(s&mask)
        if j not in parts:parts[j]=([0]*5,[0]*5)
        h,l=parts[j]
        for k in active:
            z=row[k]
            if not hit[k]:
                tests+=1
                if not z:continue
                hit[k]=True
            h[k]+=u*z;l[k]+=v*z;slots+=1
    # The positive denominator's high partial sum bounds the bit lengths of
    # every inner multiplier. The final mass dominates the early result widths.
    charge(op.__self__,Add=2*slots,Mult=2*slots,Compare=tests,RShift=len(bins),BitAnd=len(bins))
    t=[0]*5
    for j,(h,l)in parts.items():
        u,v=rom.get(j+offset)
        for k in active:t[k]=op('Add',t[k],reader.beam.mul(op,h[k],l[k],u,v))
    return tuple(t),tuple(hit[1:]),len(parts)
def med(reader,shift,op,bins,bank,active,fixed):
    small=shift==6
    if small:bank.start(348)
    offset=32 if small else 264
    index=65 if small else 0
    mask=(1<<shift)-1
    hit=[True,False,False,False,False]
    parts={};tests=slots=0
    for s,row in bins:
        j=s>>shift
        w=reader.midweight(bank,index+(s&mask))
        if j not in parts:parts[j]=[0]*5
        v=parts[j]
        for k in active:
            z=row[k]
            if not hit[k]:
                tests+=1
                if not z:continue
                hit[k]=True
            slots+=1;v[k]+=w*z
    charge(op.__self__,Add=slots,Mult=slots,Compare=tests,RShift=len(bins),BitAnd=len(bins))
    t=[0]*5
    for j,row in parts.items():
        u=reader.midweight(bank,j+offset)
        for k in active:t[k]=op('Add',t[k],op('RShift',op('Mult',row[k],u),488))
    if not any(hit[1:]):return (348,tuple(t),(0,)*4,tuple(hit[1:]),'YES',(0,)*4,'zero',0),len(parts)
    a=sc.centers(op,t,348)
    values=tuple(reader.snap(op,z) if fixed&(1<<j)else z for j,z in enumerate(a))
    flags=[z and not fixed&(1<<j)for j,z in enumerate(hit[1:])]
    y,w,why,risk=sc.decide(op,values,348,flags,True)
    return (348,tuple(t),values,tuple(hit[1:]),y,w,why,int(risk)),len(parts)
def specialize(reader,shift):
    bank=SimpleNamespace(**(vars(reader.beam)|{'grouped':lambda *args:grouped(reader,shift,*args)}))
    run=clone(reader.core,Meter=Meter,beam=bank,medium=lambda *args:med(reader,shift,*args))
    def call(s,a,b,cap,rapid):
        if cap==ck.CAP:return run(s,a,b,cap,True)
        return reader.core(s,a,b,cap,False)
    make=clone(reader.make,base=SimpleNamespace(make=engine))
    ask=clone(reader.ask,core=call)
    return SimpleNamespace(make=make,ask=ask,core=call,receipt=reader.receipt,
        response=clone(reader.response,ask=ask))
Shore=specialize(shore,8)
Ripple=specialize(ripple,6)
