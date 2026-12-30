"""Uniform public budget optimization using exact corrections at shared products."""
from dataclasses import dataclass
from pathlib import Path
from types import FunctionType
from collections import defaultdict
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stride as S
from stride import need, bill, gate, branch, part, advance, UNIT

SLOTS=618
WIDTH=84
DIR=16*256*4
COST_BYTES=SLOTS*WIDTH+DIR+1328

def design():
    """Offline choice of structural wiring. Only the 16x255 scalar grid enters."""
    edges=defaultdict(list)
    for m in range(1,17):
        for t in range(2,257):
            edges[m*t].append(m-1)
    hits=[0]*16
    assigned={}
    for j in range(1,SLOTS+1):
        weights=[1<<(255-h) for h in hits]
        target=max(edges,key=lambda k:sum(weights[i]for i in edges[k]))
        assigned[target]=j
        for i in edges.pop(target):
            hits[i]+=1
    directory=bytearray(DIR)
    first=set()
    for m in range(1,17):
        for t in range(2,257):
            slot=assigned.get(m*t)
            if slot is None:
                continue
            value=-slot if slot not in first else slot
            first.add(slot)
            u=((m-1)*256+t-1)*4
            directory[u:u+4]=value.to_bytes(4,'little',signed=True)
    return bytes(directory)


@dataclass(frozen=True)
class Table:
    policy='Common'
    directory: bytes
    anchors: bytes
    size: int
    startup: int
    hits: tuple
    max_correction: int
    multiplier: int
    width: int
    setup_public_loads: int


def initialize(layout):
    """Canonical public ROM builder. layout is the certified, fixed address wiring."""
    need(len(layout)==DIR and COST_BYTES<=69649,'size')
    m=gate.Meter(10**7)
    op=m.op
    directory=bytearray(layout)
    bank=bytearray(WIDTH*SLOTS)
    max_delta=0
    coverage=[]
    ctr=0
    fetched=0
    for i,inc in enumerate(branch._STEPS):
        m.debit('rom')
        fetched+=83
        step=x=part(op,inc)
        count=0
        for t in range(2,257):
            x=advance(op,x,step)
            p=(i*256+t-1)*4
            m.debit('rom')
            fetched+=4
            code=int.from_bytes(directory[p:p+4],'little',signed=True)
            if op('Eq',code,0):
                continue
            if op('Lt',code,0):
                slot=op('USub',code)
                bank[(slot-1)*WIDTH:slot*WIDTH]=S.encode(x)
                delta=0
                ctr+=1
            else:
                slot=code
                m.debit('rom')
                fetched+=84
                h,l=S.read(bank,slot-1)
                need(op('Eq',x[0],h),'upper limb agreement')
                delta=op('Sub',x[1],l)
                need(op('LtE',-2097152,delta) and op('Lt',delta,2097152),'signed correction')
                max_delta=max(max_delta,abs(delta))  # audit metadata only
            # Fixed field packing, two's complement signed 22-bit upper field.
            directory[p:p+4]=((delta<<10)|slot).to_bytes(4,'little',signed=True)
            count+=1
        coverage.append(count)
    need(ctr==SLOTS and min(coverage)>=141,'coverage')
    return Table(bytes(directory),bytes(bank),COST_BYTES,branch.INIT_CREDITS+m.credits,tuple(coverage),
                 max_delta,m.mul_width,m.width,fetched)


def walk(inc, neg, rows, key, table, meter, traffic):
    need(isinstance(traffic,list),'meter')
    def fetch(count):
        meter.debit('rom')
        traffic.append(count)
    op=meter.op
    step=part(op,inc)
    powers=[None]*257
    powers[0],powers[1]=UNIT,step
    active=[0]*257
    for k,values in rows:
        active[k]=1
    if neg:
        active.reverse()
    todo=[]
    for t in range(256,1,-1):
        if op('Eq',active[t],0):
            continue
        p=(key*256+t-1)*4
        fetch(4)
        code=int.from_bytes(table.directory[p:p+4],'little',signed=True)
        slot=code&1023  # fixed packed fields
        delta=code>>10
        if op('Eq',slot,0):
            active[t-1]=1
            todo.append(t)
        else:
            fetch(84)
            h,l=S.read(table.anchors,slot-1)
            powers[t]=h,op('Add',l,delta)
    for t in reversed(todo):
        powers[t]=advance(op,powers[t-1],step)
    if neg:
        powers.reverse()
    return [powers[k]for k,row in rows]


def high(inc, neg, rows, key, table, meter, traffic):
    values=walk(inc,neg,rows,key,table,meter,traffic)
    op=meter.op
    upper=[0]*5
    lower=[0]*5
    for (h,l),(_,row) in zip(values,rows,strict=True):
        for j,t in enumerate(row):
            upper[j]=op('Add',upper[j],op('Mult',h,t))
            lower[j]=op('Add',lower[j],op('Mult',l,t))
    return tuple(op('Add',op('LShift',a,328),b)for a,b in zip(upper,lower,strict=True))


def charged(packet,q,table,method='Branch102',cap=24576):
    traffic=[]
    def bind(m):
        d=bill.bind(m)
        def apply(inc,neg,rows):
            return high(inc,neg,rows,abs(q)-1,table,m,traffic)
        d['_high']=apply
        return d
    fn=FunctionType(bill.charged.__code__,dict(vars(bill),bind=bind))
    out=fn(packet,q,method,cap)
    out['rom_bytes']+=sum(traffic)-83*len(traffic)
    out['anchor_reads']=traffic.count(84)
    return out
