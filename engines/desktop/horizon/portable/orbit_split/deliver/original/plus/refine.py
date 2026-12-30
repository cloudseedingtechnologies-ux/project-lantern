"""Optional precision reserve. Independent version and wire tag. Baseline Quartz stays intact."""
import sys,os,math,struct,runpy
from pathlib import Path
from collections import Counter
from functools import lru_cache
from hashlib import sha256
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'quartz')]
import builder as b
from builder import need,atlas
M=atlas['_METER']
Q=1<<344
CODE=22
POSE=30*512+112
EXTRA=68850
TICKS=(-2048,)+tuple(1<<i for i in range(12))
@lru_cache(1)
def make():
    out=bytearray(b.make())
    need(not any(out[EXTRA:]),'reserve occupied')
    for i,t in enumerate(TICKS):
        k=EXTRA+44*i
        out[k:k+44]=atlas['_floor'](t).to_bytes(44,'little')
    need(k+44==69422 and len(out)==69649,'layout')
    return bytes(out)
def address(i):return 512*(i//18)+28*(i%18)
def value(buf,i):
    k=EXTRA+44*i
    return int.from_bytes(buf[k:k+44],'little')
def marker(blob,i):
    p=address(i)+25
    code=int.from_bytes(blob[p:p+2],'little')
    drop=code&511
    meta=blob[p+2]
    return drop,meta,code>>11,(code>>9)&3
def affine(rows,U):
    # Return the first nonconstant direction when all keys lie on one affine line.
    x,y=rows[0][:2];d=None
    for i,j,*_ in rows:
        a=i-x;b=j-y
        U.update(Sub=2,Compare=2)
        if d is not None:
            U.update(Mult=2,Compare=1)
            if d[0]*b!=a*d[1]:return None
        elif a or b:d=a,b
    return d or (0,0)
def price(U):return sum(M.PRICE[k]*v for k,v in U.items())
def select(rows,tree,U):
    picked=[]
    # Seven spare bits in the shift field. Five are used as a schema marker.
    for i,(x,y)in enumerate(atlas['ALL']):
        p,meta,version,tag=marker(tree,i)
        need(not version and not tag and p<=329,'original header')
        U.update(Add=2,Sub=1,BitAnd=1,Compare=3)
        if meta&15==15:continue
        z=p-(310+(meta>>4))+125
        if -2<=z<=5:picked.append((i,x,y))
    if not picked:return {},{},0
    d=affine(rows,U)
    classes={}
    ordinals={}
    for i,x,y in picked:
        key=i if d is None else d[0]*x+d[1]*y
        ordinals[i]=key
        score=(abs(x)+abs(y),x,y)
        U.update(abs=2,Add=2 if d is not None else 1,Mult=2 if d is not None else 0,Compare=4)
        classes[key]=min(classes.get(key,score),score)
    # Positions in a preordered integer key space may use a direct priority scan.
    # Count an upper allowance of two comparisons of three scalar entries per key.
    U.update(Compare=6*len(classes))
    best=[]
    for k,v in classes.items():
        if not best or v<classes[best[0]]:best=[k]+best[:1]
        elif len(best)==1 or v<classes[best[1]]:best=[best[0],k]
    chosen={k:i+1 for i,k in enumerate(best)}
    U.update(Compare=2*len(ordinals))
    return {i:chosen[h]for i,h in ordinals.items()if h in chosen},{v:classes[k][1:]for k,v in chosen.items()},len(classes)
def high(t,buf,U):
    U.update(Compare=13,LShift=12,BitAnd=12)
    if t<0:
        t+=2048;z=value(buf,0);U.update(rom=1,Add=1)
    else:z=Q
    for i in range(12):
        if t&(1<<i):
            z=(z*value(buf,i+1))>>344
            U.update(rom=1,Mult=1,RShift=1,wide=2)
    return z
def exact(rows,q,buf,U):
    i,j=q
    X,Y=rows[0][:2]
    T={}
    # integer projected bins. Coalesce before costly evaluation.
    for a,b,*v in rows:
        t=a*i+b*j
        s=T.setdefault(t,[0,0,0,0,0])
        s[0]+=1
        for c,w in enumerate(v,1):s[c]+=w
    # One offset and one tag check per projected bucket update.
    U.update(Mult=4096,Add=7*2048,Compare=2048)
    totals=[0]*5
    for t,S in T.items():
        z=high(t,buf,U)
        for c,w in enumerate(S):totals[c]+=z*w
    U.update(Mult=5*len(T),Add=5*len(T))
    d,*v=totals
    need(d.bit_length()<=361 and all(abs(x)<1<<241 for x in v),'wide field')
    data=d.to_bytes(46,'little')+b''.join(x.to_bytes(32,'little',signed=True)for x in v)
    return data+struct.pack('<4h2x',i,j,X,Y),len(T)
def build(rows,buf):
    need(buf==make(),'public image')
    # Model the occupied Quartz core as an alias of the low ROM address space.
    # Its builder validates the original zero padding, so provide that precise view.
    core,old=b.build(rows,b.make())
    need(not any(core[POSE:]),'reserve')
    U=Counter()
    pointers,rep,distinct=select(rows,core,U)
    tree=bytearray(core)
    k=0
    for i in range(544):
        j=address(i)+25
        pos=pointers.get(i,0)
        tree[j+1]|=(CODE<<3)|(pos<<1)
    U.update(LShift=1088,Add=1088)
    for pos,q in rep.items():
        data,n=exact(rows,q,buf,U);k+=n
        start=POSE+184*(pos-1)
        need(len(data)==184 and start+184<=15872,'record')
        tree[start:start+184]=data
    info=dict(original_estimate=old['credits'],extra_estimate=price(U),setup_estimate=price(U)+old['credits'],
      original_rom=old['rom_bytes'],extra_rom=44*U['rom'],original_raw=old['logical_raw_bytes'],
      extra_raw=14336*(len(rep)+int(bool(rep))),classes=distinct,entries=len(rep),tagged=len(pointers),
      projected_bins=k,representatives=rep,extra_units=dict(U))
    return bytes(tree),info
def inspect_record(data):
    D=int.from_bytes(data[:46],'little')
    N=[int.from_bytes(data[k:k+32],'little',signed=True)for k in range(46,174,32)]
    return [D,*N],struct.unpack('<4h2x',data[174:184])
def read(tree,buf,q,cap=24576):
    a,b=atlas['_query'](q)
    need(type(cap)is int and 0<=cap<=24576 and len(tree)==15872 and len(buf)==69649,'arguments')
    meter=M.Meter(cap,buf);f=meter.fn
    exec(atlas['_FAST'],f.__dict__);exec(atlas['_KERNEL'],f.__dict__)
    f.MASS_ERR=2048*(56<<110)+1;f.VALUE_ERR=262144*(56<<110)+1
    visits=[];trace=[];attempted=traffic=0;negative=None
    op=meter.op
    def lookup(idx):
        nonlocal traffic
        meter.tick('rom');traffic+=44
        return value(buf,idx)
    def weight(t):
        if op('Lt',t,0):
            u=lookup(0);t=op('Add',t,2048)
        else:u=Q
        for i in range(12):
            if op('NotEq',op('BitAnd',t,op('LShift',1,i)),0):
                u=op('RShift',op('Mult',u,lookup(i+1)),344)
        return u
    def done(outcome,reason,words=()):
        return dict(status='YES'if words else'HOLD',outcome=outcome,words=words,reason=reason,
                    visits=visits,opens=[],attempts=attempted,credits=meter.cost,units=meter.t,trace=trace,
                    rom_bytes=traffic,denied=meter.denied,negative=negative)
    try:
        meter.tick('rom');traffic=2
        offset=2*((a+16)*33+b+16);slot,j=buf[offset:offset+2]
        need(1<=slot<=31 and j<18,'address')
        visits.append(slot)
        page=tree[(slot-1)*512:slot*512]
        record=bytearray(page[j*28:j*28+28])
        drop,meta,ver,tag=marker(record,0)
        need(op('Eq',ver,CODE),'wrong receiver')
        mask=meta&15
        if op('Eq',tag,0):
            record[26]&=1
            fields=atlas['_decode'](record,0)
            box=f.unpack_box(*fields)
            action='atlas'
        else:
            need(tag in (1,2),'pointer')
            if slot!=31:visits.append(31)
            page=tree[-512:]
            start=112+184*(tag-1)
            z,(i,j,x,y)=inspect_record(page[start:start+184])
            d=op('Add',op('Mult',op('Sub',a,i),x),op('Mult',op('Sub',b,j),y))
            if op('Eq',d,0):ed,en=1<<22,1<<29
            else:
                t=op('RShift',d,1)
                F=op('RShift',op('Mult',weight(t),weight(op('Sub',d,t))),344)
                z=[op('RShift',op('Mult',u,F),344)for u in z]
                ed,en=1<<36,1<<43
            box=[(op('Sub',z[0],ed),op('Add',z[0],ed))]
            for k,w in enumerate(z[1:]):
                if op('BitAnd',mask,op('LShift',1,k)):box.append((0,0))
                else:box.append((op('Sub',w,en),op('Add',w,en)))
            action='refine'
        attempted=1
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action=action,scale=Q,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:return done('YES',action,words)
        bad=f.exclude_relative(box,words,mask)
        negative=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=bad,cost=meter.cost)
        trace[-1]['negative']=negative
        return done('IMPOSSIBLE'if bad else'HOLD','impossible'if bad else'box')
    except M.Halt:return done('HOLD','budget')
