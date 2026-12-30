"""Integer-factor stream reader. No query at build time. No data access outside the packet at read time."""
import sys,math
from pathlib import Path
HERE1=Path(__file__).resolve().parent
HOME=HERE1.parent
sys.path[:0]=[str(HERE1),str(HOME)]
import divide as algebra
from oblique import study as s
from candidate import need,reader,bank,enc,dec,BIG,device,meter,clock,poly
from itertools import chain
from functools import lru_cache
c=s.c
ROOT=32
PROGS=('Wide','Multi','Lines','Early')
PREFIX=device.compile_one(HERE1/'numeric.py')
MSPEC=tuple((((13+min(7*r,64))+7)//8,max(0,7*r-64))for r in range(23))
def size(d):
    return sum((r+1)*MSPEC[r][0]for r in range(d+1))
def audit_precision(buf):
    maximum=0;emax=0
    for h in range(1,17):
        for d in [10,14,22]:
            e,_,_,*z=poly(buf,h,d)
            absolute=sum(abs(x)*(128*h)**j for j,x in enumerate(z))
            bound=sum(abs(x)*h**j*((1<<MSPEC[j][1])//2)for j,x in enumerate(z))
            need(absolute<=64*BIG and bound<=(1<<286)and (e*2048+(1<<286))*2<BIG,'rounding or positive mass')
            maximum=max(maximum,absolute);emax=max(emax,bound)
    return dict(mass=maximum,quant=emax,allowance=1<<286,scale=BIG)
def mass_fields(bins):
    # Exact integers first, then keep at least 64 fractional bits on x/128, y/128.
    col={}
    for (x,y),row in bins.items():
        k=col.setdefault(y,[0]*23)
        z=row[0]
        for i in range(23):
            k[i]+=z
            z*=x
    m=[0]*276
    for y,vals in col.items():
        for i,v in enumerate(vals):
            for r in range(i,23):
                m[r*(r+1)//2+i]+=v;v*=y
    b=bytearray()
    at=0
    for r,(w,p) in enumerate(MSPEC):
        for j in range(r+1):
            b.extend(enc((m[at]+(1<<p)//2)>>p,w));at+=1
    need(len(b)==size(22),'mass')
    return bytes(b)
def mass_words(payload,d):
    off=0
    for r,(w,shift) in enumerate(MSPEC[:d+1]):
        for j in range(r+1):
            yield (dec(payload[off:off+w]),shift);off+=w
def cost_bound(items):
    return sum(35*len(P)+70*len(K)+208 for K,P in items)
def total_size(items):
    return ROOT+sum(15+2*len(K)+13*len(P) for K,P in items)+size(22)
def allowed(items):
    return 0<len(items)<=64 and total_size(items)<=7680 and cost_bound(items)<=16000 and all(
        1<=len(P)<=2048 and len(K)<=48 and max(c.l1(P))<=262144 and
        all(sum(abs(d[i])for d in K)<=256 for i in (0,1))
        for K,P in items)
def compound(items):
    data=bytearray()
    for K,P in items:
        data.extend(bytes([len(K)])+enc(len(P),2,False))
        data.extend(b''.join(enc(x,3,False)for x in c.l1(P)))
        data.extend(b''.join(enc(u,1)+enc(v,1)for u,v in K))
        data.extend(c.pack_list(P,False))
    return bytes(data)
def parts(buf,n):
    at=ROOT
    for _ in range(n):
        r=buf[at];num=dec(buf[at+1:at+3],False)
        vol=tuple(dec(buf[i:i+3],False)for i in range(at+3,at+15,3))
        at+=15
        K=tuple((dec(buf[i:i+1]),dec(buf[i+1:i+2]))for i in range(at,at+2*r,2))
        at+=2*r
        end=at+13*num
        yield K,vol,c.read_list(buf[at:end],num,False)
        at=end
def build(t,raw):
    need(t in PROGS,'policy')
    method='wide' if t=='Wide'else'forest'if t=='Multi'else'line'
    physical=tuple(reader.unpack(raw));P=algebra.coalesce(physical)
    n=len(set(row[:2]for row in physical))
    items=();fail=0
    if P and n>128:
        items,fail=algebra.components(physical,method)
    if not allowed(items):
        tree,info=c.build(raw,'Ladder')
        return tree,dict(route='Ladder',keys=n,active=len(P),groups=0,terms=0,depth=0,quote=0,
                        bytes=info['length'],failed_divisions=fail)
    flags=algebra.directions(P,bank.RAYS)
    payload=compound(items)
    head=bytes([4,len(items)])+enc(ROOT+len(payload),2,False)+enc(flags,20,False)
    bins,_=reader.table(raw)
    tree=head.ljust(ROOT,b'\0')+payload+mass_fields(bins)
    need(len(tree)==total_size(items),'length')
    return tree.ljust(15872,b'\0'),dict(route='binomial',keys=n,active=len(P),groups=len(items),
         terms=sum(len(H)for _,H in items),depth=sum(len(K)for K,_ in items),quote=cost_bound(items),
         bytes=len(tree),failed_divisions=fail)
def read(t,tree,buf,q,cap=24576,stats=True):
    need(t in PROGS and len(tree)==15872 and len(buf)==69649 and type(q)is tuple and q in bank.ALL and all(type(x)is int for x in q)
         and type(cap)is int and 0<=cap<=24576,'input')
    if tree[0]!=4 and cap:
        # The first record is buffered. Dispatch pays one comparison, including on the old path.
        z=c.read('Ladder',tree,buf,q,cap-1,stats)
        z['units']['Compare']+=1;z['credits']+=1
        for stage in z['trace']:stage['cost']+=1
        if z['negative']is not None:z['negative']['cost']+=1
        return z
    met=c.Ticket(cap,buf);f=met.fn
    exec(PREFIX,f.__dict__)
    if not stats:f.charge=meter.Meter.op.__get__(met)
    get=met.lookup
    attempts=0;trace=[];visits=[];opened=bytearray()
    out='HOLD';words=();why='box';negative=None
    def fetch(n):
        need(ROOT<=n<=7680,'range')
        while len(opened)<n:
            k=len(opened)
            visits.append(k//512+1)
            opened.extend(tree[k:k+512])
    def result():
        need(met.cost==sum(meter.PRICE[k]*v for k,v in met.t.items())<=cap,'tariff')
        return dict(status='YES'if words else 'HOLD',outcome=out,words=words,reason=why,
            visits=visits,opens=[],attempts=attempts,credits=met.cost,units=met.t,denied=met.denied,
            trace=trace,negative=negative,rom_bytes=met.traffic,mult=met.mult,peak=met.peak)
    def trial(action,box,scale):
        nonlocal out,attempts,words,why
        attempts+=1
        w,ok=f.rectangle_wide(box)
        trace.append(dict(action=action,scale=scale,box=box,words=w,ok=ok,cost=met.cost))
        if ok:words=w;why=action;out='YES'
        return ok
    try:
        fetch(ROOT);met.tick('Compare')
        a,b=q
        if f.test_zero(dec(opened[4:24],False),get,a,b):
            trial('zero',f.positive_zero(),1)
            return result()
        off=dec(opened[2:4],False)
        fetch(off)
        num=f.sum_terms(get,a,b,parts(opened,opened[1]))
        pw=f.power2(a,b)
        box=None
        for d in ((10,22) if t=='Early'else(22,)):
            fetch(off+size(d))
            D=f.mass(get,pw,d,mass_words(opened[off:off+size(d)],d))
            cur=f.finish_box(D,num,None)
            box=f.shrink(box,cur)if box else cur
            if trial('factor'+str(d),box,BIG):return result()
        tiny=f.surely_tiny(box)
        bad=tiny or f.strict(box,trace[-1]['words'])
        negative=dict(nonzero=True,tiny=tiny,impossible=bad,cost=met.cost)
        if bad:why='tiny'if tiny else'strict';out='IMPOSSIBLE'
    except meter.Halt:why='budget'
    return result()
