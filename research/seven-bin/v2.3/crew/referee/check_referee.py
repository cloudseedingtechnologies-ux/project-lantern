"""Read only the pinned Desktop ZIP. No supplied code is imported. CPython 3.12+."""
import sys,hashlib,io,zipfile,json,struct
from pathlib import Path
from collections import Counter
from functools import lru_cache
from fractions import Fraction as F
from math import isqrt

PIN='6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34'
MISSES='4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b'
TOP='Lantern-Desktop-Exact-Referee.1/'
MODES=('FP64','FP32','BF16')
U=1<<1074      # a unit of real value is represented by U in the binary64 emulator
S=1<<266       # integer exact score scale
B=1<<133       # integer BF16 scale
W=1<<4096      # exponential enclosure grid
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def sub(z,end,pin):
    [key]=[k for k in z.namelist() if k.endswith('/'+end)]
    b=z.read(key);check(sha(b)==pin,'input '+end)
    return zipfile.ZipFile(io.BytesIO(b))
def sources(filename):
    b=Path(filename).read_bytes()
    check(len(b)==8989930 and sha(b)==PIN,'outer identity')
    z=zipfile.ZipFile(io.BytesIO(b))
    check(z.testzip() is None and len(z.filelist)==len(set(z.namelist()))==108,'crc and names')
    f=lambda path:z.read(TOP+path)
    manifest={line[66:]:line[:64] for line in f('SHA256SUMS').decode().splitlines()}
    check(len(manifest)==107 and all(sha(f(k))==v for k,v in manifest.items()),'manifest')
    a=sub(z,'Lantern-Desktop-rc2-Evidence.1.zip','53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917')
    b=sub(a,'Lantern-rc2-resume.1.zip','1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616')
    c=sub(b,'Lantern-Evidence-Auditor-v1.3.0-rc1.zip','bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279')
    d=sub(z,'Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28.zip','66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90')
    check(sha(d.read('gpu_v72_3/lantern_v72_3_gpu.cu'))=='d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7','Cobalt source')
    raw=c.read('Lantern-Evidence-Auditor-v1.3.0-rc1/evidence/raw.txt')
    check(sha(raw)=='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66','transcript')
    return f,raw

# Positive, non-range-reduced Taylor recurrence for exp(g), then reciprocate.
# After term m where m+1 >= 2g the residual sum is at most term m.
@lru_cache(None)
def expminus(t):
    check(t>=0,'gap')
    if not t:return W,W
    if t>=4096*S:return 0,1 # exp(1)>2
    n,m=(F(t,S)).as_integer_ratio()
    a=b=x=y=W
    for j in range(1,1536+(4*n+m-1)//m):
        a=a*n//(j*m);b=-((-b*n)//(j*m))
        x+=a;y+=b
    check((j+1)*m>=2*n,'geometry')
    y+=b
    return W**2//y,-((-W**2)//x)

# Software nearest-even binary64 on integers in multiples of 2^-1074.
def rn(a,d=1):
    if a<0:return -rn(-a,d)
    if not a:return 0
    check(d>0,'denominator')
    e=a.bit_length()-d.bit_length()
    if e>=0 and (d<<e)>a:e-=1
    step=1<<max(0,e-52)
    n,r=divmod(a,d*step)
    out=(n+int(2*r>d*step or (2*r==d*step and n%2==1)))*step
    check(out.bit_length()<=2098,'overflow')
    return out
def root(a):
    n=a*U;t=isqrt(n)
    step=1<<max(0,t.bit_length()-53)
    i=t//step
    mid=((2*i+1)*step)**2
    return (i+int(4*n>mid or (4*n==mid and i%2==1)))*step
def norm(v):
    b=0
    for x in v:
        if x:b=rn(b+rn(x*x,U))
    return root(b)
def from_float(x):
    n,d=x.as_integer_ratio()
    return n*(U//d)
def tohex(x):
    # For comparison against the frozen text only.
    a=float(F(x,U));check(from_float(a)==x,'emulated binary64 geometry')
    return a.hex()
@lru_cache(None)
def bf(w):
    s=-1 if w>=32768 else 1
    exp,mant=divmod(w%32768,128)
    check(exp<255,'finite')
    return s*(mant if not exp else ((128+mant)<<(exp-1)))
def vector(z,mode):
    check(mode in MODES and len(z)==512,'return format/length')
    out=[]
    for v, in struct.iter_unpack('<d',z):
        if mode!='FP64':
            raw=struct.pack('<f',v)
            check(struct.unpack('<f',raw)[0]==v and (mode=='FP32' or not any(raw[:2])),'format')
        out.append(from_float(v))
    return out

def derive(src):
    check(len(src)==33920,'132 rows')
    rows=struct.iter_unpack('<64H',src)
    q=[bf(w) for w in next(rows)]
    act=[j for j in range(64) if q[j]]
    true=[];host=[]
    for _ in range(132):
        h=t=0
        k=next(rows)
        for j in act:
            if k[j]:
                p=q[j]*bf(k[j]);t+=p
                h=rn(h+rn(p*(U//S)))
        true.append(t);host.append(h)
    values=[[bf(w) for w in row] for row in rows]
    check(len(values)==132,'values')
    # Group exact scores and form exact sums in raw BF16 units.
    g={}
    for x,v in zip(true,values):
        agg=g.setdefault(x,[0]*65);agg[-1]+=1
        for j,u in enumerate(v):
            if u:agg[j]+=u
    # Interval on each component of y in units 2^-1074. All denominators positive.
    hi=max(g)
    loN=[0]*64;hiN=[0]*64
    loD=hiD=0
    for x,agg in g.items():
        l,r=expminus(hi-x)
        loD+=l*agg[-1];hiD+=r*agg[-1]
        for j,a in enumerate(agg[:-1]):
            if a:loN[j]+=min(l*a,r*a);hiN[j]+=max(l*a,r*a)
    check(hiD>=loD>0,'denominator')
    # If each conditional mean equals the same vector, y is exactly that vector.
    anchor=g[hi];den=anchor[-1]
    if all(all(w*den==a*t[-1] for a,w in zip(anchor[:-1],t)) for t in g.values()):
        box=[(v*(U//B),v*(U//B),den) for v in anchor[:-1]]
    else:
        box=[]
        for a,b in zip(loN,hiN):
            if not(a or b):box.append((0,0,1));continue
            common=loD*hiD
            box.append((min(a*loD,a*hiD)*(U//B),max(b*loD,b*hiD)*(U//B),common))
    # Independent host emulation, no libm floating computations.
    hh=max(host);weights=[];norm0=0
    for score in host:
        gap=rn(hh-score);j,m=divmod(gap*S,U)
        check(not m,'aligned gap')
        a,b=expminus(j)
        x=rn(a*U,W)
        check(x==rn(b*U,W),'unresolved host exponential')
        weights.append(x);norm0=rn(norm0+x)
    y=[0]*64
    for x,v in zip(weights,values):
        p=rn(x*U,norm0)
        for j,w in enumerate(v):
            if w:y[j]=rn(y[j]+rn(p*w,B))
    return box,y

def grade(box,z):
    # Exact equivalence ||99*y-100*z||² <= 100*||z||²; avoid divisions per term.
    lhs=rh=0
    largest=max(d for _,_,d in box)
    for (a,b,d),x in zip(box,z):
        if not(a or b or x):continue
        check(largest%d==0 and a<=b,'box')
        s=(99*a-100*x*d)*(largest//d);t=(99*b-100*x*d)*(largest//d)
        lhs+=max(0,s,-t)**2
        rh+=max(abs(s),abs(t))**2
    lim=100*sum(v*v for v in z)*largest**2
    return 'PASS' if rh<=lim else 'FAIL' if lhs>lim else 'HOLD'
limit=rn(U,10)
def serial(y,z):
    dn=norm(y)
    err=norm([rn(a-b) for a,b in zip(z,y)])
    ratio=rn(err*U,dn) if dn else err
    return dict(host='PASS' if ratio<=rn(limit+rn(U,10**12)) else 'FAIL',
                no_slack='PASS' if ratio<=limit else 'FAIL',relative_or_absolute=tohex(ratio),serial_error=tohex(err))

def inspect(path):
    read,raw=sources(path)
    lines=raw.splitlines(keepends=True)
    check(len(lines)==618*19,'population')
    def ledger(a):return list(map(json.loads,read('expected/'+a+'.jsonl').splitlines()))
    frozen=ledger('serial/serial');hist=ledger('history/history');other=ledger('comparison/rows')
    check(len(frozen)==len(hist)==len(other)==3708,'population')
    votes=Counter();split=Counter();classes=Counter();modes=Counter();missed=[];keys=set();distinct=set()
    slack=0;mn_index=set();calls=[];rawpins=[];all_accurate=0
    for i in range(618):
        frame=lines[19*i:19*i+19]
        tag,index,q,words=frame[0].split()
        src=bytes.fromhex(words.decode())
        check(tag==b'I' and int(index)==i and b''.join(b'\0\0'+src[k:k+2] for k in range(0,128,2))==bytes.fromhex(q.decode()),'query bytes')
        box,y=derive(src)
        ref=[[j,tohex(x)] for j,x in enumerate(y) if x]
        nr=tohex(norm(y))
        for j,line in enumerate(frame[9:15]):
            fields=line.split();idx,m,fb,ok,st=map(int,fields[1:6])
            check(fields[0]==b'R' and (idx,m,fb)==(i,j//2,1-j%2) and ok in (0,1) and (st==3)==(ok==0),'request order')
            mode=MODES[m];rawpin=sha(line);key=(i,mode,fb)
            check(key not in keys,'duplicate');keys.add(key);rawpins.append(bytes.fromhex(rawpin))
            serial_vote=dict(index=i,format=mode,fallback=fb,raw_sha256=rawpin,host_norm=nr,host_reference=ref)
            if ok:
                data=bytes.fromhex(fields[-1].decode())
                z=vector(data,mode)
                exact=grade(box,z)
                check(exact!='HOLD','true box ambiguous')
                serial_vote.update(serial(y,z))
                slack+=int(serial_vote['host']!=serial_vote['no_slack'])
                alt='PASS' if 100*sum((v-w)**2 for v,w in zip(z,y))<=sum(w*w for w in y) else 'FAIL'
                out_sha=sha(data)
                if exact=='FAIL' and serial_vote['host']=='PASS':
                    check(not any(z) and norm(y)==0,'mismatch classification')
                    check(any(a>0 or b<0 for a,b,d in box),'prove nonzero')
                    check(all(max(abs(a),abs(b))<(d<<(1074-540)) for a,b,d in box),'small target')
                    cause='nonzero_reference_zero_square' if any(y) else 'zero_reference'
                    split[cause]+=1;modes[mode+'-'+str(fb)]+=1
                    missed.append(bytes.fromhex(rawpin));mn_index.add(i);distinct.add((sha(src),mode,fb))
                    calls.append((i,mode,fb,rawpin,sha(src),cause))
            else:
                check(fields[-1]==b'-','unexpected return')
                exact='REFUSAL';serial_vote['host']='NO DELIVERY';alt='NO DELIVERY';out_sha=None
            votes[exact+' / '+serial_vote['host']]+=1
            classes[exact+' / '+alt]+=1
            serial_vote['exact']=exact
            k=6*i+j
            check(serial_vote==frozen[k],('all serial fields',k,serial_vote,frozen[k]))
            expected=dict(index=i,format=mode,fallback=fb,raw_sha256=rawpin,stored_sha256=sha(src),widened_sha256=out_sha,status=exact)
            check(all(hist[k][a]==v for a,v in expected.items()),('history',k))
            check((other[k]['raw_sha256'],other[k]['initial'],other[k]['integer_reduction'],other[k]['linear']['status'])==(rawpin,serial_vote['host'],alt,exact),('comparison',k))
    ordered=sha(b''.join(missed))
    check(ordered==MISSES,'ordered miss pins')
    controls={};tally=Counter()
    for rule in json.loads(read('expected/synthetic/cases.json')):
        tag=rule['name'];pre='expected/synthetic/fixtures/'+tag
        rkv=read(pre+'.rkv');z64=read(pre+'.z64le')
        check(struct.unpack('<4s7I',rkv[:32])==(b'RKV1',132,1,1,64,0,4,1),'header')
        check(sha(rkv)==rule['rkv1_sha256'] and sha(z64)==rule['proposed_output_sha256'],'synthetic pins')
        box,y=derive(rkv[32:])
        for mode in MODES:
            z=vector(z64,mode)
            status=grade(box,z)
            check(status!='HOLD' and status==rule['decisions'][mode]['status'],('control',tag,mode))
            tally[status]+=1
        if tag.startswith('order-'):
            a,b,d=box[0]
            check(a==b and 33*a==256*U*d,'permutation invariant')
        controls[tag]=dict(exact=status,modeled=serial(y,z)['host'])
    return dict(source=PIN,python_required='CPython 3.12 or later',inputs=618,identities=len(keys),
        all_ordered_raw_pin_digest=sha(b''.join(rawpins)),missed_ordered_pin_digest=ordered,missed_indices=len(mn_index),
        missed_distinct_stored_settings=len(distinct),missed_mode_counts=modes,missed_classification=split,
        all_misses_zero_delivery_nonzero_target=True,all_misses_all_target_words_below_2neg540=True,
        exact_vs_serial=votes,exact_vs_exact_reduction_of_rounded_reference=classes,removing_slack_changed=slack,
        full_serial_records_verified=len(keys),history_identity_verdict_verified=len(keys),comparison_votes_verified=len(keys),
        synthetic_votes=tally,synthetic_controls=controls,native_observations=0),calls

if __name__=='__main__':
    result,missed=inspect(sys.argv[1])
    if len(sys.argv)>2:
        import csv
        with open(sys.argv[2],'x',newline='') as out:
            c=csv.writer(out,lineterminator='\n')
            c.writerow(['fixture','format','fallback','raw_sha256','stored_sha256','modeled_cause'])
            c.writerows(missed)
    print(json.dumps(result,sort_keys=True,indent=2))
