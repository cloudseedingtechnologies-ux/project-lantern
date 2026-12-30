"""Read only packed records. Numerical preparations, proposals, grants and exclusions are charged."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from seal import *
from sources import meter
import device
AST=device.compile_one(HERE/'kernel.py')
class Ticket(device.Bill):
    def __init__(self,cap,buf):
        super().__init__(cap,buf)
        exec(AST,self.fn.__dict__)
        self.mult=0;self.peak=0
    def op(self,code,*args):
        v=super().op(code,*args)
        if code=='Mult':
            self.mult=max(self.mult,max(x.bit_length()for x in args))
            need(self.mult<=511,'multiplicand')
        self.peak=max(self.peak,v.bit_length())
        return v
    def lookup(self,key,a,b):
        if key=='binom':
            self.toll(3)
            pos=BIN+3*(a*(a+1)//2+b)
            return dec(self.rom_bytes[pos:pos+3],False)
        if key=='poly':
            for _ in range(b+4):self.toll(44)
            return poly(self.rom_bytes,a,b)
        if key=='ray':
            self.toll(1)
            return self.rom_bytes[DIR+(a+16)*33+b+16]
        return self.grab(key,a,b)
def read(t,tree,buf,q,cap=24576,stats=True):
    need(t in METHODS and len(tree)==15872 and len(buf)==69649 and type(q)is tuple and q in bank.ALL and all(type(x)is int for x in q) and 0<=cap<=24576,'configuration')
    a,b=q
    met=Ticket(cap,buf)
    f=met.fn
    if not stats:f.charge=meter.Meter.op.__get__(met)
    get=met.lookup
    visits=[];data=bytearray();trace=[]
    attempts=0
    words=();negative=None;out='HOLD';why='box'
    def fetch(size):
        need(1<=size<=15*512,'length')
        while len(data)<size:
            pos=len(data)
            visits.append(1+pos//512)
            data.extend(tree[pos:pos+512])
    def vote(box,action,scale=BIG):
        nonlocal words,attempts,why,out
        attempts+=1
        w,ok=f.rectangle_wide(box)
        trace.append(dict(action=action,scale=scale,box=box,words=w,ok=ok,cost=met.cost))
        if ok:
            out='YES';words=w;why=action
        return ok
    def result():
        need(met.cost==sum(meter.PRICE[k]*n for k,n in met.t.items())<=cap,'cost')
        return dict(status='YES' if words else 'HOLD',outcome=out,words=words,reason=why,
              visits=visits,opens=[],attempts=attempts,credits=met.cost,units=met.t,denied=met.denied,
              trace=trace,negative=negative,rom_bytes=met.traffic,mult=met.mult,peak=met.peak)
    try:
        fetch(HEADER)
        mode,n,flags,mag,K=header(data)
        if f.test_zero(flags,get,a,b):
            vote(f.positive_zero(),'zero',1)
            return result()
        met.tick('Compare')
        if mode==1:
            fetch(HEADER+14*n)
            box=f.point_sum(get,a,b,read_list(data[HEADER:],n,True),(2048,*mag))
            if vote(box,'direct'):return result()
        else:
            met.tick('Compare')
            if mode==2:
                off=HEADER+13*n
                fetch(off)
                sign=f.point_sum(get,a,b,read_list(data[HEADER:],n,False),mag)
                budget=(2048,)
            else:
                need(mode==3,'mode')
                off=HEADER;budget=(2048,*mag)
            fac=f.factors_box(get,a,b,K)if K else None
            pw=f.power2(a,b)
            box=None
            for d in ENDPOINTS.get(t,(22,)):
                ncols=len(budget)-1
                end=off+lengths(d,ncols)-HEADER
                fetch(end)
                fields=unpack(data[off:end],d,ncols)
                approx=f.approximate(get,pw,d,fields,budget)
                curr=f.finish_box(approx[0],approx[1:] if ncols else sign,fac)
                box=f.shrink(box,curr) if box else curr
                if vote(box,('dense' if ncols else 'split')+str(d)):return result()
        reject=f.strict(box,trace[-1]['words'])
        negative=dict(impossible=reject,nonzero=True,cost=met.cost)
        if reject:out='IMPOSSIBLE';why='strict'
    except meter.Halt:why='budget'
    return result()
