"""Packed numerical payload model and separate optional Python allocation probe.
The compact model counts integer buffers, not interpreter headers or allocator fragmentation.
"""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import samples,need,sha
from certify import prior_cost
from duplex import fixtures
c=stripe.c

def inputs():
    for key,w,qs in samples():yield key,w,len(qs)
    for j,(_,w,rows,*_)in enumerate(fixtures()):yield 'split%02d'%j,c.ck.old.pack(rows),1

def working(cache,first,profile,raw,axis,buckets,lanes,mixed,exact):
    # Values in bytes. The (score,row) exact map is dimensioned with a
    # direct signed-score slot index and a list of live signed-score keys.
    # The index map is a layout estimate, not additional executed work.
    cells=axis*2*lanes
    final=cells*112
    sums=buckets*lanes*112
    roots=mixed*112*(axis+1)
    scope=lanes*62
    plane=max((p*(2+4*t)+4097*2 for p,t in exact),default=0)
    blocks=dict(occupancy=514,fold=first+sums+final,
                align=cache+final+roots+scope,identity=cache+final+scope+plane,
                serialize=cache+final+scope+96)
    peak=max(blocks.values())
    return dict(buffers=blocks,working=peak,public_plus_packet_plus_buffers=profile+raw+peak)
def inspect(engine,base):
    r,k,_=c.BANKS[engine]
    m=r.Meter(c.LIMIT-prior_cost(base))
    s=base.state
    op=m.op
    need(not op('Gt',s.light,8)and not op('Eq',s.fixed,15),'shape')
    need(not op('Lt',min(96-6*(s.packet[7]>>3),15*512-s.used),5),'room')
    def sites():return c.ck.decode(s.packet)
    rom=r.beam.Factors(r.beam.public(),m)
    swap,dim,sums,a=c.axis(m,sites,s.fixed)
    col,b=c.collapse(m,sites,r.beam,k,rom,swap,a)
    before=(rom.size,len(rom.entries),len(rom.seen))
    note={}
    status=c.contacts(m,r.beam,k,rom,col,a,note)
    after=(rom.size,len(rom.entries),len(rom.seen))
    exact=[]
    for y in c.SIDES:
        for i,x in enumerate(c.SLOPES):
            lanes=sum(status[y,j][i]==c.UNKNOWN for j in a)
            if lanes:
                p=len({x*(v if swap else u)+y*(u if swap else v)for u,v,z in sites()})
                exact.append((p,lanes))
    c.exact_ties(m,sites,swap,a,status,note)
    c.encode(m,swap,a,status,min(96-6*(s.packet[7]>>3),7680-s.used),note)
    _,bill=c.make_relation(s,engine,c.LIMIT-prior_cost(base))
    need(bill['fee']==m.credits and bill['public_reads']==after[0],'instrumentation')
    return dict(before=before,after=after,columns=len(col),buckets=b,lanes=len(a),
                mixed=2*len(a)-note['constant_sign_rows'],exact=exact)
def estimate(stats,k,pub):
    nf=(1<<k)+2*(1<<(11-k))+1
    blocks=nf+(nf+3)//4
    bitmap=(nf+7)//8+(blocks+7)//8
    def project(cache_mode):
        def cache(row):
            raw,count,_=row
            return raw+bitmap+(103*count if cache_mode=='duplicate'else 0)
        return working(cache(stats['after']),cache(stats['before']),pub,15872,
            stats['columns'],stats['buckets'],stats['lanes'],stats['mixed'],stats['exact'])
    return dict(measure=stats,duplicate=project('duplicate'),alias=project('alias'))
def main():
    out={}
    for key,(r,k,_)in c.BANKS.items():
        public=r.beam.build()[1]['public']
        entries={}
        for name,w,H in inputs():
            o=r.make(w,H)
            rows=inspect(key,o)
            entries[name]=estimate(rows,k,public)
        nf=(1<<k)+2*(1<<(11-k))+1
        groups=16*(2 if k==8 else 5)
        full=(nf*103,nf,nf+(nf+3)//4)
        ceiling=estimate(dict(before=full,after=full,columns=8,buckets=groups,lanes=4,
                mixed=8,exact=[(1024,4)]),k,public)
        peaks={mode:max(r[mode]['working']for r in entries.values())for mode in ('alias','duplicate')}
        out[key]=dict(public=public,rows=entries,peaks=peaks,ceiling=ceiling)
    return out

def host():
    import tracemalloc,gc,platform
    out={}
    for key,(r,k,_)in c.BANKS.items():
        r.beam.public()
        peak={}
        for name,w,H in inputs():
            x=r.make(w,H);cap=c.LIMIT-prior_cost(x)
            gc.collect();tracemalloc.start(1)
            alt,receipt=c.make_relation(x.state,key,cap)
            current,size=tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak[name]=dict(bytes=size,retained=current,packet=sha(alt.packet))
        out[key]=dict(peak=max(v['bytes']for v in peak.values()),rows=peak)
    return dict(runtime=sys.version,host=platform.machine(),measured=out)

if __name__=='__main__':
    if len(sys.argv)==1:result=main()
    elif sys.argv[1:]==['--host']:result=host()
    else:raise ValueError('expected no arguments or --host')
    print(json.dumps(result,sort_keys=True,indent=2))
