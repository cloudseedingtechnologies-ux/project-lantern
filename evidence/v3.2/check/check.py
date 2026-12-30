"""Independent raw-to-bill checks for EE3.2. Only the input generator is imported.
Run with python3 -IBS check/check.py in the kit. JSON goes to standard output."""
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache
import csv, hashlib, json, math, runpy, struct

ROOT=Path(__file__).resolve().parents[1]
Q=tuple(i for i in range(-16,17) if i)
B,S,E='Branch102','Strand','EagerReuse'
PRICE=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,BitAnd=1,
           abs=1,min=1,max=1,bit_length=1,Compare=1,isqrt=64,rom=4,wide=2)

def need(ok,*what):
    if not ok:raise ValueError(what)
def match(r,**wanted):
    for k,v in wanted.items():
        need(r[k]==str(v),r.get('name'),r.get('q'),r.get('method'),k,r[k],v)
def load(file,fields):
    out={}
    with (ROOT/file).open(newline='') as f:
        for row in csv.DictReader(f):
            key=tuple(row[k] for k in fields)
            need(key not in out,'duplicate',key)
            out[key]=row
    return out

# A rational Taylor sum for |qk|/512 <= 4. Beyond degree 250 the term
# ratio is below 1/2. The floor and floor+2 enclose exp*2^736.
F=math.factorial(250)
COEFF=tuple(F//math.factorial(i)<<(9*(250-i)) for i in range(250,-1,-1))
@lru_cache(None)
def expfloor(t,bits):
    need(abs(t)<=2048 and 2*4**251*(1<<736)<math.factorial(251),'range')
    if not t:return 1<<bits
    a=0
    for c in COEFF:a=a*abs(t)+c
    r=(a<<736)//(F<<2250)
    if t>0:l,h=r>>(736-bits),(r+2)>>(736-bits)
    else:l,h=(1<<(736+bits))//(r+2),(1<<(736+bits))//r
    need(l==h and l>0,'ambiguous exponential floor',t,bits)
    return l

def schedule(targets):
    """Compute set cardinalities, not the producer's ordered multiplication graph."""
    old=set()
    def add(t):
        if t<2 or t in old:return
        old.add(t)
        add(t//2)
        add((t+1)//2)
    for t in targets:add(t)
    cost=2                    # empty check and plan choice
    gap=set()
    if targets:
        first=min(max(targets),11)
        cost+=2+len(targets)  # clamp, end of range, target comparisons
        gap.update(range(2,first+1))
        prev=first
        for t in sorted(k for k in targets if k>first):
            steps=range(prev+11,t,11)
            gap.update(steps)
            gap.add(t)
            cost+=2+3*len(steps)
            prev=t
    chosen=old if len(old)<len(gap) else gap
    first_gap=next(k for k in range(2,130) if k not in chosen)
    skip=first_gap-2
    cost+=2*skip+int(skip!=len(chosen))
    return len(old),len(chosen),skip,cost

def describe(raw):
    bins=defaultdict(lambda:[0]*5)
    for k,*v in struct.iter_unpack('<5h',raw):
        need(all(-128<=x<=128 for x in (k,*v)),'tick')
        for j,a in enumerate((1,*v)):bins[k][j]+=a
    rows=sorted(bins.items())
    J=len(rows)
    need(sum(v[0] for k,v in rows)==2048,'mass')
    ref=rows[0][1]
    group=30720+257
    checks=mask=prop=0
    for j in range(1,5):
        a=next((l for l,(_,v) in enumerate(rows) if v[j]),J)
        b=next((l for l,(_,v) in enumerate(rows) if v[j]*ref[0]!=ref[j]*v[0]),J)
        group+=J+3 if a==J else a+1
        group+=5*J+3 if b==J else 5*(b+1)
        checks+=257 if a==J else rows[a][0]+129
        mask|=int(a==J)<<(j-1)
        prop|=int(b==J)<<(j-1)
    plans=[schedule([s*k for k,v in rows if s*k>1]) for s in (-1,1)]
    C,A,skip,planning=map(sum,zip(*plans))
    planning+=2*J+1  # target tests and negation, capacity comparison
    branch=group+J+sum(k<0 for k in bins)+254+2*C
    bsize=6+3*C+(101*J+7)//8
    capacity=512*((bsize+511)//512)
    regular=[v for k,v in rows if k!=128 and v[0]<256]
    W=J-len(regular)
    strand=branch+planning+2*J-int(128 in bins)+2+4*len(regular)
    size=15+20*W+3*(A-skip)
    links=[]
    direct=[]
    radix=dot=0
    for j in range(5):
        cells=[v for v in regular if v[j]]
        n=len(cells)
        if j:strand+=1  # minimum support test
        if j and n>=8:
            for i,support in direct:
                strand+=1
                if n!=support:continue
                strand+=1
                a,b=cells[0][j],cells[0][i]
                if b==0:continue
                failures=[x for x,(_,v) in enumerate(rows,1) if v[j]*b!=v[i]*a]
                strand+=5*(failures[0] if failures else J)
                if not failures:
                    links.append((j,i,a,b))
                    break
        if links and links[-1][0]==j:
            strand+=2
            size+=9
            dot+=10
        else:
            direct.append((j,n))
            lengths=Counter(v[j] for v in cells)
            strand+=n+len(lengths)
            radix+=3*n
            size+=4+(2 if j==0 else 3)*len(lengths)+sum(f for f in lengths.values() if f>1)
            dot+=n+3*W+2*len(lengths)
    reuse=int(size>capacity)
    use=bsize if reuse else size
    need(use<=4096 and dot<=15*J and A<=C,'layout')
    active=mask!=15
    prefix=30720+checks+5+2*mask.bit_count()
    if active:
        magnitudes=len({abs(k) for k in bins}-{0})
        prefix+=64+96+32768+256-sum(k>0 for k in bins)+522*magnitudes+5+16*10+32*9
    return dict(rows=rows,J=J,C=C,A=C if reuse else A,links=[] if reuse else links,
                dot=dot,prop=prop,mask=mask,prefix=prefix,
                branch=dict(setup=branch,bytes_used=bsize,keys=J,mask=mask,ops=C),
                strand=dict(setup=strand,bytes_used=use,keys=J,mask=mask,old=C,nodes=C if reuse else A,
                            prefix=0 if reuse else skip,link_count=len(links),reuse=reuse,
                            planning=planning,attempt=size,radix=radix))

def sums(rows,weights):
    return tuple(sum(w*a for w,a in zip(weights,col)) for col in zip(*(v for k,v in rows)))
@lru_cache(None)
def high(m):
    step=expfloor(m,656)
    arr=[1<<656]
    for _ in range(256):arr.append(arr[-1]*step>>656)
    return tuple(divmod(u,1<<328) for u in arr)
def inspect(rec,q):
    """Classify active, marked and high visits from low sums, independently of traces."""
    rows=rec['rows']
    v=sums(rows,[expfloor(k*q,250) for k,_ in rows])
    d,*ns=v
    need(d>0,'denominator')
    h=max(map(abs,ns))
    neg=q<0
    allzero=rec['mask']==15
    marked=(h<<128)>=d and (h<<126)<(d<<4)
    refine=False
    if not marked and not allzero:
        xs=[(n<<228)//d for n in ns]
        large=max(map(abs,xs))>=15<<102
        for i,(x,n) in enumerate(zip(xs,ns)):
            # Near-midpoint changes are too small to cross the 15-unit leaf.
            # Nonzero midpoint contacts never touch the sign probe at |x|<=1.
            t=(abs(x)+(1<<100))>>101
            p=max(0,t.bit_length()-9)
            if 0<t<1<<134 and abs(abs(x)-(t<<101))<=1 and t%(2<<p)==1<<p:
                g=abs(n)*(1<<127)-t*d
                if abs(g)<=d>>109 and (g or not(rec['prop']>>i&1)):refine=True
            if large and abs(x)<=1 and not(rec['mask']>>i&1) and (abs(n)<<126)<=d>>110:
                refine=True
    stage='mask' if allzero else 'marked' if marked else 'refined' if refine else 'ordinary'
    layers=[v]
    neg_n=sum(x<0 for x in ns)
    if marked or refine:
        packed=[high(abs(q))[128-k if neg else 128+k] for k,_ in rows]
        top,bot=(sums(rows,w) for w in zip(*packed))
        layers.extend((top,bot))
        y=[(a<<328)+b for a,b in zip(top,bot)]
        need(y[0]>0,'high denominator')
        if marked:neg_n=sum(x<0 for x in y[1:])
    link_den=link_neg=link_num=links=0
    for j,i,a,b in rec['links']:
        for layer in layers:
            quotient,remainder=divmod(layer[i]*a,b)
            need(not remainder and quotient==layer[j],'link identity')
            link_den+=b<0
            link_num+=layer[i]*a<0
            link_neg+=quotient<0
            links+=1
    saving=0
    if not allzero and not rec['strand']['reuse']:
        cheaper=15*rec['J']-rec['dot']
        saving=7*(rec['C']-rec['A'])+cheaper
        if marked or refine:
            end=max(1,128+max(-k if neg else k for k,v in rows))
            saving+=2*cheaper+28+37*(256-end)
    need(not allzero or not links,'masked link')
    return dict(stage=stage,branch_div=0 if allzero else 9 if marked else 5,
                marked=int(marked),extra_test=int(d<=h<<128),den=d.bit_length(),
                links=links,negative_link_divisors=link_den,negative_link_numerators=link_num,
                negative_link_quotients=link_neg,negative_ratios=neg_n,saving=saving)

def wide(x):return int(abs(x)>=(1<<511))
def quotient_bill(n,d):
    """Charge the two-limb quotient from operand lengths, not the final remainder."""
    b=1<<328
    a=n<<312
    k,r=divmod(a,d)
    u,l=divmod(d,b)
    c=k*u
    left=c<<328
    right=k*l
    total=left+right
    tax=wide(n)+int(bool(wide(a) or wide(d)))+2*wide(d)
    tax+=sum(k.bit_length()+z.bit_length()>511 for z in (u,l))
    tax+=wide(c)+max(wide(left),wide(right))+max(wide(a),wide(total))
    tax+=wide(k)+wide(r)+max(wide(r<<312),wide(d))+max(wide(k<<312),wide((r<<312)//d))
    return 29+2*tax

def eager_setup(rec,details):
    """Reconstruct EagerReuse setup independently, including high and link-free contacts."""
    if rec['mask']==15:return rec['prefix']
    flags={}
    rows=rec['rows']
    cost=rec['prefix']
    for m in range(1,17):
        for q in (-m,m):
            info=details[q]
            cost+=3*info['extra_test']
            if info['stage'] in ('marked','refined'):
                pairs=[high(m)[128+k if q>0 else 128-k] for k,_ in rows]
                upper,lower=[sums(rows,c) for c in zip(*pairs)]
                D,*A=[(u<<328)+l for u,l in zip(upper,lower)]
                cost+=9740+30*len(rows)+2*sum(wide(u<<328) for u in upper)
            if info['marked']:
                cost+=sum(quotient_bill(a,D) for a in A)
                continue
            d,*ns=sums(rows,[expfloor(q*k,250) for k,_ in rows])
            xs=[(n<<228)//d for n in ns]
            cost+=36+9
            for i,(n,x) in enumerate(zip(ns,xs),1):
                t=(abs(x)+(1<<100))>>101
                if not 0<t<1<<134:
                    cost+=6 if t==0 else 8
                    continue
                if abs(abs(x)-(t<<101))>1:
                    cost+=12
                    continue
                cost+=20
                p=max(0,t.bit_length()-9)
                if t%(2<<p)!=1<<p:continue
                cost+=9
                g=(abs(n)<<127)-t*d
                if abs(g)>d>>109:
                    cost+=7
                    continue
                cost+=1
                if g==0:
                    cost+=2
                    if i not in flags:
                        sign=1 if n>=0 else -1
                        bad=next(((k+129,idx) for idx,(k,v) in enumerate(rows,1)
                                  if sign*(v[i]<<127)!=t*v[0]),None)
                        probes,visited=bad or (257,len(rows))
                        cost+=probes+6*visited
                        flags[i]=not bad
                    if flags[i]:
                        cost+=4
                        continue
                gap=(abs(A[i-1])<<127)-t*D
                cost+=14+2*(5+2*wide(A[i-1])+wide(gap)+max(wide(gap),wide(D>>512)))
                if abs(gap)>D>>512:cost+=5+2*wide(gap)
            if max(map(abs,xs))>=15<<102:
                for i,(n,x) in enumerate(zip(ns,xs)):
                    cost+=3
                    if rec['mask']>>i&1:continue
                    cost+=2
                    if abs(x)>1:continue
                    cost+=4
                    if abs(n)<<126<=d>>110:
                        n=A[i]
                        cost+=4+2*(2*wide(n)+1+max(wide(n<<126),wide(D>>513)))
                        if abs(n)<<126<=D>>513:continue
                    cost+=1+2*wide(n)
    return cost

def branch_prefix(rec,q,info):
    """Price up to, but excluding, the common delivery gate on the fresh routes."""
    if info['stage']=='mask':return 1
    rows=rec['rows']
    d,*ns=sums(rows,[expfloor(k*q,250) for k,_ in rows])
    cost=1+6+14+7*rec['C']+16*len(rows)+9+3*info['extra_test']
    if info['stage']=='marked':
        pairs=[high(abs(q))[128+k if q>0 else 128-k] for k,_ in rows]
        upper,lower=[sums(rows,c) for c in zip(*pairs)]
        D,*A=[(u<<328)+l for u,l in zip(upper,lower)]
        # Original 256 transitions, then two dot products and recombination.
        cost+=6+31+255*37+30*len(rows)+10+2*sum(wide(u<<328) for u in upper)
        return cost+6+sum(quotient_bill(a,D)-6 for a in A)
    if info['stage']=='refined':return None
    xs=[(n<<228)//d for n in ns]
    cost+=4*(9+1)+8
    for i,(n,x) in enumerate(zip(ns,xs)):
        t=(abs(x)+(1<<100))>>101
        p=max(0,t.bit_length()-9)
        if t==0:cost+=4
        elif t>=1<<134:cost+=5
        elif abs(abs(x)-(t<<101))>1:cost+=9
        else:
            cost+=17
            if t%(2<<p)!=1<<p:continue
            g=abs(n)*(1<<127)-t*d
            cost+=8+(3 if abs(g)>d>>109 else 4)+3+int(n<0)
    if max(map(abs,xs))>=15<<102:
        for i,x in enumerate(xs):
            cost+=3
            if rec['mask']>>i&1:continue
            cost+=2+5*int(abs(x)<=1)
    return cost

def digest(data):return hashlib.sha256(data).hexdigest()
def amounts(r,kind):
    units={k:int(r[kind+k]) for k in PRICE}
    need(min(units.values())>=0,'negative operation')
    return sum(units[k]*PRICE[k] for k in PRICE)

def main():
    draw=(ROOT/'draw.json').read_bytes()
    need(digest(draw)=='60d69e68d7c6e12021a3b5e08c03eca513b123efabd0720bcc88e3efad1f3b02','seed pin')
    draw=json.loads(draw)
    pin=(ROOT/'freeze.json').read_bytes()
    need(digest(pin)==draw['freeze'],'manifest')
    gen=ROOT/'fresh/generate.py'
    need(digest(gen.read_bytes())==json.loads(pin)['fresh/generate.py'],'challenge')
    source=runpy.run_path(str(gen))['streams'](bytes.fromhex(draw['seed']))
    setup=load('setup.csv',('name','method'))
    calls=load('calls.csv',('name','method','q'))
    counts=Counter()
    totals={u:Counter() for u in (B,S,E)}
    den=[]
    leaders=Counter()
    cases=[]
    times={m:[0]*32 for m in totals}
    for name,family,raw,order in source:
        need(tuple(sorted(order))==Q,'ticks')
        rec=describe(raw)
        info={q:inspect(rec,q) for q in Q}
        dmask=rec['mask']
        active=int(dmask!=15)
        marks=sum(t['marked'] for t in info.values())
        eager_div=144*active+4*marks
        e_cost=eager_setup(rec,info)
        seals={m:setup.pop((name,m)) for m in totals}
        match(seals[B],setup_div=0,**rec['branch'])
        match(seals[S],setup_div=0,**rec['strand'])
        match(seals[E],setup=e_cost,setup_div=eager_div,marks=marks,scans=32*active-marks,
              keys=rec['J'],mask=dmask,bytes_used=8192,public_reads=16*active)
        bins=dict(rec['rows'])
        aux=b''.join(int(a).to_bytes(3,'little',signed=True) for k in range(-128,129)
                     for a in bins.get(k,(0,)*5)[1:])
        for m,r in seals.items():
            match(r,family=family,raw=digest(raw),side=digest(aux),pages=(int(r['bytes_used'])+511)//512)
            totals[m].update(setup=int(r['setup']),setup_div=int(r['setup_div']),radix=int(r['radix']),
                             setup_rom=int(r['public_reads'])*83)
        counts.update(streams=1,reverted=rec['strand']['reuse'],selected_with_links=int(bool(rec['links'])))
        debits={m:int(r['setup']) for m,r in seals.items()}
        strand_paid=None
        for pos,q in enumerate(order,1):
            t=info[q]
            counts[t['stage']]+=1
            counts.update({k:v for k,v in t.items() if k.startswith('negative_') or k=='links'})
            den.append(t['den'])
            rows={m:calls.pop((name,m,str(q))) for m in totals}
            bpre=branch_prefix(rec,q,t)
            need(bpre is not None,'absolute Branch prefix audit not implemented for refinement',name,q)
            for m,r in rows.items():
                main_fee=amounts(r,'op_')
                extra=amounts(r,'diag_')
                pre={B:bpre,S:bpre-t['saving'],E:0}[m]
                div={B:t['branch_div'],S:t['branch_div']+t['links'],E:0}[m]
                rom=83 if m!=E and active else 0
                pages=int(seals[m]['pages']) if m!=E and active else 1
                scans=int(r['diag_rom'])
                match(r,family=family,raw=digest(raw),position=pos,
                      stage=t['stage'] if m!=E else 'sealed',div=div,op_FloorDiv=div,diag_FloorDiv=0,
                      pre=pre,core=rows[E]['core'],credits=main_fee,pages=pages,rom_bytes=rom,
                      extra=extra,extra_pages=7*scans,extra_rom=83*scans,
                      result=rows[E]['result'],words=rows[E]['words'],box_digest=rows[E]['box_digest'])
                need(scans in (0,1) and main_fee-pre==int(rows[E]['credits']) and
                     extra==int(rows[E]['extra']),'gate mismatch',m,name,q)
                ok=(main_fee+extra<=24576 and pages+7*scans<=15 and int(r['attempts'])<=10)
                match(r,eligible=int(ok))
                need(int(r['peak'])<=1023 and int(r['mult'])<=511,'operand caps')
                roll=totals[m]
                roll.update(calls=1,credits=main_fee,extra=extra,div=div,pages=pages,extra_pages=7*scans,
                            rom_bytes=rom+83*scans,diagnostic_scans=scans,ineligible=int(not ok),
                            max_pages_warning=int(pages+7*scans+1>15))
                roll['peak_credits']=max(roll['peak_credits'],main_fee+extra)
                roll['peak_pages']=max(roll['peak_pages'],pages+7*scans)
                debits[m]+=main_fee+extra
                times[m][pos-1]+=debits[m]
            if strand_paid is None and debits[S]<debits[B]:strand_paid=pos
        leaders[min(debits,key=debits.get)]+=1
        cases.append(dict(name=name,raw=digest(raw),family=family,total_ex_init=debits,
                          setup_div_Eager=eager_div,online_div_Branch=sum(x['branch_div'] for x in info.values()),
                          extra_div_Strand=sum(x['links'] for x in info.values()),
                          first_strict_Strand_win_over_Branch=strand_paid,
                          attempted_links=rec['strand']['link_count'],selected_links=len(rec['links']),
                          revert=rec['strand']['reuse']))
    need(not setup and not calls and counts['streams']==96,'coverage')
    for m,r in totals.items():
        r.update(init_div=50,init=1316)
        r['all_div']=50+r['setup_div']+r['div']
        r['cold']=1316+r['setup']+r['credits']+r['extra']
        r['cold_plus_two_per_radix']=r['cold']+2*r['radix']
        r['online_bytes']=512*(r['pages']+r['extra_pages'])+r['rom_bytes']
        need(r['cold']==1316+times[m][-1],'time series')
    result=dict(seed=draw['seed'],model='one common initialization per arm, full distinct draw, no cache work',
                observations=counts,totals=totals,prefix_with_init={m:[x+1316 for x in a] for m,a in times.items()},
                low_denominator_bits=[min(den),max(den)],cheapest_at_32=leaders,streams=cases,
                input_sha256={f:digest((ROOT/f).read_bytes()) for f in ('setup.csv','calls.csv')})
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':main()
