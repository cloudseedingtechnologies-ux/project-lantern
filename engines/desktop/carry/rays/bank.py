"""Precise exception bank. Up to 128 Q344 aggregate enclosures, chosen by structural zeros."""
from pathlib import Path
import sys,math
from collections import defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import extension as x
from extension import s,w,c,r,reader,TABLE,need
from factors import first
from rom import common_read
from sources import meter
ADDRESS=50000
COUNT=ADDRESS+1089
WMAX=1<<99
AST=c.device.compile_one(HERE/'kernel.py')
def how(ray):
    u,v=TABLE[ray]
    return 2*(16//(abs(u)+abs(v)))
def tick(ray,k):
    u,v=TABLE[ray];a=(k//2+1)*(-1 if k&1 else 1)
    return u*a,v*a
def make():
    buf=bytearray(c.make())
    need(not any(buf[ADDRESS:]),'free ROM')
    valid=set()
    for ray in range(160):
        buf[COUNT+ray]=how(ray)
        for k in range(how(ray)):
            a,b=tick(ray,k)
            valid.add((a,b));buf[ADDRESS+(a+16)*33+b+16]=k
    need(valid==set(c.bank.ALL)and sum(sorted(map(how,range(160)),reverse=True)[:7])==126,'alphabet')
    return bytes(buf)
def one(bins,u,v,m,table):
    # Aggregate by primitive projections before forming any numerical answer.
    # Here bins is the grouped array of physical counts and four signed sums.
    parts=defaultdict(lambda:[0]*5)
    for (a,b),vec in bins.items():
        row=parts[u*a+v*b]
        for j,t in enumerate(vec):row[j]+=t
    bytecode=bytearray()
    for i in range(m):
        d=(i//2+1)*(-1 if i&1 else 1)
        sums=[0]*5
        for j,group in parts.items():
            z=j*d
            a=common_read(table,'high',z>>6)
            b=common_read(table,'low',z&63)
            v=((a*b)>>344)+29
            for k,y in enumerate(group):sums[k]+=v*y
        D,*N=sums
        shift=max(0,max(abs(q).bit_length()for q in N)-99)
        code=D>>261
        need(0<code<1<<100 and shift<=269,'mass or exponent')
        for k,y in enumerate(N,1):
            q=y>>shift
            need(-WMAX<=q<WMAX,'field')
            code|=(q%(1<<100))<<(100*k)
        bytecode.extend((code|(shift<<500)).to_bytes(64,'little'))
    return bytecode,len(parts)
def build(raw,table):
    base,k=w.build(raw,'Subspace')
    k.update(candidates=0,stored=0,rays='',extra_bytes=0,terms_alt=0,factors_alt=0,entries=0,bank_estimate=0)
    if base[0]!=3:return base,k
    bins,_=reader.table(raw)
    P=c.nz(bins)
    zero=int.from_bytes(base[4:24],'little')
    which=sorted((h for h in x.roots(P)if not (zero>>h)&1),key=lambda j:(-how(j),j))
    if not which:return base,k
    need(not any(base[72:80])and not any(base[7680:]),'free')
    selected=which[:7]
    packet=bytearray(base)
    packet[72]=len(selected);packet[73:73+len(selected)]=bytes(selected)
    at=7680
    for ray in selected:
        m=how(ray)
        blob,n=one(bins,*TABLE[ray],m,table)
        # Isolated cost estimate from already grouped bins. 10 per key includes
        # 2 products + 1 sum and 5 accumulations. 35 per projected bin includes
        # a signed scale, two index ops, two ROM loads, wide product + shift,
        # add 29 and five scaled accumulations. 32 per row allows normalization.
        k['bank_estimate']+=10*len(bins)+m*(35*n+32)
        k['terms_alt']+=n;k['entries']+=m
        packet[at:at+len(blob)]=blob
        at+=len(blob)
    k.update(candidates=len(which),stored=len(selected),rays=' '.join(map(str,selected)),extra_bytes=at-7680)
    need(at<=15872 and at==7680+64*k['entries'],'tail')
    return bytes(packet),k
def decode(data):
    val=int.from_bytes(data,'little')
    return val%(1<<100),tuple((((val>>(100*k))%(1<<100))^WMAX)-WMAX for k in range(1,5)),val>>500
def read(tree,buf,q,cap=24576,stats=True):
    need(len(tree)==15872 and len(buf)==69649 and type(cap)is int and 0<=cap<=24576,'size')
    need(type(q)is tuple and q in c.bank.ALL and all(type(z)is int for z in q),'query')
    view=x.Window(tree);top=view.slot(1)
    m=c.Ticket(cap,buf)
    f=m.fn
    exec(r.PREFIX,f.__dict__);exec(AST,f.__dict__)
    if not stats:f.charge=meter.Meter.op.__get__(m)
    trace=[];attempts=0;words=();out='HOLD';negative=None;why='box';idx=None
    try:
        if m.op('Eq',top[0],3) and m.op('Gt',top[72],0):
            ray=m.lookup('ray',*q)
            pos=0
            for key in top[73:73+top[72]]:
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
        block=view.slot(16+idx//8)
        j=64*(idx%8)
        box=f.bankbox(*decode(block[j:j+64]))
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
if __name__=='__main__':
    buf=make()
    gen,key=w.matrix('transfer')
    for n,fam,p,qs in gen.generate(key):
        if fam!='masked':continue
        tree,meta=build(reader.pack(p),buf)
        print(meta)
        for q in qs:
            event=read(tree,buf,q);result=x.judge(event,s.oracle.reference(p,q))
            print(n,q,event['redirect'],result['verdict'],result['credits'],event['units'],result['visits'])
        break
