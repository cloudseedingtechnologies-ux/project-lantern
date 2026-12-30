"""Offline check for exactly the v1.3.0-rc1 capture. No imports from the kit.
Usage: python3 -IBS independent.py /path/to/extracted/kit [new-directory]
"""
from pathlib import Path
from collections import Counter
from functools import lru_cache
from fractions import Fraction as F
from struct import unpack,pack
from hashlib import sha256
import csv,io,json,sys

B=1<<2048
L=1<<112
U=B>>1074
PIN='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66'
MODES=['FP64','FP32','BF16']
def need(x,msg):
    if not x:raise ValueError(msg)
def ceil(a,b):return -((-a)//b)
@lru_cache(None)
def bf(x):
    return F(unpack('>f',pack('>I',x<<16))[0])
def dyad(x):
    a,b=x.as_integer_ratio()
    return a*(B//b)
def doubles(h,n):
    return tuple(map(dyad,unpack('<%dd'%n,bytes.fromhex(h))))
@lru_cache(None)
def small(g):
    # For x=g/2^160, 1-x < exp(-x) < 1/(1+x). Round out after each squaring.
    need(700<g<720,'small-gap domain')
    x=g*B/(1<<160)
    need(x.denominator==1,'exact grid')
    low,high=B-int(x),ceil(B*B,B+int(x))
    for _ in range(160):
        low,high=low*low//B,ceil(high*high,B)
    need(0<low<high,'mass bracket')
    return low*B//(131*B+low),ceil(high*B,131*B+high)
def grid(t,mode):
    a=abs(t)
    if a==0:return 0
    precision,floor=[(53,-1074),(24,-149),(8,-133)][mode]
    unit=1<<max(2048+floor,a.bit_length()-precision)
    n,r=divmod(a,unit)
    n+=2*r>unit or (2*r==unit and n%2==1)
    return (-1 if t<0 else 1)*n*unit
def possible(lo,hi,mode):
    z=grid(lo,mode)
    need(z==grid(hi,mode),'ambiguous nearest output')
    errs=[100*(z-t)**2-t*t for t in (lo,hi)]
    if max(errs)<=0:return True,z
    # Prove failure for every point in the interval via the quadratic minimum.
    v=min(max(100*z,99*lo),99*hi)
    need(100*(99*z-v)**2>v*v,'undecided feasibility')
    return False,z
def up64(a):
    unit=1<<max(974,a.bit_length()-53)
    return ceil(a,unit)*unit
def encode(a):
    bits=pack('<d',float(F(a,B)))
    need(dyad(unpack('<d',bits)[0])==a,'serialization')
    return bits.hex()
def assess(w,j,lo,hi,E=None):
    a=w[j];other=sum(x*x for k,x in enumerate(w) if k!=j)
    if E is None:
        def test(t):return 100*((a-t)**2+other)-t*t
        v=F(100*a,99)
    else:
        def test(t):return (a-t)**2+other-E*E
        v=a
    if max(test(lo),test(hi))<=0:return 'PASS'
    v=min(max(v,lo),hi)
    # Every non-point interval used here is open at both ends.
    if test(v)>0 or (lo<hi and v in [lo,hi] and test(v)==0):return 'FAIL'
    raise ValueError('undecided observation')
def qcheck(gaps,early):
    # Domain-specific reconstruction only for the original 407 Tier 1B calls.
    def mass(g):
        if g==0:return L,L
        need(65535<g<=65536,'gap class')
        return (L if g<65536 and ceil(g.numerator*L,g.denominator)==1<<128 else 0),1
    exps=list(map(mass,gaps))
    lower=sum(i for i,j in exps);upper=sum(j for i,j in exps)
    return sum(i*L//upper>ceil(j*L,lower)+int(early and j*L%lower==0) for i,j in exps)
def solved(x,i):
    need(x[:2]==['I',str(i)],'record')
    buf=bytes.fromhex(x[3])
    words=unpack('<16960H',buf)
    need(bytes.fromhex(x[2])==b''.join(pack('<I',w<<16) for w in words[:64]),'widened query')
    q=[(j,bf(w)) for j,w in enumerate(words[:64]) if w&32767]
    s=[sum(a*bf(words[64+64*t+j]) for j,a in q) for t in range(132)]
    top=max(s); gaps=[top-a for a in s]
    v={t:bf(w) for t,w in enumerate(words[64*133:]) if w&32767}
    j=next(iter(v),0 if words[0]&32767 else 63)%64
    need(all(k%64==j for k in v),'one axis')
    if max(gaps)<720:
        t=gaps.index(max(gaps))
        need(gaps.count(0)==131 and set(v)<={64*t+j},'tail')
        amp=v.get(64*t+j,0)
        w=small(gaps[t])
        p,r=sorted(amp*u for u in w)
        return buf,gaps,j,p//1,ceil(r.numerator,r.denominator),t,amp
    need(all(g==0 or g>65535 for g in gaps),'dominant group')
    m=gaps.count(0);a=v[64*gaps.index(0)+j]
    need(abs(a)==1 and len(v)==132 and all(v[64*k+j]==a if g==0 else abs(v[64*k+j])==1 for k,g in enumerate(gaps)),'values')
    # Nonmax mass < 132*2^-65535. Thus deficit is strictly less than 1/B.
    d=int(len(set(v.values()))>1)
    lo,hi=sorted([int(a)*B,int(a)*(B-d)])
    return buf,gaps,j,lo,hi,None,None

def main(kit):
    raw=kit/'evidence/raw.txt'
    with raw.open('rb') as f:
        import hashlib
        need(hashlib.file_digest(f,'sha256').hexdigest()==PIN,'capture pin')
    rows=[];unique=set(); totals=Counter();groups=Counter();pairs=Counter()
    key28=None;tail={};bad=set();neg=set()
    with raw.open(encoding='ascii') as f:
        for i in range(618):
            a=[next(f).split() for _ in range(19)]
            buf,gaps,j,lo,hi,t,amp=solved(a[0],i)
            digest=sha256(buf).hexdigest();unique.add(digest)
            family='max' if t is None else 'tail'
            if t is not None:
                mu,rad=[doubles(k,132)[t] for k in a[15][3:5]]
                if amp:
                    rec=tail.setdefault(str(gaps[t]),dict(center_units=mu//U,radius_units=rad//U,refused=0,wrong=0))
                    need(mu==U*rec['center_units'] and rad==U*rec['radius_units'],'tail consistency')
            for b,x in enumerate(a[9:15]):
                mode,fb=b//2,1-b%2
                need(x[:4]==['R',str(i),str(mode),str(fb)] and len(x)==21,'setting order')
                route=['fast','tier1a','tier1b','refused'][int(x[5])]
                got=x[4]=='1'
                need(got==(route!='refused'),'delivery flag')
                yes,witness=possible(lo,hi,mode)
                radius=up64(max(abs(witness-lo),abs(witness-hi)))
                if yes:
                    need(11*radius<=abs(witness) and grid(witness,mode)==witness,'offline sufficient test')
                e=doubles(x[17],6)
                acc=proxy='NA';rev='NA';under=False
                if got:
                    y,z=map(lambda h:doubles(h,64),x[19:])
                    need(all(grid(u,mode)==u for u in z),'format')
                    acc=assess(z,j,lo,hi);proxy=assess(y,j,lo,hi,e[5])
                    need(acc!='PASS' or yes,'attainability')
                    rev=0
                    if route=='tier1b':
                        rev=qcheck(gaps,False)
                        need(rev==qcheck(gaps,True),'evaluation order')
                    if proxy=='FAIL' and acc=='PASS':bad.add((i,b))
                    if i==28 and not b:
                        ratio=F(abs(y[j]-B),e[5])
                        key28=dict(proxy=str(F(y[j],B)),delivered=str(F(z[j],B)),radius=str(F(e[5],B)),ratio=str(ratio),ratio_floor=int(ratio),target='1')
                        need(lo==hi==B and ratio>750000000000000 and acc=='PASS' and proxy=='FAIL','fixture 28')
                else:
                    need(x[19:]==['-','-'],'refusal bytes')
                    if t is not None:
                        product=mu*amp
                        under=(-U<2*product<0 and e[3]==0)
                        if under:neg.add((i,b))
                outcome={'NA':'refused','PASS':'accurate','FAIL':'wrong'}[acc]
                if t is not None and amp:
                    need(outcome!='accurate','unexpected accurate tail')
                    rec[outcome]+=1
                totals[outcome]+=1;totals['false_proxy']+=proxy=='FAIL'
                totals['reversed']+=rev!='NA' and rev>0
                totals['representable']+=yes
                groups[(family,outcome,'possible' if yes else 'excluded')]+=1
                if fb:last=outcome
                else:pairs[(last,outcome)]+=1
                rows.append(dict(index=i,stored_sha256=digest,mode=MODES[mode],fallback=fb,family=family,axis=j,route=route,accuracy=acc,proxy=proxy,
                                 attainable='PASS' if yes else 'FAIL',reversed_weights=rev,negative_zero_refusal=int(under),
                                 witness_f64le=encode(witness) if yes else '',radius_f64le=encode(radius) if yes else ''))
        need(f.read()=='','trailing rows')
    need(not neg&bad,'overlap')
    # Only now import Desktop verdicts for a paired comparison.
    worst=F(0);checked=0
    with (kit/'results/rows.csv').open() as fp:
        for x,y in zip(rows,csv.DictReader(fp),strict=True):
            for k in list(x)[:-3]:need(str(x[k])==y[k],(x['index'],k,x[k],y[k]))
            if x['witness_f64le']:
                val,rad=[F(unpack('<d',bytes.fromhex(x[k]))[0]) for k in ('witness_f64le','radius_f64le')]
                for target in (F(y['target_lo']),F(y['target_hi'])):
                    need(abs(val-target)<=rad and 11*rad<=abs(val),'second enclosure')
                    if target:worst=max(worst,abs(val-target)/abs(target))
                checked+=1
    with (kit/'results/refusal-diagnostics.csv').open() as fp:
        reported={(int(r['index']),2*MODES.index(r['mode'])+1-int(r['fallback'])) for r in csv.DictReader(fp) if r['arithmetic_underbound']=='1'}
    need(neg==reported,'refusal group')
    need(assess([B,B],0,B,B)=='FAIL' and assess([0],0,1,4)=='FAIL' and assess([B],0,B,B,0)=='PASS','controls')
    stream=io.StringIO()
    out=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    out.writeheader();out.writerows(rows);data=stream.getvalue().encode()
    d=dict(offline_pairs_with_radius=checked,offline_worst_percent=float(100*worst),raw_sha256=PIN,rows=len(rows),distinct_stored_inputs=len(unique),fixture28=key28,totals=dict(totals),accurate_false_proxy=len(bad),
        inferred_negative_zero_underbounds=len(neg),intersection=len(neg&bad),by_family={' '.join(k):v for k,v in groups.items()},
        fallback_on_to_off={' -> '.join(k):v for k,v in pairs.items()},nonzero_tails=tail,paired_differences=0,register_sha256=sha256(data).hexdigest())
    return json.dumps(d,sort_keys=True,indent=2)+'\n',data

if __name__=='__main__':
    result,calls=main(Path(sys.argv[1]))
    if len(sys.argv)>2:
        dest=Path(sys.argv[2]);dest.mkdir(mode=0o700)
        (dest/'check.json').write_text(result)
        (dest/'calls.csv').write_bytes(calls)
    print(result,end='')
