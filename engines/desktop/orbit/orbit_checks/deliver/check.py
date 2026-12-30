"""Independent planar arithmetic and envelope checks on deterministic, synthetic CPU inputs."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from bisect import bisect_left
from collections import Counter
from itertools import product
import json,sys

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'orbit9/reader.py').is_file())
PINS={
    'orbit9/reader.py': 'd26b8558ce10ef06139096a0beaa7187fcea29dd87be033a73bcdad4980232ad',
    'orbit9/kernel.py': 'a6cff9d578b3199633eaab100ff3277eb418cbc8ad8c87964b9ac7205f8a2f15',
    'orbit9/powers.py': '583a538544a4c398390b1688d90f9a05a9b6db4e6bf8c061b7cc93b479fdc8f5',
    'demand6/charge_gate.py': 'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66',
}
def require(ok,reason):
    if not ok:raise ValueError(reason)
def sha(data):return sha256(data).hexdigest()
def encode(z):return json.dumps(z,sort_keys=True,separators=(',',':')).encode()
for name,pin in PINS.items():require(sha((ROOT/name).read_bytes())==pin,'source '+name)
sys.path.insert(0,str(ROOT/'orbit9'))
import reader as sub
import kernel, powers

# All offline arithmetic uses unrestricted integers. A common grid induces outward bounds.
G=1<<1024
S=1<<126
def up(a,b):return -((-a)//b)
@lru_cache(maxsize=4097)
def enclosure(s):
    v=abs(s)
    if not v:return G,G
    # Positive Taylor through order 256, followed by twice the next term.
    # Terms past 257 have ratio <= 4/258. Negative scores use a reciprocal.
    n=d=power=1
    for i in range(1,257):
        d*=512*i;power*=v
        n=n*(512*i)+power
    d*=512*257;n*=512*257
    upper=n+2*power*v
    if s<0:return G*d//upper,up(G*d,n)
    return G*n//d,up(G*upper,d)
def exact_floor(s,f):
    l,h=enclosure(s)
    require((l<<f)//G==(h<<f)//G,'floor ambiguity')
    return (l<<f)//G
@lru_cache(maxsize=8194)
def weight(s,f):
    q=248 if f==108 else 672
    u=64*(s//64)
    a=exact_floor(u,q);c=exact_floor(s-u,q)
    if f==108:return (a*c)>>248
    # Full product minus precisely the discarded pieces, using unbounded integers.
    z,w=a%(1<<424),c%(1<<248)
    loss=z*w+((((a-z)*w)% (1<<672))+(((c-w)*z)% (1<<672)))
    require((a*c-loss)%(1<<672)==0,'limbs')
    return (a*c-loss)>>672

def grid():
    bank,info=powers.build()
    require(bank==powers.public() and len(bank)==15093,'ROM image')
    m=powers.Meter(999999)
    lookup=powers.Lookup(bank,m)
    # Deliberately alternate unlike fields in the same cache.
    for i in range(129):
        s=64*(i-32)if i<65 else i-65
        a,b=lookup.large(i)
        require((a<<(424 if i<65 else 248))+b==exact_floor(s,672),'high word')
        require(lookup.small(i)==exact_floor(s,248),'low word')
    require((m.credits,lookup.size,lookup.count)==(792,15093,198),'all loads')
    result={}
    for f,q in ((108,248),(532,672)):
        losses=[]
        for s in range(-2048,2049):
            n=weight(s,f)
            l,h=enclosure(s)
            require(n>0 and n*G<=l<<q,'one-sided')
            rho=(1<<q)-n*G//h
            require((rho<<(132+f)) < (1<<q)-rho,'radius')
            losses.append((rho,s))
        rho,s=max(losses)
        result[f]=dict(scores=len(losses),worst_upper=rho,example=s,Q=q)
    return dict(start=info,entries=129,max_mixed_loads=lookup.count,relative=result)

def physical(rows,q):
    merged={}
    for x,y,a,b,c,d in rows:
        score=q[0]*x+q[1]*y
        entry=merged.setdefault(score,[0]*5)
        for j,v in enumerate((1,a,b,c,d)):entry[j]+=v
    return merged
def raw_code(rows):
    # Big-endian field strings reverse each row. Each complete word is little-endian.
    return b''.join(int(''.join(f'{v+128:09b}'for v in row[::-1]),2).to_bytes(7,'little')for row in rows)+bytes(6144)
def sorted_sites(rows):
    hist={}
    for x,y,*values in rows:
        lane=hist.setdefault((x,y),[0]*5)
        lane[0]+=1
        for j,v in enumerate(values,1):lane[j]+=v
    return [(x,y,tuple(hist[x,y]))for x,y in sorted(hist)]
def pack_groups(sites):
    if len(sites)>558:return b''
    pieces=[]
    for x,y,(c,*v)in sites[::-1]:
        pieces.extend(f'{a%(1<<20):020b}'for a in v[::-1])
        pieces.extend((f'{c:012b}',f'{y%512:09b}',f'{x%512:09b}'))
    pieces.append(f'{len(sites):016b}')
    return int(''.join(pieces),2).to_bytes(15872,'little')

def value(w):
    e,tail=divmod(w&32767,128)
    require(e!=255,'finite')
    z=((128+tail)<<(e-1))if e else tail
    return -z if w>=32768 else z
LATTICE=tuple(value(i)for i in range(0x3f82))
def nearest(x,unit):
    y=abs(x)
    idx=bisect_left(LATTICE,up(y,unit))
    require(idx<len(LATTICE),'range')
    word=min({idx,max(0,idx-1)},key=lambda z:(abs(unit*LATTICE[z]-y),z%2))
    return word+32768*(x<0)
def box(groups):
    dl=dh=0
    nl=[0]*4;nh=[0]*4
    for s,(c,*v)in groups.items():
        lo,hi=enclosure(s)
        dl+=c*lo;dh+=c*hi
        for j,a in enumerate(v):
            nl[j]+=min(a*lo,a*hi)
            nh[j]+=max(a*lo,a*hi)
    c0,*v0=next(iter(groups.values()))
    out=[]
    for j in range(4):
        if all(v[j+1]*c0==v[0]*v0[j]for v in groups.values()):
            q,r=divmod((S*G)*v0[j],c0)
            out.append((q,q+(r!=0)))
        else:
            out.append(((S*G)*nl[j]//(dh if nl[j]>=0 else dl),up((S*G)*nh[j],dl if nh[j]>=0 else dh)))
    return out
def physical_vote(bounds,words):
    # Conservative component separation from independent forward evaluation.
    def square(l,h):
        return (0 if l<=0<=h else min(l*l,h*h)),max(l*l,h*h)
    lo=hi=0
    for (l,h),w in zip(bounds,words,strict=True):
        a,b=square(l,h)
        c,d=square(l-G*value(w),h-G*value(w))
        lo+=a-100*d;hi+=b-100*c
    if lo>=0:return 'YES'
    if hi<0:return 'IMPOSSIBLE'
    raise ArithmeticError('true decision unresolved')
def physical_check(groups):
    bounds=box(groups)
    lo=tuple(nearest(l,G)for l,h in bounds)
    require(lo==tuple(nearest(h,G)for l,h in bounds),'nearest uncertain')
    return bounds,lo,physical_vote(bounds,lo)

# Independent closed invoice from complete mathematical products and operand lengths.
# No operator from the subject meter is used in these formulas.
def wide(*v):return 2*int(any(abs(y)>=1<<511 for y in v))
def prod(x,y):return 2+2*(x.bit_length()+y.bit_length()>511)
def prices(value,square_total,high):
    if not high:return 3
    k=1<<532
    a,b=divmod(value,1<<266)
    hi,lo=divmod(square_total,k)
    cross=(a*b)<<267
    lower=b*b+cross
    core=lower+lo
    return (2+2*wide(value)+prod(a,a)+prod(b,b)+prod(a,b)+1+wide(a*b)
            +2+wide(b*b,cross)+wide(lower,lo)
            +2+wide(hi,a*a)+wide(hi+a*a,core>>532)+1+wide(core)+3)
def rounded_rate(t,f,large,guard):
    x=abs(t)
    p=max(0,x.bit_length()-f-8)if large else 0
    step=1<<(p+f)
    q,r=divmod(x,step)
    price=(7+wide(x)if large else 0)+1+wide(x)+3+wide(x)+wide(r)
    if guard:price+=1+3*(x>1)
    price+=(1+wide(step))*(1+(2*r<=step))+2*(2*r==step)
    price+=int(2*r>step or (2*r==step and q%2))+1+wide(t)+(t<0)
    return price
def gate(ts,f,hit,guard):
    # Independent corners and signed distances, with directed endpoints.
    k=1<<f
    high=f==532
    peak=max(map(abs,ts))
    xs=list(map(abs,ts))
    price=8+sum(map(wide,xs))+wide(*xs)+wide(15*k)
    large=peak>=15*k
    if not large:
        price+=2+wide(peak)+wide(k//2)
        if peak+2<=k//2:return ('IMPOSSIBLE',(),'tiny',False),price
    words=tuple(nearest(y,k)for y in ts)
    price+=sum(rounded_rate(y,f,large,guard and b)for y,b in zip(ts,hit))
    zs=[value(w)for w in words]
    contact=guard and any(b and (x<=1 or nearest(x-1,k)!=nearest(x+1,k)
                                or any(2*(x+i)%(2*(1<<max(f,x.bit_length()-8)))==1<<max(f,x.bit_length()-8)for i in (-1,0,1)))
                          for x,b in zip(xs,hit))
    if large:return ('YES',words,'ordinary',contact),price
    scores=[sum(100*(a-k*z)**2-a*a for a,z in zip(corner,zs))
            for corner in product(*[(t-2,t+2)for t in ts])]
    pa=pb=0
    for x,z in zip(xs,map(abs,zs)):
        delta=abs(99*x-100*z*k)
        # Relative price of p, 99*x, completing the square and the bound.
        left=2 if not high else 6+3*wide(x)+wide(64*x)+wide(2*x)+wide(96*x)
        price+=1+left+6+wide(99*x,100*z*k)+2*wide(delta)+5+prices(delta+198,pa,high)
        pa+=(delta+198)**2;pb+=100*(k*z)**2
    require(pa-pb==99*max(scores),'corner identity')
    if high:
        a,b=divmod(pa,k)
        price+=1+(1+wide(a,pb//k))*(1+(a>=pb//k))+(a==pb//k)*(1+wide(b))
    else:price+=2
    if max(scores)<=0:return ('YES',words,'small',contact),price
    lo=hi=0
    for x,z in zip(xs,map(abs,zs)):
        delta=abs(x-z*k)
        u=max(0,delta-2)
        price+=4+wide(x,z*k)+2*wide(delta)+wide(delta-2)
        price+=3+2*wide(u)+wide(8*u)if high else 2
        price+=prices(10*u,lo,high)+prices(x+2,hi,high)+1+wide(x)
        lo+=(10*u)**2;hi+=(x+2)**2
    if high:
        a,b=divmod(lo,k);c,d=divmod(hi,k)
        price+=(1+wide(a,c))*(1+(a<=c))+(1+wide(b,d))*(a==c)
    else:price+=1
    return (('IMPOSSIBLE',(),'strict',False)if lo>hi else ('HOLD',(),'overlap',False)),price

def center_rate(n,d,f):
    k=n<<(126+f)
    q,r=divmod(k,d)
    jam=1+wide(r)+(2+(1+wide(q))*(not q%2)if r else 0)
    if f==108:return 12+jam
    h,l=divmod(d,1<<336)
    cost=0
    for z,s in ((n,327),((n<<327)%d,331)):
        v=z<<s;y=v//d
        cost+=11+wide(z)+prod(h,y)+prod(l,y)+1+wide(h*y)
        cost+=2+wide(h*y<<336,l*y)+wide(v,y*d)
    return cost+2+wide((q>>331)<<331)+jam

def weights_rate(groups,f):
    blocks=set()
    high=f==532
    fee=0
    for s,_ in groups:
        a,b=divmod(s,64)
        for j in (a+32,b+65):
            blocks.add(j if high else j//2)
            if high:blocks.add(129+j//33)
        if not high:
            fee+=5
            continue
        # a*d is narrow, c*b varies with occupied scores.
        u=exact_floor(a*64,672)%(1<<424)
        v=exact_floor(b,672)>>248
        fee+=18+prod(u,v)+wide(u*v)
    if high:size=sum(83 if i<129 else (60 if i==132 else 66)for i in blocks)
    else:size=sum(32 if i==64 else 64 for i in blocks)
    return fee+4*len(blocks),size,len(blocks)

def audit_stage(groups,final_groups,method,f):
    high=f==532
    unit=1<<f
    price,size,loads=weights_rate(groups,f)
    dot=[sum(weight(s,f)*lane[j]for s,lane in groups)for j in range(5)]
    active=[]
    for j in range(5):
        first=next((i for i,(s,m)in enumerate(groups)if m[j]),len(groups))if j else 0
        if j:active.append(first<len(groups))
        price+=first+bool(j and first<len(groups))+(len(groups)-first)*(6 if high else 3)
    if high:
        # Carry into low digits is postponed. The large-limb term is based only on the upper cross product.
        for j in range(5):
            upper=sum(((exact_floor(s//64*64,672)>>424)*(exact_floor(s%64,672)>>248)>>336)*m[j]for s,m in groups)
            price+=2+wide(upper<<336)
    if method=='Direct':
        price+=next((i for i,t in enumerate(dot[1:],1)if t),4)
        if not any(dot[1:]):
            price+=11*len(groups)-5*len(final_groups)
            active=[]
            for j in range(1,5):
                first=next((i for i,(s,m)in enumerate(final_groups)if m[j]),len(final_groups))
                price+=min(first+1,len(final_groups))
                active.append(first<len(final_groups))
    vals=[]
    for n in dot[1:]:
        q,r=divmod(n*S*unit,dot[0])
        vals.append(q if not r else q|1)
    if not any(active):
        verdict,w,route,risk='YES',(0,0,0,0),'zero',False
    else:
        price+=6*high+sum(center_rate(n,dot[0],f)for n in dot[1:])
        (verdict,w,route,risk),bill=gate(vals,f,active,method=='Orbit'and not high)
        require(bill<= (849 if high else 515),'gate maximum')
        price+=bill
    return (f,tuple(dot),tuple(vals),tuple(active),verdict,w,route,risk),price,size,loads

def audit(sites,q,method):
    simple=method=='Direct'
    flexible=method in ('Relay','Orbit')
    directed=[(q[0]*x+q[1]*y,c)for x,y,c in sites]
    grouped={}
    for s,lane in directed:
        old=grouped.get(s,[0]*5)
        grouped[s]=[a+b for a,b in zip(old,lane)]
    merged=list(grouped.items())
    j,p=len(sites),len(grouped)
    groups=directed if simple else merged
    price=(5*j if simple else 11*j-5*p)+6*flexible
    f=532 if method=='Far'or (flexible and 11*j+69*p>21976)else 108
    legs=[];reads=loads=0
    for _ in range(2):
        leg,c,b,n=audit_stage(groups,merged,method,f)
        legs.append(leg)
        price+=c;reads+=b;loads+=n
        if f==532 or not flexible or (leg[4]!='HOLD'and not leg[-1]):break
        f=532
    if simple:ceiling=36*j+900
    elif len(legs)==2:ceiling=11*j+69*p+2600
    elif f==532:ceiling=11*j+49*p+1706
    else:ceiling=11*j+15*p+900
    require(price<=ceiling,('credit bound',method,price,ceiling))
    return legs,price,reads,loads,ceiling

U=(1,1,2,3,3,5,4,7,1,2,5,1,3,4,7,11,1,13,2,1,5,3,1,2,5,1,4,3,7,6,9,8,2)
def perturb(n,anchor=False,ballast=0):
    poly=[1]
    for i in U[:n]:
        poly=[a-b for a,b in zip(poly+[0]*i,[0]*i+poly)]
    out=[]
    for x,p in enumerate(poly,-128):
        if p:
            c=up(abs(p),252)*4 if anchor else up(abs(p),128)
            for k in range(c):
                v=p//c+(k<p%c)
                v0=(257*c//4+p)if anchor else 0
                out.append((x,0,v0//c+(k<v0%c),v,(-p)//c+(k<(-p)%c),0))
    c=2048-len(out)
    out.extend((ballast-128,0,64+(k<c//4)if anchor else 0,0,0,0)for k in range(c))
    return out
def spread(j):
    return [((i%j)//15-128,(i%j)%15-128,((-i*7)%257)-128,128,(-i*3)%257-128,(-i*11)%257-128)for i in range(2048)]
def controls():
    yield 'peak',[(128,-128,128,-128,128,-128)]*2048,[(16,0),(-16,0)]
    yield 'zero',[(-128,-128,0,0,0,0)]*2048,[(0,16)]
    yield 'tie',[(n%4,-(n%4),64+(n%4==0),-64-(n%4==0),64+(n%4!=0),-64-(n%4!=0))for n in range(2048)],[(1,1),(1,-1)]
    yield 'exact',[(0,0,5,0,0,0)]*2048,[(1,0)]
    rows=[((j%128)-64,64-(j%128),*([1 if (j%256)<128 else -1]*4))for j in range(2048)]
    # Make the signed sites distinct while preserving projection.
    rows=[(x+(v[0]<0),y+(v[0]<0),*v)for x,y,*v in rows]
    yield 'collision',rows,[(1,-1),(-1,1),(1,0)]
    for n,b in ((15,0),(15,104),(16,0),(33,0)):
        yield 'poly'+str(n)+'-'+str(b),perturb(n,False,b),[(1,0),(-1,0)]
    yield 'flip',perturb(33,True),[(1,0),(-1,0)]
    for j in (257,274,275,381,382,558,559,2048):
        yield 'spread'+str(j),spread(j),[(15,1),(0,1),(-15,-1)]
    yield 'square',[(n%22-128,(n//22)%22-128,7,-9,12,47)for n in range(2048)],[(15,1),(11,5)]
    # In Direct, all active sums vanish at every occupied score only after projection.
    rows=[]
    for k in range(279):
        x,y=divmod(k,15)
        for sign in (-1,1):
            rows.append((x-120-sign,y-110+15*sign,*([128*sign]*4)))
    rows.extend([(*rows[0][:2],0,0,0,0)]*(2048-len(rows)))
    yield 'cancel558',rows,[(15,1),(0,1)]

    rows=[]
    for k in range(512):
        x,y=divmod(k%274,15)
        rows.extend((x-128,y-128,64+(j==0),-64-(j==0),64+(j!=0),-64-(j!=0))for j in range(4))
    yield 'tie274',rows,[(15,1)]
    # Project 381 sites onto consecutive scores. Use 335 denominator-only sites.
    poly=perturb(15,False,0)
    rows=[]
    for x,y,h,u,v,k in poly:
        if not u:continue
        d,e=divmod(x+128,15)
        rows.append((-128+d,-128+e,u,v,v,u))
    covered={15*x+y+2048 for x,y,*_ in rows}
    for s in range(381):
        if s in covered:continue
        d,e=divmod(s,15)
        rows.append((-128+d,-128+e,0,0,0,0))
    d,e=divmod(104,15)
    rows.extend([(-128+d,-128+e,0,0,0,0)]*(2048-len(rows)))
    yield 'strict381',rows,[(15,1)]
def gate_stress():
    results={}
    for f in (108,532):
        k=1<<f
        todo=[(k//2+u,-k//2+u,5*k//2+u,-7*k//2+u)for u in range(-3,4)]
        for d in (9,11):
            todo.extend((sign*(10*k//d+u),0,0,0)for u in range(-12,13)for sign in (-1,1))
        for boundary in (0,1,14,15,127,128,255,256,1<<90):
            todo.extend(((boundary*k+r,-r,0,-boundary*k-r))for r in (0,1,2,k//2-1,k//2,k//2+1))
        todo.extend((sign*(1<<133)*k,u,0,-u)for sign in (-1,1)for u in range(-3,4))
        # Deliberate box probes may have no corresponding physical stream.
        rows=Counter();peak=width=mult=0
        for vals in todo:
            hit=[True]*4
            z,fee=gate(vals,f,hit,f==108)
            meter=powers.Meter(1024)
            y=kernel.decide(meter.op,vals,f==532,hit,f==108)
            require(z==y and meter.credits==fee,('probe',f,vals,z,y,fee,meter.credits))
            rows[z[0]]+=1
            peak=max(peak,fee);width=max(width,meter.width);mult=max(mult,meter.mul_width)
        require(rows['HOLD']>0 and rows['IMPOSSIBLE']>0 and rows['YES']>0 and peak<=(515 if f==108 else 849),'gate probe')
        results[f]=dict(count=len(todo),decisions=rows,peak=peak,width=width,multiplier=mult)
    return results

def integrity():
    tests=[]
    def reject(key,fn,*args):
        try:fn(*args)
        except (ValueError,TypeError):tests.append(key)
        else:raise ValueError('accepted '+key)
    rows=perturb(33,True)
    raw=raw_code(rows)
    seal=sub.prepare(raw)
    pin=sub.receipt(seal,'Orbit')
    handle=sub.receive(raw,seal.packet,'Orbit',pin)
    paid=sub.ask(seal,1,0)
    require(handle.request(1,0)==dict(**paid,binding=pin,query=(1,0),cap=24576),'positive')
    for key in pin:
        reject('missing '+key,sub.receive,raw,seal.packet,'Orbit',{k:v for k,v in pin.items()if k!=key})
        reject('changed '+key,sub.receive,raw,seal.packet,'Orbit',dict(pin,**{key:'0'}))
    reject('stale route',sub.receive,raw,seal.packet,'Far',pin)
    reject('injected method',handle.request,1,0,'Far')
    reverse=raw_code(rows[::-1])
    require(sub.prepare(reverse).packet==seal.packet and reverse!=raw,'alias')
    reject('reordered input',sub.receive,reverse,seal.packet,'Orbit',pin)
    for i in (0,1,2,511,512,seal.used-1,seal.used,15871):
        changed=bytearray(seal.packet);changed[i]^=1
        reject('packet byte '+str(i),sub.receive,raw,bytes(changed),'Orbit',pin)
    reject('capacity',sub.receive,raw_code(spread(559)),b'','Orbit',pin)
    reject('raw length',sub.prepare,raw[:-1])
    reject('raw code',sub.prepare,b'\xff\xff'+raw[2:])
    reject('raw spare',sub.prepare,raw[:6]+b'\xff'+raw[7:])
    reject('raw tail',sub.prepare,raw[:-1]+b'\x01')
    reject('row count',sub.pack,rows[1:])
    reject('float tick',sub.pack,rows[1:]+[(1.0,0,0,0,0,0)])
    reject('boolean tick',sub.pack,rows[1:]+[(True,0,0,0,0,0)])
    for i,query in enumerate([(True,1),(1.0,0),(0,0),(9,8),(1,1,-1),(1,1,24577),(1,1,True)]):
        reject('query '+str(i),handle.request,*query)
    require(handle.request(1,0,0)['words']==(),'denial')
    return dict(rejected=tests,raw=sha(raw),alternate=sha(reverse),same_packet=sha(seal.packet))
def fmt(w):return ' '.join('%04x'%n for n in w)
def scan():
    checks=[];summary=Counter();diagnostic=Counter()
    for name,rows,qs in controls():
        raw=raw_code(rows)
        seal=sub.prepare(raw)
        sites=sorted_sites(rows)
        j=len(sites)
        packet=pack_groups(sites)
        require(len(rows)==2048 and raw==sub.pack(rows)and rows==sub.unpack(raw),'wire')
        require(j==seal.n and packet==seal.packet and seal.supported==(j<=558),'encode')
        require(sha(packet)==seal.packet_sha and sha(raw)==seal.raw_sha,'pin')
        require(seal.setup==57972,'setup')
        if j<=558:
            require(list(sub.decode(packet))==sites,'decode')
            require(8*(seal.used-1)<16+110*j<=8*seal.used<=15*512*8,'capacity')
        summary['wires']+=1
        for q in qs:
            projected=physical(rows,q)
            p=len(projected)
            require(p<=seal.upper,'span')
            bounds,refwords,truth=physical_check(projected)
            if name=='exact':
                # Average 5 ticks, delivered test proposal 4.5 ticks. Exact 10% and a one-word change.
                w=nearest(9*S,2)
                require(10*abs(5*S-value(w))==5*S,'equality')
                require(physical_vote(bounds,(w,0,0,0))=='YES' and physical_vote(bounds,(w-1,0,0,0))=='IMPOSSIBLE','one step')
            summary['settings']+=1
            summary['physical_'+truth]+=1
            event=dict(fixture=name,raw=sha(raw),packet=sha(packet)if j<=558 else None,
                       sites=j,scores=p,planned=seal.plan,used=seal.used,query=q,nearest=fmt(refwords),truth=truth,methods={})
            for method in sub.METHODS:
                t=sub.ask(seal,*q,method)
                summary['calls']+=1
                summary['peak']=max(summary['peak'],t['credits'])
                summary['result_bits']=max(summary['result_bits'],t['width'])
                summary['mult_bits']=max(summary['mult_bits'],t['mult'])
                require(t['width']<=1023 and t['mult']<=511 and t['credits']<=24576,'budget')
                require(t['visits']==(seal.used+511)//512 and t['visits']<=15,'visits')
                y=t['decision'];w=t['words']
                outcome=event['methods'][method]=dict(outcome=y,words=fmt(w),billed=t['credits'],denied=t['denied'])
                if j>558:
                    require(y=='HOLD' and not w and not t['stages'] and t['denied']=='capacity'and t['credits']==0,'capacity withholding')
                    summary['capacity']+=1
                    continue
                legs,fee,size,loads,ceiling=audit(sites,q,method)
                outcome.update(unrestricted_cost=fee,upper=ceiling)
                require(not seal.plan or fee<=24576,('plan',name,method,fee))
                if t['denied']:
                    require(fee>24576 and y=='HOLD'and not w and not t['stages'],'denied')
                    summary['over_budget']+=1
                    continue
                require((fee,size,loads)==(t['credits'],t['public_reads'],t['loads']),('invoice',name,q,method))
                require(legs==t['stages']and len(legs)==t['attempts']and 1<=len(legs)<=2,'stages')
                require(t['bins']==(j if method=='Direct'else p),'bins')
                require(y==truth and (y=='YES'or not w),'verdict')
                require((y,w)==sub.plain(seal,*q,method),'plain')
                require(sub.ask(seal,*q,method,fee)==t,'exact cap')
                summary['exact_cap']+=1
                for cap in (0,fee-1):
                    z=sub.ask(seal,*q,method,cap)
                    require(z['decision']=='HOLD' and not z['words']and z['denied']and z['credits']<=cap and not z['stages'],'denial leak')
                    summary['short']+=1
                for f,dot,ts,active,answer,proposal,route,risk in legs:
                    scale=1<<f
                    for mu,(l,h) in zip(ts,bounds,strict=True):
                        require((mu-2)*G<l*scale<=h*scale<(mu+2)*G,'outward containment')
                    if answer=='YES':
                        require(physical_vote(bounds,proposal)=='YES','intermediate candidate')
                        if method=='Orbit' and f==108 and not risk:require(proposal==refwords,'fast clearance')
                    if answer=='IMPOSSIBLE':require(truth=='IMPOSSIBLE','intermediate exclusion')
                    if name=='flip' and q==(1,0) and f==108:require(dot[2]==191,'retained sign')
                summary['double']+=int(len(legs)==2)
                summary[y]+=1
                outcome.update(public=size,stages=[v[-2] for v in legs],fraction=legs[-1][0])
                if y=='YES':
                    require(physical_vote(bounds,w)=='YES','physical')
                    if w!=refwords:
                        diagnostic[method]+=1
                        outcome['distinct_numeric']=sum(value(v)!=value(u)for v,u in zip(w,refwords))
                        outcome['zero_sign']=sum(v!=u and value(v)==value(u)==0 for v,u in zip(w,refwords))
            checks.append(event)
    require(summary['exact_cap']*2==summary['short']and summary['over_budget']>0,'coverage')
    require(summary['settings']==summary['physical_YES']+summary['physical_IMPOSSIBLE'],'physical count')
    require(diagnostic['Near']>0 and diagnostic['Direct']>0 and diagnostic['Relay']>0 and not diagnostic['Orbit'],'control')
    return dict(totals=summary,off_nearest_deliveries=diagnostic,settings=checks)

def main():
    results=dict(source=PINS,grid=grid(),gates=gate_stress(),identity=integrity(),**scan())
    print(json.dumps(results,sort_keys=True,indent=2))
if __name__=='__main__':main()
