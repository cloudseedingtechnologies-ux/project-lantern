"""Duet. Build the entire 32-address packet once, without any knowledge of the requests.
Shared core packet, gate, coefficient encoder, low and high arithmetic from Strand.
Only Client and Session authorize a new seal. Internal functions assume verified data.
"""
import sys,struct
from pathlib import Path
from dataclasses import dataclass
from types import FunctionType
H=Path(__file__).resolve().parent
R=H.parent
sys.path.insert(0,str(R/'strand7'))
import reader
from reader import need,branch,fold,pg
import eager_bill,zero102
NAMES=('Solo','Duet','DuetLocal','Parity','Choose')
B=1<<328
MASK=B-1

def _parents(top,bot,inc,end):
    # If both signs need a high walk, extend only across previously absent powers.
    if len(top)==0:
        top.append(B)
        bot.append(0)
        top.append(inc>>328)
        bot.append(inc&MASK)
    u,v=top[1],bot[1]
    stop=max(1,end)
    h,l=top[-1],bot[-1]
    for i in range(len(top),stop+1):
        z=h*u+((h*v+l*u+((l*v)>>328))>>328)
        h=z>>328
        l=z&MASK
        top.append(h)
        bot.append(l)
    return [*top,*[0 for i in range(len(top),257)]],[*bot,*[0 for i in range(len(bot),257)]]

def _join(A,D):
    return tuple((a<<328)+b for a,b in zip(A,D))

def _parities(rows,mags):
    # Sign-sum and sign-difference rows for low powers. Row zero gets its exact factor of two.
    even=[]
    odd=[]
    for k in mags:
        p=rows[128+k]
        n=rows[128-k]
        even.append((k,tuple(a+b for a,b in zip(p,n))))
        odd.append((k,tuple(a-b for a,b in zip(p,n))))
    central=tuple(a<<251 for a in rows[128])
    return even,odd,central

def _groups(fields):
    return [fold._groups(fields,j)for j in range(5)]

def _pair_weights(w,mags):
    a=[0 for _ in range(129)]
    b=[0 for _ in range(129)]
    for i in mags:
        u=w[128+i]
        v=w[128-i]
        a[i]=u+v
        b[i]=u-v
    return a,b

def _combine(E,O,C):
    s=tuple(a+c for a,c in zip(E,C))
    return tuple((a-b)>>1 for a,b in zip(s,O)),tuple((a+b)>>1 for a,b in zip(s,O))

def _cost(groups):
    # Structural list lengths, with explicit arithmetic when selecting.
    n=0
    for one,many in groups:
        n=n+len(one)*3
        for _,items in many:
            n=n+(len(items)+2)
    return n

def _pick(ops,links,even,odd,mags):
    # A direct call costs twice the grouped dot, links included. Parity has 25 extra operations per pair.
    a=(_cost(ops)+10*len(links))*2
    b=_cost(even)+_cost(odd)+2*len(mags)+25
    return b<a

def _emit(out,m,neg,mask,marked,centers):
    off=(m-1)*512+(0 if neg else 256)
    out[off]=mask
    out[off+1]=marked
    for idx,x in enumerate(centers):
        k=off+2+63*idx
        out[k:k+63]=x.to_bytes(63,'little',signed=True)

def _coupled(d):
    # Rebind once per stream. State lasts for one absolute query magnitude.
    top=[];bot=[]
    s=d.copy()
    def high(inc,neg,context):
        lanes,end=context
        A,D=s['_parents'](top,bot,inc,end)
        if neg:
            A.reverse()
            D.reverse()
        return s['_join'](s['_dot'](A,lanes),s['_dot'](D,lanes))
    s['_high']=high
    s['_refine']=FunctionType(d['_refine'].__code__,s)
    return s,top,bot

PLAIN=dict(reader.P,_parents=_parents,_join=_join,_pair_weights=_pair_weights,_combine=_combine,
           _parities=_parities,_pick=_pick,_groups=_groups,_cost=_cost)
def _run(packet,method,table,rows,d=PLAIN,trace=None):
    meter=None if trace is None else trace.m
    output=bytearray(15872)
    z=reader.HEAD.unpack_from(packet)
    size,mask,prop,last,flip,L,R,M,W,flags=z
    if d['_allzero'](mask):
        for t in range(0,8192,256):output[t]=15
        return bytes(output)
    mags,_,lanes=reader._decode(packet,L,R,M,W,flags)
    if method=='Solo':
        for j in range(1,17):
            for neg,q in zip((True,False),(-j,j)):
                x,F,_,stage,pages=reader._box(packet,q,reader.TABLE,table,d,meter)
                _emit(output,j,neg,mask,F==498,x)
                if trace is not None:trace.solo(q,stage,flip if neg else last)
        return bytes(output)
    parity=False
    if method in ('Parity','Choose'):
        P,N,central=d['_parities'](rows,mags)
        even=d['_groups'](P)
        odd=d['_groups'](N)
        parity=method=='Parity' or d['_pick'](*lanes,even,odd,mags)
        if trace is not None:trace.parity(even,odd,parity)
    if method=='DuetLocal':
        plans=d['_schedule']([(j,())for j in mags])[1]
        powers=(plans,plans)
        active=[128]+[128+j for j in mags]+[128-j for j in mags]
        if trace is not None:trace.planning(len(plans))
    s,top,bot=_coupled(d)
    for j in range(1,17):
        top.clear()
        bot.clear()
        if method=='DuetLocal':
            inc,_=s['_address'](j)
            w=s['_low'](inc,False,powers,active)
        else:
            inc,_,w=pg.load(table,j,mags,meter)
        if parity:
            a,b=s['_pair_weights'](w,mags)
            values=s['_combine'](s['_plain'](a,even),s['_plain'](b,odd),central)
        else:
            values=(s['_dot'](w[::-1],lanes),s['_dot'](w,lanes))
        for neg,y in zip((True,False),values):
            ctx=lanes,flip if neg else last
            mark=s['_mark'](y[0],y[1:])
            if mark:
                stage='marked'
                x=s['_precise'](s['_high'](inc,neg,ctx))
            else:
                x,refined=s['_refine'](y[0],y[1:],inc,neg,ctx,mask,prop)
                stage='refined'if refined else'ordinary'
            _emit(output,j,neg,mask,mark,x)
            if trace is not None:trace.observe(j,neg,stage,len(top))
    return bytes(output)

def _start(raw,method,table):
    need(method in NAMES and (table is None if method=='DuetLocal'else type(table)is bytes and len(table)==pg.SIZE),'design')
    rows=branch.relay._group(raw)
    e=branch._used(rows)
    packet=reader._program(e,*branch._masks(e),reader.TABLE)
    return _run(packet,method,table,rows)

@dataclass(frozen=True,init=False)
class Session:
    public:bytes
    def __init__(self,archived=None):
        object.__setattr__(self,'public',pg.receive(archived))

@dataclass(frozen=True,init=False)
class Client(zero102.SignedReceiver):
    def __init__(self,raw,method='Duet',session=None,archived=None):
        if method=='DuetLocal':need(session is None,'small image')
        else:need(type(session)is Session,'verified table session')
        data=_start(raw,method,None if session is None else session.public)
        if archived is not None:need(type(archived)is bytes and data==archived,'packet binding')
        object.__setattr__(self,'packet',data)
    def paid(self,q,cap=24576):
        return eager_bill.measure(self.packet,q,cap)
