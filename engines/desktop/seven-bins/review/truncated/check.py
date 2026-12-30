"""Independent specification, exact width proof and deterministic controls. Offline only."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from math import factorial,comb
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fixtures as f
import truncated as t
M=1<<144
B=1<<278
P=factorial(64)
TAG=1<<3935
MAX=65536

def check(c,s):
    if not c:raise ArithmeticError(s)

def cls(n):
    if n<=63488:return n*32,21
    if n<=64512:return (64512-n)*32+16,15
    if n<=65024:return (65024-n)*16+8,13
    if n<=65280:return (65280-n)*8+4,11
    if n<=65408:return (65408-n)*4+2,9
    return (65536-n)*2+1,8

def enumrank(values):
    return sum(comb(v+i,i+1) for i,v in enumerate(values))

def prefix(n,s,tick):
    x,k=cls(n)
    if 28672<=tick<36864:
        q,h=2*(tick-28672),14
    else:q,h=2*tick+1,18
    return s+256*(x+(q<<k)),8+h+k

def oracle(state):
    # Deliberate reference giants and direct colex sums, outside the bounded implementation.
    n,status,rows=state
    mass=acc=perms=lower=0
    v=[]
    for j,row in enumerate(rows):
        mh,ml=divmod(row[0],M)
        mass+=ml<<(144*j)
        a=[]
        for i,x in enumerate(row[1:]):
            hi,lo=divmod(x+(row[0]<<133),B)
            a.append((hi,i))
            lower+=lo<<(278*(64*j+i))
        a.sort()
        v.extend(acc+digit for digit,_ in a)
        acc+=mh
        v.append(acc)
        perms=perms*P+sum(factorial(63-j)*sum(k<i for _,k in a[j+1:]) for j,(_,i) in enumerate(a))
    if n<=64512:header=(n<<9)+2*status;lead=25
    else:header=((n-64513)<<9)+2*status+1;lead=19
    r=enumrank(v)
    h1=header+(r<<lead)
    w=v[226]
    field,at=prefix(n,status,w)
    nr=(comb(w+226,226)-1).bit_length()
    x=enumrank(v[:226]);y=enumrank([z-w for z in v[227:]])
    h2=field+(x<<at)+(y<<(at+nr))
    check(max(h1,h2)<TAG,'header overflow')
    front=(perms+(mass<<2072)+(lower<<3080))<<3936
    return {t.SINGLE:(h1+front).to_bytes(16445,'little'),t.SPLIT:(h2+TAG+front).to_bytes(16445,'little')}

def widths():
    labels={}
    for n in range(MAX+1):
        a,b=cls(n)
        check(t.count_header(n)==(a,b) and t.parse_count(a)==(n,b),'count class')
        labels[b]=n
    check(len(labels)==6 and (P**7-1).bit_length()==2072,'count table')
    cases=0; peaks={};maxima=[0,0];highest=(0,0)
    for h,n in sorted(labels.items()):
        first,second=1,comb(n+228,228)
        best=[0,0]
        at=[0,0]
        for v in range(n+1):
            i,j=(first-1).bit_length(),(second-1).bit_length()
            k=int(v<28672 or v>=36864)
            size=8+h+(18 if k else 14)+i+j
            if size>best[k]:best[k]=size;at[k]=v
            if i>maxima[0]:maxima[0]=i
            if j>maxima[1]:maxima[1]=j
            cases+=1
            first=first*(v+227)//(v+1)
            second=second*(n-v)//(n-v+228)
        check(max(best)<=3935 and first==comb(n+227,226) and second==0,'class width')
        peaks[n]=dict(count_bits=h,central=best[0],outer=best[1],central_t=at[0],outer_t=at[1])
        for v in at:
            st=f.summit(n,v)
            b=t.pack(st,t.SPLIT)
            check(b==oracle(st)[t.SPLIT] and t.unpack(b,t.SPLIT)==st,'combined rank maximum')
    check(max(maxima)==2187 and 2187+17<=2560 and 8*278<2560,'split width')
    single=[(comb(n+455,455)-1).bit_length() for n in (64512,65536)]
    check(single==[3906,3916] and max(single[0]+25,single[1]+19)==3935,'single width')
    return dict(counts=MAX+1,split_endpoints=cases,classes=peaks,max_rank_bits=maxima,
                single_rank_bits=single,offset_bits=448*278,mass_bits=7*144,permutation_bits=2072)

def roundtrip(panel):
    digests={name:sha256() for name in [t.SINGLE,t.SPLIT,'full']}
    for state in panel:
        ref=oracle(state)
        for mode in (t.SINGLE,t.SPLIT):
            buf=t.pack(state,mode)
            check(buf==ref[mode] and t.unpack(buf,mode)==state and t.unpack(buf)==state,mode)
            digests[mode].update(buf)
        digests['full'].update(f.base.pack(state))
    return dict(count=len(panel),sha256={k:v.hexdigest() for k,v in digests.items()})

def negative():
    original=t.pack((0,0,(f.Z,)*7))
    def replace_head(h):return h.to_bytes(492,'little')+original[492:]
    def flip(at,v):
        q=bytearray(original);q[at]^=v
        return bytes(q)
    def fake(n,s,rank):
        bits,m=prefix(n,0,s)
        return replace_head(TAG+bits+(rank<<m))
    pbuf=bytearray(original)
    pbuf[492:751]=(P**7).to_bytes(259,'little')
    bad=dict(short=original[:-1],long=original+b'\0',
        single_count=replace_head(64513<<9),single_rank=replace_head(1<<25),
        split_count=replace_head(TAG+(63489<<13)),split_large_t=fake(0,1,0),
        split_short_t=replace_head(TAG),split_noncanonical_t=replace_head(TAG+256+((2*32768+1)<<16)),
        split_rank1=fake(1,1,227),split_rank2=fake(1,0,229),split_padding=flip(490,1),
        mass_floor=fake(1,0,0),mass_total=flip(751,1),numerator=flip(877,1),
        tie=flip(492,1),perms=bytes(pbuf))
    out={}
    for name,buf in bad.items():
        try:t.unpack(buf)
        except ValueError as e:out[name]=str(e)
        else:raise ArithmeticError('bad frame accepted '+name)
    try:t.unpack(original,t.SINGLE)
    except ValueError as e:out['variant']=str(e)
    else:raise ArithmeticError('wrong variant')
    check(t.unpack(flip(0,1))[1]==1,'valid status control')
    return out

def mechanisms():
    # Enumerate every small rank, including zero and the largest composition.
    total=0
    for k,cap in product(range(1,7),range(7)):
        for j in range(comb(k+cap,k)):
            parts=t.unrank(j,cap,k)
            check(sum(parts)<=cap and min(parts)>=0 and t.rank(parts)==j,'small inverse')
            total+=1
    def digits():
        count=0
        for k in range(2,456):
            top=65536+k
            for i in [k,k+1,k+257,top-1]:
                x=comb(i,k)
                for y in (x,comb(i+1,k)-1):
                    check(t.digit(y,k,top)==(i,x),'digit search')
                    count+=1
        return count
    direct=digits()
    # Replace the estimate only inside this process. Force bisection from a poor hint.
    hint=t.guess
    try:
        t.guess=lambda n,k,u:k
        poor=digits()
    finally:t.guess=hint
    # Check the bounded recurrence as an independent substitute for library comb.
    peak=0
    def smallcomb(n,k):
        nonlocal peak
        if n<k:return 0
        k=min(k,n-k)
        x=1
        for i in range(1,k+1):
            x*=n-k+i
            peak=max(peak,x.bit_length())
            x,r=divmod(x,i)
            check(r==0 and peak<=2204,'bounded recurrence')
        return x
    saved=t.comb
    try:
        t.comb=smallcomb
        for v in (0,28671,28672,32768,36864,65536):
            state=f.summit(MAX,v)
            b=t.pack(state,t.SPLIT)
            check(b==oracle(state)[t.SPLIT] and t.unpack(b)==state,'narrow path')
    finally:t.comb=saved
    return dict(small_ranks=total,ordinary_digits=direct,poor_hint_digits=poor,bounded_comb_peak=peak)

def main():
    old=roundtrip(list(f.frame19()))
    check(old['count']==19 and old['sha256']['full']==f.ORIGINAL,'input identity')
    return dict(oracle='direct integer colex and permutation ranks, unbounded reference',
        fixed_sources=f.PINS,codec_sha256=sha256((Path(__file__).parent/'truncated.py').read_bytes()).hexdigest(),
        original=old,additional=roundtrip(list(f.edge())),widths=widths(),
        rejected=negative(),controls=mechanisms(),different_status_accepted=True)

if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
