"""Meter the compact reader separately from optimizing and archive checks."""
import reader,ast,sys
from reader import branch,fold,pg,need,H
import bill,meter
from meter import gate,Meter
def initialize():
    tree=ast.parse((H/'reader.py').read_bytes())
    tree.body=[bill.Transform().visit(n)for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('_low','_close','_pick')]
    need(len(tree.body)==3,'coverage')
    return compile(ast.fix_missing_locations(tree),'<compact work>','exec')
CODE=initialize()
def bind(m):
    s=meter.bind(m)
    exec(CODE,s)
    s['_plain']=s['_dot']
    def dot(weights,packed):
        ops,links=packed
        return s['_close'](s['_plain'](weights,ops),links)
    s['_dot']=dot
    def fetch(i):
        m.fetch(83)
        return branch._step(i)
    s['_step']=fetch
    return s
def setup(raw,method):
    rows=branch.relay._group(raw)
    m=Meter(10**8)
    m.credits=30720
    m.units.update(dict(Compare=20480,Add=10240))
    m.width=19
    s=bind(m)
    e=s['_used'](rows)
    z,t=s['_masks'](e)
    base=m.credits
    if method==reader.TABLE:
        sites=[False]*129
        for k,v in e:sites[m.op('abs',k)]=True
        mags=bytes(i for i in range(1,129)if m.op('NotEq',sites[i],0))
        plans=([],[])
    else:
        mags=b''
        plans=s['_schedule'](e)
        for k,_ in e:
            if k<0:m.op('USub',k)  # Demand's charged sign-index convention
    plan=m.credits-base
    norm=[];wide=[]
    for k,row in e:
        if m.op('Eq',k,128)or m.op('GtE',row[0],256):wide.append((k+128,row))
        else:norm.append((k+128,row))
    p=reader._program(e,z,t,method)
    size,zero,prop,last,flip,l,r,mag,extra,flags=reader.HEAD.unpack_from(p)
    need(last==m.op('Add',128,e[-1][0])and flip==m.op('Sub',128,e[0][0]),'range')
    pre=m.credits
    sites,graphs,(ops,links)=reader._decode(p,l,r,mag,extra,flags)
    need((z,t,len(wide),mags,tuple(plans))==(zero,prop,extra,sites,graphs),'headers')
    index={k:row for k,row in norm}
    ordered=[v for k,v in e]
    supports=[];expected=[]
    dot=radix=testing=terms=mul=0
    for j in range(5):
        cells=[(v[j],k)for k,v in norm if not j or m.op('NotEq',v[j],0)]
        link=None
        if j and method!='Local':
            start=m.credits
            first=index[cells[0][1]] if cells else ordered[0]
            link=s['_pick'](supports,ordered,j,len(cells),first)
            testing+=m.credits-start
        one,multi=ops[j]
        if link is not None:
            m.op('Add',0,m.op('LShift',1,j))
            i,a,d=link
            need(not one and not multi and d and all(v[j]*d==v[i]*a for v in ordered),'column identity')
            expected.append((j,i,a,d))
            dot+=10
            mul+=1
            continue
        supports.append((j,len(cells)))
        count=0
        old=524288
        for c,k in fold._scatter(cells):
            if m.op('NotEq',c,old):
                old=c
                count+=1
        actual=list(one)
        for c,loc in multi:
            need(len(loc)>=2,'repeat')
            actual.extend((c,i)for i in loc)
        need(sorted(actual)==sorted(cells+[(v[j],k)for k,v in wide]),'column reconstruction')
        for _ in range(count):m.debit('Compare')
        need(count+len(wide)==len(one)+len(multi),'groups')
        radix+=3*len(cells)
        dot+=len(actual)+2*(count+len(wide))
        terms+=len(actual)
        mul+=count+len(wide)
    need(links==expected and p==reader.seal(raw,method),'decode')
    need(m.credits==sum(m.units[k]*price for k,price in gate.PRICE.items()),'meter')
    need(dot<=15*len(e)and len(wide)<=9 and size<=4608 and flags==sum(1<<x[0]for x in links),'cap')
    return p,dict(setup=m.credits,units=dict(m.units),base=base,plan=plan,other=pre-base-plan,
        testing=testing,radix=radix,dot=dot,terms=terms,multiplies=mul,link_count=len(links),extra=len(wide),
        keys=len(e),mask=z,prop=t,bytes_used=size,pages=(size+511)//512,ops=l+r,magnitude=mag,
        bits=m.width,mult=m.mul_width,last=last,flip=flip)
def charged(packet,q,method,public=None,cap=24576):
    need(type(packet)is bytes and len(packet)==15872 and method in reader.NAMES,'sealed')
    need(type(public)is bytes and len(public)==pg.SIZE if method==reader.TABLE else public is None,'public')
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'domain')
    m=Meter(cap)
    d=bind(m)
    xm=None
    route='budget'
    decision='HOLD'
    stage='begin'
    tries=pre=core=0
    w=()
    try:
        x,F,mask,stage,count=reader._box(packet,q,method,public,d,m)
        need(count==m.pages,'records')
        xm=(x,F,mask)
        pre=m.credits
        tries=1
        route='factor'if F==498 else'ordinary'
        score=gate._factor if F==498 else gate._ordinary
        decision,w=score(x,mask,m.op)
        if decision=='MORE':
            tries=2
            decision,w,route=gate._fallback(x,F,mask,m.op)
        core=m.credits-pre
        if decision=='YES':
            signed=[]
            for a,b in zip(w,x,strict=True):
                if m.op('Eq',a,0)and m.op('Lt',b,0):a=m.op('Add',a,32768)
                signed.append(a)
            w=tuple(signed)
    except gate.Stop:
        decision='HOLD'
        w=()
        route='budget'
    need(m.credits==sum(m.units[k]*p for k,p in gate.PRICE.items())and sum(m.loads)==m.units['rom'],'price')
    return dict(outcome=decision,words=w,credits=m.credits,units=dict(m.units),denied=m.denied,box=xm,route=route,stage=stage,
                pages=m.pages,attempts=tries,rom_bytes=m.traffic,loads=m.loads,pre=pre,core=core,peak_result=m.width,peak_multiplier=m.mul_width)
