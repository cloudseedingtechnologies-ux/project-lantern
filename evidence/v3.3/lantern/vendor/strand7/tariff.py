"""Independently charge the route even when an attempted compression costs a page."""
from types import FunctionType,SimpleNamespace
import ast,builtins
import wire,reader,count,bill
from reader import branch,need,H
from count import Meter,gate
class Tree(bill.Transform):
    def visit_Call(self,n):
        if isinstance(n.func,ast.Name)and n.func.id=='len':return self.generic_visit(n)
        return super().visit_Call(n)
def code():
    p=ast.parse((H/'wire.py').read_bytes())
    p.body=[Tree().visit(n)for n in p.body if isinstance(n,ast.FunctionDef) and n.name in ('_targets','_gap','_choose','_prefix','_shorter')]
    need(len(p.body)==5,'coverage')
    return compile(ast.fix_missing_locations(p),'<stride tariff>','exec')
RULE=code()
def setup(raw,method):
    p,s=count.setup(raw,method)
    e=branch._used(branch.relay._group(raw))
    if method==wire.TABLE:
        s.update(reuse=0,attempt=s['bytes_used'],nodes=0,prefix=0,capacity=0,old=0,planning=0)
        need(wire.seal(raw,method)==p,'meter pair')
        return p,s
    m=Meter(10**8)
    d={'_op':m.op}
    exec(RULE,d)
    out,track=wire._rewrite(e,p,d)
    need(wire.seal(raw,method)==out,'meter compact')
    s.update(track)
    s.update(planning=m.credits)
    s['setup']+=m.credits
    s['bits']=max(s['bits'],m.width)
    for k,a in m.units.items():s['units'][k]+=a
    need(s['setup']==sum(s['units'][k]*p for k,p in gate.PRICE.items()),'setup price')
    if s['reuse']:
        need(not wire.tagged(out)and out==branch.seal(raw),'selector')
        s['bytes_used']=6+3*s['ops']+(101*s['keys']+7)//8
    else:
        need(wire.tagged(out)and s['nodes']<=s['old']and s['nodes']<=s['keys']+40,'plan')
        s['bytes_used']=s['attempt']
    s['pages']=(s['bytes_used']+511)//512
    need(s['pages']*512<=s['capacity'],'pages')
    return out,s
def compact_box(packet,q,method,public,d,m):return wire._compact(packet,q,d,m)
def adapt():
    scope=vars(count).copy()
    scope['reader']=SimpleNamespace(_box=compact_box,NAMES=wire.NAMES,TABLE=wire.TABLE)
    return FunctionType(count.charged.__code__,scope)
COMPACT=adapt()
def charged(packet,q,method,public=None,cap=24576):
    if method==wire.TABLE:return count.charged(packet,q,method,public,cap)
    need(public is None and method in wire.NAMES,'local')
    if wire.tagged(packet):return COMPACT(packet,q,method,public,cap)
    a=bill.charged(packet,q,'Branch102',cap)
    a['loads']=[a['units']['rom'],0,0]
    return a
