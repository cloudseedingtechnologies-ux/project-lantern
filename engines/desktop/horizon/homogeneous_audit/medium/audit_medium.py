"""Post-draw Shore Q488 checks using the pinned grouped source and synthetic rows."""
from pathlib import Path
from collections import namedtuple
from struct import Struct
from types import SimpleNamespace as NS
import hashlib, json, math, sys

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent.parent
for line in (HERE/'sources.sha256').read_text().splitlines():
    want, path = line.split()
    target = ROOT/path[6:] if path.startswith('../../') else HERE/path
    if hashlib.sha256(target.read_bytes()).hexdigest() != want:
        raise ArithmeticError(path)

env = dict(__file__=str(HERE.parent/'audit.py'), __name__='beam_checker')
exec(compile((HERE.parent/'audit.py').read_bytes(), env['__file__'], 'exec'), env)
p = NS(**{k:v for k,v in env.items() if not k.startswith('_')})
section, check, Meter = p.section, p.verify, p.CounterMeter
spec = section('horizon_fix/spectrum.py','class Reader',power=p.power,
               PREC=p.spec.PREC,public=p.spec.public)
ck = section('horizon_fix/compact.py','SIZE=',namedtuple=namedtuple, Meter=Meter,
             old=p.witness.old, sha=p.sha, need=check)
sc = section('horizon_fix/scatter.py','UNIT=', PREC=p.spec.PREC, decode=ck.decode, header=ck.header)
reach = NS(scatter=sc, spec=spec)
arc = section('meridian12/arc.py','def refine(', 'def compact_call(',
              witness=p.witness, reach=reach, ck=ck)
fast = section('meridian12/fast.py','def charge(', '# Do not modify', sc=sc, Struct=Struct,
               price=p.power.T['PRICE'], x=NS(need=check))
shore = section('horizon13/shore.py','CAP=ck.CAP', 'def make(', Meter=Meter, Stop=p.power.Stop,
                F=816,need=check,ck=ck,sc=sc,reach=reach,arc=arc,beam=p.beam,fast=fast)

mom = section('horizon_fix/moment.py','RAYS=', 'def direction(',
              math=math,namedtuple=namedtuple)
tensor = section('horizon_fix/tensor.py','LIMIT=', 'def lanes(', moment=mom)
affine = section('meridian12/affine.py','def normal(', moment=mom,tensor=tensor)
proof = section('meridian12/sign12.py','F=96','from affine', moment=mom, compact=ck,
                Meter=Meter, Stop=p.power.Stop, Evidence=mom.Evidence, old=p.witness.old,
                need=check, sha=p.sha, spectrum=spec)
signer = section('meridian12/sign12.py','def issue(', candidates=affine.candidates, **vars(proof))

S, A, M, U = 1<<488, 1<<348, 1<<640, 1<<126
UNIT = 1<<21
DEN = UNIT**61*math.factorial(61)
C = [DEN//(UNIT**j * math.factorial(j)) for j in range(61)]


def weight(s):
    # exp(s/512) by degree 60 at s/2^21, then 12 outward squarings.
    check(abs(s)<=2048,'score')
    x=0
    for c in reversed(C):
        x=x*s+c
    pad=2*abs(s)**61
    lo,hi=(x-pad)*M//DEN,p.ceil((x+pad)*M,DEN)
    for _ in range(12):
        lo=lo*lo//M
        hi=p.ceil(hi*hi,M)
    return lo,hi


def floors():
    bank=p.beam.public()
    m=Meter(2000)
    rom=p.beam.Factors(bank,m)
    v=[]
    for i in range(273):
        s=i if i<256 else 256*(i-264)
        l,h=weight(s)
        w=shore.midweight(rom,i)
        check(w == l*S//M == h*S//M and l*55>M and h<55*M, ('floor',s))
        v.append(w)
    for i in reversed(range(273)):
        check(shore.midweight(rom,i)==v[i],'repeat')
    check((rom.count,rom.size,m.credits)==(342,28119,1368),'ROM charge')
    # Loss relative to exact weight, expressed in Q488 ticks.
    worst_s=0
    worst=(0,1)
    digest=hashlib.sha256()
    for s in range(-2048,2049):
        j,i=divmod(s,256)
        z=v[i]*v[j+264]
        l,h=weight(s)
        delta=h*S*S-z*M
        check(z*M<=l*S*S and 0<=delta<56*S*h, ('relative',s))
        if delta*worst[1] > worst[0]*S*h:
            worst_s,worst=s,(delta,S*h)
        digest.update(z.to_bytes(124,'little'))
    check(2048*weight(-2048)[0]>37*M,'true mass')
    check(113*(1<<481)<S-57 and worst[0]<15*worst[1] and 31*(1<<483)<S-16,'prejam')
    check(128**72>72*127*(1<<489)+1,'hidden')
    return v,dict(physical_rom=p.sha(bank), logical_floors=p.sha(b''.join(
             x.to_bytes(62,'little') for x in v)), loads=rom.count, tariff=m.credits,
             address_count=len(v), scores=4097, unshifted_products_sha256=digest.hexdigest(),
             maximum_upper_ticks=p.ceil(*worst), maximum_upper_score=worst_s,
             inner_bits=max(v[:256]).bit_length(), macro_bits=max(v[256:]).bit_length())


def tick_intervals(bins):
    lo,hi=[0]*5,[0]*5
    for s,c in bins:
        l,h=weight(s)
        for j,n in enumerate(c):
            lo[j] += min(l*n,h*n)
            hi[j] += max(l*n,h*n)
    return lo,hi


def verify_medium(bins, t, centers, fixed, words, decision, mask):
    lo,hi=tick_intervals(bins)
    d=t[0]
    check(37*S<d<2048*55*S,'denominator range')
    nearest=[]
    prejam=[]
    for j in range(1,5):
        q,r=divmod(t[j]*A*U,d)
        odd=q+int(r!=0 and q%2==0)
        prejam.append(odd)
        c=centers[j-1]
        is_constant=all(v[j]*bins[0][1][0]==v[0]*bins[0][1][j] for _,v in bins)
        choices=set()
        for x in (lo[j],hi[j]):
            for y in (lo[0],hi[0]):
                check(abs(U*A*(x*d-y*t[j])) < d*y, 'prejam violation')
                check(abs(U*A*x-y*c) < 2*y, 'final violation')
                choices.add(p.nearest(U*x,y))
        if fixed & 1<<(j-1):
            check(is_constant and c*bins[0][1][0]==A*U*bins[0][1][j], 'fixed snap')
        else:
            check(c==odd, 'jam')
        if is_constant:
            choices={p.nearest(U*bins[0][1][j], bins[0][1][0])}
        check(len(choices)==1, ('uncertain reference',j))
        word=choices.pop()
        nearest.append(word)
        if decision=='YES' and not mask & 1<<(j-1):
            check(word==words[j-1], ('word',j,word,words))
    low=high=0
    for j,w in enumerate(words if decision=='YES' else nearest,1):
        z=p.magnitude(w)*(-1 if w>>15 else 1)
        total=U*(lo[j]+hi[j])
        pad=U*(hi[j]-lo[j])
        dist=abs(total-z*(lo[0]+hi[0]))
        err=pad+abs(z)*(hi[0]-lo[0])
        low+=100*max(0,dist-err)**2-(abs(total)+pad)**2
        high+=100*(dist+err)**2-max(0,abs(total)-pad)**2
    if decision=='YES':
        check(high<=0,'false delivery')
    if decision=='IMPOSSIBLE':
        check(low>0,'false impossibility')
    return nearest, sum(p.nearest(v,A)!=z for v,z in zip(prejam,nearest))


def packed(sites):
    raw=bytearray()
    for x,y,fields in sites:
        n=fields[0]
        check(n>0 and max(abs(x),abs(y))<=128 and max(map(abs,fields[1:]))<=128*n, 'site')
        for i in range(n):
            vals=(x,y,*(u//n+int(i<u%n) for u in fields[1:]))
            raw.extend(sum((z+128)<<(9*j) for j,z in enumerate(vals)).to_bytes(7,'little'))
    check(len(raw)==14336,'rows')
    return bytes(raw).ljust(20480,b'\0')


def point(s):
    x=max(-128,min(128,s//15))
    return x,s-15*x


def double(s,n,t):
    x,y=point(s)
    step=1 if x<127 else -1
    a=n//2
    first=[v*a//n for v in t]
    for j in range(4):
        if t[j]==0:
            first[j]=1
    return [(x,y,(a,*first)),(x+step,y-15*step,(n-a,*(v-w for v,w in zip(t,first))))]


def streams():
    for n in (552,553,768,1024):
        scores=[-2048+i*4096//(n-1) for i in range(n)]
        sites=[]
        for i,s in enumerate(scores):
            c=2048//n+int(i<2048%n)
            sites.append((*point(s),(c, 128*c,-128*c,(i%257)-128,1)))
        yield 'sweep'+str(n),sites
    for sign in (-1,1):
        sites=[]
        for i in range(1024):
            n=1025 if i==1023 else 1
            sites.append((*point(sign*(1025+i)), (n,128*n,-128*n,n,1)))
        yield 'mass'+str(sign),sites
    sites=[(*point(i),(2,128,-127,i%7,0)) for i in range(-512,512)]
    yield 'three',sites
    for name in ('mid','permuted','allzero','fixed'):
        sites=[]
        for i in range(512):
            s=-1984+i*3968//511
            if name=='allzero':
                sites += double(s,4,[0,0,0,0])
            elif name=='permuted':
                sites += double(s,4,[257,259,-259,-257])
            elif name=='mid':
                sites += double(s,4,[257,259,-257,-259])
            else:
                sites.append((*point(s),(4,257,259,-257,i%9)))
        yield name,sites
    for amount in (1,2,3,4):
        sites=[]
        vals=[amount*(-1)**(13-j)*math.comb(13,j) for j in range(14)]
        n=[max(2, p.ceil(abs(v),128)) for v in vals]
        n[0]+=2048-sum(n)-2*(480-14)
        for s in range(-240,240):
            tick=vals[s] if 0<=s<14 else 0
            count=n[s] if 0<=s<14 else 2
            sites += double(s,count,[tick,-tick,tick,-tick])
        yield 'tiny'+str(amount),sites


def compare(v):
    results={}
    for name,sites in streams():
        check(len(sites)==len({(x,y) for x,y,_ in sites}), 'site duplicates')
        raw=packed(sites)
        seal=ck.finish(raw,sorted(sites),0,0)
        act=[0]+[i+1 for i,n in enumerate(seal.counts) if n]
        check(len(sites)==seal.n<=1024,'capacity')
        bins={}
        for x,y,co in sites:
            accum=bins.setdefault(15*x+y,[0]*5)
            for j,t in enumerate(co):
                accum[j]+=t
        keys={s//256 for s in bins}
        want=tuple(sum(sum(v[s%256]*row[k] for s,row in bins.items() if s//256==j)
                       *v[264+j]//S for j in keys) for k in range(5))
        m=Meter(24576)
        tab=p.beam.Factors(p.beam.public(),m)
        stage,blocks=shore.medium(m.op,list(bins.items()),tab,act,seal.fixed)
        f,t,x,hit,y,w,status,risk=stage
        check(blocks==len(keys) and f==348 and t==want and
              hit==tuple(any(v[j] for v in bins.values()) for j in range(1,5)),name)
        nr,wrong=verify_medium(list(bins.items()),t,x,seal.fixed,w,y,risk)
        baseline=shore.core(seal,15,1,24576,False)
        faster=shore.core(seal,15,1,24576,True)
        check(faster==baseline, 'bulk mismatch '+name)
        cut=baseline['credits']
        high=7*seal.n+(6*len(act)-3)*len(bins)+2900+578*len(act)
        if high>24576:
            check(baseline['plan']==(348,) and baseline['stages']==[stage], 'route '+name)
            check(cut<=24576 and cut<=baseline['reserve'], 'reserve')
            verify_medium(list(bins.items()),t,x,seal.fixed,baseline['words'],
                          baseline['decision'],baseline['uncertain'])
        check(shore.core(seal,15,1,cut,False)==baseline, 'exact cap '+name)
        for cap in (0,cut-1):
            denied=shore.core(seal,15,1,cap,False)
            check(denied['decision']=='HOLD' and not denied['words'] and denied['denied']
                  and denied['credits']<=cap, 'caps '+name)
        new=contact_probe(baseline,seal,nr)
        augmented={}
        if name in ('mid','permuted','fixed','sweep1024','allzero','tiny2'):
            ev,notes=signer.prepare(seal)
            z=shore.core(ev.seal,15,1,24576,False)
            check(z['decision']==baseline['decision'], 'prepared status')
            if z['decision']=='YES':
                check(all(z['uncertain']&(1<<j) or word==nr[j]
                          for j,word in enumerate(z['words'])), 'prepared nearest')
            check(shore.core(ev.seal,15,1,24576,True)==z, 'prepared bulk')
            check(shore.core(ev.seal,15,1,z['credits'],False)==z,'prepared exact cap')
            for cap in (0,z['credits']-1):
                miss=shore.core(ev.seal,15,1,cap,False)
                check(miss['decision']=='HOLD' and not miss['words'] and miss['denied'],
                      'prepared caps')
            augmented=dict(terms=len(ev.proofs), preparation=ev.fee, online=z['credits'],
                           direction=z['direct'], mask=z['uncertain'], words=z['words'])
        results[name]=dict(wire=p.sha(raw),n=seal.n,scores=len(bins),macro=blocks,
                   fixed=seal.fixed,plan=baseline['plan'],debits=cut,gate=status,
                   result=baseline['decision'],width=m.width, multiplier=m.mul_width,
                   largest_folded=max(map(int.bit_length,t)), initial_contact=risk,
                   final_contact=baseline['uncertain'], exact_repairs=len(baseline['exact']),
                   before_snap_rne_delta=wrong, nearest=nr, issued=baseline['words'],
                   exact_cap=True, both_cuts=True, full_trace_agreement=True,
                   bare_rne_delta=[j for j,w0 in enumerate(baseline['words']) if w0!=nr[j]],
                   alternative=new, with_directional_preparation=augmented)
    return results


def constant4(op,bins,j,x):
    total=op('RShift',op('Add',x,op('LShift',1,462)),463)
    if all(op('Eq',op('LShift',row[j+1],11),op('Mult',row[0],total))
           for _,row in bins):
        return op('LShift',total,463)
    return None


def contact_probe(record,seal,truth):
    """Isolated 4P check and price. Independently replay the original prefix."""
    if record['plan']!=(348,) or not record['stages'][0][-1]:
        return None
    check(not seal.packet[7]>>3 and seal.fixed!=15,'bare only')
    for alternative in (False,True):
        m=Meter(24576)
        op=m.op
        active=[0]+[i+1 for i,t in enumerate(seal.counts) if op('NotEq',t,0)]
        bins=sc.project(op,seal.packet,seal.n,15,1,spec.Reader(spec.public(),m))
        shore.choose(op,seal.n,len(bins),len(active))
        sc.classes(op,seal.counts,len(bins),True)
        stage,_=shore.medium(op,bins,p.beam.Factors(p.beam.public(),m),active,seal.fixed)
        check(stage==record['stages'][0],'prefix')
        _,_,xs,_,_,words,_,mask=stage
        words=list(words)
        start=m.credits
        guard=op('Sub',24456,op('Mult',4 if alternative else 5,len(bins)))
        for j,c in enumerate(xs):
            if not mask & 1<<j:
                continue
            if op('Gt',m.credits,guard):
                break
            if alternative:
                exact=constant4(op,bins,j,c)
            else:
                exact=shore.snap(op,c) if sc.constant(op,bins,j) else None
            if exact is None:
                continue
            words[j]=sc.round_word(op,op('abs',exact),exact,348,True,False)[1]
            mask &= ~(1<<j)
        if not alternative:
            check((m.credits,tuple(words),mask)==(record['credits'],record['words'],
                   record['uncertain']),'5P mismatch')
    check(mask==0 and words==truth, 'alternative')
    broken=[(s,list(c)) for s,c in bins]
    broken[-1][1][4]+=1
    test=Meter(3000)
    check(constant4(test.op,broken,3,xs[3]) is None, 'bad match')
    return dict(start=start, credits=m.credits, result=words, remaining=mask,
                altered_final_row_detected=True)


def exponents():
    def direct(k,a,b):
        return p.power.T['OPS'][k](a,b)
    # Every physically possible constant, both extreme integer jam errors.
    for total in range(-262144,262145):
        c=total<<463
        check(shore.snap(direct,c-1)==c==shore.snap(direct,c+1), ('snap',total))
    m=Meter(1000000)
    tests=wrong=0
    for sign in (-1,1):
        for h in range(116,126):
            for n in range(128,256):
                x=sign*(2*n+1) << (h-1+348)
                w=p.nearest(x,A)
                for shift in (-1,0,1):
                    _,word,touch=sc.round_word(m.op,abs(x+shift),x+shift,348,True,True)
                    wrong+=word!=w
                    now=shore.snap(m.op,x+shift)
                    choice=sc.round_word(m.op,abs(now),now,348,True,False)[1]
                    check(touch and choice==w and now==x, ('tie',sign,h,n,shift))
                    tests+=1
    return dict(total_tick_sums=524289,signed_ties=2560,tests=tests,
                differs_from_rne_without_snap=wrong)


def routes():
    totals={}
    touched=0
    maxprice=0
    m=Meter(10**7)
    for a in range(2,6):
        hits=0
        first=None
        for n in range(1,1025):
            limit=(24576-7*n-2900-578*a)//(6*a-3)
            hits+=max(0,n-max(0,limit))
            if first is None and limit<n:
                first=n
            for count in {1,n,limit,limit+1}:
                if not 1<=count<=n:
                    continue
                start=m.credits
                plan,_,reserve=shore.choose(m.op,n,count,a)
                check((plan==(348,))==(count>limit) and reserve<=24576,
                      ('selection',n,a,count))
                if plan==(348,):
                    check(reserve==7*n+12*count+3300 and m.credits-start==13, 'reserve')
                    maxprice=max(maxprice,reserve)
                touched+=1
        totals[a]=dict(first_possible_sites=first,count_pairs=hits)
    check(maxprice==22756,'reserve ceiling')
    return dict(by_active_fields=totals, checked=touched, max_medium_reserve=maxprice)


def main():
    coeff,rom=floors()
    wires=compare(coeff)
    check(wires['mass1']['largest_folded']==512, 'signed 512-bit stress')
    check(wires['sweep1024']['macro']==17 and wires['sweep1024']['scores']==1024,
          'full size')
    return dict(word_rule='IEEE BF16 round to nearest, ties to even, signed zero', pins=p.sha((HERE/'sources.sha256').read_bytes()), bank=rom,
                verification=exponents(), selection=routes(), packets=wires)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
