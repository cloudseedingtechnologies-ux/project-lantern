"""Crest. Post-draw experiment for hard directional contacts.
A shared scale ladder bounds the raw residual in each lane. Never sees an address,
a numerical answer or a reference during preparation.
"""
from pathlib import Path
import sys
from collections import Counter
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'horizon13'))
import shore,ripple
from shore import beam,arc,ck,need,Meter,Stop,hy,sha
S=arc.witness
LIMIT=S.moment.Budget

def factor(op,mul):
    # Directed error < 2 ticks of Q960 for every |mul|<=16.
    one=op('LShift',1,960)
    v=one
    # Multiply by the small numerator after splitting at 480 bits.
    mask=op('Sub',op('LShift',1,480),1)
    for i in range(96,0,-1):
        h,l=beam.split(op,v,480,mask)
        x=op('Add',op('LShift',op('Mult',mul,h),480),op('Mult',mul,l))
        v=op('Add',one,op('FloorDiv',x,op('LShift',i,9)))
    return beam.split(op,v,480,mask),mask,one

def coefficients(op,sites,u,v,lanes):
    totals=[0]*4;items={}
    low=2048;high=-2048
    for x,y,row in sites:
        i=op('Add',op('Mult',x,u),op('Mult',y,v))
        if op('Lt',i,low):low=i
        high=op('max',high,i)
        if i not in items:items[i]=[0]*5
        t=items[i];t[0]=op('Add',t[0],row[0])
        for j in lanes:
            t[1+j]=op('Add',t[1+j],row[1+j])
            totals[j]=op('Add',totals[j],row[1+j])
    anchors={}
    for j in lanes:
        t=totals[j]
        need(S.moment.boundary(op,t),'anchor')
        e=op('Sub',op('bit_length',op('abs',t)),9) if op('NotEq',t,0) else 0
        anchors[j]=op('RShift',t,e),e
    for row in items.values():
        for j in lanes:
            row[j+1]=op('Sub',op('LShift',row[j+1],11),op('Mult',row[0],totals[j]))
    return low,high,items,anchors

def signs(op,mul,lo,hi,items,lanes):
    step,mask,power=factor(op,mul)
    high=[0]*4;low=[0]*4
    for i in range(lo,hi+1):
        limb=beam.split(op,power,480,mask)
        if i!=hi:power=beam.mul(op,*limb,*step,480)
        if i not in items:continue
        row=items[i]
        for j in lanes:
            if op('Eq',row[j+1],0):continue
            high[j]=op('Add',high[j],op('Mult',limb[0],row[j+1]))
            low[j]=op('Add',low[j],op('Mult',limb[1],row[j+1]))
    labels={}
    edge=op('LShift',1,62)
    for j in lanes:
        n=op('Add',op('LShift',high[j],480),low[j])
        labels[j]=0 if op('LtE',op('abs',n),edge) else (-1 if op('Lt',n,0)else 1)
    return labels

def extra(s,ev,notes,maximum=LIMIT):
    # Keep only the first 16 flagged directions while the original
    # preparer is running. All extended work is paid from its remainder.
    need(ev.fee<=maximum<=LIMIT,'cap')
    m=Meter(maximum-ev.fee)
    op=m.op
    terms=[(*t[:6],tuple(t[6:]))for t in ev.proofs]
    count=Counter(t[0]for t in terms)
    todo={};log=[];reads=0;status='unused';before=len(terms)
    try:
        n=0
        for j,u,v,reason,*_ in notes:
            if reason!='uncertain':continue
            for _ in range(6):m.debit('Add')
            todo.setdefault((u,v),[]).append(j)
            n+=1
            if n>=16:break
        for (u,v),lanes in todo.items():
            # One more compressed scan per ray. No extra projected storage
            # is carried between scans.
            status='complete'
            reads+=512*((s.used+511)//512)
            lo,hi,items,anchors=coefficients(op,ck.decode(s.packet),u,v,lanes)
            r=op('FloorDiv',16,op('Add',u,op('abs',v)))
            changes={j:[]for j in lanes};bad=set()
            for direction in (1,-1):
                last=[1]*4
                for i in range(1,r+1):
                    k=op('Mult',i,direction)
                    ans=signs(op,k,lo,hi,items,lanes)
                    for j,t in ans.items():
                        if op('Eq',t,0):bad.add(j)
                        elif op('NotEq',t,last[j]):
                            changes[j].append(k);last[j]=t
            del items
            for j in lanes:
                cuts=tuple(changes[j])
                if j in bad or not (u and v) and len(cuts)>3 or count[j]>=4:
                    log.append([u,v,j,'withheld']);continue
                # Parity even, reference sign positive. Both radial halves
                # start at +1. A flip at |k|=1 is a legitimate first cut.
                for _ in range(8+5*len(cuts)):m.debit('Add')
                terms.append((j,*anchors[j],u,v,2,cuts))
                count[j]+=1;log.append([u,v,j,'complete',list(cuts)])
    except Stop:status='spent'
    seal=S.pack(s,terms) if len(terms)>before else ev.seal
    need(sum(count.values())<=16 and max(count.values(),default=0)<=4,'slots')
    return seal,dict(status=status,additional=m.credits,total=m.credits+ev.fee,
        mult=max(ev.mult,m.mul_width),width=max(ev.width,m.width),plus=len(terms)-before,
        reads=reads,prior=ev.fee,radials=log,packet=seal.digest,used=seal.used,denied=m.denied)

def make(raw,H,engine='Shore'):
    need(engine in ('Shore','Ripple'),'engine')
    early,fee,reads=hy.prefix(raw,H)
    probe=fee
    if not early:
        items,light,bill=ck.screening(raw);fee+=bill;reads+=ck.RAW
        if ck.eligible(len(items),light,H):
            s=ck.finish(raw,items,light,bill)
            del items
            ev,notes=S.prepare(s)
            t,rec=extra(s,ev,notes)
            reads+=512*((s.used+511)//512)+ev.public_reads+rec['reads']
            return hy.Plan('Crest'+engine,H,engine,s.raw,t,fee+s.extra+rec['total'],reads,False,probe),rec
        del items
    t=shore.base.facet_horner.prepare(raw)
    return hy.Plan('Crest'+engine,H,'Horner',t.raw,t,fee+t.setup,reads+t.reads,early,probe),None

def ask(plan,a,b,cap=24576):
    engine=plan.policy.removeprefix('Crest')
    need(engine in ('Shore','Ripple')and plan.policy=='Crest'+engine,'policy')
    x=shore if engine=='Shore'else ripple
    return x.ask(plan._replace(policy='Horizon131'if engine=='Shore'else 'Ripple131'),a,b,cap)
