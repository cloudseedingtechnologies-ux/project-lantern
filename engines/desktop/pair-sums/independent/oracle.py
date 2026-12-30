"""Independent dense reference for the exact output criterion of the Lantern mixed study.

All evaluation uses standard-library integer operations. The original programs and
their archived PASS / MISS labels are never used to construct attention targets.
Usage: python3 -IBS independent/oracle.py --sources sources --out NEW_DIRECTORY
       [--candidates PATH.jsonl] [--seeds NEW_STREAMS.json] [--require-full]
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from math import isqrt
from operator import mul
from pathlib import Path
from random import Random
from struct import iter_unpack
from zipfile import ZipFile
import bisect, csv, io, json, os, re

PINS = {
    'v22/fixtures.json':'1a762470c76e55c4d3370037ae306a79eab0b886cd5fd365bad4daf721681637',
    'v22/poly.json':'7c0d7ca025af113a381b60e1b8f2f6c72247cc8217d4b3cdf345e517c462f783',
    'v22/observations/directional.jsonl':'0af44cfe60529377157339ea9b76b2a7d6b43681b63ea1d2f810027e4e7a89f3',
    'v22/observations/transfer.json':'fc26fc32be871797c768c3ecc9eae0ed3346abb6577ea972b57b4889abe1bdcb',
    'v23/results/sensitivity/votes.jsonl':'6350519011555f15a704c75f5920e4c56c78f277be02c368772d06a668bbcc1b',
    'v23/Lantern_v2_3_TwoWay.csv':'7cde995e2044a14b9a72ab9cdfb04c87ffbee594ec9309539cc9f395c01ed446',
}
ZIPS = {'v23':'517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17',
        'v22':'41502b9258dbbf490832f2218cce6c3e2f3b286b08c5fc404fd68269c107435d'}
FAMILIES = ('coherent','signed','paired')
ROUTES = ('initial','plain','two_cell')
ORDERS = ('original','permuted')
PLACES = 10**15
UNIT = 1 << 192

def need(test,reason):
    if not test: raise ValueError(reason)

def sha(blob):
    return sha256(blob).hexdigest()

def store(file,blob):
    with file.open('xb') as stream:
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())
    need(file.read_bytes()==blob,'readback')

def record(obj):
    return (json.dumps(obj,separators=(',',':'),sort_keys=True,allow_nan=False)+'\n').encode()

def files_from(source):
    if (source/'v22').is_dir():
        blobs={name:(source/name).read_bytes() for name in PINS}
    else:
        rd=(source/'Lantern_v2_3_Portable.zip').read_bytes()
        need(sha(rd)==ZIPS['v23'],'v2.3 archive')
        blobs={}
        for version in ('v23','v22'):
            need(sha(rd)==ZIPS[version],'archive '+version)
            with ZipFile(io.BytesIO(rd)) as z:
                for name in PINS:
                    if name.startswith(version+'/'):
                        blobs[name]=z.read(name[4:])
                if version=='v23': rd=z.read('Lantern_v2_2_Portable.zip')
    need({n:sha(b) for n,b in blobs.items()}==PINS,'pinned source bytes')
    return blobs

def unique(items):
    d=dict(items)
    need(len(d)==len(items),'repeated JSON key')
    return d

def parse(line):
    return json.loads(line,object_pairs_hook=unique,parse_constant=lambda c:need(False,'nonfinite JSON'))

# Direct evaluation in the actual 64-dimensional Walsh coordinates.
WALSH=tuple(tuple(1-2*((i&j).bit_count()%2) for j in range(64)) for i in range(64))

def dot(x,y): return sum(map(mul,x,y))

def rotate(row):
    need(len(row)==64,'Walsh length')
    return tuple(dot(w,row) for w in WALSH)

def rows_for(seed,family,transfer=False):
    """Regenerate the public stream recipe, including overwritten RNG draws."""
    r=Random(seed)
    rows=[]
    for index in range(512):
        x=tuple(r.randrange(-8,9) for _ in range(3))
        b=[0]*61
        if transfer:
            for i in r.sample(range(61),4): b[i]=r.choice([-1,1])
        elif index<61: b[index]=r.choice([-4,4])
        elif index<64: x=tuple(8*int(j==index-61) for j in range(3))
        else:
            length=1+r.randrange(4)
            for _ in range(length):
                j=r.randrange(61)
                b[j]+=r.choice([-1,1])
        v=[r.randrange(-16,17) for _ in range(64)]
        if family=='coherent':
            v=[r.randrange(-9,10)+[5,-5][j%2] for j in range(64)]
        if transfer and index in (1,3):
            x=tuple(map(int.__neg__,rows[-1][0]))
            b=list(map(int.__neg__,rows[-1][1]))
        if family=='paired' and index%2:
            v=list(map(int.__neg__,rows[-1][2]))
            if index >= (4 if transfer else 64):
                x=tuple(min(8,max(-8,k+r.choice([-1,0,0,1]))) for k in rows[-1][0])
                if not transfer: v[index%64]=min(16,v[index%64]+1)
        rows.append((x,tuple(b),tuple(v)))
    return rows

def draws(offset,prefix):
    rng=Random(2209400+1000*offset+prefix)
    for draw in range(6):
        scale=[1,1,2]
        rng.shuffle(scale)
        xyz=[a*rng.choice([-1,1]) for a in scale]
        v=tuple(rng.randrange(-4,5) for _ in range(61))
        for radius in (1,2):
            for gain in (0,1,2,4,8,16):
                yield draw,radius,gain,tuple(a*radius for a in xyz),v

def streams(extra,blobs):
    records=[]
    pinned=sha256()
    initial=[]
    for idx,fam in enumerate(FAMILIES):
        rows=rows_for(22091+idx,fam)
        queries=[list(draws(idx,n)) for n in (64,128,256,512)]
        initial.append((rows,queries))
        for n,block in zip((64,128,256,512),queries):
            records.append((('initial',fam,n),rows[:n],block))
    latent=sha(json.dumps(initial,separators=(',',':')).encode())
    need(latent==parse(blobs['v22/fixtures.json'])['latent_inputs_sha256'],'reconstructed base')
    others=[]
    for idx,fam in enumerate(FAMILIES):
        rows=rows_for(923371+idx,fam,True)
        pinned.update(repr(rows).encode())
        for route in ROUTES[1:]:
            for n in (128,512):
                block=list(draws(9+idx,n))
                for q in block:pinned.update(repr(q).encode())
                others.append(((route,fam,n),rows[:n],block))
    records.extend(sorted(others,key=lambda t:(t[0][0],FAMILIES.index(t[0][1]),t[0][2])))
    need(pinned.hexdigest()==parse(blobs['v22/observations/transfer.json'])['latent_sha256'],'reconstructed transfer')
    seeds=[dict(family='paired',row_seed=23301+i,query_offset=230+i,shuffle_seed=23401+i) for i in range(4)]
    seen=set()
    for recipe in seeds+extra:
        need(type(recipe)==dict and set(recipe)=={'family','row_seed','query_offset','shuffle_seed'},'seed field names')
        family=recipe['family']
        seed,offset,shuffle=(recipe[k] for k in ('row_seed','query_offset','shuffle_seed'))
        need(family in FAMILIES and all(type(i)==int and 0<=i<2**63 for i in (seed,offset,shuffle))
             and seed not in seen,'seed identity')
        seen.add(seed)
        rows=rows_for(seed,family)
        block=list(draws(offset,512))
        records.append((('original',seed,512),rows,block))
        perm=rows.copy()
        Random(shuffle).shuffle(perm)
        records.append((('permuted',seed,512),perm,block))
    return records,dict(initial=latent,transfer=pinned.hexdigest())

# A positive Taylor series and geometric upper tail for exp(k/256).
# No float exponential, Taylor-30 approximation or published dense grid.
@lru_cache(None)
def series(k):
    need(type(k)==int and 0<=k<=1536,'exponent grid')
    top=denom=term=1
    # After 120 terms, first omitted term is term*k/(121*256*denom).
    # Subsequent ratios are <= 6/122.
    for j in range(1,121):
        term*=k
        top=top*(j*256)+term
        denom*=j*256
    factor=121*256*116
    return top*factor,top*factor+term*k*122,denom*factor

@lru_cache(None)
def weight(gap):
    low,high,d=series(gap)
    # Unit weights multiplied by exp(-max score) have the same normalized answer.
    a=(UNIT*d)//high
    b=-(-UNIT*d//low)
    need(0<a<=b<=UNIT and b-a<=2,'weight interval')
    return a,b

@lru_cache(None)
def atom(j):
    """D64's 20-bit signed-axis floor, independently obtained from exp bounds."""
    low,high,d=series(4*abs(j))
    if j<0: x,y=(d<<20)//high,(d<<20)//low
    else: x,y=(low<<20)//d,(high<<20)//d
    need(x==y,'axis floor ambiguous')
    return x-((64+j)<<14)

def scaled_magnitude(bits):
    exponent,frac=divmod(bits,128)
    if exponent==255:raise ValueError('nonfinite BF16')
    return ((128+frac)<<(exponent-1)) if exponent else frac

GRID=tuple(scaled_magnitude(bits) for bits in range(0x7f80))

def bf16(a,b):
    need(b>0,'rounding denominator')
    p=abs(a)<<133
    i=bisect.bisect_left(GRID,-(-p//b))
    need(i<len(GRID),'result exceeds finite BF16')
    if i:
        d=(GRID[i]+GRID[i-1])*b-2*p
        if d>0 or (d==0 and i%2): i-=1
    return ('%04x'%(i|(0x8000 if a<0 and i else 0)))

def decode(words):
    need(type(words)==str and re.fullmatch('[a-f0-9]{256}',words),'expected 64 big-endian BF16 words')
    return tuple((-1 if w&32768 else 1)*scaled_magnitude(w&32767)
        for (w,) in iter_unpack('>H',bytes.fromhex(words)))

def poly_grid(blob):
    out={}
    for obj in parse(blob)['polynomials']:
        m,T=obj['degree'],obj['radius']
        if m not in (4,6):continue
        c=obj['coefficients_Q32']
        need(len(c)==m+1,'coefficient width')
        for x in range(-64,65):
            total=0
            for i in reversed(range(m+1)):
                total=total*x+(c[i]<<(5*(6-i)))
            out[T,m,x]=total
    return out

def densify(rows,route):
    cache=[]
    for i,(a,b,v) in enumerate(rows):
        wire=rotate(tuple(2*x for x in a)+b)
        sparse=tuple((k,x) for k,x in enumerate(b) if x)
        mass=256 if route=='two_cell' and i<2 else 1
        cache.append((wire,a,sparse,v,mass))
    return cache

def problem(block,draw,pg):
    """Rebuild frozen D64 from per-row scalar weights and raw V, solely for validation."""
    _,T,g,u,r=draw
    q=rotate(tuple(4*x for x in u)+tuple(g*x for x in r))
    atoms=[(atom(-g*t),atom(g*t)) for t in r]
    data=[]
    den=0
    num=[0]*64
    for wire,a,sparse,v,mass in block:
        score,rem=divmod(dot(wire,q),64)
        p=dot(a,u)
        t=g*sum(r[j]*x for j,x in sparse)
        need(rem==0 and score==8*p+t and abs(score)<=768,'wire score')
        data.append((score,v,mass))
        h=sum(abs(x)*atoms[j][x>0] for j,x in sparse)
        if len(sparse)==1 and abs(sparse[0][1])==4:h*=2
        approx=mass*((pg[T,6,p]<<23)+pg[T,4,p]*((t<<15)+h))
        need(approx>0,'D64 weight')
        den+=approx
        for j,aij in enumerate(v):num[j]+=aij*approx
    words=''.join(bf16(v,16*den) for v in num)
    return data,words

def summed(data):
    """Integer boxes for numerator, denominator and a grouped cancellation witness."""
    need(data,'empty attention')
    top=max(t for t,v,m in data)
    D=spread=0
    mid=[0]*64
    for tick,v,mass in data:
        need(-768<=tick<=768 and len(v)==64 and max(v)<=16 and min(v)>=-16 and mass>0,'input bounds')
        low,high=weight(top-tick)
        d=low*mass
        D+=d
        spread+=(high-low)*mass
        for j,x in enumerate(v):mid[j]+=x*d
    need(D>0,'positive maximum weight')
    width=16*spread
    if max(map(abs,mid))<=width:
        # Exact zero witness if each distinct score's entire value sum vanishes.
        groups=defaultdict(lambda:[0]*64)
        for tick,v,mass in data:
            vector=groups[tick]
            for j,x in enumerate(v):vector[j]+=mass*x
        if all(not any(v) for v in groups.values()):
            need(not any(mid),'grouped cancellation')
            width=0
    return D,spread,tuple(mid),width

def judge(box,words):
    z=decode(words)
    D,d,N,w=box
    # Eliminate the common denominator 16*sum(m_i exp(s_i)).
    # N and D share the same scale. z is an exact integer in units 2^-133.
    L=U=A=B=0
    for value,t in zip(N,z,strict=True):
        n=value<<133
        width=w<<133
        center=n-16*D*t
        slack=width+16*d*abs(t)
        L+=max(0,abs(n)-width)**2
        U+=(abs(n)+width)**2
        A+=max(0,abs(center)-slack)**2
        B+=(abs(center)+slack)**2
    if 100*B<=L:status='PASS'
    elif 100*A>U:status='FAIL'
    else:status='HOLD'
    if L:
        lo=isqrt((A*PLACES*PLACES)//U)
        hi=1+isqrt((B*PLACES*PLACES-1)//L) if B else 0
        need(lo<=hi,'error interval')
    else:
        lo=hi=None
    return dict(status=status,lower_ppq=lo,upper_ppq=hi)

def typed(key):
    need(type(key) is list and len(key)==6 and type(key[0]) is str and
         (type(key[1]) is str if key[0] in ROUTES else type(key[1]) is int) and
         all(type(n) is int for n in key[2:]),'identity type')
    return tuple(key)

def incoming(blob,expected,full):
    candidates=defaultdict(dict)
    counts=Counter()
    for line in blob.splitlines():
        obj=parse(line)
        need(type(obj) is dict,'candidate object')
        k=typed(obj['key']); name=obj.get('variant','default')
        need(type(name) is str and 0<len(name)<=128 and name.isprintable(),'variant')
        need(k in expected,'unrecognized identity '+str(k))
        need(name not in candidates[k],'duplicate key + variant')
        decode(obj['hex'])
        candidates[k][name]=obj['hex']
        counts[name]+=1
    if full:need(counts and all(n==len(expected) for n in counts.values()),'incomplete full coverage')
    return candidates

def controls():
    checks=[]
    def expect(name,archive,y,status):
        need(judge(summed(archive),y)['status']==status,'control '+name)
        checks.append(name)
    def reject(name,fn):
        try:fn()
        except ValueError:
            checks.append(name)
            return
        raise ValueError('ignored control '+name)
    def vec(x):return (0,)*63+(x,)
    def out(x):return '0000'*63+x
    exact=[(11,vec(10),3)]
    expect('exact_90_percent',exact,out('3f10'),'PASS')
    expect('exact_110_percent',exact,out('3f30'),'PASS')
    expect('changed_last_word_ULP_low',exact,out('3f0f'),'FAIL')
    expect('changed_last_word_ULP_high',exact,out('3f31'),'FAIL')
    expect('negative_exact',[(0,vec(-10),1)],out('bf30'),'PASS')
    zero=[(-700,vec(-1),2),(-700,vec(2),1),(633,vec(0),1)]
    expect('zero_control',zero,out('0000'),'PASS')
    expect('zero_negative_zero',zero,out('8000'),'PASS')
    expect('zero_smallest_subnormal',zero,out('0001'),'FAIL')
    low=[(-768,vec(-16),1),(768,vec(0),1)]
    expect('extreme_grid_nonzero',low,out('0000'),'FAIL')
    expect('extreme_grid_accurate',low,out(bf16(-2472623,10**9)),'PASS')
    expect('inverse_gain',[(0,vec(-16),256),(0,vec(16),1)],out(bf16(-255,257)),'PASS')
    need(bf16(257,256)=='3f80' and bf16(-259,256)=='bf82','ties even')
    checks.append('ties_even')
    reject('nonfinite',lambda:decode(out('7f80')))
    reject('missing_coordinate',lambda:decode('0000'*63))
    key=['initial','coherent',64,0,1,0]
    row=dict(key=key,hex=out('3f10'))
    keys={tuple(key)}
    parsed=incoming(record(row)+record(dict(row,variant='another')),keys,True)
    need(len(parsed[tuple(key)])==2,'variant differentiation')
    checks.append('distinct_variants')
    reject('repeated_identity',lambda:incoming(record(row)*2,keys,False))
    reject('unknown_identity',lambda:incoming(record(row),set(),False))
    reject('wrong_type',lambda:incoming(record(dict(row,key=key[:-1]+[False])),keys,False))
    reject('missing_full',lambda:incoming(record(row),keys|{('initial','coherent',64,1,1,0)},True))
    reject('bad_json_pair',lambda:parse('{"key":"a","key":"b"}'))
    return checks

def pins(blobs):
    base={}
    line_no={}
    books={}
    for i,row in enumerate(blobs['v22/observations/directional.jsonl'].splitlines(),1):
        data=parse(row)
        k=typed(data[:6])
        need(k not in base,'duplicate D64')
        base[k]=data[-1]['d64'][-1]
        line_no[k]=i
        books[k]=data[-1]['d64'][:3]
    for row in blobs['v23/results/sensitivity/votes.jsonl'].splitlines():
        ident,h,_,_=parse(row)
        k=typed(ident)
        need(k not in base,'duplicate sensitivity record')
        base[k]=h
    need(len(base)==2304,'original coverage')
    return base,line_no,books

def run(source,out,candidate_path=None,seeds_path=None,full=False):
    need(not out.exists() and not out.is_symlink(),'use a new output directory')
    blobs=files_from(source)
    poly=poly_grid(blobs['v22/poly.json'])
    more=parse(seeds_path.read_bytes()) if seeds_path else []
    need(type(more) is list,'seed list')
    test_result=controls()
    blocks,latent=streams(more,blobs)
    expected={ident+query[:3] for ident,_,queries in blocks for query in queries}
    need(len(expected)==len(blocks)*72,'case coverage')
    frozen,number,ledger=pins(blobs)
    need(set(frozen)<=expected,'missing frozen identity')
    supplied=candidate_path.read_bytes() if candidate_path else b''
    need(not candidate_path or supplied,'empty candidate file')
    candidates=incoming(supplied,expected,full)
    main=[];checked=[]
    hist=defaultdict(Counter); totals=defaultdict(Counter)
    all_boxes={};matched=0
    for ident,rows,qs in blocks:
        scope=ident[0]
        if scope in ORDERS and ident[1] not in range(23301,23305):scope='extra_'+scope
        block=densify(rows,ident[0])
        for dr in qs:
            key=ident+dr[:3]
            table,words=problem(block,dr,poly)
            box=summed(table)
            if key in frozen:
                need(frozen[key]==words,'independent D64 projection differs '+str(key))
            if key[0]=='original':all_boxes[key[1:]]=box,words
            if key[0]=='permuted':
                need(all_boxes[key[1:]]==(box,words),'order changed target or D64')
                matched+=1
            observed=judge(box,words)
            status=observed['status']
            hist[scope][status]+=1
            packet=dict(key=key,hex=words,**observed)
            if key in ledger:packet['receipt_line']=number[key]
            main.append(packet)
            for label,h in sorted(candidates.get(key,{}).items()):
                verdict=judge(box,h)
                totals[label][verdict['status']]+=1
                checked.append(dict(key=key,variant=label,hex=h,changed=(words!=h),**verdict))
    # Compare published verdicts only once all dense decisions have been computed.
    split=Counter()
    paired={};published={}
    for row in csv.DictReader(io.StringIO(blobs['v23/Lantern_v2_3_TwoWay.csv'].decode())):
        k=(row['batch'],row['family'],*(int(row[n]) for n in ('prefix','draw','T','gain')))
        need(k not in published and int(row['receipt_line'])==number[k],'deferred identity')
        published[k]=row
    for packet in main:
        k=packet['key']
        if k not in ledger:continue
        accepted,label,radius=ledger[k]
        need(packet['status']=={1:'PASS',-1:'FAIL'}[label],'archived accuracy')
        need((packet['upper_ppq']+999999)//1000000==radius,'archived error ppb')
        need(packet['upper_ppq']-packet['lower_ppq']<=1,'interval width')
        need((k in published)==(accepted==0),'deferred set')
        split['accepted' if accepted else 'deferred_'+packet['status']]+=1
        if accepted:need(packet['status']=='PASS','false initial certificate')
        else:
            need(published[k]['decision']==('PASS' if packet['status']=='PASS' else 'MISS'),'strict classification')
            need(published[k]['bf16_sha256']==sha(bytes.fromhex(packet['hex'])),'deferred output binding')
    for row in checked:
        if row['key'][0] in ORDERS:
            key=(row['variant'],tuple(row['key'][1:]))
            paired.setdefault(key,{})[row['key'][0]]=row['hex']
    parity=defaultdict(Counter)
    for (variant,_),v in paired.items():
        parity[variant]['unpaired' if len(v)==1 else 'identical' if len(set(v.values()))==1 else 'different']+=1
    if full:need(all(not t['different'] and not t['unpaired'] for t in parity.values()),'candidate order difference')
    out.mkdir(mode=0o700)
    outputs={'original.jsonl':b''.join(map(record,main))}
    if candidate_path: outputs['checked.jsonl']=b''.join(map(record,checked))
    for f,b in outputs.items():store(out/f,b)
    obj=dict(oracle='Dense Walsh dot products and 192-bit outward inverse-series weights',
             input_digests=PINS,source_sha256=sha(Path(__file__).read_bytes()),
             generated_latent_sha256=latent,synthetic_only=True,seed_extensions=more,controls=test_result,
             original_keys_checked=len(frozen),published_main_decisions_and_ppb_verified=len(ledger),
             frozen_counts=hist,main_split=split,order_pairs_exact=matched,expected_identities=len(expected),
             maximum_coordinate_weight_width=max(weight(i)[1]-weight(i)[0] for i in range(1537)),
             candidate_input_sha256=sha(supplied) if candidate_path else None,
             candidate_totals=totals,candidate_order_pairs=parity,accuracy_units='1e-15',
             candidate_full_coverage_requested=full,output_sha256={f:sha(b) for f,b in outputs.items()})
    store(out/'receipt.json',(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(dict(frozen=hist,split=split,candidates=totals,order=parity),sort_keys=True))

if __name__=='__main__':
    os.umask(0o077)
    p=ArgumentParser(description=__doc__)
    p.add_argument('--sources',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--candidates',type=Path)
    p.add_argument('--seeds',type=Path)
    p.add_argument('--require-full',action='store_true')
    a=p.parse_args()
    run(a.sources,a.out,a.candidates,a.seeds,a.require_full)
