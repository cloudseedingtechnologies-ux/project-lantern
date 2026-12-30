"""Ridge-compatible conditional decoding. Older branches and charges carried forward."""
import struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import axis_gate as extra_gate
import moment_gate as double
import wedge_gate as wedge
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ridge'))
from sparse import atlas, M, Q, need, value, inspect_record, decode, loc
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
        token=int.from_bytes(record[25:27],'little')
        packed=op('GtE',token,376)
        if packed:
            need(1<=code<=96,'packed header')
            long_field=op('LtE',code,32)
            width=4 if long_field else 2
            coeff=struct.unpack('4b',record[5:9])
            scale_code=record[27]>>4
            bucket=op('RShift',op('Sub',511,token),3)
            label=op('Add',token,op('LShift',bucket,3))
            drop=op('Sub',op('Add',label,scale_code),321)
            best=0
            for k,u in enumerate(coeff):
                size=op('abs',u)
                if not k or op('Gt',size,best):pivot,best=k,size
            need(coeff[pivot]>0,'direction')
            wider=op('Eq',bucket,16)
            if wider:
                master=int.from_bytes(record[9:14+width],'little',signed=True)
                step=2 if long_field else 3
                vals=iter(int.from_bytes(record[i:i+step],'little',signed=True)
                        for i in range(14+width,14+width+3*step,step))
                corrections=[0 if i==pivot else next(vals)for i in range(4)]
            else:
                master=int.from_bytes(record[10:15+width],'little',signed=True)
                corrections=tuple((-1,0,1,-2)[record[9]>>(2*j)&3]for j in range(4))
            total=tuple(op('Add',op('FloorDiv',op('Mult',master,di),coeff[pivot]),c)
                for di,c in zip(coeff,corrections,strict=True))
            top=tuple(op('RShift',w,32 if long_field else 16)for w in total)
            fields=(int.from_bytes(record[:5],'little'),top,drop,scale_code,record[27]&15)
        else:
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
            extended=[];patch=b''
            for ix,t in enumerate((m,*v)):
                page_no,offset=loc(5*n*index+ix*n)
                if page_no not in visits:visits.append(page_no)
                k=(page_no-1)*512+offset
                if packed and ix:
                    patch+=tree[k:k+n]
                    limb=op('BitAnd',total[ix-1],0xffffffff if long_field else 65535)
                else:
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
        if bad or not packed:
            return done('IMPOSSIBLE'if bad else'HOLD','impossible'if bad else'box')
        # Both earlier votes are unresolved. Decode a normalized interval.
        negative=None
        raw=record[(24 if long_field else 25)if wider else 15+n:25]+patch
        moment=op('Eq',bucket,15)
        if wider:
            offset,half,lowmask=(262,1<<135,(1<<136)-1)if long_field else(232,1<<63,(1<<64)-1)
            low=int.from_bytes(raw,'little')
        elif moment:
            offset,half,lowmask=(290,1<<135,(1<<136)-1)if long_field else(258,1<<87,(1<<88)-1)
            low=int.from_bytes(raw[:-5],'little')
            companion=int.from_bytes(raw[-5:],'little')
        else:
            offset,half,lowmask,den=(318,1<<175,(1<<176)-1,1<<325) if long_field else (298,1<<127,(1<<128)-1,1<<305)
            low=int.from_bytes(raw,'little')
        exponent=op('Add',offset,op('Sub',p,op('Add',d,310)))
        if wider:
            predict,r2=wedge.predict(op,coeff,total,extended[0],exponent)
        else:
            predict=op('FloorDiv',op('LShift',master,exponent),op('Mult',extended[0],coeff[pivot]))
        displacement=op('Sub',op('BitAnd',op('Add',op('Sub',low,predict),half),lowmask),half)
        A=op('Add',predict,displacement)
        if op('NotEq',bucket,0):
            attempted=3
            action='wedge'if wider else'moments'if moment else'orthogonal'
            if wider:
                vote,data=wedge.gate(op,coeff,pivot,A,words,long_field,total,extended[0],exponent,r2)
            elif moment:
                vote,data=double.gate(op,coeff,pivot,A,words,long_field,companion)
            else:
                vote,data=extra_gate.gate(op,coeff,pivot,A,words,long_field,bucket)
            trace.append(dict(action=action,alpha=A,
                proof=data,proposal=words,result=vote,cost=meter.cost))
            if vote=='YES':return done('YES',action,words)
            negative=dict(rule=action,impossible=vote=='IMPOSSIBLE',cost=meter.cost)
            return done(vote,'impossible'if vote=='IMPOSSIBLE'else'box')
        box=[(den,den)]
        for k,di in enumerate(coeff):
            if op('BitAnd',mask,op('LShift',1,k)):
                box.append((0,0))
            else:
                w=op('LShift',op('Mult',A,di),7)
                box.append((op('Sub',w,16384),op('Add',w,16384)))
        attempted=3
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action='direction',scale=den,box=box,words=words,ok=ok,cost=meter.cost,amplitude=A))
        if ok:return done('YES','direction',words)
        bad=f.exclude_relative(box,words,mask)
        negative=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=bad,cost=meter.cost)
        trace[-1]['negative']=negative
        return done('IMPOSSIBLE'if bad else'HOLD','impossible'if bad else'box')
    except M.Halt:return done('HOLD','budget')
