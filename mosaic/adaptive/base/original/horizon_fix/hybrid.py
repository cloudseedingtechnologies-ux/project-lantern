"""Horizon route selection and receiver. Builds one final packet before the first query."""
from pathlib import Path
import sys,importlib.util,functools
from collections import namedtuple
D=Path(__file__).resolve().parent
BASE=D.parent
sys.path.insert(0,str(D))
import reach,repair,moment,tensor,compact as ck,spectrum
from spectrum import need,sha,Meter,Stop,old
sys.path[:0]=[str(BASE/'orbit9'),str(BASE/'delivery9')]
import switch as orbit,negative_zero as signs
sp=orbit.split
livefile=BASE/'dense_design/deliver/live.py'
need(sha(livefile.read_bytes())=='159f214f4b8ca3c700e7ef23382dff3198541d6b30744da4d604280e118b04ca','dense adapter')
spec=importlib.util.spec_from_file_location('live10',livefile)
live=importlib.util.module_from_spec(spec);spec.loader.exec_module(live)
Plan=namedtuple('Plan','policy horizon route raw state setup reads early probe')
def rays():
    m=Meter(100000);op=m.op;ans=[]
    for a in range(17):
        for b in range(-16,17):
            if op('Eq',a,0)and op('LtE',b,0):continue
            x=a;y=op('abs',b)
            if op('Gt',op('Add',x,y),16):continue
            while op('NotEq',y,0):
                t=op('FloorDiv',x,y)
                x,y=y,op('Sub',x,op('Mult',t,y))
            if op('Eq',x,1):ans.append((a,b))
    need(tuple(ans)==moment.RAYS and len(ans)==160,'directions')
    return m.credits
@functools.lru_cache(maxsize=1)
def startup():
    bank,desc=spectrum.build()
    need(spectrum.public()==bank,'ROM')
    price=rays()
    need(desc['public']+320<=69649,'ROM size')
    return dict(factors=desc,rays=price,rich=price+desc['price'],size=desc['public']+320,mirror=live.STARTUP)
def prefix(raw,H):
    need(type(H)is int and 1<=H<=544,'declared length')
    need(type(raw)is bytes and len(raw)==ck.RAW,'input')
    if H<512:return False,4,0
    # The online path never uses this table. 259 words with 256 bits each.
    occupied=[0]*259;xs=[0]*257;ys=[0]*257;j=0
    for i in range(384):
        p=int.from_bytes(raw[7*i:7*i+3],'little')
        x=p&511;y=(p>>9)&511
        need(x<=256 and y<=256,'invalid key')
        slot=257*x+y
        k=slot>>8;mask=1<<(slot&255)
        if not (occupied[k]&mask):
            occupied[k]+=mask;j+=1
            xs[x]=ys[y]=1
    a=min(sum(xs),sum(ys))
    fail=H*(j-a)>54400+(544-H)*257
    # 13 key/structure, 3 to compute index, 3 segment/bit, 2 membership, 2 mark
    # and count, 2 marginal writes per row. 259+514 clears, 514 marginal sums.
    return fail,4+31*384+1536,3072
def make(raw,H,policy='Horizon'):
    need(policy in ('Horizon','Reach','Mirror') and type(policy)is str,'policy')
    need(type(H)is int and 1<=H<=544,'declared length')
    fee=early=reads=0
    fail=policy=='Mirror'
    if policy=='Horizon':fail,fee,reads=prefix(raw,H)
    probe=fee
    if not fail:
        items,light,cost=ck.screening(raw)
        fee+=cost;reads+=ck.RAW
        if len(items)<=ck.MAX and (policy=='Reach'or ck.eligible(len(items),light,H)):
            base=ck.finish(raw,items,light,cost)
            fee+=base.extra
            # A second complete logical read of the compressed prefix is charged.
            ev=tensor.add(base)
            reads+=512*((base.used+511)//512)+ev.public_reads
            return Plan(policy,H,'Ray',ev.seal.raw,ev.seal,fee+ev.fee,reads,False,probe)
        del items
    t=live.prepare_wire(raw,sp=sp)
    z=live.describe(t,sp=sp)
    return Plan(policy,H,'Checked',sha(raw),t,fee+z['setup'],reads+z['raw_reads']+z['public_reads'],fail,probe)
def receipt(r):
    need(type(r)is Plan,'record')
    return dict(version='Horizon1.0.1',policy=r.policy,length=r.horizon,route=r.route,
        raw=r.raw,packet=sha(r.state.packet))
def receive(raw,H,policy,packet,pin):
    need(type(packet)is bytes and type(pin)is dict and type(pin.get('length'))is int,'pin')
    r=make(raw,H,policy)
    need(receipt(r)==pin and packet==r.state.packet,'different packet or source')
    return r
def endpoint(op,t,f):
    # Monotone BF16 nearest, ignoring any saturation well above the input range.
    return reach.scatter.round_word(op,op('abs',t),t,f,True,False)[1]
def checked(t,a,b,cap=ck.CAP):
    # Run the original price-limited proof, keep its result and the earlier sign repair.
    data=sp._visit.read(t.packet,t.rom,(a,b),cap)
    y=data['outcome'];words=tuple(data['words'])
    paid=data['credits'];extra=0
    trace=data['trace'];stopped=bool(data['denied']);mask=0
    m=Meter(cap-paid)
    if y=='YES':
        rec,=trace
        x=rec['centers'];rad=rec['radius'];bits=rec['fraction'];q=rec['mask']
        words,z=signs.correct(words,x,rad,cap-paid)
        extra=z.credits
        m=Meter(cap-paid-extra);op=m.op
        if z.denied:y='HOLD';stopped=True
        else:
            try:
                for j,(u,w) in enumerate(zip(x,words,strict=True)):
                    if q&(1<<j):
                        need(w==0,'zero witness')
                        continue
                    lo=endpoint(op,op('Sub',u,rad),bits)
                    hi=endpoint(op,op('Add',u,rad),bits)
                    if op('NotEq',lo,w)or op('NotEq',hi,w):mask|=1<<j
            except Stop:y='HOLD';mask=0;words=();stopped=True
    need(paid+extra+m.credits<=cap and (bool(words)==(y=='YES')),'dense debit')
    return dict(decision=y,words=words,credits=paid+extra+m.credits,original=paid,extra=extra,
        edges=m.credits,uncertain=mask,denied=stopped,public_reads=data['rom_bytes'],
        visits=len(data['visits']),attempts=data['attempts'],endpoint_width=m.width,endpoint_mult=m.mul_width,
        stages=[] if stopped else trace)
def ask(record,a,b,cap=ck.CAP):
    need(type(record)is Plan and type(cap)is int and 0<=cap<=ck.CAP and
        type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'call')
    if record.route=='Ray':return repair.ask(record.state,a,b,cap)
    need(record.route=='Checked','dispatch')
    return checked(record.state,a,b,cap)
def response(record,a,b,cap=ck.CAP):
    return dict(binding=receipt(record),query=[a,b],cap=cap,**ask(record,a,b,cap))
