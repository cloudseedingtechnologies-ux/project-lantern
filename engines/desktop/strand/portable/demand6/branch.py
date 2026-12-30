"""Request-time readers for the bounded, correctly sealed wire in SPEC.md.
Call Client(raw).ask(q). Each query recomputes its own box from packet bytes.
No information is transferred between queries. The independent meter runs in bill.py.
"""
from dataclasses import dataclass
import struct
import compact,kernels,arithmetic,relay
INIT_CREDITS=1316
PUBLIC_BYTES=1328
_STEPS=compact.steps()
_HALF=relay._HALF
_B=1<<328
_K=1<<274
_INV=1<<548
_ORD=1<<100
_QT=1<<134
_LEAF=15<<102
_SIZE=15872
_HEADER=struct.Struct('<HBBBB')

def _used(rows):
    return [(k,v)for k,v in enumerate(rows,-128)if v[0]!=0]

def _masks(entries):
    z=0
    t=0
    a=entries[0][1]
    for j in range(1,5):
        if all(r[j]==0 for k,r in entries):
            z=z+(1<<(j-1))
        if all(r[j]*a[0]==a[j]*r[0]for k,r in entries):
            t=t+(1<<(j-1))
    return z,t

def _empty():
    return [False]*129

def _schedule(entries):
    neg=_empty()
    pos=_empty()
    for k,r in entries:
        if k<0:neg[-k]=True
        else:pos[k]=True
    plans=[]
    for live in (neg,pos):
        ops=[]
        for t in range(128,1,-1):
            if live[t]!=0:
                a=t>>1
                b=t-a
                live[a]=True
                live[b]=True
                ops.append((t,a,b))
        ops.reverse()
        plans.append(ops)
    return plans

def _encode(entries,mask,prop,plans):
    buf=bytearray(_HEADER.pack(len(entries),mask,prop,len(plans[0]),len(plans[1])))
    for plan in plans:
        for triple in plan:buf.extend(triple)
    # Structural, fixed 101-bit fields. No large integer containing all the entries.
    w=n=0
    for k,v in entries:
        code=(k+128)|(v[0]<<9)
        for j,t in enumerate(v[1:]):code|=(t&0xfffff)<<(21+20*j)
        w|=code<<n
        n+=101
        while n>=8:
            buf.append(w&255)
            w>>=8
            n-=8
    if n:buf.append(w)
    if len(buf)>4096:raise ArithmeticError('layout overflow')
    return bytes(buf).ljust(_SIZE,b'\0')

def seal(raw,method='Branch102'):
    if method not in ('Branch102','Line102'):raise ValueError('method')
    entries=_used(relay._group(raw))
    mask,prop=_masks(entries)
    plans=_schedule(entries)if method=='Branch102'else ([],[])
    return _encode(entries,mask,prop,plans)

def _decode(data,n,l,r):
    # Byte order, page positions and fixed-field unpacking are structural.
    a=6+3*l
    b=a+3*r
    plans=(list(struct.iter_unpack('3B',data[6:a])),list(struct.iter_unpack('3B',data[a:b])))
    rows=[]
    for i in range(n):
        j,t=divmod(101*i,8)
        u=int.from_bytes(data[b+j:b+j+14],'little')>>t
        key=u&511
        values=((u>>9)&4095,*((((u>>(21+20*h))&0xfffff)^0x80000)-0x80000 for h in range(4)))
        rows.append((key,values))
    return rows,plans

def _banks():
    return [[_K]*129,[_K]*129]

def _positions(banks):
    # Pure permutation from the two signed banks to increasing key slots.
    return banks[0][:0:-1]+banks[1]

def _low(inc,neg,branch,plans,rows):
    u=inc>>382
    v=_INV//(u+1)
    banks=_banks()
    banks[0][1],banks[1][1]=(u,v)if neg else(v,u)
    for x,plan in zip(banks,plans):
        if branch:
            for t,a,b in plan:
                x[t]=(x[a]*x[b])>>274
        else:
            z=x[1]
            w=z
            for t in range(2,129):
                w=(w*z)>>274
                x[t]=w
    d=a=b=c=r=0
    power=_positions(banks)
    for key,row in rows:
        w=power[key]>>24
        d=d+w*row[0]
        a=a+w*row[1]
        b=b+w*row[2]
        c=c+w*row[3]
        r=r+w*row[4]
    return d,(a,b,c,r)

def _high(inc,neg,rows):
    u=inc>>328
    v=inc&_HALF
    h=_B
    l=0
    powers=[(h,l)]
    for _ in range(256):
        z=h*u+((h*v+l*u+((l*v)>>328))>>328)
        h=z>>328
        l=z&_HALF
        powers.append((h,l))
    if neg:powers.reverse()
    high=[0,0,0,0,0]
    low=[0,0,0,0,0]
    for k,row in rows:
        h,l=powers[k]
        for j,t in enumerate(row):
            high[j]=high[j]+h*t
            low[j]=low[j]+l*t
    return tuple((a<<328)+b for a,b in zip(high,low))

def _precise(y):
    d=y[0]
    hi=d>>328
    lo=d&_HALF
    out=[]
    for n in y[1:]:
        a=n<<312
        r=a//d
        rem=a-(((r*hi)<<328)+r*lo)
        out.append((r<<312)+((rem<<312)//d))
    return tuple(out)

def _contact(x):
    v=abs(x)
    t=(v+_ORD)>>101
    if 0<t and t<_QT and abs(v-(t<<101))<=1:
        p=max(0,t.bit_length()-9)
        if (t&((2<<p)-1))==1<<p:return t
    return 0

def _refine(d,nums,inc,neg,rows,mask,prop):
    hi=None
    xs=[]
    for j,n in enumerate(nums):
        x=(n<<228)//d
        t=_contact(x)
        if t!=0:
            g=(abs(n)<<127)-t*d
            if abs(g)>(d>>109):
                move=(g>0)-(g<0)
            elif g==0 and ((prop>>j)&1)!=0:
                move=0
            else:
                if hi is None:hi=_high(inc,neg,rows)
                D=hi[0]
                gap=(abs(hi[j+1])<<127)-(((t*(D>>328))<<328)+t*(D&_HALF))
                if abs(gap)<=(D>>512):
                    xs.append(x)
                    continue
                move=1 if gap>0 else -1
            x=(t<<101)+move
            if n<0:x=-x
        xs.append(x)
    if max(abs(xs[0]),abs(xs[1]),abs(xs[2]),abs(xs[3]))>=_LEAF:
        for j,x in enumerate(xs):
            if ((mask>>j)&1)!=0 or abs(x)>1:continue
            n=nums[j]
            if (abs(n)<<126)<=(d>>110):
                if hi is None:hi=_high(inc,neg,rows)
                n=hi[j+1]
                if (abs(n)<<126)<=(hi[0]>>513):continue
            xs[j]=1 if n>0 else -1
    return tuple(xs),hi is not None

def _step(m):return _STEPS[m-1]

def _address(q):
    return _step(abs(q)),q<0

def _mark(d,n):
    h=max(abs(n[0]),abs(n[1]),abs(n[2]),abs(n[3]))
    return d<=(h<<128) and (h<<126)<(d<<4)

def _allzero(mask):return mask==15

def _box(packet,q,method):
    first=packet[:512]
    n,mask,prop,l,r=_HEADER.unpack_from(first)
    if _allzero(mask):return (0,0,0,0),102,mask,'mask',1
    pages=(6+3*(l+r)+(101*n+7)//8+511)//512
    rows,plans=_decode(first+packet[512:512*pages],n,l,r)
    inc,neg=_address(q)
    d,nums=_low(inc,neg,method=='Branch102',plans,rows)
    if _mark(d,nums):
        return _precise(_high(inc,neg,rows)),498,mask,'marked',pages
    xs,visited=_refine(d,nums,inc,neg,rows,mask,prop)
    return xs,102,mask,'refined'if visited else'ordinary',pages

def _evaluate(x,F,mask):
    route='factor' if F==498 else'ordinary'
    vote,w,_=getattr(kernels,route)(x,mask)
    if vote=='MORE':
        w,pos,terms=arithmetic.positive(x,F,2,mask)
        if pos:vote='YES'
        elif arithmetic.negative(terms,F,2):vote='IMPOSSIBLE'
        else:vote='HOLD'
        route='uncertain' if vote=='HOLD' else'fallback'
    if vote!='YES':return relay.Answer(vote,(),route)
    return relay.Answer('YES',tuple(t+32768 if t==0 and z<0 else t for t,z in zip(w,x)),route)

@dataclass(frozen=True,init=False)
class Client:
    packet:bytes
    method:str
    def __init__(self,raw,method='Branch102',archived_packet=None):
        packet=seal(raw,method)
        if archived_packet is not None and (type(archived_packet)is not bytes or archived_packet!=packet):
            raise ValueError('archive and original input disagree')
        object.__setattr__(self,'packet',packet)
        object.__setattr__(self,'method',method)
    def ask(self,q):
        if type(q)is not int or not 1<=abs(q)<=16:raise ValueError('signed query tick')
        return _evaluate(*_box(self.packet,q,self.method)[:3])
