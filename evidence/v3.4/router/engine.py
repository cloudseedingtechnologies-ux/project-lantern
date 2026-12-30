"""P, a cross-page key tree, and X, its independent direct-access policy."""
from pathlib import Path
import sys,ast
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'old'))
import regulated,meter,numeric,group,pilot
import packed
from packed import need,ROW,NODE,PAGE,grid,encode,decode,plan,wire,digest
from meter import Meter,Halt,PRICE
from pilot import CAP,NODES,OPENS,GATES
def compile_fine():
    f=ROOT/'fine.py'
    ast0=ast.parse(f.read_text())
    for i,n in enumerate(ast0.body):
        if isinstance(n,ast.FunctionDef):ast0.body[i]=meter.Instrument().visit(n)
    return compile(ast.fix_missing_locations(ast0),'fine.py','exec')
KERNEL=compile_fine()
def bounds(s):
    need(0<=s<8,'shard')
    return range(32*s-128,32*s-96 if s<7 else 129)
def pack_shard(cols,s):
    out=bytearray()
    for k in bounds(s):
        n,*sums=cols[k+128]
        need(0<=n<=2048 and len(sums)==4,'count')
        out.extend(n.to_bytes(2,'little'))
        for t in sums:
            need(-128*n<=t<=128*n,'mass')
            out.extend(t.to_bytes(3,'little',signed=True))
    need(len(out)<=NODE,'layout')
    return bytes(out).ljust(NODE,b'\0')
def unpack_shard(b,s):
    need(len(b)==NODE,'one record')
    off=0
    for k in bounds(s):
        n=int.from_bytes(b[off:off+2],'little')
        vs=tuple(int.from_bytes(b[j:j+3],'little',signed=True)for j in range(off+2,off+14,3))
        yield k,(n,*vs)
        off+=14
    need(not any(b[off:]),'padding')
def key_count(raw):
    t=[[0]*5 for _ in range(257)]
    for k,*v in ROW.iter_unpack(raw):
        u=t[k+128]
        for j,x in enumerate((1,*v)):u[j]+=x
    return t
def merge_pair(left,right,s):
    # A whole group for a key is now available. Never drop the mass of a zero-sum group.
    buf=bytearray()
    for (k,x),(h,y)in zip(unpack_shard(left,s),unpack_shard(right,s),strict=True):
        need(k==h,'keys')
        t=[u+v for u,v in zip(x,y,strict=True)]
        buf.extend(t[0].to_bytes(2,'little'))
        for b in t[1:]:buf.extend(b.to_bytes(3,'little',signed=True))
    return bytes(buf).ljust(NODE,b'\0')
def summarize(ranges,m):
    v=[0]*(5*(m+3));g=grid(m);groups=0
    for s,b in ranges:
        for k,col in unpack_shard(b,s):
            if not col[0]:continue
            groups+=1;p=1
            for i,h in enumerate(g):
                for j,x in enumerate(col):v[5*i+j]+=p*x
                p*=k-h
            for j,x in enumerate(col):
                w=p*x
                v[5*(m+1+(w<0))+j]+=abs(w)
    return v,groups
def build(raw,m):
    need(len(raw)==2048*ROW.size,'length')
    fmt=plan('B',m)
    tree=bytearray(31*NODE)
    def get(i):return tree[(i-1)*NODE:i*NODE]
    def put(i,b):
        need(len(b)==NODE,'record size')
        tree[(i-1)*NODE:i*NODE]=b
    for part in range(2):
        stride=1024*ROW.size
        counts=key_count(memoryview(raw)[part*stride:(part+1)*stride])
        for s in range(8):put(16+2*s+part,pack_shard(counts,s))
        del counts
    for s in range(8):put(8+s,merge_pair(get(16+2*s),get(17+2*s),s))
    groups=0
    for i in range(4,8):
        v,n=summarize(((h-8,get(h))for h in (2*i,2*i+1)),m)
        groups+=n;put(i,encode(v,fmt))
    for i in (3,2,1):
        v=packed.merge('B',decode(get(2*i),fmt),decode(get(2*i+1),fmt))
        put(i,encode(v,fmt))
    return bytes(tree),groups
def evaluate(rom,tree,m,q,mode,cap=CAP):
    need(mode in ('P','X') and len(tree)==31*NODE and type(q)==int and 0<abs(q)<=16,'request')
    need(0<=cap<=CAP,'cap')
    met=Meter(cap,rom);f=met.fn;exec(KERNEL,f.__dict__)
    reads=[];trace=[];attempts=0
    def get(i):
        need(1<=i<=15 and i not in reads and len(reads)<NODES,'reads')
        reads.append(i)
        return tree[(i-1)*NODE:i*NODE]
    def entries():
        for s in range(8):
            yield from unpack_shard(get(8+s),s)
    def vote(box,stage):
        nonlocal attempts
        attempts+=1
        need(attempts<=GATES,'gates')
        w,ok=f.gate(box)
        trace.append(dict(action=stage,box=box,words=w,ok=ok,cost=met.cost))
        return w if ok else ()
    def finish(reason,w=()):
        need(met.cost==sum(PRICE[k]*n for k,n in met.t.items())<=cap,'credits')
        return dict(status='YES' if w else 'HOLD',reason=reason,words=w,visits=reads,opens=[],attempts=attempts,
                    credits=met.cost,units=met.t,trace=trace,denied=met.denied)
    try:
        if mode=='P':
            v=decode(get(1),plan('B',m));g=grid(m)
            pre=f.prep_B(met.fetch,q,g)
            box=f.constant_B(met.fetch,v,q,g) or f.moment(v,pre)
            w=vote(box,'root')
            if w:return finish('root',w)
        # New enclosure of the same sealed sum. No use of prior endpoints or annotations.
        box=f.fine(met.fetch,entries(),q)
        w=vote(box,'detail')
        return finish('detail' if w else 'hold',w)
    except Halt:return finish('budget')
