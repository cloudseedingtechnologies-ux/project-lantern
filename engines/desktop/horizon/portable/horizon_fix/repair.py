"""Apply only certified side information and keep the accuracy result distinct."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import reach,moment,compact
from spectrum import Meter,Stop,need
def refine(op,p,a,b,f,ts,w,mask):
    fixes=[]
    words=list(w)
    for j,total,u,v,signed in moment.proofs(p):
        if not mask&(1<<j):continue
        if op('NotEq',op('Mult',a,v),op('Mult',b,u)):continue
        # At zero query the coordinate, in BF16 subnormal units, is total * 2^115.
        ref=op('LShift',total,115+f)
        if op('Gt',op('abs',op('Sub',ts[j],ref)),1):continue
        # The canonical direction has u>0 or u=0 and v>0. Quotient after
        # factoring (1-T)^k has the sign encoded in the signed order.
        plus=op('Gt',a if u else b,0)
        neg=op('Lt',signed,0)
        if plus and op('BitAnd',signed,1):neg=not neg
        if op('Eq',total,0):z=32768 if neg else 0
        else:
            offset=op('Add',ref,-3 if neg else 3)
            _,z,_=reach.scatter.round_word(op,op('abs',offset),offset,f,True,False)
        fixes.append((j,words[j],z,u,v,signed))
        words[j]=z
        mask&=~(1<<j)
    return tuple(words),mask,tuple(fixes)
def ask(s,a,b,cap=compact.CAP):
    r=reach.ask(s,a,b,'Lift',cap)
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
    r['reserve']=min(compact.CAP,r['reserve']+600)
    r['width']=max(m.width,r['width'])
    r['mult']=max(m.mul_width,r['mult'])
    for k,v in m.units.items():r['units'][k]+=v
    need(r['credits']<=cap,'budget')
    return r
