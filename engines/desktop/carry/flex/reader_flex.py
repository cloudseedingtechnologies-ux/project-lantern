"""Separate, post-grid variable-width aggregate. Does not alter the reference 64-byte implementation."""
import sys,os,math
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'rays'))
import trial_grid as g
from trial_grid import s,c,need,b,x,r,reader
from rays.bank import how,tick,ADDRESS,COUNT,make
from rom import common_read
from sources import meter
AST=c.device.compile_one(HERE/'math_ops.py')
SIZES=(64,128,256)
SHIFT=(261,161,0)
def compress(D,N,code):
    n=SIZES[code]
    if n==256:
        return (D.to_bytes(47,'little')+b''.join(v.to_bytes(47,'little',signed=True)for v in N)).ljust(256,b'\0')
    bits=(100,200)[code]
    p=max(0,max(abs(q).bit_length()for q in N)-(bits-1))
    need(0<=p<512 and 0<(D>>SHIFT[code])<1<<bits,'encoding')
    value=D>>SHIFT[code]
    for k,q in enumerate(N,1):
        j=q>>p
        need(-(1<<(bits-1))<=j<(1<<(bits-1)),'signed field')
        value|=(j%(1<<bits))<<(k*bits)
    return (value|(p<<(5*bits))).to_bytes(n,'little')
def decode(data,code):
    if code==2:
        return int.from_bytes(data[:47],'little'),tuple(int.from_bytes(data[i:i+47],'little',signed=True)for i in range(47,235,47)),0,0
    x=int.from_bytes(data,'little')
    bits=(100,200)[code]
    half=1<<(bits-1)
    return x%(2*half),tuple((((x>>(bits*i))%(2*half))^half)-half for i in range(1,5)),x>>(5*bits),SHIFT[code]
def fields(bins,h,buf):
    a,b= x.TABLE[h]
    vals=defaultdict(lambda:[0]*5)
    for (u,v),data in bins.items():
        row=vals[a*u+b*v]
        for j,z in enumerate(data):row[j]+=z
    for i in range(how(h)):
        k=(i//2+1)*(-1 if i&1 else 1)
        sums=[0]*5
        for u,v in vals.items():
            t=k*u
            exp=(common_read(buf,'high',t//64)*common_read(buf,'low',t%64)//c.BIG)+29
            for j,z in enumerate(v):sums[j]+=z*exp
        yield sums
def build(raw,buf):
    tree,info=g.w.build(raw,'Subspace')
    info=dict(**info,records=0,width=0)
    if tree[0]!=3:return tree,info
    bins,_=reader.table(raw)
    zero=int.from_bytes(tree[4:24],'little')
    keys=[i for i in x.roots(c.nz(bins))if not (zero>>i)&1]
    if not keys:return tree,info
    keys=sorted(keys,key=lambda h:(-how(h),h))[:7]
    e=sum(how(h)for h in keys)
    code=2 if e<=32 else 1 if e<=64 else 0
    size=SIZES[code]
    need(not any(tree[72:80])and not any(tree[7680:]),'empty tail')
    packet=bytearray(tree)
    packet[72]=(code<<3)|len(keys)
    packet[73:73+len(keys)]=bytes(keys)
    offset=7680
    for h in keys:
        for D,*N in fields(bins,h,buf):
            packet[offset:offset+size]=compress(D,N,code)
            offset+=size
    need(offset==7680+e*size<=15872,'capacity')
    return bytes(packet),dict(info,records=e,width=size)
def read(tree,buf,q,cap=24576,stats=True):
    need(len(tree)==15872 and len(buf)==69649 and type(cap)is int and 0<=cap<=24576,'size')
    need(type(q)is tuple and q in c.bank.ALL and all(type(z)is int for z in q),'query')
    view=x.Window(tree);top=view.slot(1)
    code=top[72]>>3
    n=top[72]&7
    m=c.Ticket(cap,buf)
    f=m.fn
    exec(r.PREFIX,f.__dict__);exec(AST,f.__dict__)
    if not stats:f.charge=meter.Meter.op.__get__(m)
    trace=[];attempts=0;words=();out='HOLD';negative=None;why='box';idx=None
    try:
        if m.op('Eq',top[0],3) and m.op('Gt',n,0):
            ray=m.lookup('ray',*q)
            pos=0
            for key in top[73:73+n]:
                if m.op('Eq',ray,key):
                    a,b=q
                    m.toll(1)
                    idx=m.op('Add',pos,buf[ADDRESS+(a+16)*33+b+16])
                    break
                m.toll(1);pos=m.op('Add',pos,buf[COUNT+key])
        if idx is None:
            z=r.read('Early',view,buf,q,cap-m.cost,stats)
            for a,n in m.t.items():z['units'][a]+=n
            z['credits']+=m.cost;z['rom_bytes']+=m.traffic;z['peak']=max(z['peak'],m.peak)
            for g in z['trace']:g['cost']+=m.cost
            if z['negative']is not None:z['negative']['cost']+=m.cost
            z.update(virtual=z['visits'],redirect=None)
            need(z['visits']==list(view.seen),'identity')
            return z
        width=SIZES[code]
        block=view.slot(16+idx*width//512)
        j=idx*width%512
        box=f.contact_box(*decode(block[j:j+width],code))
        attempts+=1
        trial,ok=f.rectangle_wide(box)
        trace.append(dict(action='bank',box=box,scale=c.BIG,words=trial,ok=ok,cost=m.cost))
        if ok:
            words=trial;out='YES';why='bank'
        else:
            tiny=f.surely_tiny(box)
            bad=tiny or f.strict(box,trial)
            negative=dict(nonzero=True,tiny=tiny,impossible=bad,cost=m.cost)
            if bad:out='IMPOSSIBLE';why='tiny'if tiny else'strict'
    except meter.Halt:why='budget'
    need(m.cost==sum(meter.PRICE[a]*v for a,v in m.t.items())<=cap,'tariff')
    return dict(status='YES'if words else'HOLD',words=words,reason=why,outcome=out,visits=list(view.seen),virtual=[],
        redirect=idx,opens=[],attempts=attempts,credits=m.cost,units=m.t,denied=m.denied,trace=trace,
        negative=negative,rom_bytes=m.traffic,mult=m.mult,peak=m.peak)
