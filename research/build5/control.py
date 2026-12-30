"""Build 5 mathematical controls, independent of the producer's algorithms.
python3 -IBS control.py --inputs /path/to/work2/kit/inputs --out <fresh dir>
Only two pinned ZIPs are read, as data. No native execution or oracle reuse
for numeric certificates. All modeled Build 4 routes come from the posted
summary and are conditional. Delivered values below are offline witnesses.
"""
from argparse import ArgumentParser
from collections import Counter
import csv, hashlib, io, json, struct, zipfile
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

PINS={'builders.zip':'1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a',
      'rc1.zip':'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'}
MODES={'FP64':(53,-1074),'FP32':(24,-149),'BF16':(8,-133)}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):
    data=path.read_bytes()
    need(sha(data)==PINS[path.name],'archive digest')
    return zipfile.ZipFile(io.BytesIO(data))
def p2(k):return F(2)**k
def floor(x):return x.numerator//x.denominator
def ceil(x):return -floor(-x)
def unit(x,p,emin=None):
    if x==0:
        need(emin is not None,'zero with no minimum step')
        return p2(emin)
    x=abs(x)
    k=x.numerator.bit_length()-x.denominator.bit_length()
    k-=int(x<p2(k))
    need(p2(k)<=x<2*p2(k),'magnitude')
    return p2(max(k+1-p,emin) if emin is not None else k+1-p)
def rnd(x,how,p=53,emin=-1074):
    u=unit(x,p,emin)
    return how(x/u)*u
def narrow(x,mode):
    need(abs(x)<p2(120),'output overflow not modeled')
    return rnd(x,round,*MODES[mode])
def outward(x,how):return rnd(x,how,53,None)

@lru_cache(None)
def expneg(g):
    # For 0 < x < 1 the odd and even partial sums of exp(-x) enclose it.
    # Endpoints are rounded outwards to 53 significant bits with separately
    # tracked exponents. The initial polynomial here uses exact fractions.
    x=g/1024
    need(0<x<1,'range')
    total=term=F(1)
    for i in range(1,34):
        term*=-x/i
        total+=term
        if i==32:hi=outward(total,ceil)
    lo=outward(total,floor)
    for _ in range(10):
        lo,hi=outward(lo*lo,floor),outward(hi*hi,ceil)
    need(0<lo<hi,'positive exponential')
    return lo,hi

@lru_cache(None)
def tail(g,amp):
    # 131 zero-logit, zero-value rows plus one tail. Keep a separated
    # exponent through normalization AND amplitude scaling.
    a,b=expneg(g)
    L=outward(a/outward(131+b,ceil),floor)
    U=outward(b/outward(131+a,floor),ceil)
    return outward(abs(amp)*L,floor),outward(abs(amp)*U,ceil)
def witness(lo,hi,mode):
    need(0<=lo<=hi,'ordered magnitude')
    z=narrow((lo+hi)/2,mode)
    E=rnd(max(abs(z-lo),abs(z-hi)),ceil)
    need(E>=0 and z-E<=lo<=hi<=z+E,'final radius')
    if 11*E<=z:
        need(z or lo==hi==0,'zero only')
        need(all(10*abs(z-x)<=x for x in [lo,hi]),'direct 1/10')
        return True,z,E
    # Exclude *every* representable value. Nonzero off-axis entries can
    # only increase error, so it suffices to rule out the target axis.
    u=p2(MODES[mode][1])
    need(ceil(9*lo/(10*u))>floor(11*hi/(10*u)),'neither certified nor excluded')
    return False,None,None

def cheap_guard(kind,gap,amp,mode):
    # For this proven single-tail family the denominator is at least 131
    # and the numerator is exactly one nonzero amplitude times exp(-gap).
    # exp(7/10)>2 follows from its positive Taylor series through degree 3.
    # So exp(-g) < 2^-floor(10g/7) for g>=7/10. Work with integers only.
    if kind!='tail' or gap<F(7,10):return False
    x=F(7,10)
    need(1+x+x*x/2+x*x*x/6>2,'exponential comparison')
    upper=amp*p2(-floor(gap/x))/131
    return 11*upper<10*p2(MODES[mode][1])

@lru_cache(None)
def bf(w):
    e=(w>>7)&255
    need(e<255,'finite BF16')
    return (-1 if w>>15 else 1)*((w&127)+(128 if e else 0))*(1<<max(0,e-1))

def fixture(raw):
    a=struct.unpack('<16960H',raw)
    q=[(j,bf(w)) for j,w in enumerate(a[:64]) if w&32767]
    k=[[bf(a[64*(t+1)+j]) for j,_ in q] for t in range(132)]
    v=a[64*133:]
    nz={j%64 for j,w in enumerate(v) if w&32767}
    need(len(nz)<=1,'one-axis reference')
    axis=next(iter(nz),None)
    vals=[F(bf(v[64*t+axis]),1<<133) if axis is not None else F(0) for t in range(132)]
    common={h for h in range(len(q)) if all(s[h]==k[0][h] for s in k)}
    bias=sum(q[h][1]*k[0][h] for h in common)
    numer=[sum(x*s[h] for h,(_,x) in enumerate(q)) for s in k]
    mx=max(numer);gaps=[F(mx-y,1<<266) for y in numer]
    # Remove exactly invariant terms *before* summing, with no approximation.
    # Integer floor/ceiling per remaining product yields a coarse enclosure.
    # This argument requires all relevant coordinates or equivalent bounds.
    groups={}
    for g,w in zip(gaps,vals):groups.setdefault(g,set()).add(w)
    best=[j for j,g in enumerate(gaps) if g==0]
    carr=sum(1 for g in gaps if g<65536 and ceil(g*(1<<112))==1<<128)
    dropped=False
    if len(best)<=2:
        cls='shift' if bias else 'plain'
        need(bias in (0,1<<(266+52)),'common term')
        need(len(groups[F(0)])==1,'winner agreement')
        T=next(iter(groups[F(0)]))
        need(abs(T)==1 and all(abs(v0)==1 for v0 in vals),'unit values')
        reduced={tuple(x*s[h] for h,(_,x) in enumerate(q) if h not in common) for s in k}
        for row in reduced:
            s=F(sum(row),1<<266)
            low=sum(x//(1<<266) for x in row)
            high=-sum((-x)//(1<<266) for x in row)
            if s==65536:need(low==high==65536,'winner bound')
            else:need(high<=1,'loser bound')
            if bias and s and s<1:
                y=s+p2(52)
                need(rnd(y,round)==p2(52),'lost displacement')
                dropped=True
        need((mx-bias)==(65536<<266),'reduced max')
        need(all(g==0 or g>=65535 for g in gaps),'winner separation')
        # At least one weight numerator equals one. Every nonwinner
        # contributes < 2^-128 after centering because exp(1)>2 and gap>=65535.
        # Error from returning the common winner value is bounded by the
        # sum of |V_i-T| times this bound divided by the winner count.
        err=sum(abs(v0-T) for v0 in vals)*p2(-128)/len(best)
        lo,hi=1-err,F(1)
        sign=int(T)
    else:
        need(len(best)==131 and len(groups)==2 and groups[F(0)]=={0},'tail class')
        g=max(gaps);T=next(iter(groups[g]));sign=(T>0)-(T<0)
        need(g in (F(712),F(708)+F(190,256),F(708)+F(191,256)),'grid tail')
        cls='tail' if T else 'zero'
        lo,hi=tail(g,T) if T else (F(0),F(0))
    return cls,lo,hi,axis,sign,carr,dropped,max(gaps),abs(T)

def edge_cases():
    # An accurate delivered vector needs a *final* output charge. Halfway
    # BF16 rounding, with the even endpoint upwards, is enough to break a
    # nominal-only boundary acceptance on the exact 1/10 test.
    h=F(259,256);z=narrow(h,'BF16');E=h/11;t=h-E
    need(z==F(260,256) and 11*E==h and 10*abs(z-t)>t and 11*(E+abs(z-h))>z,'post-round gate')
    need((11*F(1))**2==F(11)**2 and 10*(11-10)==10,'equality')
    need(11*F(0)<=0 and not 11*p2(-1074)<=0,'zero')
    u=p2(-1074);tails=[]
    for gap,amp in [(F(712),p2(-38)),(F(708)+F(190,256),p2(-38)),(F(708)+F(191,256),p2(-38)),(F(744),p2(20)),(F(768),p2(100))]:
        l,h1=tail(gap,amp)
        ok,q,E0=witness(l,h1,'FP64')
        a,b=expneg(gap)
        if gap>=744:
            need(rnd(b/(131+b),round)==0 and ok and q>0,'premature flush')
        if gap==712:need(not ok,'FP64 exclusion')
        if 708<gap<709:need(ok and q/u==(89 if gap==F(708)+F(190,256) else 88),'tail boundary')
        tails.append(dict(gap=str(gap),abs_amp=str(amp),minsubnormal_interval=[str(l/u),str(h1/u)],fp64_delivered_units=str(q/u) if ok else None,
            E_units=str(E0/u) if ok else None,early_normalized_weight_rounds_to_zero=rnd(b/(131+b),round)==0))
    # Ordinary one-sided 11E triangle gate vs an optional shrink procedure.
    # Full L2: z=(11,0), target=(10,1) passes an axis-only test, fails L2.
    need(100*((11-10)**2+1)>10**2+1,'orthogonal error')
    return dict(bf16_nominal_only_false_accept=dict(h=str(h),E_pre=str(E),truth=str(t),z=str(z),
        relative_error=str((z-t)/t),corrected_gate='DECLINE'),orthogonal={'z':[11,0],'truth':[10,1],'verdict':'FAIL'},tails=tails)

def main():
    p=ArgumentParser()
    p.add_argument('--inputs',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    args=p.parse_args();b=read(args.inputs/'builders.zip');r=read(args.inputs/'rc1.zip')
    meta=list(csv.DictReader(map(bytes.decode,b.open('payload/fixtures.csv'))))
    raw=b.read('payload/inputs.dat')
    need(len(raw)==4+33920*618 and int.from_bytes(raw[:4],'little')==len(meta)==618,'roster')
    cert=[];classes=Counter();carry=Counter();lost=Counter();off=set();signatures=set();tops=Counter()
    cheap=Counter();fixture_sets={'shift':set(),'tail':set(),'zero':set()}
    for i,m in enumerate(meta):
        s=raw[4+33920*i:4+33920*(i+1)]
        need(m['stored_sha256']==sha(s) and int(m['index'])==i,'identity')
        cls,lo,hi,axis,sign,cnt,small,gap,amp=fixture(s)
        classes[cls]+=1;carry[cls,cnt]+=1;lost[cls]+=int(small)
        if cls in fixture_sets:fixture_sets[cls].add(i)
        if cls in ('shift','tail'):off.add(i)
        for mode in MODES:
            early=cheap_guard(cls,gap,amp,mode)
            ok,z,E=witness(lo,hi,mode)
            need(not (early and ok),'incorrect early rejection')
            if early:cheap[mode]+=1
            tops[mode,cls]+=int(ok)
            if ok:signatures.add((sha(s),mode))
            cert.append(dict(index=i,stored_sha256=sha(s),mode=mode,kind=cls,carried_tokens=cnt,
                gap_max=str(gap),axis=axis if axis is not None else 'ALL_ZERO',sign=sign,
                lower_magnitude=str(lo),upper_magnitude=str(hi),offline_outcome='WITNESS' if ok else 'EXCLUDED',
                signed_z=str(z*sign) if ok else '',E=str(E) if ok else '',early_exclusion=int(early),
                hypothetical_OFF_gain=int(ok and i in off)))
    # Transcribed from the operator's erratum. These are reported index ranges,
    # not proof IDs. Every index is zero-based, and range endpoints are inclusive.
    shift_starts=(8,24,111,127,214,230,40,56,143,159,246,262,
                  317,333,420,436,523,539,349,365,452,468,555,571)
    tail_starts=(64,167,270,373,476,579,77,180,283,386,489,592,90,193,296,399,502,605)
    need(fixture_sets['shift']=={j+d for j in shift_starts for d in range(8)},'reported shifts')
    need(fixture_sets['tail']=={j+d for j in tail_starts for d in range(13) if d!=1},'reported tails')
    need(fixture_sets['zero']=={j+1 for j in tail_starts},'reported zero controls')
    # Freeze independent results before reading any archived judgments.
    prior=list(csv.DictReader(map(bytes.decode,r.open('Lantern-Evidence-Auditor-v1.3.0-rc1/results/rows.csv'))))
    need(len(prior)==2*len(cert)==3708,'settings')
    hist=set();forecast=set()
    for j,w in enumerate(cert):
        for f in range(2):
            row=prior[2*j+1-f];key=(int(row['index']),row['mode'])
            need((key,row['stored_sha256'],row['fallback'])==((w['index'],w['mode']),w['stored_sha256'],str(f)),'archive pairing')
            need((row['attainable']=='PASS')==(w['offline_outcome']=='WITNESS'),'attainability')
            if f==0 and row['attainable']=='PASS' and row['accuracy']!='PASS':hist.add(key)
        if w['hypothetical_OFF_gain']:forecast.add((w['index'],w['mode']))
    need(classes==dict(plain=192,shift=192,tail=216,zero=18),'classes')
    need(sum(n for (kind,c),n in carry.items() if c>0)==192 and sum(n for (kind,c),n in carry.items() if c>0 and kind=='shift')==96,'carry')
    need(len(off)==408 and len(forecast)==744 and sum(tops.values())==1374,'forecasts')
    need(cheap=={'FP64':36,'FP32':216,'BF16':216},'early exclusions')
    need(hist==forecast,'historical OFF identity')
    rep=dict(scope='Offline witnesses only, no Build 4 or 5 raw candidate evidence consumed. Build 4 route model conditional on operator report.',
             pins=PINS,tolerance='1/10',classes=classes,carry_counts={f'{k} {n}':v for (k,n),v in sorted(carry.items())},
             shifted_fixtures_losing_nonzero_dot_displacement_on_single_fp64_rounding=lost['shift'],
             attainable_per_switch={m:{k:tops[m,k] for k in classes} for m in MODES},
             grid_witness_settings_both_switches=2*sum(tops.values()),grid_excluded=2*(len(cert)-sum(tops.values())),
             grid_distinct_witness_settings_both_switches=2*len(signatures),
             projected_gain_if_all_fast_witnesses_implemented=len(forecast),historical_missed=len(hist),intersection_with_historical=len(hist&forecast),
             historical_only=len(hist-forecast),projected_only=len(forecast-hist),
             reported_range_check='PASS for 192 shifts, 216 nonzero tails and 18 exact-zero controls',
             conditional_ON_attempts=3*len(off),max_avoided_ON_attempt_fraction=str(F(len(forecast),3*len(off))),
             additional_early_exclusions_for_90pct_attempt_reduction=ceil(F(9,10)*3*len(off))-len(forecast),
             cheap_tail_exclusions=cheap,
             conditional_fraction_if_early_guard_and_all_fast_witnesses=str(F(len(forecast)+sum(cheap.values()),3*len(off))),
             conditional_remaining_ON_attempts=3*len(off)-len(forecast)-sum(cheap.values()),
             controls=edge_cases())
    args.out.mkdir(exist_ok=False)
    with (args.out/'controls.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(cert[0]),lineterminator='\n');w.writeheader();w.writerows(cert)
    (args.out/'summary.json').write_text(json.dumps(rep,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in rep.items() if k!='controls'},indent=2))
if __name__=='__main__':main()
