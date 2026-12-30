"""Lantern v2.5. Independent direct reader for the signed D64 synthetic stream.

Requires Python standard library only. The truth and both proxy calculations
are reconstructed from rows. No candidate code or moments are imported.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from math import isqrt, factorial
from pathlib import Path
from bisect import bisect_left
from struct import pack, unpack
from hashlib import sha256
from random import Random
import json, re, sys

S = 1 << 512
BF = 1 << 133
UNIT = 10**15
PIN = 'b2d7db4f8837698f5a35aed221cec5cbe03ef80d18ee296dd0654a77352f2e16'
def need(ok, msg):
    if not ok: raise ArithmeticError(msg)
def sha(x):return sha256(x).hexdigest()
def code(d):return json.dumps(d,sort_keys=True,separators=(',',':'))
def unique(pairs):
    r=dict(pairs)
    need(len(r)==len(pairs),'duplicate field')
    return r

def identify(row):
    seed,n,L,F,R,z,st=[row[k] for k in ('seed','n','L','F','R','z','status')]
    need(type(R)==list and len(R)==64 and all(type(x)==int for x in (seed,n,L,F,*R)),'integer schema')
    need(-2<=L<=2 and 0<=F<=192 and 1<=n<=65536,'key range')
    need(type(z)==str and re.fullmatch('[0-9a-f]{256}',z),'word text')
    need(st in ('PASS','HOLD'),'status')
    need(all(w&0x7fff<=0x3f80 for w in unpack('>64H',bytes.fromhex(z))),'word domain')
    return seed,n,L,F,tuple(R)

def source(path):
    raw=path.read_bytes()
    seen=set();data=[]
    for line in raw.splitlines(keepends=True):
        row=json.loads(line,object_pairs_hook=unique)
        key=identify(row)
        need(key not in seen,'duplicate request')
        seen.add(key);data.append((key,bytes.fromhex(row['z']),row['status'],sha(line)))
    need(data,'empty')
    return data,sha(raw)

@lru_cache(None)
def expt(tick):
    # Taylor 0:128. On [-1,1] the Lagrange tail is bounded by 3/129!.
    # A single round outward on each rational endpoint, on a grid of step 2^-512.
    need(abs(tick)<=64,'score outside proof region')
    if not tick:return S,S
    x = Fraction(tick,64)
    y = Fraction(1)
    for i in range(128,0,-1):y=1+x*y/i
    rad=Fraction(3,factorial(129))
    a,b=(y-rad)*S,(y+rad)*S
    return a//1,-(-b//1)
def norm2(xs):return sum(x*x for x in xs)
def sq(a,b):
    need(a<=b,'interval order')
    return (0 if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)
def roi(a,b):
    # Outward ceiling of UNIT*sqrt(a/b).
    need(a>=0 and b>0,'ratio')
    return 1+isqrt((a*UNIT**2-1)//b) if a else 0

def stream(seed,n):
    gen=Random(seed)
    for step in range(n):
        j=gen.randrange(-60,61)
        ix=gen.sample(range(1,64),4)
        signs=[2*gen.randrange(2)-1 for _ in ix]
        v=[(-1 if j0%2==0 else 1)*gen.randrange(17) for j0 in range(64)]
        if step%257==1:v=[-x for x in last]
        last=v
        k=[j]+[0]*63
        for i,s in zip(ix,signs):k[i]=s
        yield k,v,ix,signs

# True distance calculation on all 64 final words in units of 2^-133.
def decode(w):
    e,f=divmod(w&0x7fff,128)
    need(e!=255,'nonfinite')
    z=(128+f)<<(e-1) if e else f
    return -z if w&32768 else z
BF_MAGS=[decode(m) for m in range(0x3f81)]
def cast(N,D):
    need(0<=abs(N)<=D and D>0,'proxy not a convex mean')
    a=abs(N)*BF
    j=bisect_left(BF_MAGS,-(-a//D))
    if j:
        twice=a+a
        halfway=(BF_MAGS[j]+BF_MAGS[j-1])*D
        if twice<halfway or twice==halfway and j%2:j-=1
    return j | (32768 if j and N<0 else 0)

def truth(aggregate):
    dlo=dhi=0
    lo=[0]*64;hi=[0]*64
    for t,vec in aggregate.items():
        a,b=expt(t)
        m=vec[0]
        dlo+=m*a;dhi+=m*b
        for i,x in enumerate(vec[1:]):
            if x>=0:lo[i]+=x*a;hi[i]+=x*b
            else:lo[i]+=x*b;hi[i]+=x*a
    need(0<dlo<=dhi,'normalization')
    return dlo,dhi,lo,hi
def relative(T,wire):
    # y=N/(16D), z=Z/BF. D cancels from the relative test.
    # 100*||BF*N-16*D*Z||^2 <= ||BF*N||^2.
    D0,D1,N0,N1=T
    E0=E1=T0=T1=0
    for a,b,w in zip(N0,N1,unpack('>64H',wire),strict=True):
        x=a*BF;y=b*BF
        l,h=sq(x,y);T0+=l;T1+=h
        z=16*decode(w)
        l,h=sq(x-max(D0*z,D1*z),y-min(D0*z,D1*z))
        E0+=l;E1+=h
    if not T1:return not E1,None,None
    need(T0>0 and (100*E1<=T0 or 100*E0>T1),'inconclusive')
    return 100*E1<=T0,isqrt(E0*UNIT**2//T1),roi(E1,T0)
def quotient(vec):
    d,*n=vec
    return pack('>64H',*(cast(x,16*d) for x in n))

def combine(group,L,F):
    # Initial exact weight 2^(j+60). Rotate by multiplying by 2^(4+Lh).
    # Positive scale 2^64 is common between every numerator and denominator.
    dense=defaultdict(lambda:[0]*65)
    approx=[0]*65;complete=[0]*65
    kept=0
    for (tick,h,mask),v in group.items():
        mul=1<<(4+L*h)
        target=dense[tick]
        for i,x in enumerate(v):target[i]+=x*mul
        kernel=mul*(3200000+38309*tick)
        need(kernel>0,'negative tilt')
        if (L,F) in mask:
            kept+=v[0]*mul
            for i,x in enumerate(v):approx[i]+=x*kernel
        for i,x in enumerate(v):complete[i]+=x*kernel
    need(kept>0,'empty truncated support')
    total=sum(b[0] for b in dense.values())
    T=truth(dense)
    A=quotient(approx)
    B=quotient(complete)
    # Compare the exact unrounded affine vector with its truncated counterpart.
    # Divide this displacement by the norm of the untruncated affine vector.
    dx=norm2(x*complete[0]-y*approx[0] for x,y in zip(approx[1:],complete[1:]))
    dy=norm2(complete[1:])*approx[0]**2
    dist=roi(dx,dy) if dy else None
    return dict(kept=kept,total=total,tail_mass_ppq=-(-(total-kept)*UNIT//total),
                displacement_ppq=dist,A=A,B=B,T=T,
                true_interval_sha256=sha(code(T).encode()),score_classes=len(dense))

def recompute(keys):
    bank=defaultdict(set)
    for seed,n,L,F,R in keys:bank[seed,n].add((L,F,R))
    checks={};receipts=[]
    for seed in sorted({s for s,n in bank}):
        stops=sorted(n for s,n in bank if s==seed)
        plans=set.union(*(bank[seed,n] for n in stops))
        pairs=sorted({(L,F) for L,F,R in plans})
        queries=sorted({R for L,F,R in plans})
        bins={q:defaultdict(lambda:[0]*65) for q in queries}
        # Compress only exact equal score classes on a per-query basis for replay.
        # h/j determine which precision regimes retain each row.
        masks={(j,h):frozenset((L,F) for L,F in pairs if j+L*h>=60+2*abs(L)-F)
             for j in range(-60,61) for h in range(-2,3)}
        seq=sha256()
        for n,(k,v,ix,signs) in enumerate(stream(seed,stops[-1]),1):
            seq.update(bytes(x+64 for x in k+v))
            j=k[0];h=sum(signs)//2
            m=1<<(j+60)
            mask=masks[j,h]
            V=[m]+[x*m for x in v]
            i0,i1,i2,i3=ix
            s0,s1,s2,s3=signs
            for R,bucket in bins.items():
                tick=R[0]*j+R[i0]*s0+R[i1]*s1+R[i2]*s2+R[i3]*s3
                need(abs(tick)<=64,'score bound')
                row=bucket[tick,h,mask]
                for i,x in enumerate(V):row[i]+=x
            if n in stops:
                digest=seq.hexdigest()
                if seed==2412036 and n==65536:need(digest==PIN,'v2.4 stream changed')
                receipts.append(dict(seed=seed,n=n,stream_sha256=digest))
                for L,F,R in sorted(bank[seed,n]):
                    checks[seed,n,L,F,R]=combine(bins[R],L,F)
    return checks,receipts

def expected():
    q=[(0,)+(t,)*63 for t in (0,16,-16)]
    gen=Random(2421033)
    for a,r,c in ((0,16,5),(-1,1,2),(1,1,2)):
        q.extend((a,)+tuple(gen.randrange(-r,r+1) for _ in range(63)) for _ in range(c))
    q.extend((0,)+(d,)*63 for d in (-11,11))
    need(len(set(q))==14,'query count')
    stops={2412036:[1024,4096,16384,32768,65536],2512211:[1024,4096,16384],2512212:[1024,4096,16384]}
    return {(seed,n,L,24,R) for seed in stops for n in stops[seed] for L in range(-2,3) for R in q}

def tests():
    z=bytes(128)
    truth10=truth({0:[1]+[0]*63+[10]})
    pass11=pack('>64H',*([0]*63+[cast(11,16)]))
    fail=pack('>64H',*([0]*63+[cast(11,16)+1]))
    neg=truth({0:[1]+[0]*63+[-10]})
    t=truth({0:[1]+[0]*64})
    endpoint=relative(truth10,pass11)
    checks={
      'positive_exact_tenth':endpoint==(True,10**14,10**14),
      'negative_exact_tenth':relative(neg,pack('>64H',*([0]*63+[cast(-11,16)])))==endpoint,
      'above_exact_tenth_coordinate63':not relative(truth10,fail)[0],
      'nonzero_to_zero':relative(truth10,z)==(False,UNIT,UNIT),
      'exact_zero':relative(t,z)==(True,None,None),
      'nonzero_for_zero':relative(t,pass11)==(False,None,None),
      'zero_tie':cast(1,2*BF)==0,'negative_zero_canonicalized':cast(-1,2*BF)==0,
      'minimum_subnormal':cast(-1,BF)==0x8001,
      'first_normal_carry':cast(255,2*BF)==128,
      'tie_even_positive':cast(257,512)==0x3f00,
      'tie_even_negative':cast(-259,512)==0xbf02,
      'unit_round':cast(511,512)==0x3f80,
      'exp_identity':expt(0)==(S,S),
      'exp_width':all(0<a<=b<=3*S and b-a<=2 for a,b in map(expt,range(-64,65))),
      'exp_reciprocal':all(expt(a)[0]*expt(-a)[0]<=S*S<=expt(a)[1]*expt(-a)[1] for a in range(65)),
    }
    need(all(checks.values()),'control failed '+str([k for k,v in checks.items() if not v]))
    return checks

def stats(report):
    worst=max(report,key=lambda r:r['upper_ppq'])
    return dict(proposals=len(report),accurate=sum(r['accurate'] for r in report),
                incorrect=sum(not r['accurate'] for r in report),word_matches=64*len(report),
                by_status=dict(Counter(r['status'] for r in report)),
                inaccurate_pass=sum(r['status']=='PASS' and not r['accurate'] for r in report),
                accurate_hold=sum(r['status']=='HOLD' and r['accurate'] for r in report),
                maximum_observed_upper_ppq=worst['upper_ppq'],maximum_observed_input_line=worst['line'],
                maximum_tail_mass_ppq=max(r['tail_mass_ppq'] for r in report),
                maximum_uncast_relative_change_ppq=max(r['uncast_relative_change_ppq'] for r in report),
                changed_vs_untruncated_words=sum(r['changed_words'] for r in report),
                changed_vs_untruncated_answers=sum(r['changed_words']>0 for r in report))

def review(src,out):
    need(not out.exists(),'fresh output required')
    rows,pin=source(src)
    controls=tests()
    keys={row[0] for row in rows}
    need(keys==expected(),'coverage or key mismatch')
    checks,streams=recompute(keys)
    report=[]
    for idx,(k,wire,status,h) in enumerate(rows,1):
        s,n,L,F,R=k
        calc=checks[k]
        need(calc['A']==wire,'BF16 mismatch on line '+str(idx))
        yes,a,b=relative(calc['T'],wire)
        need(a!=None and b!=None,'unexpected exact zero target')
        other,r,q=relative(calc['T'],calc['B'])
        need(calc['displacement_ppq']!=None,'unexpected zero full proxy')
        diffs=sum(i!=j for i,j in zip(unpack('>64H',wire),unpack('>64H',calc['B'])))
        report.append(dict(line=idx,line_sha256=h,seed=s,n=n,L=L,F=F,R=R,status=status,
             accurate=yes,lower_ppq=a,upper_ppq=b,
             word_sha256=sha(wire),true_interval_sha256=calc['true_interval_sha256'],
             untruncated_affine_word_sha256=sha(calc['B']),untruncated_affine_accurate=other,
             untruncated_affine_lower_ppq=r,untruncated_affine_upper_ppq=q,
             changed_words=diffs,uncast_relative_change_ppq=calc['displacement_ppq'],
             full_anchor_sum_Q64=calc['total'],retained_anchor_sum_Q64=calc['kept'],
             tail_mass_ppq=calc['tail_mass_ppq'],score_classes=calc['score_classes']))
    def partition(f):
        groups=defaultdict(list)
        for r in report:groups[str(f(r))].append(r)
        return {k:stats(v) for k,v in groups.items()}
    blob=''.join(code(r)+'\n' for r in report).encode()
    summary=dict(input_sha256=pin,verdicts_sha256=sha(blob),controls=controls,
             stream_prefixes=streams,all=stats(report),by_status=partition(lambda r:r['status']),
             by_anchor=partition(lambda r:r['L']),by_n=partition(lambda r:r['n']),
             by_seed=partition(lambda r:r['seed']),
             by_sample=partition(lambda r:'v24' if r['seed']==2412036 else 'transfer'),
             by_probe=partition(lambda r:'11/64 seam' if not r['R'][0] and len(set(r['R'][1:]))==1 and abs(r['R'][1])==11 else 'v24 profile'),
             error_units='1e-15 relative',tolerance='1/10',arithmetic='512-bit fractional intervals and Python integers')
    out.mkdir(mode=0o700)
    (out/'dense_verdicts.jsonl').write_bytes(blob)
    (out/'dense_summary.json').write_text(json.dumps(summary,sort_keys=True,indent=1)+'\n')
    print(code(summary['all']),flush=True)
    need(summary['all']['inaccurate_pass']==0,'wrong PASS')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS dense25.py PATH/requests.jsonl NEW_DIR')
    review(*map(Path,sys.argv[1:]))
