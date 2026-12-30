"""Optional post-study remedy for hard signs. Costs are additional to Wide.
The accumulated exponent sum is never used as an answer or acceptance vote.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facet,wide
from facet import check
BUDGET=1400000

def split_product(op,v,u,w,mask):
    a=op('RShift',v,336);b=op('BitAnd',v,mask)
    p=op('Add',op('Mult',a,w),op('Mult',b,u))
    q=op('Add',p,op('RShift',op('Mult',b,w),336))
    return op('Add',op('Mult',a,u),op('RShift',q,336))

def interval(op,rho,bins,l,h,j,shift,even,high):
    if high:
        frac=672
        mask=op('Sub',op('LShift',1,336),1)
        u=op('RShift',rho,336);w=op('BitAnd',rho,mask)
    else:
        frac=op('Sub',475,shift)
        inc=op('RShift',rho,op('Sub',672,frac))
    total=0
    ident=True
    for i in range(h,l-1,-1):
        if high:total=split_product(op,total,u,w,mask)
        else:total=op('RShift',op('Mult',total,inc),frac)
        v=bins[i]
        if op('Eq',0 if v is None else v[0],0):continue
        g=op('Sub',op('LShift',v[j+1],shift),op('Mult',even,v[0]))
        if op('NotEq',g,0):ident=False
        total=op('Add',total,op('LShift',g,frac))
    if ident:return 0
    margin=op('LShift',1,op('Add',45,shift))
    if op('Gt',total,margin):return 1
    if op('Lt',total,op('USub',margin)):return -1
    return None

class Cells(wide.Cells):
    def project(self,out,pending):
        super().project(out,pending)
        m=self.m
        base=m.cost
        m.cap=base+BUDGET
        op=m.op
        rho=None
        try:
            for i,_,_ in pending:
                at=facet.header(i)
                if op('Lt',out[at+10],128):continue
                mask,risk=facet.decode(out[at+10],op)
                z=int.from_bytes(out[at:at+10],'little')
                # Reserve refinement for packets with at least one resolved
                # amplitude above this fixed scale. No behavior bit is stored.
                if all(op('Lt',(z>>(j*20))&524287,250) for j in range(4)):continue
                if rho is None:
                    m.tick('rom');m.tick('rom');self.rom+=85
                    rho=int.from_bytes(m.rom_bytes[68850:68935],'little')
                m.tick('rom');self.rom+=2
                a,b=facet.sp._build.Q[i]
                self.raw+=14336
                bins=[None]*4097
                for k in range(4097):op('Add',0,0)
                l=4096;h=0
                for x,y,*vals in self.rows:
                    t=op('Add',op('Add',op('Mult',a,x),op('Mult',b,y)),2048)
                    l=op('min',l,t);h=op('max',h,t)
                    v=bins[t]
                    if op('Eq',0 if v is None else v[0],0):bins[t]=[1,*vals]
                    else:
                        v[0]=op('Add',v[0],1)
                        for j in range(4):v[j+1]=op('Add',v[j+1],vals[j])
                self.c['horner_builds']+=1
                for j in range(4):
                    if not op('BitAnd',risk,1<<j):continue
                    orig=(z>>(20*j))&1048575
                    code=op('BitAnd',orig,524287)
                    s=op('max',0,op('Sub',op('RShift',code,11),1))
                    q=op('Sub',code,op('LShift',s,11))
                    tiny=op('LtE',q,1)
                    if tiny:shift=even=0
                    else:
                        shift=op('Sub',127,s)
                        even=op('Add',op('LShift',op('RShift',q,4),1),1)
                        if op('GtE',orig,524288):even=op('USub',even)
                    for high in (False,True):
                        self.c['stage672' if high else 'stage475']+=1
                        direction=interval(op,rho,bins,l,h,j,shift,even,high)
                        if direction is not None:break
                    if direction is None:
                        self.c['overlap']+=1
                        continue
                    if tiny:
                        check(direction,'missed zero mask')
                        candidate=524289 if op('Lt',direction,0)else 1
                    else:
                        neg=op('Lt',even,0)
                        q0=op('LShift',op('abs',even),3)
                        q1=op('Sub',q0,direction)if neg else op('Add',q0,direction)
                        check(0<=q1<=4095 and (not s or q1>=2048),'mantissa')
                        candidate=op('Add',op('LShift',s,11),q1)
                        if neg:candidate=op('Add',candidate,524288)
                    z=(z&~(1048575<<(20*j)))|(candidate<<(20*j))
                    risk&=~(1<<j)
                    # Per-lane atomic commit. A failed debit can never leave
                    # the stale center with a newly removed warning.
                    for k in range(32):m.tick('Add')
                    data=z.to_bytes(10,'little')+bytes([facet.encode(mask,risk)])
                    out[at:at+11]=data
                    self.c['resolved_horner']+=1
                del bins
        except facet.M.Halt:self.c['spent']+=1
        finally:
            self.c['horner_credits']=m.cost-base
            check(0<=m.cost-base<=BUDGET,'fee')
            m.cap=100000000
            m.denied=None

def prepare(raw):return wide.make(raw,cls=Cells,policy='Horner')
def receive(raw,packet,pin):
    t=prepare(raw)
    check(type(packet)is bytes and type(pin)is dict and packet==t.packet and facet.pin(t)==pin,'binding')
    return t
