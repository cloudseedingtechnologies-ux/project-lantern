"""Reachability of the full-size cache, and compact alternatives."""
from pathlib import Path
from types import SimpleNamespace as NS
import runpy,json
a=NS(**runpy.run_path(str(Path(__file__).resolve().with_name('audit.py'))))
bins=next(rows for key,rows in a.examples() if key=='all800')
bins=[(s,(r[0],1,0,0,0)) for s,r in bins]
seal=a.pack(bins)
q=a.rip.core(seal,15,1,24576,False)
a.require(q['plan']==(816,) and q['blocks']==65 and q['bins']==800,'reachable')
a.require(q==a.rip.core(seal,15,1,q['credits'],False),'exact')
for k in (q['credits']-1,0):
    w=a.rip.core(seal,15,1,k,False)
    a.require(w['decision']=='HOLD' and w['denied'] and not w['words'],'cut')
m=a.Meter(24576)
cache=a.wave.Factors(a.wave.public(),m)
a.wave.grouped(m.op,bins,cache,[0,1])
a.require(cache.size==13287 and cache.count==162,'full high bank')
# J>=P means any high arm has (6a+6)P + 1900 + (34a+1)H <= 24576.
max_by_active={}
for fields in range(2,6):
    choices=[]
    for h in range(1,66):
        maxp=min(800,64*h,(24576-1900-(34*fields+1)*h)//(6*fields+6))
        if maxp>=h:
            total=14*maxp+8194+108*fields*h+13287+3584
            choices.append((total,maxp,h))
    max_by_active[fields]=max(choices)
a.require(max(max_by_active.values())==(64659,321,65),'active packing')
print(json.dumps(dict(wire=seal.raw,occupied=800,macros=65,active_fields=2,
        high_loads=cache.count,loaded_bytes=cache.size,plan=q['plan'],price=q['credits'],
        initial_reserve=q['reserve'],exact_and_cut_caps=True,
        all_factor_5_field_bytes=14*800+8194+108*5*65+cache.size+3584,
        reaching_active_bytes_bins_blocks=max_by_active,
        compact=a.constants()['scratch']),sort_keys=True,indent=2))
