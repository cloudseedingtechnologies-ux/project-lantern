"""Additional stress-study comparison. Reuse a projection across a primitive line.
Each sign reused along a different oriented sum is justified by integer identities.
"""
from pathlib import Path
from types import FunctionType
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facet,wide,facet_horner as core
from facet import check
def primitive(op,a,b):
    x=op('abs',a);y=op('abs',b)
    while op('NotEq',y,0):
        x,y=y,op('Sub',x,op('Mult',op('FloorDiv',x,y),y))
    if op('Lt',a if a else b,0):x=op('USub',x)
    return op('FloorDiv',a,x),op('FloorDiv',b,x)

def power(op,rho,k):
    if op('Eq',k,1):return rho
    mask=op('Sub',op('LShift',1,336),1)
    u=op('RShift',rho,336);w=op('BitAnd',rho,mask)
    z=rho
    for i in range(1,k):z=core.split_product(op,z,u,w,mask)
    return z

def params(op,word):
    x=op('BitAnd',word,524287)
    s=op('max',0,op('Sub',op('RShift',x,11),1))
    q=op('Sub',x,op('LShift',s,11))
    if op('LtE',q,1):return 0,0,s
    shift=op('Sub',127,s)
    even=op('Add',op('LShift',op('RShift',q,4),1),1)
    if op('GtE',word,524288):even=op('USub',even)
    return shift,even,s
def redirect(op,direction,even,s):
    if op('Eq',even,0):
        check(direction,'exact zero')
        return 524289 if op('Lt',direction,0)else 1
    neg=op('Lt',even,0)
    q0=op('LShift',op('abs',even),3)
    q1=op('Sub',q0,direction)if neg else op('Add',q0,direction)
    check(0<=q1<=4095 and (not s or q1>=2048),'mantissa')
    val=op('Add',op('LShift',s,11),q1)
    return op('Add',val,524288) if neg else val

def compare_lane(op,bins,l,h,j,j0,e,e0):
    plus=op('Eq',e,e0)
    minus=op('Eq',e,op('USub',e0))
    if not plus and not minus:return 0
    for i in range(l,h+1):
        z=bins[i]
        if op('Eq',0 if z is None else z[0],0):continue
        if plus and op('NotEq',z[j+1],z[j0+1]):plus=False
        if minus and op('NotEq',z[j+1],op('USub',z[j0+1])):minus=False
        if not plus and not minus:return 0
    return 1 if plus else -1
def reflect(op,bins,l,h,j,e,shift):
    def term(z):
        if op('Eq',0 if z is None else z[0],0):return 0
        if not e:return z[j+1]
        return op('Sub',op('LShift',z[j+1],shift),op('Mult',e,z[0]))
    plus=minus=True
    for k in range((h-l)//2+1):
        a=term(bins[l+k]);b=term(bins[h-k])
        if plus and op('NotEq',a,b):plus=False
        if minus and op('NotEq',a,op('USub',b)):minus=False
        if not plus and not minus:return 0
    return 1 if plus else -1
def evaluate(op,inc,bins,l,h,j,shift,even,reverse,high):
    if high:
        frac=672
        mask=op('Sub',op('LShift',1,336),1)
        u=op('RShift',inc,336);w=op('BitAnd',inc,mask)
    else:
        frac=op('Sub',475,shift)
        inc=op('RShift',inc,op('Sub',672,frac))
    total=0
    ident=True
    for i in (range(l,h+1) if reverse else range(h,l-1,-1)):
        if high:total=core.split_product(op,total,u,w,mask)
        else:total=op('RShift',op('Mult',total,inc),frac)
        v=bins[i]
        if op('Eq',0 if v is None else v[0],0):continue
        g=op('Sub',op('LShift',v[j+1],shift),op('Mult',even,v[0]))
        if op('NotEq',g,0):ident=False
        total=op('Add',total,op('LShift',g,frac))
    if ident:return 0
    margin=op('LShift',1,op('Add',48,shift))
    if op('Gt',total,margin):return 1
    if op('Lt',total,op('USub',margin)):return -1
    return None

class Cells(wide.Cells):
    def project(self,out,pending):
        super().project(out,pending)
        m=self.m;op=m.op
        base=m.cost
        m.cap=base+core.BUDGET
        try:
            groups={}
            for i,_,_ in pending:
                at=facet.header(i)
                if op('Lt',out[at+10],128):continue
                z=int.from_bytes(out[at:at+10],'little')
                if all(op('Lt',(z>>(j*20))&524287,250) for j in range(4)):continue
                m.tick('rom');self.rom+=2
                r=m.rom_bytes[sp_plan()+2*i+1]
                groups.setdefault(r,[]).append(i)
                for k in range(3):m.tick('Add')
            if not groups:return
            m.tick('rom');m.tick('rom');self.rom+=85
            rho=int.from_bytes(m.rom_bytes[68850:68935],'little')
            for r,indices in groups.items():
                a,b=primitive(op,*facet.sp._build.Q[indices[0]])
                bins=[None]*4097
                for _ in range(4097):op('Add',0,0)
                self.raw+=14336
                l=4096;h=0
                for x,y,*vals in self.rows:
                    t=op('Add',op('Add',op('Mult',a,x),op('Mult',b,y)),2048)
                    l=op('min',l,t);h=op('max',h,t)
                    v=bins[t]
                    if op('Eq',0 if v is None else v[0],0):bins[t]=[1,*vals]
                    else:
                        v[0]=op('Add',v[0],1)
                        for j in range(4):v[j+1]=op('Add',v[j+1],vals[j])
                self.c['line_builds']+=1
                # Only one unsigned multiplier needed at a time. Processing
                # these bins in fixed magnitude order needs no cached powers.
                byk={}
                for i in indices:
                    x,y=facet.sp._build.Q[i]
                    k=op('FloorDiv',x,a)if a else op('FloorDiv',y,b)
                    check((a*k,b*k)==(x,y),'line')
                    byk.setdefault(op('abs',k),[]).append((i,op('Lt',k,0)))
                    for z0 in range(3):m.tick('Add')
                for k,items in byk.items():
                    check(k*(h-l)<=4096,'span')
                    inc=power(op,rho,k)
                    cache=[]
                    for i,rev in items:
                        at=facet.header(i)
                        mask,risk=facet.decode(out[at+10],op)
                        z=int.from_bytes(out[at:at+10],'little')
                        for j in range(4):
                            if not op('BitAnd',risk,1<<j):continue
                            shift,even,s=params(op,(z>>(j*20))&1048575)
                            direction=None
                            for rev0,j0,sh0,e0,v0 in reversed(cache):
                                if op('NotEq',shift,sh0):continue
                                if op('Eq',rev,rev0):
                                    t=compare_lane(op,bins,l,h,j,j0,even,e0)
                                    if t:self.c['related']+=1
                                elif op('Eq',j,j0)and op('Eq',even,e0):
                                    t=reflect(op,bins,l,h,j,even,shift)
                                    if t:self.c['opposite']+=1
                                else:t=0
                                if op('NotEq',t,0):
                                    direction=op('Mult',t,v0)
                                    break
                            if direction is None:
                                for high in (False,True):
                                    self.c['stage672'if high else 'stage475']+=1
                                    direction=evaluate(op,inc,bins,l,h,j,shift,even,rev,high)
                                    if direction is not None:break
                            if direction is None:
                                self.c['overlap']+=1
                                continue
                            cache.append((rev,j,shift,even,direction))
                            candidate=redirect(op,direction,even,s)
                            z=(z&~(1048575<<(20*j)))|(candidate<<(20*j))
                            risk&=~(1<<j)
                            for step in range(32):m.tick('Add')
                            out[at:at+11]=z.to_bytes(10,'little')+bytes([facet.encode(mask,risk)])
                            self.c['resolved_line']+=1
                del bins
        except facet.M.Halt:self.c['spent']+=1
        finally:
            self.c['line_credits']=m.cost-base
            check(0<=m.cost-base<=core.BUDGET,'fee')
            m.cap=100000000
            m.denied=None
def sp_plan():return facet.sp._build.b.PLAN
def prepare(raw):return wide.make(raw,cls=Cells,policy='PairedSign')
def receive(raw,packet,pin):
    t=prepare(raw)
    check(type(packet)is bytes and type(pin)is dict and packet==t.packet and facet.pin(t)==pin,'binding')
    return t
