"""Supplementary common-origin specialization. The active signed support can be much smaller than the physical support."""
from pathlib import Path
from types import FunctionType,SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facet,wide,facet_horner as core,paired_sign as paired
from facet import check

class Cells(paired.Cells):
    def project(self,out,pending):
        m=self.m;op=m.op
        start=m.cost
        m.cap=start+600000
        try:
            if op('GtE',len(pending),12):self.line(out,pending)
        except facet.M.Halt:self.c['axis_spent']+=1
        finally:
            fee=m.cost-start
            self.c['axis_credits']=fee
            m.cap=100000000;m.denied=None
        keep=[]
        for item in pending:
            i,mask,risk=item
            if risk:keep.append(item)
            else:out[facet.header(i)+10]=mask
        # This private call shares the same 1,400,000 additional credit ceiling.
        f=paired.Cells.project
        coreview=SimpleNamespace(**dict(vars(core),BUDGET=core.BUDGET-fee))
        run=FunctionType(f.__code__,dict(f.__globals__,core=coreview),f.__name__,f.__defaults__,f.__closure__)
        run(self,out,keep)
        check(self.c['line_credits']+fee<=core.BUDGET,'shared bound')

    def line(self,out,pending):
        m=self.m;op=m.op
        rho=None
        for j in range(4):
            keys=[]
            bit=1<<j
            for n,(i,mask,risk) in enumerate(pending):
                if not op('BitAnd',risk,bit):continue
                at=facet.header(i)
                z=int.from_bytes(out[at:at+10],'little')
                if op('LtE',(z>>(20*j))&524287,1):
                    keys.append(n);m.tick('Add')
            if op('Lt',len(keys),6):continue
            x0=y0=u=v=None
            self.raw+=14336
            bins=[None]*513
            for _ in range(513):op('Add',0,0)
            l=h=256
            valid=True
            for r in self.rows:
                value=r[2+j]
                if op('Eq',value,0):continue
                if x0 is None:x0,y0=r[:2]
                x=op('Sub',r[0],x0);y=op('Sub',r[1],y0)
                if u is None and (op('NotEq',x,0)or op('NotEq',y,0)):
                    u,v=paired.primitive(op,x,y)
                if u is not None:
                    if op('NotEq',op('Mult',x,v),op('Mult',u,y)):
                        valid=False;break
                    step=op('FloorDiv',x,u)if u else op('FloorDiv',y,v)
                    check((u*step,v*step)==(x,y),'affine parameter')
                else:step=0
                t=op('Add',256,step)
                l=op('min',l,t);h=op('max',h,t)
                g=bins[t]
                if g is None:bins[t]=[1,value]
                else:g[1]=op('Add',g[1],value)
            if not valid or u is None:continue
            self.c['affine_lanes']+=1
            if rho is None:
                m.tick('rom');m.tick('rom');self.rom+=85
                rho=int.from_bytes(m.rom_bytes[68850:68935],'little')
            cache={}
            for n in keys:
                i,mask,risk=pending[n]
                a,b=facet.sp._build.Q[i]
                m.tick('rom');self.rom+=2
                k=op('Add',op('Mult',a,u),op('Mult',b,v))
                ak=op('abs',k)
                if op('Gt',ak,16)or op('Eq',ak,0):continue
                check(ak*(h-l)<=4096,'span')
                m.tick('Compare')
                if k not in cache:
                    inc=paired.power(op,rho,ak)
                    for high in (False,True):
                        self.c['axis672'if high else 'axis475']+=1
                        sign=paired.evaluate(op,inc,bins,l,h,0,0,0,op('Lt',k,0),high)
                        if sign is not None:break
                    cache[k]=sign
                else:self.c['axis_reused']+=1
                sign=cache[k]
                if sign is None:continue
                check(sign,'missed zero')
                at=facet.header(i)
                z=int.from_bytes(out[at:at+10],'little')
                candidate=524289 if op('Lt',sign,0)else 1
                z=(z&~(1048575<<(20*j)))|(candidate<<(20*j))
                for _ in range(4):m.tick('Add')
                out[at:at+10]=z.to_bytes(10,'little')
                pending[n]=(i,mask,risk&~bit)
                self.c['axis_solved']+=1

def prepare(raw):return wide.make(raw,cls=Cells,policy='Line')
def receive(raw,packet,pin):
    t=prepare(raw)
    check(type(packet)is bytes and type(pin)is dict and packet==t.packet and facet.pin(t)==pin,'binding')
    return t

if __name__=='__main__':
    import extra
    extra.run('Line',prepare)
