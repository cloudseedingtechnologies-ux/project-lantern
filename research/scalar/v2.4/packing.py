"""Packed logical peak stack + independent replay of Cobalt's two scale streams.
Run from this kit with python3 -IBS packing.py. No files written.
"""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
from decimal import Decimal, Context
from struct import Struct
from math import prod, isqrt
from io import StringIO
import json, os, sys
HERE=Path(__file__).resolve().parent
def need(ok,label):
    if not ok:raise ArithmeticError(label)
def digest(b):return sha256(b).hexdigest()
def capture():
    # Only observe outputs outside the producer's numerical work.
    p=HERE/'run_v2_3_crosspage.py'
    need(digest(p.read_bytes())=='3f73abe13fee29f133a20849dd2e4e6f766cee1387c1b36419829c983afc9b8a','Cobalt driver')
    sys.path.insert(0,str(HERE))
    os.environ['ASTRA_V22_DIR']=str(HERE/'old')
    import run_v2_3_crosspage as c
    roots=[];data=[]
    original=c.TightMeter;enc=c.encode
    def save(*args):
        b=enc(*args);roots.append(b);return b
    class Observe(original):
        def __init__(self,*args):
            super().__init__(*args)
            gate=self.fn.gate
            def wrapper(box):
                w,ok=gate(box);need(ok,'Cobalt gate')
                data.append((w,box,self.cost))
                return w,ok
            self.fn.gate=wrapper
    c.encode=save;c.TightMeter=Observe
    try:
        with redirect_stdout(StringIO()):
            c.run_1m_token_streaming_scale_test(c.score.table())
    finally:
        c.encode=enc;c.TightMeter=original
    need(len(roots)==2 and len(data)==8,'capture cardinality')
    return roots,data

def shape(level):
    # n <= 2^(7+level), |s| <= 2^(14+level) inclusively.
    u=(8+level+7)//8
    return u,u+1
BINS=257
CARRY=Struct('<Iiiii')
ROW=Struct('<hhhhh')
PAGES=8192
WIDTHS=[shape(j) for j in range(13)]
STRIDE=[a+4*b for a,b in WIDTHS]
BASE=[sum(STRIDE[:j])*BINS for j in range(13)]
PEAK=sum(STRIDE)*BINS
BYTES=PEAK+BINS*CARRY.size
def store(buf,off,level,a,b,c,d,e):
    u,v=WIDTHS[level]
    buf[off:off+u]=a.to_bytes(u,'little')
    i=off+u
    for s in (b,c,d,e):
        buf[i:i+v]=s.to_bytes(v,'little',signed=True);i+=v
def read(buf,off,level):
    u,v=WIDTHS[level]
    a=int.from_bytes(buf[off:off+u],'little')
    i=off+u
    return a,*(int.from_bytes(buf[j:j+v],'little',signed=True) for j in range(i,i+4*v,v))
def capacity():
    buf=bytearray(BYTES)
    for j in range(13):
        n=128<<j
        for scale in (-128,128):
            row=(n,scale*n,-scale*n,0,scale*n)
            offset=BASE[j]+256*STRIDE[j]
            store(buf,offset,j,*row)
            need(read(buf,offset,j)==row,'extreme count and sums')
    n=1<<20; values=(n,128*n,-128*n,1,-1)
    CARRY.pack_into(buf,BYTES-20,*values)
    need(CARRY.unpack_from(buf,BYTES-20)==values,'extreme carry')
    need(BYTES==len(buf)==55769 and BYTES+4096<=65536,'scratch')
    return dict(peaks=PEAK,carry=BINS*20,arena=BYTES,unallocated=65536-BYTES,
                level_widths=WIDTHS,boundary_roundtrips=27)

def stream(signal):
    # Single bytearray for the numerical histograms. Python object overhead, the
    # raw hash, analytical audit, and result collection are outside this model.
    buf=bytearray(BYTES); h=sha256();hfront=sha256()
    for p in range(PAGES):
        i=p%4096
        x=(17+2654435761*i)%(1<<32)
        m=1 if p<4096 else -1
        for off in range(PEAK,BYTES,20):
            CARRY.pack_into(buf,off,0,0,0,0,0)
        for t in range(128):
            x=(1013904223+1664525*x)%(1<<32)
            index=(x//65536)%257
            a,b,c,d=(m*(s%241-120) for s in (x//256,x,(x//4096)^i,(x//16)^t))
            if signal and not (p or t):a+=1 if a<120 else -1
            h.update(ROW.pack(index-128,a,b,c,d))
            pos=PEAK+index*20
            n,A,B,C,D=CARRY.unpack_from(buf,pos)
            CARRY.pack_into(buf,pos,n+1,A+a,B+b,C+c,D+d)
        level=0
        while p&(1<<level):
            for k in range(BINS):
                off=PEAK+k*20
                n,A,B,C,D=CARRY.unpack_from(buf,off)
                count,a,b,c,d=read(buf,BASE[level]+k*STRIDE[level],level)
                CARRY.pack_into(buf,off,n+count,A+a,B+b,C+c,D+d)
            level+=1
        if level<13:
            for k in range(BINS):
                store(buf,BASE[level]+k*STRIDE[level],level,*CARRY.unpack_from(buf,PEAK+k*20))
            hfront.update(memoryview(buf)[BASE[level]:BASE[level]+257*STRIDE[level]])
    need(level==13 and len(buf)==BYTES,'final state')
    rows=[(k-128,CARRY.unpack_from(buf,PEAK+k*20)) for k in range(BINS)]
    need(sum(c[0] for k,c in rows)==2**20,'mass')
    nz=[(k,c[1:])for k,c in rows if any(c[1:])]
    need((len(nz)==1 and abs(nz[0][1][0])==1 and not any(nz[0][1][1:])) if signal else not nz,'signal')
    return rows,dict(wire_sha256=h.hexdigest(),packed_frontier_writes_sha256=hfront.hexdigest(),residual=nz)

def recover(rows):
    active=[(k,v) for k,v in rows if v[0]]
    signed=[k for k,v in active if any(v[1:])]
    knots=list(range(-112,113,32))
    out=bytearray()
    for degree in range(9):
        terms=[(prod(k-g for g in knots[:degree]),v)for k,v in active]
        for s in ((1,-1) if degree==8 else (0,)):
            for i in range(5):
                z=sum(max(0,s*t*x[i]) if s else t*x[i] for t,x in terms)
                out.extend(z.to_bytes(8 if degree<=4 else 12,'little',signed=True))
    out.extend(Struct('<hhhh').pack(active[0][0],active[-1][0],min(signed,default=129),max(signed,default=-129)))
    need(len(out)==508,'layout')
    return bytes(out)+bytes(4)

def lifted(x):
    e,f=divmod(x&32767,128);need(e<255,'finite')
    return (-1 if x>=32768 else 1)*(((128+f)<<(e-1)) if e else f)

def audit(rows,q,words,box,cost):
    # Decimal.exp is correctly rounded. q*k/512 is exact here. At 96 significant
    # digits and exp(x)<55, scaling to 10^90 and rounding to integer costs <1 tick.
    ctx=Context(prec=96);scale=10**90
    center=[0]*5;rad=[0]*5
    for k,v in rows:
        a=ctx.exp(ctx.divide(Decimal(q*k),Decimal(512)))
        w=int(ctx.to_integral_value(ctx.scaleb(a,Decimal(90))))
        for j,t in enumerate(v):
            center[j]+=w*t;rad[j]+=abs(t)*int(k!=0)
    for (l,r),u,b in zip(box,center,rad,strict=True):
        need(l*scale<=(u-b)<<128<=(u+b)<<128<=r*scale,'box')
    need(center[0]>rad[0] and len(words)==4,'mass/words')
    L=R=0
    for j,w in enumerate(words,1):
        z=128*lifted(w)
        L+=(abs((center[j]<<133)-z*center[0])+(rad[j]<<133)+abs(z)*rad[0])**2
        R+=(max(0,abs(center[j])-rad[j])<<133)**2
    need(100*L<=R and (R>0 or not any(words)),'actual error')
    ppq=isqrt(L*10**30//R)+1 if L else 0
    return dict(q=q,words=words,error_upper_ppq=ppq,credits=cost)


def witness():
    """Rounding each local endpoint before summing can exceed a global hull."""
    import run_v2_3_crosspage as c
    data=[(-128,1,0,0,0)]*1024+[(128,1,0,0,0)]*1024
    raw=c.wire(data);rom=c.score.table();ref=c.reference(data,1)
    full,_=c.seal_H_mmr(raw,6,False)
    tight,_=c.seal_H_mmr(raw,6,True)
    a=c.pilot.read(rom,raw,1,'B',6,full)
    b=c.read_tight(rom,raw,1,6,tight)
    for z in (a,b):
        c.score.valid(z['trace'],ref)
        need(z['status']=='YES' and z['words']==(0x3c00,0,0,0),'exact gate')
        need(z['reason']=='root' and z['trace'][0]['upper']==0,'known constant answer')
    x=a['trace'][0]['box'];y=b['trace'][0]['box']
    diff=[(l-u,v-h) for (l,h),(u,v) in zip(x,y,strict=True)]
    need(diff==[(227328,227328)]*2+[(0,0)]*3,'widening witness')
    return dict(q=1,m=6,wire_sha256=digest(raw),words=a['words'],H_Stack=x,H_Tight=y,
                outward_deltas_Q128=diff)

if __name__=='__main__':
    doc=dict(storage=capacity(),verified=[])
    roots,data=capture()
    doc['widening']=witness()
    for case in [0,1]:
        rows,meta=stream(case);root=recover(rows)
        need(root==roots[case],'root byte parity')
        meta.update(root_sha256=digest(root),signal=bool(case),
          checks=[audit(rows,q,*data[4*case+i]) for i,q in enumerate((-16,-4,4,16))])
        doc['verified'].append(meta)
    print(json.dumps(doc,indent=2,sort_keys=True))
