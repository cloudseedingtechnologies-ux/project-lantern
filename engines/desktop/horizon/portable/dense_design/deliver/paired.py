"""Mirror. Exact operation-counted reformulation of the Carry/Split preparer.

Use paired.prepare_wire(raw, sp=the_original_split_adapter). Returned state
is constructed by the adapter, including its canonical public image.
The unchanged extension's historical estimates are identified separately.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
from hashlib import sha256
import importlib.util
HOME=Path(__file__).resolve().parents[2]/'orbit_split'/'deliver'
PIN='7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb'
MODULE='3af56800ed51c87774bb9499bb9234d4678f60ea4bd0afdd8682272273f33ca6'
R=1<<234
M=(1<<255)-1
CACHE=576
CHUNK=128
STARTUP=91033
PUBLIC_SHA="d2b414ade74de30f2a099662fc0ae2fc1baad64b52cfaf2acb8e6ac37a34d8d6"
def need(t,m):
    if not t:raise ValueError(m)
def sha(buf):return sha256(buf).hexdigest()
@lru_cache(maxsize=1)
def check():
    manifest=(HOME/'SHA256SUMS').read_bytes()
    need(sha(manifest)==PIN,'Split inventory')
    for s in manifest.decode().splitlines():
        h,k=s.split('  ',1)
        need(sha((HOME/k).read_bytes())==h,k)
    need(sha((HOME/'baseline.py').read_bytes())==MODULE,'adapter')
    return True
@lru_cache(maxsize=1)
def adapter():
    check()
    spec=importlib.util.spec_from_file_location('mirror_original',HOME/'baseline.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
def initialize(sp=None):
    return source(sp).initialize()
def source(sp):
    check()
    if sp is None:return adapter()
    need(Path(sp.__file__).resolve()==(HOME/'baseline.py').resolve(),'source')
    return sp
def pair_read(rom,b):
    # The sorted canonical table contains t and -t symmetrically.
    view=memoryview(rom)
    slots=view[b.INDEX:b.TABLE].cast('H') if __import__('sys').byteorder=='little' else None
    def get(t):
        idx=t+2048
        j=slots[idx] if slots is not None else int.from_bytes(view[b.INDEX+idx*2:b.INDEX+idx*2+2],'little')
        p=b.TABLE+30*j
        q=b.TABLE+30*(1912-j)
        return int.from_bytes(view[p:p+30],'little'),int.from_bytes(view[q:q+30],'little')
    return get
def stage(raw,sp):
    # Keep an index into the original 7-byte wire for each entry in a bucket.
    # Python's (slot, first, second) tuples model reads of fixed wire bit fields.
    rows=sp.unpack(raw)
    cost=Counter(Compare=7*2048+96,Sub=6*2048)
    sx=[0]*257;sy=[0]*257
    for r in rows:sx[r[0]+128]=sy[r[1]+128]=1
    swap=sum(sx)<sum(sy)
    cost.update(Add=2*2048+2*257,Compare=1)
    groups=[[]for _ in range(257)]
    for i in range(2048):
        w=int.from_bytes(raw[7*i:7*i+7],'little')
        x=w&511;y=(w>>9)&511
        a,b1=((y,x)if swap else(x,y))
        l=((w>>18)&511)|(((w>>27)&511)<<255)
        h=((w>>36)&511)|(((w>>45)&511)<<255)
        groups[b1].append((a,l,h))
    cost.update(Add=2*2048+257)
    kset=[k for k in range(1,129)if groups[128+k]or groups[128-k]]
    cost.update(Compare=2*128+1,Add=128,Sub=128,LShift=2)
    return rows,groups,swap,kset,cost
def band(group,wx):
    d=x=y=0
    for j in range(0,len(group),CHUNK):
        a=p=r=0
        for h,l,w2 in group[j:j+CHUNK]:
            w=wx[h]
            a+=w;p+=w*l;r+=w*w2
        d+=a;x+=p&M;y+=r&M
        if j==0:u=p>>255;v=r>>255
        else:u+=p>>255;v+=r>>255
    adj=d<<7
    return d,x-adj,u-adj,y-adj,v-adj
def base(raw,sp):
    """Recreate all 544 Quartz records prior to the unmodified extension."""
    b=sp._build.b;at=b.atlas
    rom=sp.initialize()
    rows,groups,swap,active,scan=stage(raw,sp)
    n=sum(bool(g)for g in groups)
    pairs=sum(bool(groups[128+k]) and bool(groups[128-k]) for k in active)
    chunks=sum((len(g)+127)//128 for g in groups)
    # n, pairs, chunks and price calculations describe the schedule. They
    # cannot affect the reader choices. Optional clear surcharge is listed.
    out=bytearray(15872)
    get=pair_read(rom,b)
    cache=[None]*(CACHE+1)
    misses=0;lookups=0
    hit0=bool(groups[128])
    witnesses=at['_witness'](rows,None)
    pending=[]
    next_query=0
    for a in range(-16,17):
        h=16-abs(a)
        wx=[R]*257
        if a:
            # Populate the first array from a symmetric pair of actual records.
            tick=0
            for k in range(1,129):
                tick+=a
                wx[128+k],wx[128-k]=get(tick)
        zero=band(groups[128],wx) if hit0 else (0,0,0,0,0)
        z=[r<<234 for r in zero]
        center=list(z)
        even=[[c<<1 for c in z]for _ in range(h)]
        odd=[[0]*5 for _ in range(h)]
        for k in active:
            plus=groups[128+k];minus=groups[128-k]
            if plus and minus:
                p=band(plus,wx);q=band(minus,wx)
                e=[i+j for i,j in zip(p,q)]
                o=[i-j for i,j in zip(p,q)]
            elif plus:
                e=o=band(plus,wx)
            else:
                e=band(minus,wx);o=[-i for i in e]
            if a:
                for j in range(5):center[j]+=e[j]<<234
            tick=0
            for i in range(h):
                tick+=k
                lookups+=1
                inside=tick<=CACHE
                pair=cache[tick] if inside else None
                if pair is None:
                    p,q=get(tick)
                    pair=p+q,p-q
                    if inside:cache[tick]=pair
                    misses+=1
                c,d=pair
                evenrow,oddrow=even[i],odd[i]
                for j in range(5):
                    evenrow[j]+=e[j]*c
                    oddrow[j]+=o[j]*d
        for val in range(-h,h+1):
            if not a and not val:continue
            if val<0:
                G=[(u-v)>>125 for u,v in zip(even[-val-1],odd[-val-1])]
            elif val>0:
                G=[(u+v)>>125 for u,v in zip(even[val-1],odd[val-1])]
            else:G=[v>>124 for v in center]
            d,*N=G
            i=next_query;next_query+=1
            j=rom[b.PLAN+2*i]-16
            ray=rom[b.PLAN+2*i+1]
            need(j==val,'plan')
            if swap:
                pos=2*((j+16)*33+a+16)
                block,index=rom[pos:pos+2]
                off=(block-1)*512+index*28
            else:off=at['_address'](i)
            out[off:off+28]=at['_record'](d,N,witnesses)
            if any(abs(x)<=b.VALUE_ERR and not(witnesses&(1<<r))for r,x in enumerate(N)):
                pending.append((off+27,ray,(j,a)if swap else(a,j)))
    need(next_query==544,'completeness')
    # The paired-Q234 scratch is now released. Witnesses need no cached pair.
    del cache,wx,even,odd,groups
    exact={}
    for offset,ray,q in pending:
        if ray not in exact:exact[ray]=at['_witness'](rows,q)
        out[offset]=(out[offset]&240)|exact[ray]
    count=len(exact)
    # A limbwise upper invoice. All variable multiplicities come from this run.
    # The original bit-field packing and indexing conventions are unchanged.
    c0=Counter(rom=544,Sub=544)
    if swap:c0.update(Add=3*544,Mult=544,rom=544)
    first=Counter()
    # 32 nonzero first ticks times 128 symmetric loads.
    u=32*128
    first.update(Add=3*u,Sub=2*u,rom=3*u)
    # Each packed row costs seven numerical credits plus one index allowance.
    # Five running accumulators, two high and two low field extractions per
    # chunk. Include the adds into zero and charge loop chunk rounding.
    nr=33*2048
    first.update(Add=4*nr+33*(5*chunks+257),Mult=2*nr,BitAnd=66*chunks,
                 RShift=66*chunks,LShift=33*n,Sub=33*4*n)
    # Upper bound route tests for both sides of each pair and the center.
    na=len(active)
    second=Counter(Compare=33*(2*na+1),Add=33*(5*pairs+na),Sub=33*(5*pairs+na),
                    USub=33*5*(na-pairs),LShift=5*33+5*256)
    # Every pair updates its zero-tick sum except at a=0, which has no origin.
    second.update(LShift=5*32*na,Add=5*32*na)
    # Each cache probe costs one increment and a guard, plus a conservative
    # data-presence check. Each miss costs two addressing ops, three ROMs
    # and an exact sum and difference.
    need(lookups==256*na,'pair schedule')
    second.update(Add=lookups+2*misses,Sub=2*misses,rom=3*misses,Compare=2*lookups)
    second.update(Mult=10*lookups,Add=10*lookups+5*256,Sub=5*256)
    # Absolute gates, exceptional arithmetic, and all final shifts and fields.
    nrec=544
    pack=Counter(RShift=10*nrec,abs=8*nrec,Compare=8*nrec,bit_length=2*nrec,
                 Sub=3*nrec,max=4*nrec,LShift=5*nrec,BitAnd=4*nrec,Add=nrec+len(pending))
    # Conservative global radix grouping, and a full projected count scan for
    # each exceptional direction. 4 sums and their 4 zero tests per row.
    globalmask=Counter(Add=2*(4*2048+257)+4*2048+4,Compare=2*2047+4*2048,LShift=4)
    witness=Counter(Add=(6*2048+4+4*4097)*count,Compare=(4*4097)*count,
                    Mult=2*2048*count,LShift=4*count,BitAnd=len(pending),Sub=0)
    # Reference implementation counts fixed indexing and dispatch separately.
    # Additional upper allowance for inactive checks, query orientation, sign
    # routing, cache clearing and the location and mask of a pending witness.
    dispatch=Counter(Compare=6*544+4*33+33*257+2*len(pending),Sub=33,
                     abs=33,Add=CACHE+33+3*len(pending)+nrec)
    components={'wire_sort':scan,'first_axis':first,'second_axis':second,'plan':c0,
                'output':pack,'global_witness':globalmask,'projected_witness':witness,
                'dispatch':dispatch}
    allunits=Counter()
    for u in components.values():allunits.update(u)
    cost=sp._build.cost
    # The historical comparator bills support scan, grouping, first and
    # second axes, global mask and each exceptional projected scan separately.
    old=b.prices('Quartz',n,swap,count,len(pending))
    raw_passes=2+33+1+count
    byteROM=62*(32*128+misses)+1088*(1+int(swap))
    stats=dict(credits=cost(allunits),units=dict(allunits),logical_raw_passes=raw_passes,
               logical_raw_bytes=14336*raw_passes+6144,rom_bytes=byteROM,
               columns=n,paired_bands=pairs,abs_bands=na,chunks=chunks,swap=swap,
               pair_requests=lookups,pair_misses=misses,pair_hits=lookups-misses,
               zero_probes=count,eligible=len(pending),historical_quartz=old['credits'],
               historical_rom=old['rom_bytes'],historical_raw=old['logical_raw_bytes'],
               charges={k:cost(v)for k,v in components.items()})
    need(sum(stats['charges'].values())==stats['credits'],'schedule accounting')
    return bytes(out),stats,rows
def prepare_wire(raw,sp=None):
    sp=source(sp)
    a,meta,rows=base(raw,sp)
    rom=sp.initialize()
    pkt,p=sp._build.extend(rows,rom,a)
    return sp._State(pkt,dict(**p,original=meta,estimate=meta['credits']+p['extra_estimate']),rom)
def prepare(rows,sp=None):
    sp=source(sp)
    return prepare_wire(sp.pack(rows),sp)
def describe(state,sp=None):
    sp=source(sp)
    ans=sp.describe(state)
    m=state.meta
    x=m['original']
    ans.update(method='Mirror1',pins=dict(inventory=PIN,adapter=MODULE,public=sha(state.rom)),
               startup=STARTUP,
               mirror=x,extension=m['extra_estimate'],
               unpaired_setup=x['historical_quartz']+m['extra_estimate'],
               unpaired_public=x['historical_rom']+m['extra_rom_bytes'],
               unpaired_raw=x['historical_raw']+m['extra_raw_bytes'])
    need(ans["pins"]["public"]==PUBLIC_SHA,"Split public image")
    return ans
