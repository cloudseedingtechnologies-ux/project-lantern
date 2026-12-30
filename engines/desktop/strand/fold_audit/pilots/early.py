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
