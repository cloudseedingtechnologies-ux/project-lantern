"""Direct public controls, without reading any study or generator data."""
from pathlib import Path
import math, sys, time, types, ast, struct, json
from collections import Counter
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'input/old'),str(ROOT/'study'),str(ROOT/'oblique')]
import audit
import meter, regulated, numeric, packed
sources=types.ModuleType('sources')
sources.__dict__.update(meter=meter,numeric=numeric,packed=packed,clock=time.perf_counter_ns,
                        HERE=ROOT/'study',a=None,c=None,need=packed.need,digest=packed.digest)
sys.modules['sources']=sources
# Only the two public interpolation grids, the ray order and the Horner evaluator.
bank=types.ModuleType('bank')
bank.ALL=audit.G.QUERIES
bank.RAYS=audit.G.DIRECTIONS
bank.ray=audit.G._ray
bank.NODES={10:(-2027,-1863,-1548,-1107,-577,0,577,1107,1548,1863,2027),
            14:(-2037,-1948,-1774,-1522,-1204,-833,-426,0,426,833,1204,1522,1774,1948,2037)}
def eval_int(c,x):
    return sum(v*x**i for i,v in enumerate(c))
bank.eval_int=eval_int
sys.modules['bank']=bank
reader=types.ModuleType('reader')
def table(rows):
    grouped={}
    for x,y,*v in rows:
        group=grouped.setdefault((x,y),[0]*5)
        for i,z in enumerate((1,*v)):
            group[i]+=z
    return grouped,None
reader.table=table
sys.modules['reader']=reader
import weights, seal, candidate
from audit import need


def pad(rows,dense=False):
    rows=list(rows)
    if dense:
        rows += [(i-128,-127,0,0,0,0) for i in range(129)]
    need(len(rows)<=2048 and all(len(r)==6 and max(map(abs,r))<=128 for r in rows),'fixture')
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))


def difference(order,multiplier=1,dense=False):
    rows=[]
    for j in range(order+1):
        n,r=divmod(math.comb(order,j)*multiplier,128)
        for x in [128]*n+([r]if r else []):
            v=(-1)**(order-j)*x
            rows.append((j,0,v,-v,0,v))
    return pad(rows,dense)


def controls():
    yield 'empty', pad([])
    yield 'maximum', ((128,128,128,-128,128,-128),)*2048
    yield 'neg', ((-128,-128,0,0,-128,0),)*2048
    yield 'cancel', pad([(9,-11,0,0,128,1),(9,-11,0,0,-128,-1)])
    yield 'projected', pad([(-128,128,1,0,-4,1),(-127,113,-1,0,4,-1)])
    for n in (128,129,2048):
        yield f'keys{n}',pad((i%257-128,i//257-128,-1,127,i%129,-128) for i in range(n))
    for dense in (False,True):
        for order,c in ((13,3),(13,4),(15,1),(17,1)):
            yield f'diff{order}_{c}_{int(dense)}',difference(order,c,dense)
    # (1-z)^18 (1+z)(1+z+...+z^(n-2)) leaves n terms
    # after exhausting the 18-factor budget. The telescoped version
    # (1-z)^16 (1-z^2) (1-z^(n-1)) fits 2048 legal rows.
    for n in (128,129):
        c = Counter()
        for j in range(17):
            for k,s in ((0,1),(2,-1),(n-1,-1),(n+1,1)):
                c[j+k] += (-1)**j*math.comb(16,j)*s
        rows = []
        for i,z in sorted(c.items()):
            while z:
                v = min(128,max(-128,z))
                rows.append((i-72,0,v,-v,v,-v))
                z -= v
        yield f'factors18_{n}',pad(rows,True)
    yield 'outside',pad([(0,0,1,1,-1,1),(63,-64,-1,-1,1,-1)],True)
    yield 'clip_tie',pad([(128,128,-128,127,126,127),(-128,-128,128,-128,127,126)])
    yield 'mixed',pad([(x,y,a,b,c,d) for i in range(384)
                       for x,y,a,b,c,d in ((i%16-8,i//16-12,128,-128,i%121,0),
                                           (i%16-8+3,i//16-12-2,-128,128,-(i%121),0))],True)

    # Dense, active opposite pairs. The surviving signal controls the early exit.
    for edge in (0,-128):
        rows=[]
        for i in range(1023):
            x=i%257-128
            y=2*(i//257)-128
            rows.extend([(x,y,128,-128,128,-128),(x,y+1,-128,128,-128,128)])
        rows += [(edge,128,1,0,0,0),(0,0,0,0,0,0)]
        yield f'dense_signal{edge}',tuple(rows)
    # Tiny subnormal near the inclusive boundary with high query norm.
    for ypad in (-72,-70,-67):
        rows=[]
        for j in range(14):
            n,r=divmod(4*math.comb(13,j),128)
            for x in [128]*n+([r]if r else []):
                rows.append((-128,j-127,(-1)**(13-j)*x,0,0,0))
        rows += [(-127+i//20,-100+i%20,0,0,0,0) for i in range(129)]
        rows += [(-128,ypad,0,0,0,0)]*(2048-len(rows))
        yield f'split_signal{ypad}',tuple(rows)


def instrument(t,tree,buf,q):
    """Record successful operation order only for prefix-cut controls."""
    timeline,entries = [],[]
    class AuditTicket(candidate.Ticket):
        width=0
        def __init__(self,*args):
            super().__init__(*args)
            original=self.fn.rectangle_wide
            def wrapped(box):
                entries.append(len(timeline))
                return original(box)
            self.fn.rectangle_wide=wrapped

        def tick(self,key):
            super().tick(key)
            timeline.append((key,self.width))

        def toll(self,size):
            self.width=size
            super().toll(size)
            self.width=0
    f=candidate.read
    observed=types.FunctionType(f.__code__,dict(f.__globals__,Ticket=AuditTicket),f.__name__,f.__defaults__)
    return observed(t,tree,buf,q),timeline,entries


def short_tests(t,tree,buf,q,full):
    from bisect import bisect_right
    event,log,gates = instrument(t,tree,buf,q)
    need(full==event,'timeline instrumentation drift')
    costs = [0]
    for name,width in log:
        costs.append(costs[-1]+audit.G.TARIFF[name])
    need(costs[-1]==full['credits'],'timeline cost')
    cuts = {0,1,3,4,5,6,7,8,costs[-1]-1}
    for key in ('wide','rom','FloorDiv'):
        i=next((i for i,(k,w) in enumerate(log) if k==key),None)
        if i is not None:
            cuts.update((costs[i],costs[i+1]-1))
    for g,s in zip(gates,event['trace'],strict=True):
        cuts.update((costs[g],costs[g]+1,s['cost']-1,s['cost']))
    need(candidate.read(t,tree,buf,q,cap=costs[-1])==full,'exact cap failed')
    denials = Counter()
    for cap in sorted(c for c in cuts if 0<=c<costs[-1]):
        observed=candidate.read(t,tree,buf,q,cap)
        n=bisect_right(costs,cap)-1
        baseline=Counter(k for k,w in log[:n])
        need(observed['reason']=='budget' and observed['outcome']=='HOLD' and
             not observed['words'] and observed['negative'] is None,'premature delivery')
        need(observed['credits']==costs[n] and observed['denied']==log[n][0],'denial')
        need(observed['units']=={k:baseline[k] for k in audit.G.TARIFF},'cut categories')
        need(observed['rom_bytes']==sum(w for k,w in log[:n]),'cut ROM')
        need(observed['attempts']==sum(i<=n for i in gates),'cut gate attempt')
        need(observed['trace']==[s for s in full['trace'] if s['cost']<=cap],'cut trace')
        need(observed['visits']==full['visits'][:len(observed['visits'])] and not observed['opens'],'cut visits')
        denials[observed['denied']]+=1
    return denials


def width_bounds(buf):
    Q,C,U = audit.Q,audit.C,audit.U
    peak = maxerr = maxfield = 0
    for h in range(1,17):
        for d in audit.DEGREES:
            first = audit.COEF+44*(58*(h-1)+sum(k+4 for k in audit.DEGREES if k<d))
            e,qm,qv,*c=[audit.sint(buf,first+i*44,44) for i in range(d+4)]
            need(e>0 and qm>=0 and qv>=0,'radius fields')
            maxerr=max(maxerr,e*2048+qm)
            for mass,limit,quant in ((True,2048,qm),(False,1<<18,qv)):
                for r in range(d+1):
                    width,scale=audit.format_for(r,mass)
                    maxfield=max(maxfield,width)
                    need((limit*128**r)>>scale < 1<<(width-1),'signed moment field')
                total=sum(abs(x)*(128*h)**i*limit for i,x in enumerate(c))+e*limit+quant
                peak=max(peak,total.bit_length())
    need(peak<=370 and maxfield+7<=72 and 2*maxerr<Q,'moment bounds')
    # For every score, a valid box is within twice its radius of truth.
    # 2048/55 > 1, while twice the largest mass radius is below 1.
    B = (55*2048+1)*Q
    N = 128*B
    gap = 99*C*N+100*U*B
    center = 2*C*N
    p = center+2*U*B
    # span<=Q, nearest lifted values <=U. Each factor modulus <=8.
    fact = Q*8**18
    mul_in = max(fact,1<<peak,55*Q+58,gap,10*p,p+center)
    mul_out = max(fact*(1<<peak),fact*8*Q,(p+center)*Q,
                  4*gap**2,4*(10*U*B)**2,4*(10*p)**2,4*center**2)
    need(mul_in.bit_length()<=511 and mul_out.bit_length()<=1023,'integer lanes')
    return dict(poly_magnitude_bits=peak,maxfield=maxfield,
                max_mass_radius_q344=maxerr,max_mul_bits=mul_in.bit_length(),
                max_result_bits=mul_out.bit_length(),
                modes={k:[audit.packet_size(k,128,d) for d in audit.DEGREES] for k in range(4)})


def corrupt(t,tree,buf,q,z):
    from copy import deepcopy
    alterations = 0
    for key in ('credits','rom_bytes','attempts','peak','mult','visits','words',
                'status','outcome','denied','trace','units','negative','box','action'):
        w=deepcopy(z)
        if key in ('visits','trace'):
            w[key]=w[key]+w[key][-1:]
        elif key=='units':
            w[key]['Add']+=1
        elif key=='words':
            w[key]=(1,1,1,1) if not w[key] else ()
        elif key in ('status','outcome','denied','negative'):
            w[key]='bad'
        elif key=='box':
            a,b=w['trace'][0]['box'][0]
            w['trace'][0]['box'][0]=(a-1,b)
        elif key=='action':
            w['trace'][0]['action']='bad'
        else:
            w[key]+=1
        try:
            audit.verify(t,tree,buf,q,w)
        except ValueError:
            alterations+=1
        else:
            raise ValueError('corruption missed: '+key)
    return alterations


def run():
    buf = weights.make()
    routes=Counter()
    denials=Counter()
    totals=Counter()
    maxima={t:Counter() for t in audit.TAGS}
    verdicts=Counter()
    cases = {}
    for label,rows in controls():
        trials=[]
        for t in audit.TAGS:
            tree,meta=seal.build(rows,t)
            if label.startswith('factors18') and t in audit.FACTORED:
                need(meta['divisions']==18 and meta['quotient']==int(label[-3:]),'large quotient')
            trials.append((meta['mode'],meta['divisions'],meta['quotient']))
            for q in ((1,0),(15,1),(0,-16),(-3,-4),(0,1),(-16,0),(7,9),(16,0)):
                z = candidate.read(t,tree,buf,q)
                need(audit.verify(t,tree,buf,q,z),'verification')
                totals['verified']+=1
                totals['gates']+=z['attempts']
                routes['+'.join(s['action'] for s in z['trace'])]+=1
                verdicts[z['outcome']]+=1
                for key in ('credits','attempts','peak','mult','rom_bytes'):
                    maxima[t][key]=max(maxima[t][key],z[key])
                maxima[t]['visits']=max(maxima[t]['visits'],len(z['visits']))
                if q==(1,0) and label in ('empty','keys128','keys129','diff13_3_0','factors18_128','factors18_129'):
                    denials.update(short_tests(t,tree,buf,q,z))
                    totals['exact_caps']+=1
                if t in ('Steps','Ladder') and ((q==(16,0) and label.startswith('dense_signal')) or
                        (q==(15,1) and label.startswith('split_signal'))):
                    denials.update(short_tests(t,tree,buf,q,z))
                    totals['exact_caps']+=1
                if q==(1,0) and label in ('empty','diff13_3_0'):
                    totals['altered_events']+=corrupt(t,tree,buf,q,z)
                if q==(-3,-4) and label in ('empty','diff17_1_1'):
                    w=candidate.read(t,tree,buf,q,stats=False)
                    need(audit.verify(t,tree,buf,q,w),'timing path')
                    totals['no_telemetry']+=1
        cases[label]=trials
    need(set(verdicts)=={'HOLD','IMPOSSIBLE','YES'},'outcome coverage')
    need(all(name in routes for name in ('dense10+dense14','split10+split14',
             'dense10+dense14+dense22','split10+split14+split22')), 'missing route')
    totals['shortened']=sum(denials.values())
    totals['fixtures']=len(cases)
    paths=['oblique/'+p+'.py' for p in ('candidate','kernel','weights','seal','factors')]
    paths+=['plane_math/audit.py','study/device.py','study/fast.py','study/rom.py',
            'input/old/numeric.py','input/old/meter.py','input/old/regulated.py']
    return dict(totals=totals, outcomes=verdicts, observed=maxima, routes=routes,
                cuts=denials, widths=width_bounds(buf), seal_profiles=cases,
                tags=audit.TAGS, ceilings={t:audit.ceilings(t) for t in audit.TAGS},
                table_sha256=sha256(buf).hexdigest(),
                inputs={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths})


if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
