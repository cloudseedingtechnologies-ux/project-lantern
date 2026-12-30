"""Quartz 1.0. A different public ROM and prepared sums for the existing finite query alphabet.
This file and all comparisons are separate, exploratory follow-up work."""
import sys,os,runpy,ast
from pathlib import Path
from collections import Counter
from functools import lru_cache
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
def need(v,m):
    if not v:raise ValueError(m)
for path,pin in [('atlas/bench.py','5f39fdbf8c76c09786b094876d085848c2be8e6ea1e01e91dbf57ea69f965353'),
                 ('atlas/kernel.py','0dff9f821d5d3bd131659d34932e9d8e1a11a472fedd0d18439e555e7c242058')]:
    need(sha256((ROOT/path).read_bytes()).hexdigest()==pin,path)
atlas=runpy.run_path(str(ROOT/'atlas/bench.py'))
old=atlas['make']
ROM=69649
SLOT=512
SIZE=15872
PLAN=2*33**2
INDEX=PLAN+2*544
TABLE=INDEX+2*4097
TICKS=tuple(sorted({x*a for a in range(-16,17) for x in range(-128,129)}))
MASS_ERR=(56*2048<<110)+1
VALUE_ERR=(56*262144<<110)+1
need(len(TICKS)==1913 and TABLE+30*len(TICKS)==68850,'layout')
@lru_cache(1)
def make():
    p=atlas['PREFIX']
    out=bytearray(old()[p:p+INDEX])
    at={t:i for i,t in enumerate(TICKS)}
    for t in range(-2048,2049):out.extend(at.get(t,65535).to_bytes(2,'little'))
    for t in TICKS:out.extend((atlas['_floor'](t)>>110).to_bytes(30,'little'))
    need(len(out)==68850,'ROM')
    return bytes(out).ljust(ROM,b'\0')
def lookup(buf):
    # The two views alias ROM storage. No Python list of predecoded products.
    index=memoryview(buf)[INDEX:TABLE]
    if sys.byteorder=='little':
        view=index.cast('H')
        def slot(t):return view[t+2048]
    else:
        def slot(t):return int.from_bytes(index[2*(t+2048):2*(t+2048)+2],'little')
    def read(t):
        pos=TABLE+30*slot(t)
        return int.from_bytes(buf[pos:pos+30],'little')
    return read
def schedule(rows,active):
    # A first scan chooses the inner, repeatedly visited axis by distinct support.
    if not active:return atlas['_rows'](rows),False
    need(type(rows)in(tuple,list)and len(rows)==2048,'rows')
    H=[0]*257;K=H.copy()
    for row in rows:
        need(type(row)==tuple and len(row)==6 and all(type(x)is int and -128<=x<=128 for x in row),'domain')
        H[row[0]+128]=1;K[row[1]+128]=1
    swap=sum(H)<sum(K)
    groups=[[]for _ in H]
    for row in rows:groups[row[0 if swap else 1]+128].append(row)
    return groups,swap
def prices(tag,n,flip,probes,eligible):
    # Adjust only terms whose counts differ from the original upper schedule.
    direct=tag.startswith('Quartz')
    active=tag in ('Quartz','Active')
    stats=atlas['_estimate'](probes,eligible)
    U=Counter(stats['units'])
    x=33*257;y=544*n
    before=x+544*257
    after=x+y
    e=after-before
    # Remove original split-weight charges, then add the actual path.
    U.subtract(dict(Mult=2*before,Add=2*before,RShift=2*before,BitAnd=before,rom=2*before,wide=2*before))
    if direct:
        # Coordinate-times-tick, signed bias, two ROM lookups.
        U.update(Mult=after,Add=after,rom=2*after)
    else:
        U.update(Mult=2*after,Add=2*after,RShift=2*after,BitAnd=after,rom=2*after,wide=2*after)
    # Remove the second-pass charge for unused rows.
    U.update(Mult=5*e,Add=5*e,wide=10*e)
    if direct:
        # No second-axis wide products, wide accumulations or wide final shift inputs.
        U.subtract(dict(wide=10*y+5*544))
    if active:
        # Support scan, occupancy reduction, addressing and dense-band predicate.
        U.update(Add=2*2048+2*257,Compare=1+33*257)
        # Compute transposed output by public ROM address, retaining signed order for witness lookup.
        if flip:U.update(Add=3*544,Mult=544,rom=544)
    need(set(U)==set(atlas['_METER'].PRICE)and min(U.values())>=0,'units')
    stats.update(units=dict(U),credits=sum(U[k]*v for k,v in atlas['_METER'].PRICE.items()),
        y_weights=y,second_pass_products=5*y,
        rom_bytes=(32 if direct else 88)*after+1088+1088*int(flip),
        logical_raw_passes=stats['logical_raw_passes']+int(active),logical_raw_bytes=stats['logical_raw_bytes']+14336*int(active))
    return stats
def build(rows,buf,tag='Quartz'):
    need(tag in ('All544','Active','QuartzDense','Quartz'),'tag')
    if tag=='All544':return atlas['build'](rows,buf)
    direct=tag.startswith('Quartz')
    active=tag in ('Active','Quartz')
    need(type(buf)is bytes and buf==(make()if direct else old()),'ROM')
    bands,swap=schedule(rows,active)
    if direct:
        wt=lookup(buf)
    else:
        # Same host numeric view as the original Atlas baseline.
        view=[int.from_bytes(buf[i:i+44],'little') for i in range(0,atlas['PREFIX'],44)]
        H,L=view[:65],view[65:]
        def wt(t):return ((H[(t>>6)+32]*L[t&63])>>344)+29
    off=0 if direct else atlas['PREFIX']
    base=atlas['_witness'](rows,None);exact={}
    pack=atlas['_record'];out=bytearray(SIZE)
    m=0;consider=0
    count=sum(bool(g)or not active for g in bands)
    err=VALUE_ERR if direct else atlas['VALUE_ERR']
    shift=124 if direct else 344
    axis=int(swap)
    for i in range(-16,17):
        end=m+2*(16-abs(i))+1-int(i==0)
        queries=[(buf[off+PLAN+2*k]-16,k,buf[off+PLAN+2*k+1])for k in range(m,end)]
        m=end
        wx=[wt(i*j)for j in range(-128,129)]
        totals=[[0]*5 for _ in queries]
        for start in range(0,257,64):
            block=[]
            for k in range(start,min(257,start+64)):
                group=bands[k]
                if active and not group:continue
                d=u=v=w=z=0
                for row in group:
                    h=wx[row[axis]+128]
                    d+=h;u+=row[2]*h;v+=row[3]*h;w+=row[4]*h;z+=row[5]*h
                block.append((k-128,d,u,v,w,z))
            for (j,_,_),g in zip(queries,totals):
                d,u,v,w,z=g
                for t,b,m0,m1,m2,m3 in block:
                    h=wt(j*t)
                    d+=b*h;u+=m0*h;v+=m1*h;w+=m2*h;z+=m3*h
                g[:]=d,u,v,w,z
        for (j,k,ray),F in zip(queries,totals):
            D,*N=(v>>shift for v in F)
            mask=base
            if any(abs(x)<=err and not(base&(1<<r))for r,x in enumerate(N)):
                consider+=1
                if ray not in exact:exact[ray]=atlas['_witness'](rows,(j,i)if swap else(i,j))
                mask=exact[ray]
            if swap:
                w=off+2*((j+16)*33+i+16);place,point=buf[w:w+2]
                pos=(place-1)*512+point*28
            else:pos=atlas['_address'](k)
            out[pos:pos+28]=pack(D,N,mask)
        del totals,block,wx
    need(m==544 and len(out)==SIZE,'coverage')
    return bytes(out),prices(tag,count,swap,len(exact),consider)
# Arithmetic identical to the Atlas tariffed read, with constants bound per call.
def read(tree,buf,q,cap=24576):
    x,y=atlas['_query'](q)
    need(type(cap)is int and 0<=cap<=24576,'budget')
    need(len(tree)==SIZE and len(buf)==ROM,'wire lengths')
    meter=atlas['_METER'].Meter(cap,buf);f=meter.fn
    exec(atlas['_FAST'],f.__dict__)
    exec(atlas['_KERNEL'],f.__dict__)
    f.MASS_ERR=MASS_ERR;f.VALUE_ERR=VALUE_ERR
    visits=[];trace=[];attempted=traffic=0;negative=None
    def done(outcome,reason,words=()):
        return dict(status="YES"if words else"HOLD",outcome=outcome,words=words,reason=reason,
              visits=visits,opens=[],attempts=attempted,credits=meter.cost,units=meter.t,trace=trace,rom_bytes=traffic,
              denied=meter.denied,negative=negative)
    try:
        meter.tick("rom");traffic=2
        offset=2*((x+16)*33+y+16);slot,j=buf[offset:offset+2]
        need(1<=slot<=31 and j<18,"address")
        visits.append(slot)
        data=tree[(slot-1)*512:slot*512]
        fields=atlas['_decode'](data,j)
        box=f.unpack_box(*fields)
        attempted=1
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action="atlas",scale=1<<344,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:return done("YES","atlas",words)
        bad=f.exclude_relative(box,words,fields[-1])
        negative=dict(rule="relative_denominator_or_subnormal",nonzero=fields[-1]!=15,impossible=bad,cost=meter.cost)
        trace[-1]["negative"]=negative
        return done('IMPOSSIBLE'if bad else'HOLD','impossible'if bad else'box')
    except atlas['_METER'].Halt:return done("HOLD","budget")
