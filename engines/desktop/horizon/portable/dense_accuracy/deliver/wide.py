"""Independent post-study improvement. A loose 2-step endpoint still excludes distant contacts."""
from pathlib import Path
import sys
from types import FunctionType
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facet
from facet import check
class Cells(facet.Cells):
    def project(self,out,pending):
        op=self.m.op
        active=[]
        contact=False
        for i,mask,risk in pending:
            at=facet.header(i)
            raw=int.from_bytes(out[at:at+10],'little')
            for j in range(4):
                if not op('BitAnd',risk,1<<j):continue
                x=(raw>>(20*j))&524287
                s=op('max',0,op('Sub',op('RShift',x,11),1))
                q=op('Sub',x,op('LShift',s,11))
                margin=op('abs',op('Sub',op('BitAnd',q,15),8))
                if op('GtE',q,2) and op('GtE',margin,2):
                    risk&=~(1<<j)
                    self.c['far']+=1
                elif op('GtE',s,116):
                    contact=True
            if op('NotEq',risk,0):active.append((i,mask,risk))
            else:out[at+10]=mask
        if not active:return
        if not contact:self.mode='Simple'
        super().project(out,active)

def make(raw,cls=Cells,policy='Wide'):
    f=facet.prepare
    return FunctionType(f.__code__,dict(f.__globals__,Cells=cls))(raw,'Facet')._replace(mode=policy)
def receive(raw,packet,pin):
    t=make(raw)
    check(type(packet)is bytes and type(pin)is dict and packet==t.packet and facet.pin(t)==pin,'binding')
    return t
