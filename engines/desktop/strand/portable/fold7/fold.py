"""Grid, Sieve and Fold readers for correctly sealed scalar inputs. No query cache."""
from dataclasses import dataclass
import struct
from types import FunctionType
import pairgrid as pg
from pairgrid import branch,need
NAMES=('Grid','Sieve','Fold')
SIZE=15872
_H=struct.Struct('<HBBHHH')
_D=struct.Struct('<10H')
_S=struct.Struct('<iH')
_C=struct.Struct('<HH')
def _scatter(items):
    # Stable radix on three fixed index fields. No hash of a numerical value.
    for b in (0,7,14):
        banks=[[]for _ in range(128)]
        for a in items:banks[(a[0]>>b)&127].append(a)
        items=[a for bank in banks for a in bank]
    return items
def _values(entries):
    return [(k+128,r)for k,r in entries]
def _sites(entries):
    taken=[False]*129
    for k,v in entries:taken[abs(k)]=True
    return bytes(i for i in range(1,129)if taken[i])
def _all(a,j):
    return [(v[j],i)for i,v in a],[]
def _live(a,j):
    return [(v[j],i)for i,v in a if v[j]!=0],[]
def _groups(a,j):
    cells,none=_live(a,j)
    out=[]
    one=[]
    many=[]
    t=None
    for r,k in _scatter(cells):
        if t!=r:
            t=r
            keys=[]
            out.append((t,keys))
        keys.append(k)
    for t,keys in out:
        if len(keys)==1:one.append((t,keys[0]))
        else:many.append((t,keys))
    return one,many
def _record(entries,mask,prop,method):
    keys=_sites(entries)
    a=_values(entries)
    f=(_all,_live,_groups)[NAMES.index(method)]
    sizes=[]
    body=bytearray()
    for j in range(5):
        code=_S if j else _C
        one,many=f(a,j)
        sizes.extend((len(one),len(many)))
        for t,k in one:body.extend(code.pack(t,k))
        for t,idx in many:
            body.extend(code.pack(t,len(idx)))
            body.extend(struct.pack('<%dH'%len(idx),*idx))
    length=_H.size+_D.size+len(keys)+len(body)
    need(length<=7354,'packet size')
    header=_H.pack(length,mask,prop,len(keys),128+entries[-1][0],128-entries[0][0])+_D.pack(*sizes)
    return (header+keys+bytes(body)).ljust(SIZE,b'\0')
def seal(raw,method='Fold'):
    need(method in NAMES,'method')
    entries=branch._used(branch.relay._group(raw))
    return _record(entries,*branch._masks(entries),method)
def _unpack(data,n):
    lens=_D.unpack_from(data,_H.size)
    start=_H.size+_D.size
    keys=data[start:start+n]
    p=start+n
    lanes=[]
    for j in range(5):
        c=_S if j else _C
        end=p+c.size*lens[2*j]
        single=list(c.iter_unpack(data[p:end]))
        p=end
        repeats=[]
        for _ in range(lens[2*j+1]):
            t,count=c.unpack_from(data,p)
            p+=c.size
            sites=struct.unpack_from('<%dH'%count,data,p)
            repeats.append((t,sites))
            p+=2*count
        lanes.append((single,repeats))
    need(p==int.from_bytes(data[:2],'little'),'length')
    return keys,lanes
def _dot(weights,lanes):
    totals=[]
    for singles,repeats in lanes:
        acc=0
        for t,k in singles:
            acc=acc+weights[k]*t
        for t,sites in repeats:
            subtotal=weights[sites[0]]
            for k in sites[1:]:
                subtotal=subtotal+weights[k]
            acc=acc+subtotal*t
        totals.append(acc)
    return tuple(totals)
_B=1<<328
_HALF=_B-1
def _high(inc,neg,context):
    lanes,end=context
    u=inc>>328
    v=inc&_HALF
    h=u
    l=v
    stop=max(1,end)
    top=[_B,h]
    bottom=[0,l]
    for i in range(2,stop+1):
        z=h*u+((h*v+l*u+((l*v)>>328))>>328)
        h=z>>328
        l=z&_HALF
        top.append(h)
        bottom.append(l)
    for _ in range(stop+1,257):
        top.append(0)
        bottom.append(0)
    if neg:
        top.reverse()
        bottom.reverse()
    A=_dot(top,lanes)
    B=_dot(bottom,lanes)
    return tuple((a<<328)+b for a,b in zip(A,B))
P=vars(branch).copy()
P.update(_dot=_dot,_high=_high)
P['_refine']=FunctionType(branch._refine.__code__,P)
def _box(packet,q,public,d=P,m=None):
    first=packet[:512]
    if m is not None:m.pages=1
    size,mask,prop,n,last,flip=_H.unpack_from(first)
    if d['_allzero'](mask):return (0,0,0,0),102,mask,'mask',1
    pages=(size+511)//512
    if m is not None:m.pages=pages
    keys,lanes=_unpack(first+packet[512:512*pages],n)
    inc,neg,w=pg.load(public,q,keys,m)
    y=d['_dot'](w,lanes)
    context=(lanes,flip if neg else last)
    mass=y[0]
    nums=y[1:]
    if d['_mark'](mass,nums):
        return d['_precise'](d['_high'](inc,neg,context)),498,mask,'marked',pages
    x,visited=d['_refine'](mass,nums,inc,neg,context,mask,prop)
    return x,102,mask,'refined'if visited else'ordinary',pages
def _ask(packet,q,public):
    need(type(q)is int and 1<=abs(q)<=16,'query')
    return branch._evaluate(*_box(packet,q,public)[:3])
@dataclass(frozen=True,init=False)
class Session:
    public:bytes
    def __init__(self,archived=None):
        object.__setattr__(self,'public',pg.receive(archived))
    def reader(self,raw,method='Fold',archived=None):
        return Client(self,raw,method,archived)
@dataclass(frozen=True,init=False)
class Client:
    table:Session
    packet:bytes
    def __init__(self,table,raw,method='Fold',archived=None):
        need(type(table)is Session,'session')
        data=seal(raw,method)
        if archived is not None:need(type(archived)is bytes and data==archived,'packet binding')
        object.__setattr__(self,'packet',data)
        object.__setattr__(self,'table',table)
    def ask(self,q):
        return _ask(self.packet,q,self.table.public)
