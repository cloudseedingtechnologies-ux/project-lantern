"""Exploratory composed anchors. Same 8192-byte ROM cap, identical proof gates."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anchors import (Program,need,up,rn,mant,prod,clip,Q,R,A,const)
from fractions import Fraction as F
from functools import lru_cache
import hashlib
@lru_cache(None)
def pin(i,den):
    # exp(i/den). Scale a 56-term polynomial by den^56*56! exactly.
    if i==0:return Q
    a=h=1
    for j in range(56,0,-1):
        h0=h
        h*=j*den
        a=h+i*a
    # Absolute error ≤2/57! for 0<=x<=1.
    from math import factorial
    y=rn(Q*a,h)
    need((2*y-1)*h<2*Q*a and 2*Q*(a*factorial(57)+2*h)<(2*y+1)*h*factorial(57),'pin')
    return y
class Composed:
    def __init__(self,B):
        self.B=B;self.name='radix'
        self.widths={8:(7,7,6),9:(7,6,6,6)}.get(B,(6,6,6,6,6))
        k=len(self.widths)
        self.cost=k+5
        self.bits=sum(self.widths)
        self.factors=[];entries=0;shift=0
        for j,w in enumerate(self.widths,1):
            shift+=w
            row=[pin(2*i+int(j==k),2<<shift) for i in range(1<<w)]
            self.factors.append(row);entries+=len(row)
        d=F(1,2<<self.bits)
        E=(1+d+d*d)/2+Q*d**3/(12*R)+Q*d**5/(120*(1-d))
        self.init=E
        bound=F(11,4)*(E+k)
        self.radius=up(bound.numerator,bound.denominator)
        need(F(2719,1000)*(1+F(1,2*Q))**k<F(11,4),'growth')
        head=bytes([k,*self.widths])+const(self.radius)
        self.rom=head.ljust(128,b'\0')+b''.join(const(y) for row in self.factors for y in row)
        need(0<self.radius<Q//1024 and entries==320 and len(self.rom)<=8192 and self.cost<=B,'budget')
    def info(self):
        return dict(arm=self.name,budget=self.B,slots=self.cost,bytes=len(self.rom),widths=self.widths,
          records=320,centers=1<<self.bits,rom_sha256=hashlib.sha256(self.rom).hexdigest(),
          residual_ticks=str(self.init),radius_ticks=self.radius,certified_fraction_bits=160-(self.radius-1).bit_length())
    def bracket(self,T):
        need(type(T) is int and abs(T)<=A,'query')
        t=abs(T)<<11
        if t==0:return (Q,Q,Q),'origin',0
        i=min((1<<self.bits)-1,t>>(160-self.bits))
        x=t-((2*i+1)<<(159-self.bits))
        need(abs(x)<=Q>>(self.bits+1),'cell')
        # Only the smooth cubic factor 1+u/4 uses 64 fractional bits.
        h=mant(R+rn(x,1<<98))
        h=mant(Q//2+rn(prod(x,h),6*R))
        h=mant(Q+rn(prod(x,h),Q))
        y=mant(Q+rn(prod(x,h),Q))
        shift=self.bits
        for w,row in zip(self.widths,self.factors):
            shift-=w
            y=mant(rn(prod(y,row[(i>>shift)&((1<<w)-1)]),Q))
        return clip(y,self.radius),'cell_'+str(i),self.cost

def programs(B,kind):
    need(kind in ('plus','transfer'),'set')
    # For B=9,10 build the same optimally segmented comparator at the new cap.
    # Only the admission list of accepted budgets is extended.
    import anchors
    anchors.BUDGETS=tuple(sorted(set(anchors.BUDGETS+(9,10))))
    return [Program(B,'single'),Composed(B)]
if __name__=='__main__':
    import json
    print(json.dumps([p.info() for b in (8,9,10,12,16,22) for p in programs(b,'plus')],indent=2,sort_keys=True))
