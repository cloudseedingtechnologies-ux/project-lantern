"""Compact grouped coefficients, optional exact rational links and two power supplies."""
from pathlib import Path
from dataclasses import dataclass
from types import FunctionType
import sys,struct
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'fold7'))
import fold
from fold import need,branch,pg
NAMES=('Local','Strand','StrandGrid')
TABLE='StrandGrid'
HEAD=struct.Struct('<HBBHHBBBBB')
WIDE=struct.Struct('<HH4i')
ADDRESS=struct.Struct('<HH')
COUNT=struct.Struct('<BB')
VALUE=struct.Struct('<hB')
LINK=struct.Struct('<Bii')
def _split(entries):
    regular=[]
    extra=[]
    for k,v in entries:
        if k==128 or v[0]>=256:extra.append((k+128,v))
        else:regular.append((k+128,v))
    return regular,extra
def _sites(entries):
    commons,wide=_split(entries)
    index=[None]*257
    for k,r in commons:index[k]=r
    return commons,wide,[r for k,r in entries],index
def _pick(sources,allrows,j,n,first):
    # Deliberately bounded scan. Null or a ratio to an earlier direct column.
    if n<8:return None
    a=first[j]
    for i,w in sources:
        if n!=w:continue
        b=first[i]
        if b==0:continue
        if all(x[i]*a==x[j]*b for x in allrows):return i,a,b
    return None
def _buckets(pairs):
    previous=524288
    seq=[]
    for t,i in fold._scatter(pairs):
        if t!=previous:
            slots=[]
            seq.append((t,slots))
            previous=t
        slots.append(i)
    singles=[];multiple=[]
    for t,l in seq:
        if len(l)==1:singles.append((t,l[0]))
        else:multiple.append((t,bytes(l)))
    return singles,multiple
def _mkhdr(entries,mask,prop,method):
    if method==TABLE:return fold._sites(entries),([],[])
    return b'',branch._schedule(entries)
def _program(entries,z,t,method):
    need(method in NAMES,'reader')
    mags,plans=_mkhdr(entries,z,t,method)
    payload=bytearray(mags)
    for plan in plans:
        for triple in plan:payload.extend(triple)
    normal,wide,rows,index=_sites(entries)
    for k,r in wide:payload.extend(WIDE.pack(k,*r))
    sources=[]
    aliases=0
    for j in range(5):
        code=VALUE if j else COUNT
        cells=[(v[j],k) for k,v in normal if v[j]!=0] if j else [(v[j],k)for k,v in normal]
        link=None
        if j and method!='Local':
            first=index[cells[0][1]] if cells else rows[0]
            link=_pick(sources,rows,j,len(cells),first)
        if link is not None:
            aliases=aliases+(1<<j)
            payload.extend(LINK.pack(*link))
            continue
        sources.append((j,len(cells)))
        one,groups=_buckets(cells)
        payload.extend(ADDRESS.pack(len(one),len(groups)))
        for v,k in one:payload.extend(code.pack(v,k))
        for v,l in groups:
            payload.extend(code.pack(v,len(l)-1))
            payload.extend(l)
    length=len(payload)+HEAD.size
    data=HEAD.pack(length,z,t,128+entries[-1][0],128-entries[0][0],len(plans[0]),len(plans[1]),len(mags),len(wide),aliases)+payload
    need(len(wide)<=9 and length<=4608,'storage')
    return data.ljust(15872,b'\0')
def seal(raw,method='Strand'):
    entries=branch._used(branch.relay._group(raw))
    return _program(entries,*branch._masks(entries),method)
def _decode(buf,L,R,M,W,linked,start=HEAD.size):
    p=start+M
    mags=buf[start:p]
    b=p+3*L
    end=b+3*R
    plans=(list(struct.iter_unpack('3B',buf[p:b])),list(struct.iter_unpack('3B',buf[b:end])))
    p=end+W*WIDE.size
    extra=list(WIDE.iter_unpack(buf[end:p]))
    ops=[];links=[]
    for j in range(5):
        if linked>>j&1:
            links.append((j,*LINK.unpack_from(buf,p)))
            p+=LINK.size
            ops.append(([],[]))
            continue
        code=VALUE if j else COUNT
        n,m=ADDRESS.unpack_from(buf,p)
        p+=ADDRESS.size
        edge=p+n*code.size
        one=list(code.iter_unpack(buf[p:edge]))
        p=edge
        for row in extra:one.append((row[j+1],row[0]))
        groups=[]
        for _ in range(m):
            v,k=code.unpack_from(buf,p)
            p+=code.size
            groups.append((v,buf[p:p+k+1]))
            p+=k+1
        ops.append((one,groups))
    need(p==(int.from_bytes(buf[:2],'little')&32767),'parse')
    return mags,plans,(ops,links)
def _close(y,links):
    # Link only to a direct lane. A signed divisor is valid as the quotient is exact.
    vals=[a for a in y]
    for j,i,a,b in links:vals[j]=(vals[i]*a)//b
    return tuple(vals)
def _dot(w,lanes):
    ops,links=lanes
    return _close(_plain(w,ops),links)
_plain=fold._dot
def _active(ops):
    one,many=ops[0]
    return [k for t,k in one]+[k for t,slots in many for k in slots]
_INV=branch._INV
_banks=branch._banks
_positions=branch._positions
def _low(inc,neg,plans,active):
    u=inc>>382
    v=_INV//(u+1)
    banks=_banks()
    banks[0][1],banks[1][1]=(u,v)if neg else(v,u)
    for x,plan in zip(banks,plans):
        for t,a,b in plan:
            x[t]=(x[a]*x[b])>>274
    w=_positions(banks)
    for k in active:w[k]=w[k]>>24
    return w
P=vars(branch).copy()
P.update(_dot=_dot,_low=_low,_close=_close,_plain=_plain)
P['_refine']=FunctionType(branch._refine.__code__,P)
P['_high']=FunctionType(fold._high.__code__,P)
def _box(packet,q,method,public=None,d=P,m=None):
    first=packet[:512]
    if m is not None:m.pages=1
    length,z,t,last,flip,L,R,M,W,linked=HEAD.unpack_from(first)
    if d['_allzero'](z):return (0,0,0,0),102,z,'mask',1
    pages=(length+511)//512
    if m is not None:m.pages=pages
    mags,plans,lanes=_decode(first+packet[512:512*pages],L,R,M,W,linked)
    if method==TABLE:
        inc,neg,weights=pg.load(public,q,mags,m)
    else:
        inc,neg=d['_address'](q)
        weights=d['_low'](inc,neg,plans,_active(lanes[0]))
    y=d['_dot'](weights,lanes)
    context=(lanes,flip if neg else last)
    if d['_mark'](y[0],y[1:]):
        return d['_precise'](d['_high'](inc,neg,context)),498,z,'marked',pages
    x,visited=d['_refine'](y[0],y[1:],inc,neg,context,z,t)
    return x,102,z,'refined'if visited else'ordinary',pages
@dataclass(frozen=True,init=False)
class Client:
    public:bytes|None
    method:str
    packet:bytes
    def __init__(self,raw,method='Strand',table=None,archived=None):
        if method==TABLE:need(type(table)is fold.Session,'public session')
        else:need(table is None,'local does not use a table')
        p=seal(raw,method)
        if archived is not None:need(type(archived)is bytes and p==archived,'wire binding')
        object.__setattr__(self,'packet',p)
        object.__setattr__(self,'method',method)
        object.__setattr__(self,'public',table.public if table else None)
    def ask(self,q):
        need(type(q)is int and 1<=abs(q)<=16,'query')
        return branch._evaluate(*_box(self.packet,q,self.method,self.public)[:3])
