"""Trusted in-process Orbit seals, tariff, plain clock path and raw input binding.
An imported record must go through receive with independent pins. Internal objects
are local immutable results of a trusted construction. No arbitrary packet API.
"""
from pathlib import Path
from collections import namedtuple
import ast,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from powers import Meter,Stop,Lookup,public,need,sha
import kernel
METHODS=('Direct','Near','Far','Relay','Orbit')
PRICE=24576
RAW=20480
DATA=14336
SIZE=15872
_Seal=namedtuple('_Seal','packet raw_sha packet_sha n used setup plan upper supported')
def pack(rows):
    need(type(rows)in (list,tuple) and len(rows)==2048,'2048 rows')
    raw=bytearray()
    for r in rows:
        need(type(r)is tuple and len(r)==6 and all(type(x)is int and -128<=x<=128 for x in r),'row')
        raw.extend(sum((x+128)<<(9*i)for i,x in enumerate(r)).to_bytes(7,'little'))
    return bytes(raw).ljust(RAW,b'\0')

def unpack(raw):
    need(type(raw)is bytes and len(raw)==RAW and not any(raw[DATA:]),'wire')
    rows=[]
    for i in range(0,DATA,7):
        n=int.from_bytes(raw[i:i+7],'little')
        v=tuple(((n>>s)&511)-128 for s in range(0,54,9))
        need(n>>54==0 and max(v)<=128,'raw code')
        rows.append(v)
    return rows

def combine(rows):
    # Stable radix permutation of y and then x. Price two complete counting passes.
    for column in (1,0):
        bins=[[]for _ in range(257)]
        for r in rows:bins[r[column]+128].append(r)
        rows=[r for b in bins for r in b]
    out=[]
    for x,y,*v in rows:
        if out and (x,y)==out[-1][:2]:
            c=out[-1][2]
            c[0]+=1
            for i,z in enumerate(v,1):c[i]+=z
        else:out.append((x,y,[1,*v]))
    return out

def eligibility(sites):
    j=len(sites)
    x,y,_=zip(*sites)
    p=min(j,1+16*max(max(x)-min(x),max(y)-min(y)))
    # High-only reserve 1,700 plus six control credits when required.
    return p, j<=558 and 11*j+49*p+1706<=PRICE

def estimate(j):
    # 6 decodes, 6 upper checks and one top-bit check. 96 padding blocks.
    # Two counting sorts, each with 2 signed key offsets per row and two increments.
    # Price comparisons conservatively on both key fields. Count all extrema updates,
    # count advances, stream eligibility, offsets for fixed output size and dispatch.
    return 13*2048+96 + 2*(4*2048+257) + 2*2047+5*(2048-j)+j+4*j+20

def encode(sites):
    tmp=0;bits=0;buf=bytearray(len(sites).to_bytes(2,'little'))
    for x,y,(c,*v) in sites:
        row=(x&511)|((y&511)<<9)|(c<<18)
        for i,a in enumerate(v):
            row|=(a&1048575)<<(30+i*20)
        tmp|=row<<bits
        bits+=110
        n=bits//8
        buf.extend((tmp&((1<<(n*8))-1)).to_bytes(n,'little'))
        bits-=n*8;tmp>>=n*8
    if bits:buf.append(tmp)
    need(len(buf)==2+(110*len(sites)+7)//8 and len(buf)<=15*512,'summary')
    return bytes(buf).ljust(SIZE,b'\0'),len(buf)
def signed(x,k):return x-(1<<k) if x>>(k-1) else x
def decode(p):
    # Only records intersecting the contiguous occupied prefix are read.
    j=int.from_bytes(p[:2],'little')
    need(1<=j<=558,'trusted header')
    at=2;tmp=bits=0
    for _ in range(j):
        n=(110-bits+7)//8
        tmp|=int.from_bytes(p[at:at+n],'little')<<bits
        at+=n;bits+=n*8
        x=signed(tmp&511,9)
        y=signed((tmp>>9)&511,9)
        t=((tmp>>18)&4095,*(signed((tmp>>(30+i*20))&1048575,20) for i in range(4)))
        yield x,y,t
        tmp>>=110;bits-=110

class _Sites:
    """Streaming first scan. Direct alone retains its prefix if an exact-zero check is needed."""
    __slots__=('packet','n')
    def __init__(self,seal):
        self.packet=seal.packet
        self.n=seal.n
    def __len__(self):return self.n
    def __iter__(self):return decode(self.packet)

def prepare(raw):
    """Trusted construction with no query input. Unsupported streams have no packet."""
    sites=combine(unpack(raw))
    j=len(sites)
    p,plan=eligibility(sites)
    pk,n=encode(sites) if j<=558 else (b'',0)
    return _Seal(pk,sha(raw),sha(pk),j,n,estimate(j),plan,p,j<=558)
def receipt(s,method):
    need(type(s)is _Seal and method in METHODS,'seal')
    return dict(format='Orbit-1-C6',method=method,raw=s.raw_sha,packet=s.packet_sha)
class _Handle:
    __slots__=('__seal','__method')
    def __init__(self,seal,method):
        self.__seal=seal
        self.__method=method
    def request(self,a,b,cap=PRICE):
        t=ask(self.__seal,a,b,self.__method,cap)
        return dict(binding=receipt(self.__seal,self.__method),query=(a,b),cap=cap,**t)

def receive(raw,packet,method,pin):
    """Rebuild from a fresh raw wire, require separate receiver-side identity fields."""
    need(type(pin)is dict and type(packet)is bytes and type(method)is str,'binding types')
    t=prepare(raw)
    need(t.supported and t.packet==packet and receipt(t,method)==pin,'wrong input, method or artifact')
    return _Handle(t,method)

class _Unprice(ast.NodeTransformer):
    """Convert op calls for timing only. Decisions always require a metered match."""
    def visit_Call(self,n):
        self.generic_visit(n)
        if not isinstance(n.func,ast.Name)or n.func.id!='op':return n
        key=ast.literal_eval(n.args[0])
        xs=n.args[1:]
        if key in ('Add','Mult','LShift','RShift','FloorDiv','Sub','BitAnd'):
            return ast.copy_location(ast.BinOp(xs[0],getattr(ast,key)(),xs[1]),n)
        if key in ('Eq','NotEq','Gt','Lt','GtE','LtE'):
            return ast.copy_location(ast.Compare(xs[0],[getattr(ast,key)()],[xs[1]]),n)
        need(key in ('bit_length','abs','max'),'pricing key')
        if key=='bit_length':return ast.copy_location(ast.Call(ast.Attribute(xs[0],key,ast.Load()),[],[]),n)
        return ast.copy_location(ast.Call(ast.Name(key,ast.Load()),xs,[]),n)
def unpriced():
    f=HERE/'kernel.py'
    t=ast.fix_missing_locations(_Unprice().visit(ast.parse(f.read_text())))
    space={}
    exec(compile(t,str(f),'exec'),space)
    return space['run']
PLAIN=unpriced()
def validate(seal,a,b,method,cap):
    need(type(seal)is _Seal and type(method)is str and method in METHODS,'reader')
    need(type(a)is int and type(b)is int and 1<=abs(a)+abs(b)<=16,'query')
    need(type(cap)is int and 0<=cap<=PRICE,'cap')
def plain(seal,a,b,method='Orbit'):
    """Price-blind. Compare only to completed metered calls. Never deliver from a timing run."""
    validate(seal,a,b,method,PRICE)
    if not seal.supported:return 'HOLD',()
    return PLAIN(None,_Sites(seal),a,b,Lookup(public(),None),method,dict(stages=[],attempts=0))

def ask(seal,a,b,method='Orbit',cap=PRICE):
    validate(seal,a,b,method,cap)
    m=Meter(cap);rom=Lookup(public(),m)
    trace=dict(stages=[],attempts=0,bins=0)
    reason=None
    if not seal.supported:
        y,w='HOLD',()
        reason='capacity'
    else:
        try:y,w=kernel.run(m.op,_Sites(seal),a,b,rom,method,trace)
        except Stop:
            # No intermediate prediction or center leaves a denied request.
            y,w='HOLD',()
            reason=m.denied
            trace['stages']=[]
    need(m.credits<=cap and m.width<=1023 and m.mul_width<=511 and trace['attempts']<=2,'limit')
    need((y=='YES'and len(w)==4) or (y in ('HOLD','IMPOSSIBLE')and not w),'outcome')
    return dict(decision=y,words=w,credits=m.credits,visits=(seal.used+511)//512,public_reads=rom.size,loads=rom.count,
                width=m.width,mult=m.mul_width,denied=reason,units=dict(m.units),**trace)
