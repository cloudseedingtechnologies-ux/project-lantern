"""Direct public controls, without reading any study or generator data."""
from pathlib import Path
import math, sys, time, types, json
from collections import Counter
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'input/old'),str(ROOT/'study'),str(ROOT/'oblique')]
import importlib.util
_spec = importlib.util.spec_from_file_location("_stride_checked",HERE/"audit.py")
audit=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit)
import meter, numeric, packed
sources=types.ModuleType('sources')
sources.__dict__.update(meter=meter,numeric=numeric,packed=packed,clock=time.perf_counter_ns,
                        HERE=ROOT/'study',a=None,c=None,need=packed.need,digest=packed.digest)
sys.modules['sources']=sources
# Only the two public interpolation grids, the ray order and integer polynomial evaluation.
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
need=audit.need


# Route the collector's sole c reference to the arithmetic reader. No run code.
reader.unpack=lambda rows:iter(rows)
oblique=types.ModuleType("oblique")
oblique.study=types.SimpleNamespace(c=candidate)
sys.modules['oblique']=oblique
sys.path.insert(0,str(ROOT/'stride'))
import receiver

def pad(rows,dense=False):
    rows=list(rows)
    if dense:
        rows.extend((i-128,-123,0,0,0,0) for i in range(129))
    need(len(rows)<=2048 and all(len(r)==6 and max(map(abs,r))<=128 for r in rows),'public input')
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))

def difference(order,c=1,x=0,y=0,u=1,v=0,multi=True):
    for j in range(order+1):
        z=(-1)**j*math.comb(order,j)*c
        while z:
            w=max(-128,min(128,z))
            yield x+j*u,y+j*v,w,-w if multi else 0,0,w if multi else 0
            z-=w

def controls():
    yield 'empty',pad([])
    yield 'maximum',((128,-128,128,-128,128,-128),)*2048
    yield 'direct_cancel',pad([(2,-7,15,-128,0,7),(2,-7,-15,128,0,-7)])
    yield 'projection',pad([(-128,128,51,2,-1,-1),(-127,113,-51,-2,1,1)])
    for n in (128,129,386,387,2048):
        rows = [(i%257-128,i//257-128,-128,7,1+i%121,21) for i in range(n)]
        yield 'support'+str(n),tuple(rows)+((-128,-128,0,0,0,0),)*(2048-n)
    for dense in (False,True):
        for order,c in ((13,3),(13,4),(14,1),(17,1)):
            yield f'diff{order}_{c}_{int(dense)}',pad(difference(order,c),dense)
    for ux,uy in ((127,127),(127,-127),(0,127),(127,1)):
        yield f'long{ux}_{uy}',pad(difference(2,1,-ux,-uy,ux,uy),True)
    for ypad in (-72,-70,-67):
        rows=list(difference(13,4,-128,-127,0,1,False))
        rows += [(-127+i//20,-100+i%20,0,0,0,0) for i in range(129)]
        rows += [(-128,ypad,0,0,0,0)]*(2048-len(rows))
        yield f'early{ypad}',tuple(rows)
    for edge in (0,-128):
        rows=[]
        for i in range(1023):
            x,y=i%257-128,2*(i//257)-128
            rows.extend([(x,y,128,-128,128,-128),(x,y+1,-128,128,-128,128)])
        rows += [(edge,128,1,0,0,0),(0,0,0,0,0,0)]
        yield f'fallback{edge}',tuple(rows)
    for same in (False,True):
        rows=[]
        for i in range(72):
            rows.extend(difference(4,1+i%10,-125,-128+i,7,0))
            rows.extend(difference(4,1+(i+3)%9,i+11,60,0,9,same))
        yield ('axes' if same else 'colors'),pad(rows)


    rows=[]
    for i in range(470):
        x,y = i%257-128,2*(i//257)-128
        rows.extend([(x,y,128,-128,128,-128),(x,y+1,-128,128,-128,128)])
    rows.extend(difference(13,1,-128,100))
    yield 'undecided',pad(rows)
    for delta in (-1,0,1):
        rows=[]
        for i in range(15):
            x,y=-128+(i%4)*64,-128+(i//4)*32
            a,b=20+i,1+i%3
            c,d=1+i%7,5
            for j in range(20+int(i<8+delta)):
                for u,v,w in [(0,0,1),(a,b,-1),(c,d,-1),(a+c,b+d,1)]:
                    rows.append((x+j+u,y+v,w,w*(i+1),w*(2*i+1),-w))
        yield 'quote'+str(delta),pad(rows)
    # P=(1-z)(1-z^200)+(1-z^2) has a dense stride-two quotient,
    # while its primitive quotient is 2+z-z^200. Two unequal rows avoid
    # a common y difference. Physically sparse, with zero padding keys.
    yield 'prefer_primitive',pad(((i-100,y,v*c,-v*c,0,v*c)
                                  for y,c in [(1,1),(5,2)]
                                  for i,v in [(0,2),(1,-1),(2,-1),(200,-1),(201,1)]),True)
    rows=[]
    for i in range(14):
        x,y=-128+(i%4)*64,-128+(i//4)*32
        a,b=22+i,0
        c,d=1+i%7,5
        for j in range(20+int(i<5)):
            for u,v,w in [(0,0,1),(a,b,-1),(c,d,-1),(a+c,b+d,1)]:
                rows.append((x+j+u,y+v,w,w*(i+1),w*(2*i+1),-w))
    rows.extend(difference(13,2,127,0,0,1))
    yield 'quote_late',pad(rows)

def bounds(buf):
    Q,C,U=audit.Q,audit.C,audit.U
    peak,err,tail,field=0,0,0,0
    for h in range(1,17):
        for d in (10,14,22):
            off=audit.O.COEF+44*(58*(h-1)+{10:0,14:14,22:32}[d])
            E,ud,un,*w=[audit.sint(buf,off+i*44,44) for i in range(d+4)]
            need(0<E and ud>=0 and un>=0,'enclosure signs')
            radial=sum(abs(v)*(128*h)**j for j,v in enumerate(w))
            need(radial<=64*Q,'coefficient envelope')
            moment=sum(abs(v)*h**j*((1<<audit.LAYOUT[j][1])//2) for j,v in enumerate(w))
            tail=max(tail,moment)
            for j,(width,s) in enumerate(audit.LAYOUT):
                need(2048*128**j>>s < 1<<(8*width-1),'mass width')
                field=max(field,width)
            err=max(err,E*2048+max(ud,1<<286))
            peak=max(peak,2048*(radial+E)+max(ud,1<<286),(1<<18)*(radial+E)+un)
    need(tail<=1<<286 and err*2<Q and peak.bit_length()<=370,'mass positivity')
    # For valid component groups at any point in an outward product.
    F=3025*(Q+48)
    H=(55*Q+58)*(1<<18)
    A=64*((F*H+Q-1)//Q)
    D=(55*2048+1)*Q
    N=128*D
    gap=99*C*N+100*U*D
    center=2*C*N
    diff=center+2*U*D
    mult=max(F,H,A,peak,gap,10*diff,diff+center)
    output=max(F*H,F*55*Q,A,peak,(diff+center)*Q,
               4*gap**2,4*(10*U*D)**2,4*(10*diff)**2,4*center**2)
    need(mult.bit_length()<=511 and output.bit_length()<=1023,'integer envelope')
    max_exp=0
    max_billed=0
    for g in range(1,65):
        for k in range(0,min(16000//70,48*g)+1):
            m=min((16000-208*g-70*k)//35,(7680-32-audit.mass_size(22)-15*g-2*k)//13)
            if m>=g:
                max_exp=max(max_exp,m+k)
                max_billed=max(max_billed,35*m+70*k+208*g)
    need((max_exp,max_billed)==(416,16000),'discrete ceiling')
    return dict(credit={t:audit.ceilings(t) for t in audit.TAGS},fields=field,
                mass_bytes={i:audit.mass_size(i) for i in (10,22)},
                max_poly_bits=peak.bit_length(),max_mass_radius=err,max_quantization=tail,
                max_factor_bits=F.bit_length(),max_list_bits=H.bit_length(),
                max_unclipped_bits=A.bit_length(),max_mul_bits=mult.bit_length(),
                max_result_bits=output.bit_length(),max_exp_count=max_exp,
                rom_bytes={t:1+max_exp*88+sum(44*(d+4)+3*math.comb(d+2,2)
                                            for d in audit.endpoints(t)) for t in audit.TAGS})

def sabotage(t,tree,buf,q,z,cap):
    from copy import deepcopy
    checked=0
    names=['visits','status','reason','outcome','words','negative','credits','rom_bytes',
           'units','peak','mult','attempts','denied']
    if z['trace']:
        names+=['box','ok','vote','action','scale','cost']
    for k in names:
        w=deepcopy(z)
        stage=w['trace'][-1] if w['trace'] else {}
        if k in ('status','reason','outcome','negative','denied'):
            w[k]='bad'
        elif k=='visits':
            w[k].append(16)
        elif k=='words':
            w[k]=(0,0)
        elif k=='units':
            w[k]['Sub']+=1
        elif k=='action':
            stage[k]='bad'
        elif k=='box':
            l,h=stage[k][0]
            stage[k][0]=(l-1,h)
        elif k=='ok':
            stage[k]=not stage[k]
        elif k=='vote':
            stage['words']=(0,)
        elif k in ('scale','cost'):
            stage[k]+=1
        else:
            w[k]+=1
        try:
            audit.verify(t,tree,buf,q,w,cap,stats=True)
        except ValueError:
            checked+=1
        else:
            raise ValueError('missed corruption '+k)
    return checked

def prefix_tests(t,tree,buf,q,z,seq,counters,denials):
    cuts={0,1,2,3,4,5,6,7,8,z['credits']-1}
    for phase in z['trace']:
        cuts.update((phase['cost']-1,phase['cost'],phase['cost']+1))
    for key in audit.G.TARIFF:
        hits=[c for c,k,b,a,s in seq.log if k==key]
        if hits:
            cuts.update((hits[0],hits[0]+audit.G.TARIFF[key]-1,hits[-1]))
    last=(0,1)
    for start,key,n,a,s in seq.log:
        if last!=(a,s):
            cuts.update((start-1,start))
        last=a,s
    exact=receiver.read(t,tree,buf,q,z['credits'])
    need(exact==z,'exact cap')
    audit.verify(t,tree,buf,q,exact,z['credits'],stats=True)
    counters['exact_caps']+=1
    for cap in sorted(c for c in cuts if 0<=c<z['credits']):
        w=receiver.read(t,tree,buf,q,cap)
        need(w['denied'] is not None,'uncut')
        audit.verify(t,tree,buf,q,w,cap,stats=True)
        denials[w['denied']]+=1
        counters['budget_holds']+=1
        if cap==z['credits']-1 and t=='Early':
            counters['mutations']+=sabotage(t,tree,buf,q,w,cap)
            audit.verify(t,tree,buf,q,json.loads(json.dumps(w)),cap,stats=True)

def run():
    buf=weights.make()
    methods={t:Counter() for t in audit.TAGS}
    totals,denials,finishes,routes,modes=Counter(),Counter(),Counter(),Counter(),Counter()
    profiles={}
    tests={('empty',(1,0)),('maximum',(1,0)),('support386',(15,1)),('diff13_3_0',(1,0)),
           ('diff13_3_1',(1,0)),('diff17_1_1',(1,0)),('undecided',(16,0)),
           ('prefer_primitive',(1,0)),('early-70',(15,1)),('quote_late',(0,1))}
    for label,rows in controls():
        profile={}
        for t in audit.TAGS:
            tree,meta=receiver.build(t,rows)
            profile[t]=[tree[0],meta['groups'],meta['terms'],meta['depth'],meta['quote'],meta['bytes']]
            modes[tree[0]]+=1
            if label in ('quote0','quote_late') and t!='Wide':
                need(meta['quote']==16000 and tree[0]==4,'limit equality')
            if label=='quote1':
                need(tree[0]==3,'over quote fallback')
            if label=='prefer_primitive':
                need(tree[0]==2,'primitive split fallback')
            for q in ((1,0),(15,1),(16,0),(0,-16),(-3,-4),(7,9),(-16,0),(0,1)):
                z=receiver.read(t,tree,buf,q)
                audit.verify(t,tree,buf,q,z,stats=True)
                tests_here=(label,q) in tests
                seq=audit.sequence(t,tree,buf,q,record=tests_here)
                need(seq.denied is None and seq.paid==z['credits'] and seq.count==z['units'] and
                     seq.trace==z['trace'] and seq.attempts==z['attempts'] and seq.traffic==z['rom_bytes'] and
                     seq.slots==len(z['visits']) and seq.mult==z['mult'] and seq.peak==z['peak'],'instruction order')
                totals['full']+=1
                totals['gates']+=z['attempts']
                finishes[z['outcome']+'/'+z['reason']]+=1
                routes['+'.join(s['action'] for s in z['trace'])]+=1
                for k in ('credits','peak','mult','rom_bytes','attempts'):
                    methods[t][k]=max(methods[t][k],z[k])
                methods[t]['visits']=max(methods[t]['visits'],len(z['visits']))
                if tests_here:
                    prefix_tests(t,tree,buf,q,z,seq,totals,denials)
                    audit.verify(t,tree,buf,q,json.loads(json.dumps(z)),stats=True)
                    t0=receiver.read(t,tree,buf,q,stats=False)
                    audit.verify(t,tree,buf,q,t0,stats=False)
                    totals['stats_off']+=1
                    if t=='Early':
                        totals['mutations']+=sabotage(t,tree,buf,q,z,24576)
        profiles[label]=profile
    need(set(modes)==set(range(5)),'mode coverage')
    need(set(denials)==set(audit.G.TARIFF)-{'isqrt'},'denial coverage')
    need(all(x in finishes for x in ['HOLD/box','IMPOSSIBLE/tiny','IMPOSSIBLE/strict',
                                     'YES/zero','YES/factor10','YES/factor22','YES/dense22']),'branch coverage')
    need('factor10+factor22' in routes and 'split10' in routes,'route coverage')
    totals['fixtures']=len(profiles)
    paths=['oblique/'+p+'.py' for p in ('candidate','kernel','weights','seal','factors')]
    paths+=['stride/'+p+'.py' for p in ('receiver','numeric','divide')]
    paths+=['plane_math/audit.py','oblique_review/audit.py','study/device.py','study/fast.py','study/rom.py',
            'input/old/numeric.py','input/old/meter.py','input/old/packed.py']
    return dict(totals=totals,finishes=finishes,routes=routes,denials=denials,modes=modes,
                ceilings=bounds(buf),observed=methods,profiles=profiles,
                table_sha256=sha256(buf).hexdigest(),
                inputs={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths})

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
