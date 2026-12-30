"""End-to-end compact arms. Structural packet tags are read from the first record."""
from types import FunctionType
import sys,struct
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import reader,fold
from reader import need,branch,pg
TABLE=reader.TABLE
NAMES=reader.NAMES
def _targets(entries):
    a=[]
    b=[]
    for k,r in entries:
        if k< -1:a.append(-k)
        elif k>1:b.append(k)
    a.reverse()
    return a,b
def _gap(targets):
    # Fixed prefix up to 11. Fill any long gap with increments of 11.
    if len(targets)==0:return []
    p=targets[-1]
    if p>11:p=11
    ops=[(i,j,1)for i,j in zip(range(2,p+1),range(1,p))]
    for t in targets:
        if t<=p:continue
        gap=t-p
        while gap>11:
            h=p+11
            ops.append((h,p,11))
            p=h
            gap=gap-11
        ops.append((t,p,gap))
        p=t
    return ops
def _choose(orig,gap):
    if len(gap)<=len(orig):return gap
    return orig
def _prefix(plan):
    n=0
    for i,t in enumerate(plan,2):
        if t[0]!=i:break
        n=n+1
    return n
def _shorter(size,capacity):return size<=capacity
def _rewrite(entries,p,d):
    size,z,t,last,flip,L,R,m,w,f=reader.HEAD.unpack_from(p)
    start=reader.HEAD.size
    plans=(list(struct.iter_unpack('3B',p[start:start+3*L])),list(struct.iter_unpack('3B',p[start+3*L:start+3*(L+R)])))
    alternative=[]
    skipped=[]
    for orig,pos in zip(plans,d['_targets'](entries)):
        choice=d['_choose'](orig,d['_gap'](pos))
        n=d['_prefix'](choice)
        alternative.append(choice)
        skipped.append(n)
    cut=bytearray(skipped)
    for ops,n in zip(alternative,skipped):
        for triple in ops[n:]:cut.extend(triple)
    cut.extend(p[start+3*(L+R):size])
    length=len(cut)+reader.HEAD.size
    capacity=((6+3*(L+R)+(101*len(entries)+7)//8+511)//512)*512
    if not d['_shorter'](length,capacity):
        return branch._encode(entries,z,t,plans),dict(reuse=1,attempt=length,nodes=L+R,prefix=0,capacity=capacity,old=L+R)
    new=reader.HEAD.pack(length|0x8000,z,t,last,flip,len(alternative[0]),len(alternative[1]),0,w,f)
    return (new+bytes(cut)).ljust(15872,b'\0'),dict(reuse=0,attempt=length,nodes=sum(map(len,alternative)),
                                                  prefix=sum(skipped),capacity=capacity,old=L+R)
def seal(raw,method='Strand'):
    e=branch._used(branch.relay._group(raw))
    p=reader._program(e,*branch._masks(e),method)
    if method==TABLE:return p
    return _rewrite(e,p,globals())[0]
def tagged(packet):return bool(packet[1]&128)
def _decode(buf,L,R,w,f):
    n=reader.HEAD.size
    prefixes=buf[n:n+2]
    n+=2
    plans=[]
    for t,k in zip((L,R),prefixes):
        stop=n+3*(t-k)
        plans.append([(i,j,1)for i,j in zip(range(2,k+2),range(1,k+1))]+list(struct.iter_unpack('3B',buf[n:stop])))
        n=stop
    _,_,lanes=reader._decode(buf,0,0,0,w,f,n)
    return plans,lanes
def _compact(packet,q,d=reader.P,m=None):
    first=packet[:512]
    if m is not None:m.pages=1
    tag,z,t,last,flip,L,R,unused,w,f=reader.HEAD.unpack_from(first)
    if d['_allzero'](z):return (0,0,0,0),102,z,'mask',1
    pages=((tag&32767)+511)//512
    if m is not None:m.pages=pages
    plans,lanes=_decode(first+packet[512:512*pages],L,R,w,f)
    inc,neg=d['_address'](q)
    powers=d['_low'](inc,neg,plans,reader._active(lanes[0]))
    y=d['_dot'](powers,lanes)
    context=(lanes,flip if neg else last)
    if d['_mark'](y[0],y[1:]):
        return d['_precise'](d['_high'](inc,neg,context)),498,z,'marked',pages
    x,high=d['_refine'](y[0],y[1:],inc,neg,context,z,t)
    return x,102,z,'refined'if high else'ordinary',pages
def box(packet,q,method,public=None):
    if method==TABLE:return reader._box(packet,q,method,public)
    if tagged(packet):return _compact(packet,q)
    return branch._box(packet,q,'Branch102')
class Client:
    __slots__=('_public','_packet','_method')
    def __init__(self,raw,method='Strand',table=None,archived=None):
        need(type(table)is fold.Session if method==TABLE else table is None,'public')
        self._public=table.public if table else None
        self._method=method
        self._packet=seal(raw,method)
        if archived is not None:need(type(archived)is bytes and self._packet==archived,'seal')
    @property
    def packet(self):return self._packet
    def ask(self,q):
        need(type(q)is int and 1<=abs(q)<=16,'query')
        return branch._evaluate(*box(self._packet,q,self._method,self._public)[:3])
