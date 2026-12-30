"""Independent logical setup estimate for the table-free scalar relay.

Use measure(raw) on legal source rows. No producer or external data is imported.
The accounting cache belongs only to the offline reviewer. It is excluded from
the modeled receiver and can be discarded between calls with clear_cache().
"""
from collections import Counter
from functools import cache
from struct import iter_unpack

PRICE=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,
           BitAnd=1,abs=1,min=1,max=1,bit_length=1,Compare=1,isqrt=64,
           rom=4,wide=2)
# Numerical expression counts reproduced on the sealed compact.py.
STEPS=dict(Add=95,BitAnd=16,FloorDiv=50,LShift=50,Mult=60,RShift=62,wide=283)
DIRECT=dict(Add=16,FloorDiv=16,Mult=4064,RShift=8176,wide=8160)
MODULE=dict(LShift=5,Sub=2)
S=1<<328
MASK=S-1


def _need(t,m):
    if not t:raise ValueError(m)


def _cost(c):
    return sum(PRICE[k]*v for k,v in c.items())


def memory(pairs,active):
    # Intentionally allow simultaneous duplicate row and packet buffers,
    # including one extra supplied archive on the optional comparison path.
    fields=dict(groups=257*14,pair_list=29*pairs if active else 0,
                high_steps=16*83 if active else 0,working_slots=64*128,
                signed_rows=2*257*32 if active else 0,
                mutable_packet=15872,optional_input_packet=15872)
    return fields


@cache
def _low(t):
    # Independent Q352 direct signed Horner enclosure. 64*4^129*2^352 < 129!.
    if t==0:return 1<<250
    a=b=1<<352
    for j in range(128,0,-1):
        u,v=sorted((a*t,b*t))
        a=(1<<352)+u//(512*j)
        b=(1<<352)-(-v//(512*j))
    _need((a-1)>>102==(b+1)>>102,'Q250 reference')
    return (a-1)>>102


@cache
def _step(p):
    x=t=1<<688
    for i in range(1,97):
        t=sum(t<<b for b in range(5)if p>>b&1)//(i<<9)
        x+=t
    _need(x>>32==(x+193)>>32,'Q656 reference')
    return x>>32


def _wide(x,y,mul=False):
    if mul:
        _need(max(x.bit_length(),y.bit_length())<=511,'multiplier')
        return x.bit_length()+y.bit_length()>511
    return max(x.bit_length(),y.bit_length())>511


@cache
def _walk(p):
    # Count all width-dependent debits against actual input bit lengths.
    inc=_step(p)
    a,b=divmod(inc,S)
    h,l=S,0
    totals=Counter(RShift=1,BitAnd=1,LShift=1,wide=2)
    weights=[(h,l)]
    for _ in range(256):
        wide=sum(_wide(x,y,True)for x in (h,l)for y in (a,b))
        x=h*b+l*a
        t=l*b
        y=x+(t>>328)
        v=h*a+(y>>328)
        wide+=_wide(h*b,l*a)+_wide(x,t>>328)+_wide(h*a,y>>328)
        wide+=_wide(t,328)+_wide(y,328)+_wide(v,328)+_wide(v,MASK)
        totals.update(Mult=4,Add=3,RShift=3,BitAnd=1,wide=wide)
        h,l=divmod(v,S)
        weights.append((h,l))
    return totals,tuple(weights)


def clear_cache():
    for f in (_low,_step,_walk):f.cache_clear()


def _ratio(n,d,units):
    # Simulate the exact quotient sequence independently of the reader.
    hi,lo=divmod(d,S)
    num=n<<312
    k,r=divmod(num,d)
    _need(num.bit_length()<=998 and r.bit_length()<=679,'division')
    high=k*hi
    low=k*lo
    wide=_wide(n,312)+_wide(num,d)+_wide(d,328)+_wide(d,MASK)
    wide+=_wide(k,hi,True)+_wide(k,lo,True)+_wide(high,328)
    wide+=_wide(high<<328,low)+_wide(num,(high<<328)+low)
    wide+=_wide(k,312)+_wide(r,312)+_wide(r<<312,d)+_wide(k<<312,(r<<312)//d)
    units.update(LShift=4,FloorDiv=2,Sub=1,Mult=2,RShift=1,BitAnd=1,Add=2,wide=wide)
    result=(k<<312)+(r<<312)//d
    _need(result.bit_length()<=503,'marked')
    return result


def _refine(g,q):
    base,w=_walk(abs(q))
    c=base.copy()
    c.update(Compare=257,Add=10*len(g),Mult=10*len(g))
    high=[0]*5
    low=[0]*5
    for k,t in g.items():
        a,b=w[128+(k if q>0 else -k)]
        for i,v in enumerate(t):
            high[i]+=v*a
            low[i]+=v*b
    z=[]
    for h,l in zip(high,low,strict=True):
        c.update(LShift=1,Add=1,wide=_wide(h,328)+_wide(h<<328,l))
        z.append((h<<328)+l)
    return c,tuple(_ratio(v,z[0],c)for v in z[1:])


def _mark(g,q):
    # Direct one-sign dot products in the audit. The measured implementation
    # instead charges the two-sign pairing identity using the same floors.
    v=[0]*5
    for k,group in g.items():
        w=_low(q*k)
        for j,x in enumerate(group):
            v[j]+=x*w
    h=max(abs(x)for x in v[1:])
    return v[0]<=h<<128, (h<<126)<(v[0]<<4)


def measure(raw):
    """Return a JSON-safe setup ledger. Does not charge any online queries."""
    _need(type(raw)is bytes and len(raw)==20480,'expected 20480 raw bytes')
    groups=[[0]*5 for _ in range(257)]
    for k,a,b,c,d in iter_unpack('<5h',raw):
        _need(-128<=k<=128 and -128<=a<=128 and -128<=b<=128 and
              -128<=c<=128 and -128<=d<=128,'tick')
        t=groups[128+k]
        t[0]+=1
        t[1]+=a
        t[2]+=b
        t[3]+=c
        t[4]+=d
    g={k:t for k,t in enumerate(groups,-128)if t[0]}
    pairs=len(set(map(abs,g))-{0})
    mask=0
    probes=0
    for i in range(4):
        for t in groups:
            probes+=1
            if t[i+1]:break
        else:
            mask|=1<<i
    phases={}
    phases['range']=Counter(Compare=10*2048)
    phases['group']=Counter(Add=5*2048)
    phases['mask']=Counter(Compare=probes+4+1,LShift=mask.bit_count(),Add=mask.bit_count())
    refined=[]
    large=0
    if mask!=15:
        phases['steps']=Counter(STEPS)
        phases['steps_validation']=Counter(Compare=48,bit_length=16,wide=16)
        phases['Q250_grid']=Counter(DIRECT)
        npositive=sum(k>0 for k in g)
        phases['pairs']=Counter(Compare=256-npositive,Add=5*pairs,Sub=5*pairs,LShift=5)
        phases['both_signs']=Counter(Mult=160*pairs,Add=176*pairs+80,Sub=16*pairs+80)
        for p in range(1,17):
            for q in (-p,p):
                bottom,inside=_mark(g,q)
                large+=int(bottom)
                if bottom and inside:refined.append(q)
        phases['mark_tests']=Counter(abs=128,max=96,LShift=32+2*large,Compare=32+large)
        ordinary=4*(32-len(refined))
        phases['ordinary']=Counter(LShift=ordinary,FloorDiv=ordinary)
        stages=Counter()
        for q in refined:
            costs,_=_refine(g,q)
            stages.update(costs)
        phases['refinement']=stages
    aggregate=Counter()
    for c in phases.values():aggregate.update(c)
    per_phase={k:_cost(t)for k,t in phases.items()}
    fee=_cost(aggregate)
    checks=per_phase['range']+per_phase.get('steps_validation',0)
    sizes=memory(pairs,mask!=15)
    _need(sum(sizes.values())<=65536,'scratch')
    return dict(credits=fee,units=dict(aggregate),phase_credits=per_phase,
                range_check_credits=checks,excluding_range_checks=fee-checks,
                module_init_once=_cost(MODULE),keys=len(g),pairs=pairs,mask=mask,
                marks=len(refined),marked_queries=refined,peak_tests_ge_quarter=large,
                scratch_upper=sum(sizes.values()),scratch_breakdown=sizes,
                raw_bytes=20480,packet_bytes=15872,public_exponential_bytes=0)
