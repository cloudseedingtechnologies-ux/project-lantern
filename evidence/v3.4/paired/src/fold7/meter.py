"""Count numerical operations on sealed images, retaining the Demand signed gate."""
from pathlib import Path
import ast
import fold
from fold import need,branch,pg
import bill,charge_gate as gate
class Meter(gate.Meter):
    def __init__(self,cap):
        super().__init__(cap)
        self.pages=1
        self.traffic=0
        self.loads=[0,0,0]
    def fetch(self,width):
        self.debit('rom')
        self.traffic+=width
        self.loads[(83,80,64).index(width)]+=1
class Transform(bill.Transform):
    def visit_Call(self,n):
        if isinstance(n.func,ast.Name) and n.func.id=='_dot':return self.generic_visit(n)
        return super().visit_Call(n)
def code():
    p=ast.parse(Path(fold.__file__).read_bytes())
    p.body=[Transform().visit(n)for n in p.body if isinstance(n,ast.FunctionDef)and n.name in ('_dot','_high')]
    need(len(p.body)==2,'instrumentation')
    return compile(ast.fix_missing_locations(p),'<fold costs>','exec')
CODE=code()
def bind(m):
    s=bill.bind(m)
    exec(CODE,s)
    return s
def setup(raw,method='Fold'):
    # Same validated grouping and exact zero/proportionality masks as the parent.
    rows=branch.relay._group(raw)
    m=Meter(10**8)
    m.credits=30720
    m.units.update(dict(Compare=20480,Add=10240))
    m.width=19
    s=bill.bind(m)
    e=s['_used'](rows)
    z,t=s['_masks'](e)
    base=m.credits
    occupied=[False]*129
    for k,v in e:occupied[m.op('abs',k)]=True
    mag=bytes(i for i in range(1,129)if m.op('NotEq',occupied[i],0))
    groups=0
    live=0
    for j in range(5):
        a=[]
        for k,r in e:
            if method=='Grid'or m.op('NotEq',r[j],0):a.append((r[j],k+128))
        live+=len(a)
        if method=='Fold':
            sentinel=524288
            lengths=[]
            for c,k in fold._scatter(a):
                if m.op('NotEq',c,sentinel):
                    sentinel=c
                    lengths.append([])
                lengths[-1].append(k)
            for v in lengths:m.op('Eq',len(v),1)
            groups+=len(lengths)
        else:groups+=len(a)
    pk=fold._record(e,z,t,method)
    length,mask,prop,M,last,flip=fold._H.unpack_from(pk)
    need(last==m.op('Add',128,e[-1][0]) and flip==m.op('Sub',128,e[0][0]),'endpoints')
    keys,lanes=fold._unpack(pk,M)
    need((mask,prop,keys)==(z,t,mag)and len(pk)==15872 and pk==fold.seal(raw,method),'seal')
    mul=terms=0
    for j,(one,many)in enumerate(lanes):
        mul+=len(one)+len(many)
        c=list(one)
        for v,r in many:
            need(len(r)>=2,'list')
            c.extend((v,k)for k in r)
        terms+=len(c)
        need(sorted(c)==sorted((r[j],k+128)for k,r in e if r[j]or method=='Grid'),'recover all terms')
    need((terms,mul)==(live,groups),'term count')
    need(m.credits==base+len(e)+130+5*len(e)*(method!='Grid')+(groups+live)*(method=='Fold'),'setup')
    need(m.credits==sum(m.units[k]*p for k,p in gate.PRICE.items()),'meter')
    return pk,dict(keys=len(e),mask=z,prop=t,bytes_used=length,pages=(length+511)//512,
        base=base,setup=m.credits,mult=m.mul_width,bits=m.width,units=dict(m.units),
        magnitude=M,last=last,flip=flip,terms=terms,products=mul,dot=terms+2*mul,radix=terms*3 if method=='Fold'else 0)
def charged(packet,q,public,cap=24576):
    # Same validity contract as Demand. The reader constructs and authenticates packet and public.
    need(type(packet)is bytes and len(packet)==15872 and type(public)is bytes and len(public)==pg.SIZE,'images')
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
        x,F,mask,stage,count=fold._box(packet,q,public,d,m)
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
