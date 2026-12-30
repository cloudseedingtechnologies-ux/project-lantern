"""One query on a fully validated Facet packet. No other input is consulted."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from facet import M,sp,check,header,decode,Plan,Meter
CAP=24576
def start(f):
    exec(sp._visit.visit.KERNEL,f.__dict__)
    exec(sp._visit.K,f.__dict__)
def ask(plan,a,b,cap=CAP):
    check(type(plan)is Plan and type(cap)is int and 0<=cap<=CAP and type(a)is type(b)is int and
          1<=abs(a)+abs(b)<=16 and len(plan.packet)==15872 and len(plan.rom)==69649,'plan')
    m=Meter(cap,plan.rom)
    op=m.op
    visits=0;public=0;action='none';mask=0
    def finish(y='HOLD',w=(),risk=0):
        check(m.cost<=cap and visits<=2 and (len(w)==4 if y=='YES'else not w and not risk),'debit')
        return dict(decision=y,words=tuple(w),uncertain=risk,credits=m.cost,attempts=int(visits>0),visits=visits,
            public_reads=public,denied=m.denied,mult=m.maxmul,width=m.maxwidth,units=m.t,route=action,mask=mask)
    try:
        m.tick('rom');public=2
        pos=2*((a+16)*33+b+16)
        p,t=plan.rom[pos:pos+2]
        page,col=divmod(18*(p-1)+t,46)
        rec=plan.packet[512*page:512*(page+1)];visits=1
        at=11*col
        tag=rec[at+10]
        data=int.from_bytes(rec[at:at+10],'little')
        if op('Lt',tag,16) or op('GtE',tag,128):
            action='compact'
            mask,risk=decode(tag,op)
            if op('Eq',mask,15):return finish('YES',(0,0,0,0))
            peak=0
            words=[]
            for i in range(4):
                if op('BitAnd',mask,1<<i):
                    words.append(0)
                    continue
                c=(data>>(20*i))&1048575
                x=op('BitAnd',c,524287)
                s=op('max',0,op('Sub',op('RShift',x,11),1))
                q=op('Sub',x,op('LShift',s,11))
                peak=op('max',peak,op('LShift',q,s))
                h=op('RShift',q,4)
                r=op('BitAnd',q,15)
                if op('Gt',r,8) or (op('Eq',r,8) and op('BitAnd',h,1)):h=op('Add',h,1)
                z=op('Add',op('LShift',s,7),h)
                if op('GtE',c,524288):z=op('Add',z,32768)
                words.append(z)
            if op('LtE',peak,10):return finish('IMPOSSIBLE')
            if op('GtE',peak,250):return finish('YES',words,risk)
            return finish()
        check(16<=tag<=61,'tail')
        w=rec[506]
        if op('Eq',w,65):w=64
        F=op('min',522,op('Add',op('Mult',8,w),12))
        per=op('FloorDiv',128,w)
        ident=int.from_bytes(rec[507:509],'little')+tag-16
        page=12+ident//per;at=4*w*(ident%per)
        span=plan.packet[512*page:512*(page+1)];visits+=1
        X=[]
        for j in range(4):
            raw=span[at+j*w:at+(j+1)*w]
            # Fixed wire sign-extension from the bottom 8w-1 bits.
            v=int.from_bytes(raw,'little')
            if op('NotEq',(raw[-1]>>7)&1,(raw[-1]>>6)&1):mask|=1<<j
            h=v & ((1<<(8*w-1))-1)
            if h>>(8*w-2):h-=1<<(8*w-1)
            X.append(op('Add',op('LShift',h,20),(data>>(20*j))&1048575))
        f=m.fn
        start(f)
        if op('Eq',F,522):
            action='split'
            words,ok,terms,_,_=f.longer(X)
            if not ok:return finish('IMPOSSIBLE'if f.strict(terms)[0]else'HOLD')
        else:
            action='carry'
            words,ok,terms=f.positive(X,F,2,0)
            if not ok:return finish('IMPOSSIBLE'if f.negative(terms,F,2)else'HOLD')
        updated=[];risk=0
        scale=op('LShift',1,F)
        for i,(x,z)in enumerate(zip(X,words)):
            if op('BitAnd',mask,1<<i):
                check(z==0,'zero witness')
                updated.append(0)
                continue
            t=op('abs',x)
            r=op('Sub',t,op('LShift',op('RShift',t,F),F))
            if op('Lt',t,2) or op('Lt',op('abs',op('Sub',op('LShift',r,1),scale)),4):
                risk|=1<<i
            if op('Eq',z,0) and op('LtE',x,-2):z=op('Add',z,32768)
            updated.append(z)
        return finish('YES',updated,risk)
    except M.Halt:
        return finish()
