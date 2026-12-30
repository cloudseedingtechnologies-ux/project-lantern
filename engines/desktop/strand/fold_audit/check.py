"""Independent Fold packet and tariff review on constructed physical inputs only.

Requires the verified sibling fold7, demand6 and demand_ceiling directories.
Run with python3 -IBS. This script neither reads draw data nor writes any files.
"""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import isqrt
from pathlib import Path
import json,struct,sys

ROOT=Path(__file__).resolve().parents[1]
PINS={
    'demand6/lock.json':'791d08eee5c5c693ee1ae68364179229b7db9d4b77b298030bace425b96d3a12',
    'demand_ceiling/ceilings.py':'2313da3c1697b7fd16efd8b01afd753b19cb6a872cdb02a49326659c7155c69c',
    'fold7/pairgrid.py':'8c65ebd53bffd3261077b4fc251460916a0d037b30e2b63552b9546b2bad1105',
    'fold7/fold.py':'c52a765088b440f48608cf78173f6dbb13a09d95347cd1811ab4dfe90126a538',
    'fold7/meter.py':'54fd55b54e19e0a68c921979eb3b88bab87f07092de9e91425739161d71a5d75'}
PUBLIC='2c9bb376ad7f7032b96cbdeb0b073e36f20e612569fcfaea711942258f28a518'
METHODS=('Grid','Sieve','Fold')
TICKS=[q for q in range(-16,17)if q]
def must(ok,*why):
    if not ok:raise ArithmeticError(why)

def digest(b):
    return sha256(b).hexdigest()

def validate():
    for name,h in PINS.items():
        must(digest((ROOT/name).read_bytes())==h,'input pin',name)

must(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and __debug__,'use -IBS')
validate()
sys.path[:0]=[str(ROOT/'fold7'),str(ROOT/'demand_ceiling')]
import ceilings as before
import fold,meter
before.CODE=before.build()

def pack(rows):
    raw=b''.join(struct.pack('<5h',*row) for row in rows)
    must(len(raw)==20480,'length')
    return raw

def gmax(J):
    return min(J,(1+isqrt(1+8*(2048-J)))//2)

def maxcounts(J):
    g=gmax(J)
    n=[1]*(J-g+1)+list(range(2,g+1))
    n[-1]+=2048-sum(n)
    must(len(n)==J and sum(n)==2048 and len(set(n))==g,'distinct')
    return n

def maxlength():
    # Two copies of each of 1..42, an extra 172 copies of 1, and 70.
    n=sorted(2*list(range(1,43))+[1]*172+[70])
    must(len(n)==257 and sum(n)==2048,'bytes')
    return n

def make(n,style='unique'):
    def rows():
        for i,t in enumerate(n):
            a=i+1 if i<128 else 127-i
            for j in range(t):
                if style=='zero':
                    v=(0,0,0,0)
                elif style=='ratio':
                    v=(-128,1,-1,128)
                elif style=='sparse':
                    v=(i%4,remainder(i,j),0,(i%2)*3)
                elif style=='unique':
                    # At most 129 in magnitude and the last key can split it.
                    z=max(-128,min(128,a))
                    a-=z
                    v=(z,-z,z,-z)
                else:raise ValueError(style)
                yield (i-128,*v)
            must(style!='unique' or a==0,'sum')
    return pack(rows())

def remainder(i,j):
    return (1 if j%2==0 else -1)*(i%128)

def panel():
    yield 'full_zero',make(maxcounts(257),'zero')
    yield 'full_proportional',make(maxcounts(257),'ratio')
    yield 'full_dot',make(maxcounts(257))
    yield 'full_packet',make(maxlength())
    yield 'mix',make(maxcounts(257),'sparse')
    for key in (-128,0,128):
        yield 'point'+str(key),pack([(key,128,-128,0,17)]*2048)
    yield 'opposite',pack([(-128,128,-128,0,0),(128,-128,128,17,0)]*1024)
    for n,raw in before.panel():
        if n in ('above','below','mark','mark2','contact'):
            yield 'high_'+n,raw

def source(raw):
    ticks={}
    for row in struct.iter_unpack('<5h',raw):
        must(all(-128<=x<=128 for x in row),'wire')
        k=row[0]
        a=ticks.setdefault(k,[0]*5)
        a[0]+=1
        for j,x in enumerate(row[1:],1):a[j]+=x
    J=len(ticks)
    keys=sorted(ticks)
    rows={k+128:tuple(ticks[k]) for k in keys}
    sites=sorted(set(map(abs,keys))-{0})
    count=Counter(Compare=20480+257,Add=10240)
    flags=[0,0]
    mult=0
    bits=19
    for i in range(1,5):
        for k in keys:
            count['Compare']+=1
            if ticks[k][i]:break
        else:flags[0]|=1<<(i-1)
        a=ticks[keys[0]]
        for k in keys:
            b=ticks[k]
            p=a[0]*b[i]
            q=b[0]*a[i]
            mult=max(mult,*(v.bit_length()for v in (a[0],b[i],b[0],a[i])))
            bits=max(bits,p.bit_length(),q.bit_length())
            count['Mult']+=2
            count['Compare']+=1
            if p!=q:break
        else:flags[1]|=1<<(i-1)
    for op in ('LShift','Add','Sub'):
        count[op]+=sum(n.bit_count()for n in flags)
    return rows,sites,flags,count,mult,bits

def price(count):
    return sum(before.COST[k]*v for k,v in count.items() if v)

def independently_seal(raw,name):
    rows,sites,flags,counts,mult,bits=source(raw)
    J=len(rows)
    M=len(sites)
    base=price(counts)
    counts.update(dict(abs=J,Compare=128,Add=1,Sub=1))
    if name!='Grid':counts['Compare']+=5*J
    T=G=0
    lanes=[]
    per=[]
    payload=bytearray()
    for i in range(5):
        kind='<iH' if i else '<HH'
        sel=[(r[i],k)for k,r in rows.items()if name=='Grid' or r[i]]
        if name=='Fold':
            each={}
            for t,k in sel:each.setdefault(t,[]).append(k)
            pairs=sorted(each.items(),key=lambda z:z[0]%(1<<21))
            counts['Compare']+=len(each)+len(sel)
        else:pairs=[(t,[k])for t,k in sel]
        singles=[(t,v)for t,v in pairs if len(v)==1]
        repeats=[(t,v)for t,v in pairs if len(v)>1]
        per.extend([len(singles),len(repeats)])
        T+=len(sel)
        G+=len(pairs)
        lanes.append(singles+repeats)
        for t,v in singles:
            payload+=struct.pack(kind,t,v[0])
        for t,v in repeats:
            payload+=struct.pack(kind,t,len(v))
            for k in v:payload+=struct.pack('<H',k)
    length=30+M+len(payload)
    end=(max(rows),256-min(rows))
    header=struct.pack('<HBB13H',length,*flags,M,*end,*per)
    image=(header+bytes(sites)+payload).ljust(15872,b'\0')
    info=dict(keys=J,mask=flags[0],prop=flags[1],bytes_used=length,pages=(length+511)//512,
              magnitude=M,last=end[0],flip=end[1],terms=T,products=G,dot=T+2*G,base=base,
              setup=price(counts),mult=mult,bits=bits,radix=3*T if name=='Fold'else 0)
    expected,found=meter.setup(raw,name)
    must(expected==image,'independent packet',name)
    units=found.pop('units')
    must(Counter(units)==counts and info==found,'independent seal bill',name,counts,units,info,found)
    return rows,lanes,info,image

@lru_cache(None)
def exact(x,bits):
    # Direct positive Taylor polynomial plus an exact geometric tail, then reciprocal as needed.
    n=d=1
    for j in range(184,0,-1):
        d*=512*j
        n=d+abs(x)*n
    n*=512*185
    d*=512*185
    u=n+2*abs(x)**185
    lo,hi=(((d<<bits)//u,(d<<bits)//n)if x<0 else ((n<<bits)//d,(u<<bits)//d))
    must(lo==hi,'power',x,bits)
    return lo

def dot(obs,powers,lanes,rows,expected):
    totals=[]
    was=obs.price()
    for j,groups in enumerate(lanes):
        v=0
        for t,ks in groups:
            group=powers[ks[0]]
            for k in ks[1:]:
                group=obs.op('Add',group,powers[k])
            v=obs.op('Add',v,obs.op('Mult',group,t))
        must(v==sum(powers[k]*r[j]for k,r in rows.items()),'sum',j)
        totals.append(v)
    must(obs.price()-was==expected,'dot tariff')
    return tuple(totals)

def high(obs,q,lanes,rows,expected):
    start=obs.price()
    op=obs.op
    inc=exact(abs(q),656)
    u=op('RShift',inc,328)
    v=op('BitAnd',inc,(1<<328)-1)
    oriented=lambda k:k if q>0 else 256-k
    last=op('max',1,max(map(oriented,rows)))
    op('Add',last,1)
    values=[1<<656,inc]
    for j in range(2,last+1):
        h,l=divmod(values[-1],1<<328)
        prod=[op('Mult',a,b)for a,b in ((h,u),(h,v),(l,u),(l,v))]
        right=op('Add',op('Add',prod[1],prod[2]),op('RShift',prod[3],328))
        z=op('Add',prod[0],op('RShift',right,328))
        a=op('RShift',z,328)
        b=op('BitAnd',z,(1<<328)-1)
        exact_next=(values[-1]*inc)>>656
        must((a<<328)+b==exact_next,'step')
        values.append(exact_next)
    op('Add',last,1)
    h={k:values[oriented(k)]>>328 for k in rows}
    l={k:values[oriented(k)]%(1<<328)for k in rows}
    top=dot(obs,h,lanes,rows,expected)
    bottom=dot(obs,l,lanes,rows,expected)
    totals=tuple(op('Add',op('LShift',a,328),b)for a,b in zip(top,bottom))
    R=sum(abs(a)>=(1<<183)for a in top)
    budget=19+37*(last-1)+2*expected+2*R
    must(obs.price()-start==budget,'high price')
    return totals,budget

def observe(q,fields,session,instance,cap_trials):
    rows,lanes,meta,image=fields
    env,obs=before.observe()
    mask,prop=meta['mask'],meta['prop']
    cost=meta['dot']
    walks=[]
    def lookup(*args):
        v,price0=high(obs,q,lanes,rows,cost)
        walks.append(price0)
        return v
    env['_high']=lookup
    active=not env['_allzero'](mask)
    if not active:
        xyz=(0,0,0,0)
        F=102
        stage='mask'
        pages=1
        loads=[0,0,0]
        traffic=0
        extra=0
    else:
        pages=meta['pages']
        M=meta['magnitude']
        loads=[1,2,M]
        traffic=243+64*M
        obs.op('abs',q)
        neg=obs.op('Lt',q,0)
        obs.count['rom']+=3+M
        weights={k:exact(q*(k-128),250)for k in rows}
        vals=dot(obs,weights,lanes,rows,cost)
        mark=env['_mark'](vals[0],vals[1:])
        subtotal=15+4*M+cost+9+3*(vals[0]<=max(map(abs,vals[1:]))<<128)
        must(obs.price()==subtotal,'low price')
        if mark:
            F=498
            stage='marked'
            xyz=env['_precise'](lookup())
        else:
            F=102
            xyz,used=env['_refine'](vals[0],vals[1:],None,neg,None,mask,prop)
            stage='refined' if used else 'ordinary'
        extra=obs.price()-subtotal-sum(walks)
        must(len(walks)<=1 and extra<=(186 if mark else 416),'correction ceiling')
    pre=obs.price()
    result,w,parts=before.gate(env,obs,xyz,F,mask)
    attempts=1+bool(parts['positive'])
    route=('uncertain'if result=='HOLD' else 'fallback')if attempts==2 else ('ordinary' if F==102 else 'factor')
    bill0=obs.price()
    estimate=meter.charged(image,q,session.public)
    expected=dict(credits=bill0,words=w,outcome=result,box=(xyz,F,mask),stage=stage,pages=pages,
               attempts=attempts,rom_bytes=traffic,pre=pre,core=bill0-pre-parts['signed'],denied=None,
               peak_multiplier=obs.mul,peak_result=obs.bits,loads=loads,route=route)
    units=dict(estimate)
    counts=units.pop('units')
    must(obs.count==Counter(counts),'operations',obs.count,counts)
    must(units==expected,'meter',units,expected)
    actual=instance.ask(q)
    must((actual.words,actual.outcome,actual.route)==(w,result,route),'reader')
    must(bill0<=22142 and obs.mul<=506 and obs.bits<=1013 and pages<=15,'resource')
    n=sum(k!=128 for k in rows)
    stress=bill0+(8*n-8-4*meta['magnitude']if active else 0)
    trials={0,bill0-1}
    if cap_trials:trials.update(t for t in (1,2,3,6,7,10,11,14,15,18,19,pre-1,pre)if t<bill0)
    must(meter.charged(image,q,session.public,bill0)==estimate,'exact')
    denied=Counter()
    for cap in sorted(trials):
        z=meter.charged(image,q,session.public,cap)
        must(z['denied'] and z['outcome']=='HOLD' and not z['words'] and z['route']=='budget'
           and price(z['units'])==z['credits']<=cap and z['attempts']<=attempts
           and z['pages']<=pages and z['rom_bytes']==sum(x*y for x,y in zip(z['loads'],(83,80,64)))<=traffic,
           'short cap',cap,z)
        denied[z['denied']]+=1
    return dict(q=q,cost=bill0,pessimistic=stress,stage=stage,result=result,words=[f'{v:04x}' for v in w],
                high=sum(walks),correction=extra,denials=dict(denied),bits=obs.bits,mult=obs.mul)
def newstress():
    # The short coefficient list in the development search receipt is fixed.
    path=Path(__file__).resolve().parent/'pilots/construct.json'
    study=json.loads(path.read_bytes())
    b=study['b']
    p=[1]
    for j in range(18):
        d=1+j%15
        p=[x-y for x,y in zip([0]*d+p,p+[0]*d)]
    a=[0]*257
    for i,q in enumerate(b):
        for j,c in enumerate(p):a[i+j]+=q*c
    must(a==study['a'],'stress')
    # Add an unshifted fourteenth finite difference to break a duplicate at index 6.
    from math import comb
    for i in range(15):a[i]+=(-1)**i*comb(14,i)
    n=[max(1,(abs(x)+127)//128) for x in a]
    spare=2048-sum(n)
    used=set()
    pool=[]
    for i,m in enumerate(n):
        if m in used:pool.append((m,i))
        else:used.add(m)
    for k in range(1,100):
        if k in used:continue
        choices=[(m,i)for m,i in pool if m<=k]
        if not choices:continue
        m,i=max(choices)
        if k-m>spare:break
        pool.remove((m,i))
        spare-=k-m
        n[i]=k
    n[n.index(max(n))]+=spare
    must(0 not in a and len(set(a))==257 and len(set(n))==51 and sum(n)==2048,'distinctness')
    rows=[]
    for i,(x,m) in enumerate(zip(a,n)):
        for _ in range(m):
            v=min(128,max(-128,x))
            x-=v
            rows.append((i-128,v,v,v,v))
        must(x==0,'stress range')
    return pack(rows)

def truth(rows,q):
    """Independent per-key exact intervals of true means in 2^-133 units."""
    scale=1<<512
    U=126+512
    def word(x):
        # Binary search the positive BF16 grid up to one.
        def size(w):
            return (w if w<=127 else (128+(w&127))<<((w>>7)-1))*scale
        a=0
        b=0x3f80
        while b-a>1:
            mid=(a+b)//2
            if size(mid)<=abs(x):a=mid
            else:b=mid
        i=min((a,b),key=lambda t:(abs(abs(x)-size(t)),t%2))
        return ((i|32768)if x<0 else i),(-size(i)if x<0 else size(i))
    def squares(x,y):
        return 0 if x<=0<=y else min(x*x,y*y),max(x*x,y*y)
    w={k:exact(q*(k-128),656)for k in rows}
    d=sum(w[k]*r[0]for k,r in rows.items())
    dmax=d+sum(r[0] for k,r in rows.items()if k!=128)
    code=[]
    low=high=0
    for j in range(1,5):
        n=sum(w[k]*r[j]for k,r in rows.items())
        z=n+sum(min(0,r[j])for k,r in rows.items()if k!=128)
        t=n+sum(max(0,r[j])for k,r in rows.items()if k!=128)
        a=(z<<U)//(dmax if z>=0 else d)
        b=-((-t<<U)//(dmax if t<=0 else d))
        must(a<=b and word(a)==word(b),'nearest',q,j,a,b)
        label,point=word(a)
        code.append(f'{label:04x}')
        s,r=squares(a,b)
        v,u=squares(a-point,b-point)
        low+=s-100*u
        high+=r-100*v
    must(low<=high and (low>=0 or high<0),'truth')
    return ('YES',code) if low>=0 else ('IMPOSSIBLE',[])

def widths():
    low=328
    hi=0
    count=0
    for q in range(1,17):
        step=exact(q,656)
        y=step
        for _ in range(255):
            v=y% (1<<328)
            low=min(low,v.bit_length())
            hi=max(hi,y.bit_length())
            y=(y*step)>>656
            count+=1
        hi=max(hi,y.bit_length())
    must(low>=256 and hi<=668,'limbs')
    return dict(transitions=count,minimum_low_limb_width=low,maximum_power_width=hi)

def bounds():
    legacy=before.bounds()
    vectors=[]
    lengths=[]
    setup=[]
    for J in range(1,258):
        s=max(g for g in range(1,J+1)if J+g*(g-1)//2<=2048)
        must(s==gmax(J),'g')
        t=max(g for g in range(1,J+1)if J+(g-1)**2//4<=2048)
        vectors.append(13*J+2*s)
        lengths.append(30+min(J,128)+26*J+2*t)
        setup.append(30720+257+J+130+5*J+J+s+4*(6*J+max(6,s+4)))
    line=legacy['setup']['Line102']
    resources={}
    for name in METHODS:
        dot0=max(vectors)if name=='Fold'else 3*5*257
        packet=max(lengths)if name=='Fold'else 30+128+28*257
        main=max(setup) if name=='Fold'else line+257+130+(1285 if name=='Sieve'else 0)
        peak=15+4*128+dot0+12+19+37*255+2*dot0+10
        tail=max(legacy['ratio']+legacy['marked_gate'],legacy['refine']+legacy['ordinary_gate'])
        full=peak+tail
        alt=full-(8+4*128)+8*256
        resources[name]=dict(dot=dot0,setup=main,active_bytes=packet,visits=(packet+511)//512,
             setup_with_radix=main+(3*5*257 if name=='Fold'else 0),
             query=full,signed_loads=alt)
        must(full==(20960 if name=='Fold'else 22142) and alt<24576,'query envelope')
    must(max(lengths)==7010 and max(setup)==39390 and max(vectors)==3461,'optima')
    # Direct index through 1024 maps into a packed pool of the 687 occupied lower products.
    public=687*70+1025*2+956*6+83+64+8192
    query=7680+7354+257*(32+84)+160+64+83+8192+514
    seal=2*15872+257*24+2*257*6+3*129*2+257*8+8192+7354
    must(max(public,query,seal)<=65536,'scratch')
    return dict(methods=resources,packed_scratch=dict(public=public,query=query,seal=seal),
                high=widths(),reservation=20480+15872+69649+65536+128)

def compare_bills(s):
    results=[]
    chosen=set()
    for radix in (False,True):
        for name in ('Grid','Sieve'):
            for H in (1,4,8,16,32):
                lower=lambda J:2*(J-gmax(J))*H-((14 if name=='Grid'else 9)+15*radix)*J-gmax(J)
                j=max(J for J in range(1,258) if lower(J)<=0)
                must(all(lower(J)>0 for J in range(j+1,258)),'strict')
                row=dict(charged_radix=radix,against=name,H=H,first=j+1 if j<257 else None,
                         last_counterexample=j,margin=lower(j))
                results.append(row)
                chosen.add(j)
                if j<257:chosen.add(j+1)
    samples={}
    details={}
    for j in sorted(chosen):
        raw=make(maxcounts(j))
        methods=[independently_seal(raw,m)for m in METHODS]
        data={m:v[2] for m,v in zip(METHODS,methods)}
        samples[j]=data
        must(data['Fold']['terms']==5*j and data['Fold']['products']==4*j+gmax(j),'term optimum')
        for q in TICKS:
            a=fold._box(methods[-1][-1],q,s.public)
            must(a[3]=='ordinary','witness',j,q)
        costs=[]
        for v in methods:
            r=meter.charged(v[-1],1,s.public)
            costs.append(r['credits'])
        must(costs[0]==costs[1] and costs[0]-costs[2]==2*(j-gmax(j)),'witness price')
        details[j]=dict(raw=digest(raw),g=gmax(j),ordinary_ticks=len(TICKS),q1=costs)
    for item in results:
        j=item['last_counterexample']
        x=samples[j][item['against']]
        y=samples[j]['Fold']
        overhead=y['setup']-x['setup']+(y['radix'] if item['charged_radix'] else 0)
        delta=item['H']*(x['dot']-y['dot'])-overhead
        must(delta==item['margin'] and delta<=0,'sharpness')
    return dict(strict=results,witness=details)

def changed(b,j):
    return b[:j]+bytes((b[j]^1,))+b[j+1:]
def negatives(s):
    raw=make(maxcounts(257))
    reader=s.reader(raw)
    image=reader.packet
    out=[]
    def reject(label,f,*args):
        try:f(*args)
        except ValueError:out.append(label)
        else:raise ArithmeticError('mutation undetected',label)
    for i in (0,1327,1328,3887,3888,len(s.public)-1):
        reject('public '+str(i),fold.Session,changed(s.public,i))
    for i in (0,2,4,8,10,30,158,165,len(image)-1):
        reject('packet '+str(i),s.reader,raw,'Fold',changed(image,i))
    reject('wrong source',s.reader,make(maxlength()),'Fold',image)
    reject('wrong reader',s.reader,raw,'Grid',image)
    reject('truncated',s.reader,raw[:-1])
    reject('invalid key',s.reader,struct.pack('<h',129)+raw[2:])
    reject('invalid lane',s.reader,raw[:2]+struct.pack('<h',-129)+raw[4:])
    for q in (0,True,-17,17):
        reject('tick '+str(q),reader.ask,q)
    for c in (-1,True,24577):
        reject('cap '+str(c),meter.charged,image,1,s.public,c)
    return out


def tail_control():
    from math import comb
    ns=[]
    for i in range(14):
        v=4*((-1)**(13-i))*comb(13,i)
        ns.append((i-100,v,max(1,(abs(v)+127)//128)))
    extra=2048-sum(t[2]for t in ns)
    rows=[]
    for k,v,n in ns:
        for _ in range(n+(extra if k==-100 else 0)):
            t=min(128,max(-128,v))
            rows.append((k,t,-t,-t,t))
            v-=t
        must(v==0,'shifted difference')
    return pack(rows)

def certify_branch(raw,ledger,s):
    packet,b=before.bill.setup(raw,'Branch102')
    grid,t=meter.setup(raw,'Grid')
    keys=source(raw)[0]
    J=len(keys)
    N=J-(128 in keys)
    M=t['magnitude']
    B=sum(k<128 for k in keys)
    C=b['ops']
    must(C>=max(M-1,N-2,0) and B>=N-M,'occupied lower bounds')
    must(b['credits']+B-t['setup']==124+B+2*C,'branch seal')
    for q,fee,stage,result,words,denied in ledger['Grid']['checks']:
        r=before.bill.charged(packet,q,'Branch102')
        a=meter.charged(grid,q,s.public)
        must((r['words'],r['outcome'],r['stage'],r['box'])==
             (a['words'],a['outcome'],a['stage'],a['box']),'parent comparison')
        if stage=='mask':
            must(r['credits']==fee==10,'mask')
            continue
        lower=6+7*C+J-4*M
        alt=14+7*C+J-8*N
        extra=0
        if stage in ('marked','refined'):
            stop=max(1,t['flip'] if q<0 else t['last'])
            extra=28+37*(256-stop)
        must(lower>=3 and alt>=0 and r['credits']-fee==lower+extra,'parent identity')
    return dict(children=C,negative=B)

def levels(H,stress,J):
    """Worst possible Branch minus Fold credit difference before public startup."""
    result=[]
    for N in (J-1,J):
        if N>256:continue
        for M in range((N+1)//2,min(N,128)+1):
            B=N-M
            C=max(0,M-1,N-2)
            g=gmax(J)
            seal=124+B+2*C-14*J-g-15*J*stress
            low=(14+7*C+J-8*N if stress else 6+7*C+J-4*M)+2*(J-g)
            result.append((seal+H*low,N,M,C))
    return min(result)

def challenge_raw(J,N,M,r):
    keys=list(range(-(N-M),0))+([0]if J>N else [])+list(range(1,M+1))
    must(len(keys)==J,'key arithmetic')
    n=maxcounts(J)
    values=[i+1 if i<128 else 127-i for i in range(J)]
    if J<=64:
        values=[i+r+1 for i in range(J)]
    else:
        values=values[r:J-1]+values[:r]+values[J-1:]
    must(len(set(values))==J and 0 not in values,'uniqueness')
    rows=[]
    for k,t,v in zip(keys,n,values,strict=True):
        for _ in range(t):
            c=max(-128,min(128,v))
            rows.append((k,c,-c,c,-c))
            v-=c
        must(v==0,'total')
    return pack(rows)

def sharp(s):
    summary=[]
    for stress in (False,True):
        startup=16616-1316+18020*stress
        for H in (4,32):
            bounds={J:levels(H,stress,J)for J in range(1,258)}
            j=max(i for i,u in bounds.items()if 64*u[0]<=startup)
            diff,N,M,C=bounds[j]
            pin=sha256()
            local=set()
            for r in range(64):
                raw=challenge_raw(j,N,M,r)
                must(raw not in local,'batch duplicate')
                local.add(raw)
                pin.update(raw)
                pk=fold.seal(raw,'Fold')
                for q in TICKS:
                    must(fold._box(pk,q,s.public)[3]=='ordinary','policy witness',j,r,q)
                if r==0:
                    b,bb=before.bill.setup(raw,'Branch102')
                    f,ff=meter.setup(raw,'Fold')
                    bc=before.bill.charged(b,1,'Branch102')
                    fc=meter.charged(f,1,s.public)
                    must(bb['ops']==C and ff['dot']==13*j+2*gmax(j) and ff['magnitude']==M,'branch extremum')
                    saved=bb['credits']+N-M-ff['setup']-stress*ff['radix']
                    per=bc['credits']-fc['credits']-stress*(8*N-8-4*M)
                    must(saved+H*per==diff,'sharp price')
            larger=[64*u[0]-startup for i,u in bounds.items()if i>j]
            must(not larger or min(larger)>0,'universal')
            summary.append(dict(all_stresses=stress,H=H,min_occupancy=j+1 if larger else None,
                lower_margin=min(larger) if larger else None,counterexample_J=j,
                counterexample_net=64*diff-startup,nonzero=N,magnitudes=M,branch_nodes=C,
                startup_difference=startup,distinct=len(local),batch=pin.hexdigest()))
    return summary

def run():
    s=fold.Session()
    must(digest(s.public)==PUBLIC and s.public==fold.Session(s.public).public,'public')
    caps=bounds()
    bad=negatives(s)
    ledger={}
    fees={method:[] for method in METHODS}
    A=list(panel())+[('polynomial',newstress()),('tail',tail_control())]
    calls=denials=0
    pairs=0
    seen=set()
    transcript=sha256()
    for label,raw in A:
        must(raw not in seen,'duplicate')
        seen.add(raw)
        rows=source(raw)[0]
        tests={}
        for q in (-16,-1,1,16):
            tests[q]=truth(rows,q)
            pairs+=1
        branches={}
        compare={}
        for key in METHODS:
            fields=independently_seal(raw,key)
            info=fields[2]
            reader=s.reader(raw,key,fields[3])
            qs=[]
            costs=caps['methods'][key]
            for q,t in tests.items():
                x=observe(q,fields,s,reader,q==1)
                must((x['result'],x['words'])==t,'accuracy',label,key,q,t,x)
                must(x['cost']<=costs['query'] and x['pessimistic']<=costs['signed_loads'],
                     'ceiling',label,key,q)
                if key=='Grid':compare[q]=x
                else:
                    y=compare[q]
                    multiplier=0 if y['stage']=='mask'else (3 if y['high'] else 1)
                    must(y['stage']==x['stage'] and y['cost']-x['cost']==
                         multiplier*(branches['Grid']['dot']-info['dot']),'saved cost')
                denied=sum(x['denials'].values())
                calls+=1
                denials+=denied
                fees[key].append((x['cost'],x['pessimistic'],label,q))
                transcript.update(json.dumps([label,key,x],sort_keys=True).encode()+b'\n')
                qs.append([q,x['cost'],x['stage'],x['result'],x['words'],denied])
            branches[key]=dict(setup=info['setup'],bytes=info['bytes_used'],dot=info['dot'],
                terms=info['terms'],products=info['products'],sha256=digest(reader.packet),checks=qs)
            must(info['setup']<=costs['setup'] and info['bytes_used']<=costs['active_bytes'] and
                 info['dot']<=costs['dot'],'setup bound')
        ledger[label]=dict(raw=digest(raw),arms=branches,branch=certify_branch(raw,branches,s))
    for key in METHODS:
        for item,field in (('bytes','active_bytes'),('setup','setup'),('dot','dot')):
            must(max(w['arms'][key][item]for w in ledger.values())==caps['methods'][key][field],
                 'missing witness',key,item)
    states=compare_bills(s)
    validate()
    return dict(status='PASS',pins=PINS,public=PUBLIC,universal=caps,requests=pairs,full=calls,
            exact_cap=calls,short_caps=denials,mutations=bad,details=ledger,
            peak={k:max(v) for k,v in fees.items()},ordering=states,cold=sharp(s),
            transcript=transcript.hexdigest())

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,separators=(',',':')))
