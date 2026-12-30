"""Deterministic independent physical enclosures and conservation checks."""
import json,lzma,math,struct,sys
from fractions import Fraction as Q
from functools import cache
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import refill_ref as reader
import forward, controls
from forward import hold,sha,QUERIES,check_real
import proof_cases as prior
from optional import PINS

T=1<<848
N=246
hold(64*4**(N+1)*T<math.factorial(N+1),'physical Taylor tail')


@cache
def exp_box(t):
    hold(abs(t)<=2048,'domain')
    a=b=T
    for j in range(N,0,-1):
        l,h=sorted((a*t,b*t))
        a,b=T+l//(j*512),T-(-h//(j*512))
    hold(a>1,'weight')
    return a-1,b+1


def physical(data,q):
    # Unrestricted offline row-wise interval proof. No prior packet data.
    low=[0]*5
    high=[0]*5
    for k,*v in struct.iter_unpack('<5h',data):
        a,b=exp_box(q*k)
        low[0]+=a
        high[0]+=b
        for j,x in enumerate(v,1):
            low[j]+=x*(a if x>=0 else b)
            high[j]+=x*(b if x>=0 else a)
    d,e=low[0],high[0]
    hold(0<d<=e,'mass')
    return [(Q(l<<126,e if l>=0 else d),Q(h<<126,d if h>=0 else e))
            for l,h in zip(low[1:],high[1:],strict=True)]


def guarded(seq,offset):
    for j in range(offset,len(seq)):
        words,label=seq[j]
        if label!='HOLD':break
    return words,label,j


def read(name,data):
    root,packet=forward.build(data)
    hold(reader.original(packet)==root,'exact predecessor')
    hold(reader.parent_rom(forward.rom())==forward.paired(),'paired inverse')
    ordered,size=reader.groups(packet)
    if root[0]&63:
        hold(ordered==tuple(map(tuple,forward.table(data))),'signed binding')
    x=reader.layout(data,packet,forward.rom())
    base=reader._s.layout(data,root,forward.paired())
    z=forward.serialize(data,root,'Reserve')
    old=prior.ref.layout(data,z,forward.reserve_rom('Reserve'),'Reserve')
    hold(list(x)==list(base)==list(old)==list(QUERIES),'queries')
    stats=Counter()
    attempts=[]
    marks=[]
    for q in QUERIES:
        n=len(base[q])
        hold(base[q]==x[q][:n]==old[q][:n],'identical root')
        marked=base[q][0][1]>3
        hold(len(x[q])==n+int(marked),'mark extension')
        truth=physical(data,q)
        rv=[prior.check_box(b,truth)for b in old[q]]
        nv=[prior.check_box(b,truth)for b in x[q]]
        offset=reader.guard(x[q])
        hold(offset==reader._s.guard(base[q]),'guard')
        u,v,i=guarded(rv,offset)
        w,a,j=guarded(nv,offset)
        stats.update(queries=1,boxes=len(nv),coordinates=4*len(nv),guarded_calls=j-offset+1)
        stats['Reserve_'+v]+=1
        stats['Refill_'+a]+=1
        if v!='HOLD':
            hold(v==a,'lost conclusive answer')
            if v=='YES':stats['changed_delivery']+=int(u!=w)
        if j>=n:
            stats['retries']+=1
            attempts.append([q,list(u),v,list(w),a])
        if a!=v:stats['resolved_'+a]+=1
        if not marked:continue
        marks.append(q)
        c,f,r,m=x[q][-1]
        hold((f,r,m)==(498,2,root[2]&15),'precision')
        hold(c==forward.target(data,q),'exact Q656 row calculation')
        if len(old[q])>n:
            # Independent test even when the previous gate would prevent the call.
            b,p,s,t=old[q][-1]
            hold(m==t and 336<=p<=408 and s==2,'previous')
            hold(all(((l-s)<<(f-p)) <= h-r <= h+r <= ((l+s)<<(f-p))
                     for h,l in zip(c,b,strict=True)),'nested boxes')
            if rv[-1][1]!='HOLD':hold(nv[-1][1]==rv[-1][1],'refined vote')
            stats['reserve_extensions']+=1
        stats['marked']+=1
    return dict(raw=sha(data),root=sha(root),packet=sha(packet),secondary=size,
                occupied=sum(bool(r[0])for r in ordered),escapes=sum(r[0]>=255 for r in ordered),
                marks=marks,counts=stats,actual_retries=attempts)


def streams(paths):
    if not paths:
        yield from prior.streams()
        yield from controls.special()
        return
    for path,(name,pin) in zip(paths,PINS,strict=True):
        blob=Path(path).read_bytes()
        hold(sha(blob)==pin,'compressed pin')
        data=lzma.decompress(blob)
        hold(len(data)==40960,'size')
        for i in range(2):
            yield name+str(i),data[20480*i:20480*(i+1)]


def main(paths):
    total=Counter()
    records={}
    for name,data in streams(paths):
        rec=read(name,data)
        records[name]=rec
        total.update(rec['counts'])
    hold(len({v['raw'] for v in records.values()})==len(records),'distinct streams')
    if not paths:
        hold(max(r['secondary']for r in records.values())==1884,'max size')
        hold(max(r['escapes']for r in records.values())==8,'max escapes')
        hold(set().union(*(set(r['marks'])for r in records.values()))==set(QUERIES),'mark coverage')
    return dict(status='PASS',constant_table=sha(forward.rom()),streams=len(records),
                counts=total,records=records)


if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),sort_keys=True,separators=(',',':')))
