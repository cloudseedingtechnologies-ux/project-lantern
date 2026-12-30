"""Standalone cache-layout check. Do not install or alter either reader.
Charge one cold fill per original ROM block, then structurally extract limbs
from charged blocks instead of retaining a second cache of unpacked tuples.
"""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import need,sha
from scratch import inputs,prior_cost
c=stripe.c

class Single(c.shore.beam.power.Lookup):
    __slots__=('n','visits')
    def __init__(self,bank,meter):
        self.n=len(bank)//103;self.visits=0
        super().__init__(bank,meter)
    def get(self,i):
        self.visits+=1
        n=self.n;g=i>>2
        at=80*g+83*n
        tail=self.block(n+g,at,min(80,len(self.bank)-at))
        high=self.block(i,83*i,83)
        # b[0:51] is the low limb. b[51:103] is the high limb.
        p=20*(i&3)
        return int.from_bytes(high[51:]+tail[p:p+20],'little'),int.from_bytes(high[:51],'little')

def run(s,engine,cap,variant):
    r,k,_=c.BANKS[engine]
    m=r.Meter(cap);op=m.op
    cache=Single if variant else r.beam.Factors
    rom=cache(r.beam.public(),m)
    limit=min(96-6*(s.packet[7]>>3),7680-s.used)
    need(not op('Gt',s.light,8) and not op('Eq',s.fixed,15) and not op('Lt',limit,5),'scope')
    def sites():return c.ck.decode(s.packet)
    note={}
    swap,dim,sums,anchors=c.axis(m,sites,s.fixed)
    col,_=c.collapse(m,sites,r.beam,k,rom,swap,anchors)
    status=c.contacts(m,r.beam,k,rom,col,anchors,note)
    c.exact_ties(m,sites,swap,anchors,status,note)
    p=c.encode(m,swap,anchors,status,limit,note)
    need(sum(map(len,rom.seen.values()))==rom.size,'blocks')
    if variant:need(not rom.entries,'duplicate cache')
    return dict(bill=m.credits,rom=rom.size,units=dict(m.units),width=m.width,mult=m.mul_width,
                chunks=rom.count,payload=p.hex()),dict(extractions=rom.visits if variant else len(rom.entries))
def replay():
    report={}
    for key,(r,_,_)in c.BANKS.items():
        rows={}
        for name,w,H in inputs():
            obj=r.make(w,H);s=obj.state;cap=c.LIMIT-prior_cost(obj)
            ref,bill=c.make_relation(s,key,cap)
            v,x=run(s,key,cap,False);z,y=run(s,key,cap,True)
            need(v==z,'different cache result')
            need(v['units']==bill['units']and v['rom']==bill['public_reads']and
                 v['payload']==ref.packet[s.used:ref.used].hex(),'different relation')
            rows[name]=dict(wire=sha(w),packet=ref.digest,stored_limbs=x['extractions'],
                            live_extractions=y['extractions'],bill=z['bill'],rom=z['rom'])
        report[key]=rows
    return report
def measure():
    import tracemalloc,gc
    result={}
    for engine,(r,_,_)in c.BANKS.items():
        r.beam.public();rows={}
        for name,w,H in inputs():
            if name not in ('sky18','sky19','sky22','split07'):continue
            obj=r.make(w,H);s=obj.state;cap=c.LIMIT-prior_cost(obj)
            record={}
            for variant in (False,True):
                gc.collect();tracemalloc.start()
                x,_=run(s,engine,cap,variant)
                active,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
                record['single'if variant else 'duplicate']=peak
            rows[name]=record
        result[engine]=rows
    return dict(runtime=sys.version,comparison=result)
if __name__=='__main__':
    if len(sys.argv)==1:result=replay()
    elif sys.argv[1:]==['--host']:result=measure()
    else:raise ValueError('expected no arguments or --host')
    print(json.dumps(result,indent=2,sort_keys=True))
