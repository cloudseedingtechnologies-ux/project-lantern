"""Small query-independent root with a sorted exact detail list. Host logging is uncharged."""
from sources import a,c,packed,need,digest,meter,numeric,clock,HERE
from rom import (enc,dec,INDEX,MID,getecho,common_read,public,norm_width,echo_spec,
                 BIG,BITS,MAX,slots,common,pad)
from math import prod
import ast,struct
from functools import lru_cache
CAP=24576
E=('E31','E23','E0','D344','D128')
def compile_one(p):
    t=ast.parse(p.read_text())
    for i,f in enumerate(t.body):
        if isinstance(f,ast.FunctionDef):
            t.body[i]=meter.Instrument().visit(f)
    return compile(ast.fix_missing_locations(t),p.name,'exec')
FAST=compile_one(HERE/'fast.py')
class Bill(meter.Meter):
    def __init__(self,cap,table):
        super().__init__(cap,table)
        self.traffic=0
        exec(FAST,self.fn.__dict__)
    def toll(self,size):
        self.tick('rom')
        self.traffic+=size
    def grab(self,kind,t,m):
        buf=self.rom_bytes
        if kind in ('low','high'):
            self.toll(44)
            return common_read(buf,kind,t)
        if kind=='index':
            self.toll(2)
            need(-2048<=t<=2048,'range')
            off=INDEX+2*(t+2048)
            return dec(buf[off:off+2],False)
        if kind=='mid':
            self.toll(17)
            need(0<=t<1913,'compressed index')
            off=MID+17*t
            return dec(buf[off:off+17],False)
        if kind=='echo':
            for w in echo_spec(m):self.toll(w)
            return getecho(buf,t,m)
        raise ValueError(kind)

def tables(methods,rom):
    other=set(methods)-set(E)
    ret={}
    if set(methods)&set(E):
        v=public(rom)
        for t in set(methods)&set(E):ret[t]=v
    if 'Pack3' in other:
        import codec
        ret['Pack3']=codec.rom3()
        other.remove('Pack3')
    if other:
        import mix
        labels=set(mix.CTAGS)&other
        if labels:
            ret.update(mix.make(labels))
            other-=labels
    if other:
        import curved
        ret.update(curved.tables(other))
    return ret

def raw_bins(raw):
    need(len(raw)==20480,'stream')
    dense=[[0,0,0,0,0] for _ in range(257)]
    for k,u,v,w,y in packed.ROW.iter_unpack(raw):
        if min(k,u,v,w,y)<-128 or max(k,u,v,w,y)>128:raise ValueError('domain')
        row=dense[k+128]
        row[0]+=1;row[1]+=u;row[2]+=v;row[3]+=w;row[4]+=y
    return [(i-128,tuple(r))for i,r in enumerate(dense)if r[0]]

# Count plus key in four bytes and four two's complement fields of 20 bits.
def list_code(bins):
    body=bytearray()
    for k,(n,*s) in bins:
        need(1<=n<=2048 and -128<=k<=128 and all(abs(x)<=n*128 for x in s),'stats')
        body.extend(struct.pack('<hH',k,n))
        body.extend(enc(sum((x&1048575)<<(j*20)for j,x in enumerate(s)),10,False))
    return bytes(body)
def decode_list(buf,n):
    need(1<=n<=257 and len(buf)>=14*n,'list')
    for i in range(0,n*14,14):
        k,c=struct.unpack_from('<hH',buf,i)
        t=dec(buf[i+4:i+14],False)
        yield (k,(c,*((((t>>j)&1048575)^524288)-524288 for j in (0,20,40,60))))

@lru_cache(maxsize=2)
def layout(m):
    g=packed.grid(m)
    maxs=[max(abs(prod(k-h for h in g[:j]))for k in range(-128,129)) for j in range(m+2)]
    # All signed fields. Last three per column are width penalty, net and absolute residuals.
    def lng(x):return (x.bit_length()+8)//8
    return tuple(lng(x<<18) for x in maxs[:-1])+(lng(sum(x*y for x,y in zip(maxs,norm_width(m)))<<18),lng(maxs[-1]<<18),lng(maxs[-1]<<18))

def fold(bins,m):
    g=packed.grid(m)
    A=[[0]*5 for _ in g]
    t=[0]*5;absolute=[0]*5
    for k,row in bins:
        p=1
        for axis,h in zip(A,g,strict=True):
            for i,u in enumerate(row):axis[i]+=p*u
            p*=k-h
        for i,u in enumerate(row):t[i]+=p*u;absolute[i]+=abs(p*u)
    widths=norm_width(m)
    out=bytearray()
    for j,v in enumerate(zip(*A,strict=True)):
        radius=sum(delta*abs(x)for delta,x in zip(widths,v,strict=True))
        out.extend(b''.join(enc(x,n)for x,n in zip((*v,radius,t[j],absolute[j]),layout(m),strict=True)))
    return bytes(out)

def unfold(buf,m):
    n=sum(layout(m))
    columns=[list(slots(buf[j*n:(j+1)*n],layout(m))) for j in range(5)]
    return [v[:-3]for v in columns],*[tuple(v[h] for v in columns)for h in (-3,-2,-1)]
def charges(bins):
    full=tuple(map(sum,zip(*(tuple(map(abs,row)) for k,row in bins),strict=True)))
    zero=next((tuple(map(abs,u)) for k,u in bins if k==0),(0,)*5)
    return tuple(a-b for a,b in zip(full,zero,strict=True)),tuple(29*a for a in full)
def field3(xx):return b''.join(enc(x,3,False) for x in xx)
def scan3(buf):return tuple(slots(buf,(3,)*5,False))
def padded(blob):
    need(len(blob)<=512,'record')
    return bytes(blob).ljust(512,b'\0')
def build(t,raw,m,tab=None):
    if t=='Pack3':
        import codec
        return codec.build3(raw)
    if t not in E:
        import mix
        if t in mix.CTAGS:return mix.build(t,raw,m,tab)
        import curved
        return curved.build(t,raw,m,tab)
    bins=raw_bins(raw)
    n=len(bins)
    flags=t.startswith('E')
    sparse=flags and n<=int(t[1:])
    listing=list_code(bins)
    r128,rhi=charges(bins)
    header=enc(n,2,False)+field3(r128)+field3(rhi)
    need(len(header)==32,'header')
    core=fold(bins,m) if flags else b''
    if sparse:
        out=padded(header+listing)+padded(core)
    elif not flags and n<=31:out=padded(header+listing)
    else:
        out=padded(header+core)+listing
    return out.ljust(31*512,b'\0')
def seal_many(raw,m,methods,tables):
    out={};elapsed={}
    for t in sorted(methods):
        start=clock()
        out[t]=build(t,raw,m,tables[t])
        elapsed[t]=clock()-start
    return out,elapsed

class Reader:
    def __init__(self,t,rom,q,m,tree,cap,instr=Bill):
        need(type(q)is int and 1<=abs(q)<=16 and m in (6,7)and len(rom)==MAX and len(tree)==15872,'parameters')
        need(type(cap)is int and 0<=cap<=CAP,'budget')
        self.t=t;self.q=q;self.m=m;self.tree=tree
        self.met=instr(cap,rom)
        self.f=self.met.fn
        self.reads=[];self.trace=[];self.tries=0
        self.status='HOLD'
        self.words=()
        self.negative=None
    def get(self,i):
        need(1<=i<=31 and i not in self.reads and len(self.reads)<15,'read count')
        self.reads.append(i)
        return memoryview(self.tree)[(i-1)*512:i*512]
    def detail(self,n):
        # The packed bytes stay live through the possible wide retry.
        count=(n*14+511)//512
        return b''.join(self.get(i)for i in range(2,2+count))
    def vote(self,box,stage,scale):
        need(self.tries<10,'attempt budget')
        self.tries+=1
        w,ok=self.f.rectangle_wide(box) if scale==BIG else self.f.rectangle(box)
        self.trace.append(dict(action=stage,box=box,scale=scale,words=w,ok=ok,cost=self.met.cost))
        if ok:
            self.status='YES'
            self.words=w
        return ok
    def high(self,listing,n,r):
        box=self.f.high(self.met.grab,decode_list(listing,n),self.q,r)
        if self.vote(box,'wide',BIG):return
        nz=self.f.nonempty(r)
        impossible=self.f.exclude(box,self.trace[-1]['words'],nz)
        self.negative=dict(rule='nearest_midpoint_lower_or_subnormal',nonzero=bool(nz),impossible=impossible,cost=self.met.cost)
        if impossible:self.status='IMPOSSIBLE'
    def original(self):
        root=self.get(1)
        n=dec(root[:2],False)
        r128=scan3(root[2:17])
        rhi=scan3(root[17:32])
        self.met.tick('Compare')
        if self.t in ('D344','D128'):
            listing=root[32:] if n<=31 else self.detail(n)
            if self.t=='D128':
                self.vote(self.f.exact_mid(self.met.grab,decode_list(listing,n),self.q,r128),'detail',1<<129)
            else:self.high(listing,n,rhi)
            return
        sparse=n<=int(self.t[1:])
        if sparse:
            listing=root[32:]
            if self.vote(self.f.exact_mid(self.met.grab,decode_list(listing,n),self.q,r128),'sparse',1<<129):return
            core=self.get(2)
        else:core=root[32:]
        if self.vote(self.f.echo(self.met.grab,self.q,self.m,unfold(core,self.m)),'echo',1<<128):return
        if not sparse:
            listing=self.detail(n)
            if self.vote(self.f.exact_mid(self.met.grab,decode_list(listing,n),self.q,r128),'detail',1<<129):return
        self.high(listing,n,rhi)

    def run(self):
        try:
            self.original()
            reason=self.trace[-1]['action'] if self.status=='YES' else self.status.lower()
        except meter.Halt:reason='budget'
        return dict(status='YES'if self.words else 'HOLD',outcome=self.status,words=self.words,visits=self.reads,
            attempts=self.tries,opens=[],trace=self.trace,reason=reason,denied=self.met.denied,negative=self.negative,
            credits=self.met.cost,units=self.met.t,table_bytes=self.met.traffic)
def read(t,tables,q,m,tree,cap=CAP):
    if t=='Pack3':
        import codec
        return codec.read3(t,tables[t],q,m,tree,cap)
    if t not in E:
        import mix
        if t in mix.CTAGS:return mix.read(t,tables[t],q,m,tree,cap)
        import curved
        return curved.read(t,tables[t],q,m,tree,cap)
    return Reader(t,tables[t],q,m,tree,cap).run()
