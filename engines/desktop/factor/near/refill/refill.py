"""Cold exact-bin extension of Trim32S. No labels or gate work at seal."""
from pathlib import Path
from functools import lru_cache
import sys,types
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'trim_s'))
import slim
from slim import trim,mirror,lens,need,meter,CODE,TICKS
HALF=328
B=1<<HALF
Q=B*B
MASK=B-1
F=498
loc=65280

def small(x,j):
    # Only for generating shared constants.
    low=x&((1<<352)-1);high=x>>352
    need(max(high.bit_length(),j.bit_length())<=511,'table mate')
    z=((high*j)<<352)+low*j
    need(z.bit_length()<=1023,'table bound')
    return z

def term(j):
    # t<=1/32. Tail after 144 is below 2*(1/32)^145 < 2^-704.
    u=1<<704
    lo=hi=u
    for i in range(144,0,-1):
        lo=u+small(lo,j)//(i*512)
        hi=u-(-small(hi,j)//(i*512))
    a=(lo-1)>>48
    need(a==(hi+1)>>48 and Q<a<2*Q,'constant')
    return a

@lru_cache(1)
def rom():
    p=mirror.parity_rom(lens.make())
    need(len(p)==69649 and not any(p[loc:69410]),'layout')
    z=b''.join(term(i).to_bytes(83,'little')for i in range(1,17))
    return p[:loc]+z+p[loc+len(z):]

def root(raw,table,g):
    """Reuse this stream's already validated groups in an isolated seal call."""
    def one(stream):
        need(stream is raw,'input')
        return g
    alias=types.SimpleNamespace(grouped=one,paired=mirror.paired)
    f=types.FunctionType(slim.build.__code__,dict(slim.build.__globals__,mirror=alias))
    return f(raw,table,True,None)

def tail(g):
    out=bytearray()
    last=-129
    for k,(count,*s) in g:
        need(last<k<=128 and 1<=count<=2048 and len(s)==4,'group')
        out.extend(bytes(k-1-last))
        if count<255:out.append(count)
        else:out.extend(b'\xff'+count.to_bytes(2,'little'))
        b=8+count.bit_length()
        sign=(1<<b)-1
        item=sum((x&sign)<<(b*i) for i,x in enumerate(s))
        out.extend(item.to_bytes((b+1)//2,'little'))
        last=k
    out.extend(bytes(128-last))
    need(len(out)<=1943,'capacity')
    return bytes(out)

def packet(first,g):
    if not first[0]&63:return first
    return (first[:512]+tail(g)).ljust(15872,b'\0')

def build(raw,table):
    g=mirror.grouped(raw)
    return packet(root(raw,table,g),g)

def unpack(buf,op):
    # 257 positional records. Pay for both count predicates and width.
    rows=[]
    p=0
    for _ in range(257):
        c=buf[p];p+=1
        if op('Eq',c,255):
            c=int.from_bytes(buf[p:p+2],'little');p+=2
        if op('Eq',c,0):
            rows.append(None);continue
        b=op('Add',8,op('bit_length',c))
        n=(b+1)//2
        v=int.from_bytes(buf[p:p+n],'little');p+=n
        s=1<<(b-1);mask=2*s-1
        # Fixed signed wire-field decoding is structural.
        rows.append((c,*((((v>>(b*i))&mask)^s)-s for i in range(4))))
    return rows

def advance(a,b,c,d,op):
    v=op('Add',op('Mult',a,d),op('Mult',b,c))
    v=op('Add',v,op('RShift',op('Mult',b,d),328))
    w=op('Add',op('Mult',a,c),op('RShift',v,328))
    return op('RShift',w,328),op('BitAnd',w,MASK)

def arithmetic(rows,step,mask,op):
    active=[i+1 for i in range(4)if not mask>>i&1]
    fields=[0,*active]
    c=op('RShift',step,328);d=op('BitAnd',step,MASK)
    a,b=B,0
    lhs=[0]*5;rhs=[0]*5
    for pos,item in enumerate(rows):
        if pos:a,b=advance(a,b,c,d,op)
        if item is None:continue
        for i in fields:
            lhs[i]=op('Add',lhs[i],op('Mult',a,item[i]))
            rhs[i]=op('Add',rhs[i],op('Mult',b,item[i]))
    numer=[0]*5
    for i in fields:numer[i]=op('Add',op('LShift',lhs[i],328),rhs[i])
    mass=numer[0]
    h=op('RShift',mass,328);l=op('BitAnd',mass,MASK)
    answer=[0]*4
    for i in active:
        y=op('LShift',numer[i],312)
        k=op('FloorDiv',y,mass)
        t=op('Add',op('LShift',op('Mult',k,h),328),op('Mult',k,l))
        r=op('Sub',y,t)
        u=op('FloorDiv',op('LShift',r,312),mass)
        answer[i-1]=op('Add',op('LShift',k,312),u)
    return tuple(answer)

def extra(tree,table,q,cap,prior,head):
    need(int.from_bytes(head[3:7],'little')>>TICKS.index(q)&1,'must be marked')
    mask=head[2]&15
    m=meter.Meter(cap,table)
    m.cost=prior['credits'];m.t=prior['units'].copy()
    op=m.op;fun=m.fn;exec(CODE,fun.__dict__)
    visits=[1,2,3,4,5]
    traces=prior['trace'].copy();calls=prior['attempts'];why=prior['negative']
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),trace=traces,
            negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
            visits=visits,opens=[],table_bytes=83*m.t['rom'],tie=prior.get('tie'))
    try:
        rows=unpack(tree[512:2560],op)
        mag=op('abs',q)
        if op('Lt',q,0):rows.reverse()
        p=loc+83*(mag-1)
        m.tick('rom')
        step=int.from_bytes(table[p:p+83],'little')
        xs=arithmetic(rows,step,mask,op)
        calls+=1
        words,ok,terms=fun.positive(xs,F,2,mask)
        traces.append(dict(action='refill',centers=xs,radius=2,fraction=F,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES','refill',words)
        no=fun.negative(terms,F,2)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE','refill') if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')

def read(tree,table,q,cap=24576):
    need(len(tree)==15872,'packet')
    head=tree[:512]
    z=slim.read(trim.View(head),table,q,cap,True)
    if z['outcome']!='HOLD' or z['denied']:return z
    return extra(tree,table,q,cap,z,head)
