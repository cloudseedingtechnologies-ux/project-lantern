"""Three comparable bounded readers. No experiment labels or family selectors."""
from packed import *
from meter import Meter,Halt,PRICE
from numeric import Q
CAP=24576
NODES=15
OPENS=2
GATES=10
P=16
DENSE_CAP=131072
def read(rom,raw,q,a,m,tree,cap=CAP,node_cap=NODES,opens=OPENS,checks=GATES,instrument=Meter):
    need(type(q)==int and 0<abs(q)<=16 and a in (*METHODS,"A2","B0") and len(raw)==P*PAGE*ROW.size,'inputs')
    need(len(tree)==(2*P-1)*NODE,'tree')
    g=grid(m);layout=plan("B" if a=="B0" else a,m)
    met=instrument(cap,rom);fn=met.fn
    visits=[];pages=[];trace=[];decisions=0
    def node(j):
        need(1<=j<2*P and j not in visits and len(visits)<node_cap,'node cap')
        visits.append(j)
        v=decode(tree[(j-1)*NODE:j*NODE],layout)
        if a in ('B','B0'):return fn.constant_B(met.fetch,v,q,g) or fn.moment(v,pre)
        if a=='A2':return fn.split_chord(met.fetch,v,q)
        if a=='C':return fn.constant_C(met.fetch,v,q,g) or fn.hist(v,pre,q)
        return fn.chord(met.fetch,v,q)
    def finish(reason,words=()):
        need(len(pages)<=opens and decisions<=checks and met.cost<=cap,'budget')
        need(sum(met.t[k]*PRICE[k] for k in PRICE)==met.cost,'bill')
        return dict(status='YES' if words else 'HOLD',reason=reason,words=words,credits=met.cost,
                    units=met.t,visits=visits,opens=pages,attempts=decisions,trace=trace,
                    denied=met.denied)
    try:
        if a in ('B','B0'):pre=fn.prep_B(met.fetch,q,g,a=='B0')
        if a=='C':pre=fn.prep_C(met.fetch,q,g)
        rawbox=node(1);tight=rawbox
        active={1:(fn.priority(rawbox),rawbox)}
        action='root';j=1
        while True:
            decisions+=1
            words,cert=fn.gate(tight)
            trace.append(dict(action=action,node=j,box=tight,words=words,ok=cert,cost=met.cost))
            if cert:return finish(action,words)
            if decisions>=checks:return finish('gate_cap')
            available={u:v for u,v in active.items() if (u<P and len(visits)+2<=node_cap) or (u>=P and len(pages)<opens)}
            if not available:return finish('structural_cap')
            j=fn.choose(available)
            discarded=active.pop(j)[1]
            if j<P:
                action='split';add=[]
                for z in (2*j,2*j+1):
                    sub=node(z)
                    active[z]=(fn.priority(sub),sub);add.append(sub)
            else:
                action='open'
                page=j-P;pages.append(page);size=ROW.size*PAGE
                add=[fn.direct(met.fetch,ROW.iter_unpack(raw[page*size:(page+1)*size]),q)]
            rawbox=fn.combined(rawbox,discarded,add)
            tight=fn.intersect(tight,rawbox)
    except Halt:
        return finish('arithmetic_cap')
def dense(rom,raw,q):
    met=Meter(DENSE_CAP,rom);fn=met.fn
    box=fn.direct(met.fetch,ROW.iter_unpack(raw),q)
    w,ok=fn.gate(box)
    return dict(status='YES' if ok else 'HOLD',box=box,words=w if ok else (),credits=met.cost,units=met.t)
def audit(ref,box,words,decision):
    l,h=box[0];a,b=zip(*box[1:],strict=True)
    need(ref.contains(l,h,a,b,Q),'failed independent interval')
    if not words:
        need(not decision,'no delivery')
        return ('MISSING',None)
    label,err=ref.check(words)
    need(label in ('YES','NO') and (not decision or label=='YES'),'invalid numerical verdict')
    return label,err
