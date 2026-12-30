"""Ridge • experimental post-Band replacement for near-collinear key support."""
from pathlib import Path
from collections import Counter
import sys,struct
from itertools import combinations
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'band'))
import layers as l
from layers import loc,r,atlas,M,Q,need,value,inspect_record
def encode(pt):
    return sum((v+128)<<(9*k) for k,v in enumerate(pt)).to_bytes(7,'little')
def decode(z):
    # The same 9-bit raw wire decoder as the planar stream.
    s=int.from_bytes(z,'little')
    return tuple(((s>>(9*k))&511)-128 for k in range(6))
def near(rows,eligible,C):
    pts=[];passes=1
    for row in rows:
        C.update(Compare=2*len(pts)+1)
        if row[:2] not in pts:pts.append(row[:2])
        if len(pts)==6:break
    lines=list(combinations(pts,2))
    if len(pts)<=5:lines.extend((p,p)for p in pts)
    for (x,y),(i,j)in lines:
        u=i-x;v=j-y
        C.update(Sub=2)
        alias={};reps={}
        for ix,a,b in eligible:
            h=a*u+b*v
            choice=(abs(a)+abs(b),a,b)
            C.update(Mult=2,Add=2,abs=2,Compare=6)
            reps[h]=min(reps.get(h,choice),choice)
            alias[ix]=h
            if len(reps)>2:break
        if len(reps)>2:continue
        bad=[];passes+=1
        for row in rows:
            C.update(Sub=2,Mult=2,Compare=2)
            if (row[:2]!=(x,y) if (u,v)==(0,0) else (row[0]-x)*v!=(row[1]-y)*u):bad.append(row)
            if len(bad)>4:break
        if 1<=len(bad)<=4:
            group={h:k+1 for k,h in enumerate(sorted(reps))}
            C.update(Compare=2*len(alias)+1)
            return (bad,(x,y),{i:group[h]for i,h in alias.items()},{group[h]:q[1:]for h,q in reps.items()}),passes
    return None,passes
def extend(rows,buf,tree,info):
    C=Counter(Compare=1);attempt=None;passes=0;details={}
    if info['classes']>2:
        chosen=[]
        for i,(a,b)in enumerate(atlas['ALL']):
            p,m,_,_=r.marker(tree,i)
            C.update(Add=2,Sub=1,BitAnd=1,Compare=3)
            if (m&15)!=15 and -2<=p-(310+(m>>4))+125<=5:chosen.append((i,a,b))
        attempt,passes=near(rows,chosen,C)
    if attempt is not None:
        bad,(x,y),tags,reps=attempt
        z=bytearray(15872)
        for i in range(544):
            pos=r.address(i)
            z[pos:pos+28]=tree[pos:pos+28]
            z[pos+26]=(tree[pos+26]&1)+(2*(98+tags[i])if i in tags else 0)
        C.update(BitAnd=544,Mult=len(tags),Add=2*len(tags))
        for k,q in reps.items():
            data,_=r.exact(rows,q,buf,C)
            a=r.POSE+184*(k-1)
            z[a:a+184]=data[:178]+struct.pack('<2h2x',x,y)
            passes+=1
        z[-32]=len(bad)
        for k,pt in enumerate(bad):
            a=15844+7*k;z[a:a+7]=encode(pt)
        tree=bytes(z)
        details=dict(exceptions=len(bad),anchor=[x,y],representatives=reps)
    extra=r.price(C)
    return tree,dict(base=info['estimate'],extra=extra,estimate=info['estimate']+extra,
        raw_bytes=info['raw_bytes']+passes*14336,rom_bytes=info['rom']+44*C['rom'],
        extra_units=dict(C),switched=int(attempt is not None),detail=details)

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
        code=record[26]>>1
        record[26]&=1
        fields=atlas['_decode'](record,0)
        box=f.unpack_box(*fields)
        mask=fields[-1]
        attempted=1
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action='atlas',scale=Q,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:return done('YES','atlas',words)
        bad=f.exclude_relative(box,words,mask)
        negative=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=bad,cost=meter.cost)
        trace[-1]['negative']=negative
        if bad:return done('IMPOSSIBLE','impossible')
        if op('Eq',code,0):return done('HOLD','box')
        negative=None
        if op('Gt',code,98):
            tag=code-98
            need(tag in (1,2),'exception record')
            if slot!=31:visits.append(31)
            page=tree[-512:]
            start=112+184*(tag-1)
            z,(i,j,x,y)=inspect_record(page[start:start+184])
            d=op('Add',op('Mult',op('Sub',a,i),x),op('Mult',op('Sub',b,j),y))
            n=page[480]
            need(1<=n<=4,'exception list')
            # Remove exact integer terms before a single common floor.
            for u in range(n):
                g,h,*v=decode(page[484+7*u:491+7*u])
                w=weight(op('Add',op('Mult',i,g),op('Mult',j,h)))
                z=[op('Sub',p,op('Mult',c,w)) for p,c in zip(z,[1,*v],strict=True)]
            if op('Eq',d,0):ed,en=1<<22,1<<29
            else:
                t=op('RShift',d,1)
                F=op('RShift',op('Mult',weight(t),weight(op('Sub',d,t))),344)
                z=[op('RShift',op('Mult',u,F),344)for u in z]
                ed,en=1<<36,1<<43
            for u in range(n):
                g,h,*v=decode(page[484+7*u:491+7*u])
                w=weight(op('Add',op('Mult',a,g),op('Mult',b,h)))
                z=[op('Add',p,op('Mult',c,w)) for p,c in zip(z,[1,*v],strict=True)]
            box=[(op('Sub',z[0],ed),op('Add',z[0],ed))]
            for k,w in enumerate(z[1:]):
                if op('BitAnd',mask,op('LShift',1,k)):box.append((0,0))
                else:box.append((op('Sub',w,en),op('Add',w,en)))
            action='exceptions'
        elif op('LtE',code,96):
            n=4 if op('LtE',code,32)else 2
            index=code-(1 if n==4 else 33)
            bits=32 if n==4 else 16
            m,v,p,d,_=fields
            extended=[]
            for ix,t in enumerate((m,*v)):
                page_no,offset=loc(5*n*index+ix*n)
                if page_no not in visits:visits.append(page_no)
                k=(page_no-1)*512+offset
                limb=int.from_bytes(tree[k:k+n],'little')
                extended.append(op('Add',op('LShift',t,bits),limb))
            box=f.unpack_box(extended[0],extended[1:],op('Sub',p,bits),op('Sub',d,bits),mask)
            action='suffix'
        else:
            tag=code-96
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
        attempted=2
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action=action,scale=Q,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:return done('YES',action,words)
        bad=f.exclude_relative(box,words,mask)
        negative=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=bad,cost=meter.cost)
        trace[-1]['negative']=negative
        return done('IMPOSSIBLE'if bad else'HOLD','impossible'if bad else'box')
    except M.Halt:return done('HOLD','budget')
