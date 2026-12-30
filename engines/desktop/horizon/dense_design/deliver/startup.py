"""Bounded independent construction of the exact shared Split public image."""
from pathlib import Path
import sys,operator,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paired import adapter,need,sha
OPS=dict(Add=operator.add,Sub=operator.sub,Mult=operator.mul,FloorDiv=operator.floordiv,
         LShift=operator.lshift,RShift=operator.rshift,BitAnd=operator.and_,USub=operator.neg,
         abs=abs,Eq=operator.eq,Gt=operator.gt,Lt=operator.lt,NotEq=operator.ne)
class Meter:
    def __init__(self,tariff):
        self.units={k:0 for k in tariff}
        self.tariff=tariff;self.peak=0;self.mult=0
    def op(self,k,*args):
        z=OPS[k](*args)
        self.units[k if k in self.units else 'Compare']+=1
        bits=[x.bit_length()for x in args]
        if max(bits)>511 or (k=='Mult'and sum(bits)>511):self.units['wide']+=1
        if k=='Mult':
            self.mult=max(self.mult,*bits)
            need(self.mult<=511,'multiplier')
        self.peak=max(self.peak,z.bit_length())
        need(self.peak<=1023,'width')
        return z
    def cost(self):
        return sum(self.tariff[k]*x for k,x in self.units.items())

def header(op,out):
    # Use the lexicographic order of canonical primitive integer pairs.
    rays=[None]*561
    points=[];n=0
    for a in range(-16,17):
        for b in range(-16,17):
            w=op("Add",op('abs',a),op('abs',b))
            if op("Gt",w,16) or op('Eq',w,0):continue
            r=op("abs",a);s=op("abs",b)
            while op("NotEq",s,0):
                r,s=s,op("Sub",r,op("Mult",op("FloorDiv",r,s),s))
            if op("Lt",a,0) or (op("Eq",a,0)and op("Lt",b,0)):r=op("USub",r)
            t=op('Add',op('Mult',op('FloorDiv',a,r),33),op("Add",op('FloorDiv',b,r),16))
            rays[t]=1
            points.append((t,op('Add',b,16)))
            q=op("FloorDiv",n,18)
            # The two-dimensional addressing pattern is structural.
            i=2*((a+16)*33+b+16)
            out[i]=op("Add",q,1)
            out[i+1]=op("Sub",n,op("Mult",q,18))
            n=op('Add',n,1)
    rid=0
    for i,r in enumerate(rays):
        if op('Eq',int(bool(r)),0):continue
        rays[i]=rid;rid=op('Add',rid,1)
    for i,(t,b)in enumerate(points):
        out[2178+2*i]=b;out[2179+2*i]=rays[t]
    need(n==544,'query plan')
def table(op,out):
    # Occupied products of an unsigned tick pair produce both signs.
    active=bytearray(2049);active[0]=1
    for k in range(1,129):
        t=0
        for _ in range(16):
            t=op('Add',t,k);active[t]=1
    at=0
    for i in range(-2048,2049):
        off=3266+2*(2048+i)
        if op("Eq",active[op('abs',i)],1):
            j=at;at=op('Add',at,1)
        else:j=65535
        out[off:off+2]=j.to_bytes(2,'little')
    need(at==1913,'support')
    return active
def weights(op,out,active):
    U=op("LShift",1,704)
    cut=op('Sub',op('LShift',1,352),1)
    def square(x):
        h=op('RShift',x,352);l=op("BitAnd",x,cut)
        v=op("Mult",h,l)
        m=op("Add",op('Add',v,v),op('RShift',op('Mult',l,l),352))
        return op("Add",op('Mult',h,h),op('RShift',m,352))
    t0=11460
    out[t0+30*956:t0+30*957]=op("RShift",U,470).to_bytes(30,'little')
    for sign in (1,-1):
        p=U
        for i in range(64,0,-1):
            d=op("LShift",i,9)
            if sign<0:d=op("USub",d)
            p=op("Add",U,op("FloorDiv",p,d))
        if sign==1:out[68850:68935]=op("RShift",p,32).to_bytes(85,'little')
        coeff=p
        for j in range(1,12):
            coeff=square(coeff)
            if (sign<0 and j==11)or(sign==1 and j>=2):
                i=68935 if sign<0 else 68996+61*(j-2)
                out[i:i+61]=op("RShift",coeff,224).to_bytes(61,'little')
        step=op('RShift',p,432)
        point=op("LShift",1,272)
        pos=956
        for t in range(1,2049):
            point=op("RShift",op('Mult',point,step),272)
            if op("Eq",active[t],1):
                pos=op("Add",pos,sign)
                i=t0+30*pos
                out[i:i+30]=op("RShift",point,38).to_bytes(30,'little')
        need(pos==(1912 if sign>0 else 0),'enumeration')
def make(sp=None):
    if sp is None:sp=adapter()
    m=Meter(sp._build.h.M.PRICE)
    out=bytearray(69649)
    header(m.op,out)
    front=m.cost()
    active=table(m.op,out)
    index=m.cost()-front
    weights(m.op,out,active)
    cost=m.cost()
    need(bytes(out)==sp.initialize(),'canonical Split image mismatch')
    return dict(header=front,index=index,weights=cost-index-front,start=cost,mult=m.mult,width=m.peak,
                units=m.units,sha256=sha(out),bytes=len(out),same_as_split=True)
if __name__=='__main__':print(json.dumps(make(),sort_keys=True,indent=2))
