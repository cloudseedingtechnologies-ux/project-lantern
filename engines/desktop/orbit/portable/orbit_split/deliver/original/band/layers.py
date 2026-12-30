"""Band 1.2. Add spare limbs during sealing. First vote always Quartz."""
from pathlib import Path
from collections import Counter
import sys
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'plus')]
import refine as r
from refine import b,atlas,M,Q,need,value,inspect_record
from builder import schedule,prices,lookup,old,make,SIZE,PLAN,ROM,VALUE_ERR
# Quartz builder copied with a single hook after each record.
def contract(rows,buf,emit,tag='Quartz'):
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
            emit(pos,out,D,N,mask)
        del totals,block,wx
    need(m==544 and len(out)==SIZE,'coverage')
    return bytes(out),prices(tag,count,swap,len(exact),consider)

def loc(k):
    need(0<=k<640,'virtual space')
    if k<400:return 31,112+k
    j,i=divmod(k-400,8)
    return j+1,504+i
def build(rows,buf):
    need(buf==r.make(),'public image')
    # Retain at most 64 x (20 plus 2 address) bytes in contraction order.
    log=[];selected=0;U=Counter()
    def emit(pos,tree,D,N,mask):
        nonlocal selected
        p=int.from_bytes(tree[pos+25:pos+27],'little')
        d=310+(tree[pos+27]>>4)
        U.update(Add=2,Sub=1,Compare=4)
        if mask==15 or not -2<=p-d+125<=5:return
        selected+=1
        U.update(Add=1)
        if len(log)==64:return
        U.update(RShift=5,BitAnd=5,Sub=2)
        log.append((pos,tuple((t>>s)&0xffffffff for t,s in zip([D,*N],[d-32]+[p-32]*4,strict=True))))
    core,oldest=contract(rows,make(),emit)
    tree=bytearray(core)
    distinct=0;count=0;n=0;kind='ordinary';reps={};k=0
    if selected:
        ptr,rep,distinct=r.select(rows,core,U)
        U.update(Compare=1)
        if distinct<=2:
            kind='deep'
            for i,label in ptr.items():
                tree[r.address(i)+26]|=(96+label)<<1
            U.update(LShift=len(ptr),Add=len(ptr))
            for label,q in rep.items():
                data,t=r.exact(rows,q,buf,U)
                k+=t
                pos=r.POSE+184*(label-1)
                tree[pos:pos+184]=data
            reps=rep;count=len(ptr)
        else:
            U.update(Compare=1)
            n=4 if selected<=32 else 2
            kind='suffix'+str(8*n)
            for ix,(pos,limbs)in enumerate(log):
                code=ix+(1 if n==4 else 33)
                tree[pos+26]|=code<<1
                start=ix*5*n
                for c,t in enumerate(limbs):
                    slot,j=loc(start+n*c)
                    i=512*(slot-1)+j
                    need(j+n<=512,'split limb')
                    tree[i:i+n]=(t>>(32-8*n)).to_bytes(n,'little')
                count+=1
            U.update(LShift=count,Add=count,RShift=5*count if n==2 else 0)
    extra=r.price(U)
    meta=dict(kind=kind,eligible=selected,classes=distinct,covered=count,entries=len(reps),representatives=reps,
        bins=k,base_estimate=oldest['credits'],extra_estimate=extra,estimate=oldest['credits']+extra,
        rom=oldest['rom_bytes']+44*U['rom'],raw_bytes=oldest['logical_raw_bytes']+14336*(len(reps)+int(bool(selected))),
        extra_units=dict(U),occupied=(184*len(reps)if reps else n*5*count))
    return bytes(tree),meta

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
        if op('LtE',code,96):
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
