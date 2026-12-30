"""Numerical cost of each new seal, excluding public initialization and online gates.
Only for charging and checking correct sessions. Call duet.Client for a validated seal.
"""
from pathlib import Path
from collections import Counter
import ast,sys
import duet as d
from duet import need,reader,pg
import count,bill
from meter import Meter,gate

class Transform(bill.Transform):
    def visit_Call(self,n):
        if isinstance(n.func,ast.Name)and n.func.id in ('len','_cost'):return self.generic_visit(n)
        return super().visit_Call(n)

def compile_meter():
    names={'_parents','_join','_parities','_pair_weights','_combine','_cost','_pick'}
    src=ast.parse((d.H/'duet.py').read_bytes())
    src.body=[Transform().visit(f)for f in src.body if isinstance(f,ast.FunctionDef)and f.name in names]
    need({f.name for f in src.body}==names,'coverage')
    return compile(ast.fix_missing_locations(src),'<duet credits>','exec')
CODE=compile_meter()

class Trace:
    def __init__(self):
        self.m=Meter(10**8)
        self.high={}
        self.stages={}
        self.generation={}
        self.plans=0
        self.radix=0
        self.parity_used=False
        self.parity_price=0
    def parity(self,e,o,t):
        self.parity_used=t
        self.parity_price=d._cost(e)+d._cost(o)
    def planning(self,sz):self.plans=sz
    def observe(self,j,neg,stage,n):
        q=-j if neg else j
        self.stages[str(q)]=stage
        if n:
            self.generation[str(j)]=n-1
        if stage!='ordinary':self.high[str(q)]=n-1
    def solo(self,q,stage,last):
        self.stages[str(q)]=stage
        if stage in ('marked','refined'):
            self.high[str(q)]=max(1,last)
            self.generation[str(q)]=max(1,last)
    def groups(self,fields):
        # One zero check per field, one comparison per nonzero term,
        # one singleton test per group. Three scatter passes priced separately.
        groups=d._groups(fields)
        tests=5*len(fields)
        for one,many in groups:
            terms=len(one)+sum(len(sites)for t,sites in many)
            tests+=terms+len(one)+len(many)
            self.radix+=3*terms
        for j in range(tests):self.m.debit('Compare')
        return groups

def price(units):
    return sum(n*gate.PRICE[k]for k,n in units.items())

def setup(raw,method,public=None):
    need(method in d.NAMES and (public is None if method=='DuetLocal'else type(public)is bytes and len(public)==pg.SIZE),'scope')
    packet,init=count.setup(raw,reader.TABLE)
    rows=d.branch.relay._group(raw)
    # Second computation of rows is an offline instrumentation aid. The actual program groups once.
    t=Trace()
    m=t.m
    meter=count.bind(m)
    meter.update(B=d.B,MASK=d.MASK,_groups=t.groups)
    exec(CODE,meter)
    b=d._run(packet,method,public,rows,meter,t)
    active=init['mask']!=15
    local=method=='DuetLocal'
    single=method=='Solo'
    num=(32 if single else 16)*active
    reads=[num,0,0]if local else[num,2*num,num*init['magnitude']]
    need(m.loads==reads and m.units['rom']==sum(reads) and m.traffic==sum(v*k for v,k in zip(reads,(83,80,64))),'traffic')
    need(len(t.stages)==32*active,'addresses')
    need(price(m.units)==m.credits and price(init['units'])==init['setup'],'charges')
    need(m.width<=1023 and m.mul_width<=511,'width')
    heads=Counter(t.stages.values())
    even=len(t.generation)
    stats=dict(setup=m.credits+init['setup'],core=m.credits,base=init['setup'],core_units=dict(m.units),base_units=init['units'],
        keys=init['keys'],mask=init['mask'],mags=init['magnitude'],steps=t.plans,links=init['link_count'],extra=init['extra'],radix=init['radix']+t.radix,
        init=1316 if local else pg.INIT,public=1328 if local else pg.SIZE,public_read=m.traffic,loads=m.loads,peak=max(m.width,init['bits']),
        mult=max(m.mul_width,init['mult']),parity=int(t.parity_used),pair_dot=t.parity_price+25+2*init['magnitude'] if method in ('Parity','Choose') and active else 0,
        two_dot=2*init['dot'],marked=heads['marked'],refined=heads['refined'],walks=even,steps_built=sum(v-1 for v in t.generation.values()),
        high=t.high,generation=t.generation,stages=t.stages,original=init['bytes_used'],
        needed={q:max(1,init['flip']if int(q)<0 else init['last'])for q in t.high})
    need(all(end<=t.high[q]for q,end in stats['needed'].items()),'high endpoints')
    need(stats['pair_dot']<stats['two_dot'] if method=='Choose'and t.parity_used else True,'price selection')
    need(stats['pair_dot']>=stats['two_dot'] if method=='Choose'and active and not t.parity_used else True,'rejection')
    return b,stats
