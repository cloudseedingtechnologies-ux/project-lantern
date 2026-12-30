"""Numerical tariff. Instrument the actual kernel, separate fixed-field storage from arithmetic."""
from pathlib import Path
import ast
import branch,operator
import charge_gate as gate
gate.OPS.setdefault("FloorDiv",operator.floordiv)   # setup and interval arithmetic use explicit signed floors

NAMES=set('_used _masks _schedule _low _high _precise _contact _refine _address _allzero _mark'.split())
STRUCTURAL={'zip','enumerate','all','tuple','range','_empty','_banks','_step','_positions'}
def charge(k,*args):
    return ast.Call(ast.Name('_op',ast.Load()),[ast.Constant(k),*args],[])
class Transform(ast.NodeTransformer):
    def visit_Subscript(self,n):
        return n  # indexing and slices only
    def visit_UnaryOp(self,n):
        if isinstance(n.operand,ast.Constant):return n
        if not isinstance(n.op,ast.USub):raise ValueError(ast.dump(n))
        return charge('USub',self.visit(n.operand))
    def visit_BinOp(self,n):
        return charge(type(n.op).__name__,self.visit(n.left),self.visit(n.right))
    def visit_Compare(self,n):
        if len(n.ops)!=1:raise ValueError('comparison')
        if isinstance(n.ops[0],(ast.Is,ast.IsNot)):return n
        return charge(type(n.ops[0]).__name__,self.visit(n.left),self.visit(n.comparators[0]))
    def visit_AugAssign(self,n):
        raise ValueError('augmented assignment')
    def visit_Call(self,n):
        if n.keywords:raise ValueError('keywords')
        f=n.func
        if isinstance(f,ast.Name):
            if f.id in ('abs','max'):return charge(f.id,*map(self.visit,n.args))
            if f.id not in STRUCTURAL|NAMES:raise ValueError(f.id)
        elif isinstance(f,ast.Attribute):
            if f.attr=='bit_length':return charge(f.attr,self.visit(f.value))
            if f.attr not in ('append','reverse'):raise ValueError(f.attr)
        else:raise ValueError('call')
        return self.generic_visit(n)
def instrument():
    src=Path(branch.__file__).read_bytes()
    p=ast.parse(src)
    p.body=[n for n in p.body if isinstance(n,ast.FunctionDef)and n.name in NAMES|{'_box'}]
    if {n.name for n in p.body}!=NAMES|{'_box'}:raise ValueError('coverage')
    for i,n in enumerate(p.body):
        if n.name in NAMES:p.body[i]=Transform().visit(n)
    return compile(ast.fix_missing_locations(p),'<metered Branch kernel>','exec')
CODE=instrument()

def bind(m):
    scope=vars(branch).copy()
    def fetch(i):
        m.debit('rom')
        return branch._step(i)
    scope.update(_op=m.op,_step=fetch)
    exec(CODE,scope)
    return scope

def setup(raw,method):
    rows=branch.relay._group(raw)
    if method not in ('Branch102','Line102'):raise ValueError('name')
    m=gate.Meter(10**9)
    # All valid wires must perform these range comparisons and five accumulations per row.
    m.credits=30720
    m.units.update(dict(Compare=20480,Add=10240))
    m.width=19
    s=bind(m)
    entries=s['_used'](rows)
    mask,prop=s['_masks'](entries)
    mid=m.credits
    plans=s['_schedule'](entries)if method=='Branch102'else ([],[])
    ops=sum(len(p)for p in plans)
    wire=branch._encode(entries,mask,prop,plans)
    length=6+3*ops+(101*len(entries)+7)//8
    if wire!=branch.seal(raw,method)or m.credits!=sum(m.units[k]*p for k,p in gate.PRICE.items()):
        raise ValueError('seal tariff')
    return wire,dict(keys=len(entries),mask=mask,prop=prop,ops=ops,length=length,pages=(length+511)//512,
                group=mid,plan=m.credits-mid,credits=m.credits,mult=m.mul_width,bits=m.width,units=dict(m.units))

def charged(packet,q,method,cap=24576):
    # Use only on validated packets. No access to raw data.
    if type(cap)is not int or not 0<=cap<=24576 or type(q)is not int or not 1<=abs(q)<=16:raise ValueError('domain')
    if method not in ('Line102','Branch102')or type(packet)is not bytes or len(packet)!=15872:raise ValueError('shape')
    m=gate.Meter(cap)
    d=bind(m)
    xm=None
    pages=1
    route='budget'
    decision='HOLD'
    stage='begin'
    tries=pre=core=0
    w=()
    try:
        def decode(*args):
            nonlocal pages
            pages=len(args[0])//512
            return branch._decode(*args)
        d['_decode']=decode
        x,F,mask,stage,count=d['_box'](packet,q,method)
        if count!=pages:raise ValueError('page count')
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
    if m.credits!=sum(m.units[k]*p for k,p in gate.PRICE.items()):raise ValueError('price')
    return dict(outcome=decision,words=w,credits=m.credits,units=dict(m.units),denied=m.denied,box=xm,route=route,stage=stage,
                pages=pages,attempts=tries,rom_bytes=83*m.units['rom'],pre=pre,core=core,peak_result=m.width,peak_multiplier=m.mul_width)
