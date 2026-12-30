"""Read-only verification. No native code or submitted script is loaded or called."""
from pathlib import Path
from hashlib import sha256
from itertools import combinations
from collections import Counter, defaultdict
from functools import lru_cache
import csv, io, json, os, struct, sys, zipfile

T = 132
A = 1 << 1074                   # 1.0 in units of the smallest positive binary64
D = A >> 53                     # spacing immediately below 1
B5 = '8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
GRID = '1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a'
RAW = '28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167'
HPP = '4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997'
AUDIT = 'c8216230a44db76ad63f015e4bff6df13ef3acc21edf5ae16962fc633d53f3e5'

def need(x, why):
    if not x:
        raise ValueError(why)

def check(b, h):
    need(sha256(b).hexdigest() == h, 'pin mismatch ' + h)
    return b

def spacing(x):
    return 1 << max(0, x.bit_length() - 53)

def up(x):
    q = spacing(x)
    return (x + q - 1) & -q

def even(n, d):
    q, r = divmod(n, d)
    return q + (2*r > d or 2*r == d and q & 1)

def rne(n, d):
    # Round positive rational n/d in subnormal lattice units.
    e = n.bit_length() - d.bit_length()
    need(e > 0, 'unexpected small quotient')
    step = 1 << max(0, e - (n < (d << e)) - 52)
    return even(n, d * step) * step

def calc_positions(pos):
    hi = 0
    for j in range(T):
        hi = up(hi + (A if j in pos else 1))
    return hi

def closed(pos):
    m = len(pos)
    j = pos[0]
    if m == 1:
        h = T - 1 - j + int(j > 0)
    else:
        k = pos[1]
        h = T - 1 - k + ((k-j-1+int(j > 0)+1)//2)
    return h

def closed_deficit(m,h):
    return 2 * ((h + (1 if m == 1 else -1)) // 2)

@lru_cache(None)
def evaluate(m,H):
    # Only the maxima have a nonzero unscaled product with the stored values.
    prev = lambda x: x - spacing(x-1)
    nxt = lambda x: x + spacing(x)
    L = max(A,m*prev(prev(A)))
    l = prev(rne(A*A,H))
    u = min(A,nxt(rne(A*A,L)))
    need(l <= u, 'ordered')
    mid = rne(l+u,2)
    need(l <= mid <= u, 'midpoint')
    y = m*mid
    need(spacing(y) <= D*2 and (A-y)%D == 0, 'binary grid')
    # Enclose the maximum's true individual weight using 0 < tail < (132-m) eta.
    N = T-m
    need(l*(m*A+N) <= A*A and u*m >= A, 'maximum enclosure')
    need(L <= m*A < m*A+N <= H, 'denominator enclosure')
    # Uniform 1/10 guarantee for signed as well as constant values on the active axis.
    need(10*((A-y)*m+2*N) <= m*A-2*N and 0 < y <= A,'scalar tolerance')
    return (A-y)//D

def enumerate_all():
    rows, totals = [], {}
    for m in (1,2):
        hist, outcomes = Counter(), Counter()
        batched = up(m*A + T-m)
        need(batched == m*A + spacing(m*A), 'batched bound')
        need(m*A < m*A + T-m, 'discarding the upper tail loses a positive bound')
        bdelta = evaluate(m, batched)
        for pos in combinations(range(T),m):
            H = calc_positions(pos)
            h = closed(pos)
            need(H == m*A + h*spacing(m*A), 'closed upper count')
            delta = evaluate(m,H)
            need(delta == closed_deficit(m,h), 'rounded deficit')
            need(bdelta == closed_deficit(m,1), 'batched deficit')
            need(batched <= H and bdelta <= delta, 'monotone improvement')
            hist[h]+=1
            outcomes[delta]+=1
        totals[str(m)] = dict(placements=sum(hist.values()), distinct_outputs=len(outcomes),
           current_deficit_min=min(outcomes),current_deficit_max=max(outcomes),
           grouped_distinct_outputs=1,grouped_deficit=bdelta,
           strict_improvements=sum(n for d,n in outcomes.items() if d>bdelta),
           tied=outcomes[bdelta],degradations=0)
        rows.extend([m,h,n,closed_deficit(m,h),bdelta] for h,n in sorted(hist.items()))
    # Delaying only minimum subnormals cannot fix every order dependence.
    t = A >> 54
    left,right = up(up(A+t)+t),up(A+up(t+t))
    need(left == A + 4*D and right == A+2*D,'scope control')
    return totals,rows

def bf(x):
    e=(x>>7)&255
    need(e<255,'non-finite BF16')
    return (-1 if x>>15 else 1)*((x&127)+(128 if e else 0))*(1<<max(0,e-1))

def read_grid(old):
    p=old/'inputs'/'LanternInputs-20261227T193738Z-21105ae574e3ef96.zip'
    with zipfile.ZipFile(io.BytesIO(check(p.read_bytes(),GRID))) as z:
        raw=check(z.read('payload/inputs.dat'), RAW)
    need(len(raw)==4+618*33920 and int.from_bytes(raw[:4],'little')==618,'shape')
    family=defaultdict(list)
    placement={}
    for i in range(618):
        x=raw[4+33920*i:4+33920*(i+1)]
        q=x[:128]
        keys=x[128:17024]
        vals=x[17024:]
        pairs=[(keys[k:k+128],vals[k:k+128]) for k in range(0,16896,128)]
        # Quotient by row order alone. Keep the signed coordinate map distinct.
        family[(q,tuple(sorted(pairs)))].append(i)
        qnz=[(k,bf(w)) for k,w in enumerate(struct.unpack('<64H',q)) if w&32767]
        scores=[sum(a*bf(struct.unpack_from('<H',k,2*c)[0]) for c,a in qnz) for k,_ in pairs]
        peak=max(scores)
        idx=tuple(j for j,x in enumerate(scores) if x==peak)
        if len(idx)==131:
            need(708<<266 < peak-min(scores) <= 712<<266,'tail class')
            continue
        need(len(idx) in (1,2),'maxima count')
        need(all((65535<<266) < peak-v <= (65536<<266) for v in scores if v!=peak),'large gap')
        words=struct.unpack('<8448H',vals)
        columns={j%64 for j,w in enumerate(words) if w&32767}
        need(len(columns)==1,'one coordinate')
        c=next(iter(columns))
        signs=words[c::64]
        need(all((w&32767)==0x3f80 for w in signs),'unit magnitude')
        need(len({signs[j] for j in idx})==1,'common winning sign')
        placement[i]=idx
    need(len(placement)==384 and len(family)==190,'domain population')
    return sorted(map(tuple,family.values())),placement

def reconcile(old,b5):
    families,placement=read_grid(old)
    expected={}
    for seq in families:
        if seq[0] in placement:
            need(all(i in placement for i in seq),'mixed family')
            expected[seq]=[evaluate(len(placement[i]),calc_positions(placement[i])) for i in seq]
        else:
            need(not any(i in placement for i in seq),'mixed family')
    # Open the summary only after constructing the predictions.
    with zipfile.ZipFile(io.BytesIO(check(b5.read_bytes(),B5))) as z:
        check(z.read('src/feature_e_build5_engine.hpp'),HPP)
        audit=json.loads(check(z.read('cpu_verify/blind_3708_exact_audit.json'),AUDIT))
    flags={}
    for row in audit['permutation_families_summary']:
        seq=tuple(row['indices'])
        need(row['count']==len(seq) and seq not in flags,'family identity')
        flags[seq]=row['all_permutations_identical_delivery']
        need(type(flags[seq])==bool,'flag type')
    need(sorted(flags)==families,'group membership')
    details=[]
    for seq in families:
        if seq in expected:
            ds=expected[seq]
            need(flags[seq]==(len(set(ds))==1),'model vs producer family flag')
            need(len(set(ds))==3,'three retained layouts')
            m=len(placement[seq[0]])
            details.append([' '.join(map(str,seq)),m,str(flags[seq]),' '.join(map(str,ds)),closed_deficit(m,1)])
        else:
            need(flags[seq],'unmodeled tail mismatch')
            details.append([' '.join(map(str,seq)),'tail',str(flags[seq]),'outside scope','outside scope'])
    need(len(expected)==112 and len(families)-len(expected)==78,'groups')
    fi=audit['focus_fixtures']['28']
    d=evaluate(2,calc_positions(placement[28]))
    predicted=struct.pack('<Q',0x3ff0000000000000-d)+bytes(63*8)
    for fb in ('0','1'):
        item=fi['modes']['FP64_fb'+fb]
        need(item['ok'] and predicted[:8]==struct.pack('<d',item['z0']),'focus coordinate')
        check(predicted,item['z_sha256'])
    return details,dict(total_families=len(families),modeled_families=len(expected),modeled_fixtures=len(placement),
        unequal_predicted_and_producer_reported=112,model_disagreements=0,
        tail_reported_identical_unmodeled=78,focus_28_FP64_on_and_off_digest=sha256(predicted).hexdigest(),
        focus_28_predicted_deficit=d,native_calls_observed=0)

def csv_bytes(header,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue().encode()

def main(old,b5,out):
    os.umask(0o077)
    totals,rows=enumerate_all()
    details,counts=reconcile(old,b5)
    result=dict(build5_zip_sha256=B5,grid_sha256=GRID,stored_input_sha256=RAW,
                source_header_sha256=HPP,aggregate_sha256=AUDIT,scope='independent integer model, no engine run',
                below_one_deficit_unit='2^-53',denominator_excess_unit='m*2^-52',
                enumeration=totals,comparison=counts,control_ordinary_addends_order_sensitive=True)
    payload={'placement.json':(json.dumps(result,indent=2,sort_keys=True)+'\n').encode(),
             'histogram.csv':csv_bytes([' maxima'.strip(),'h','positions','deficit','grouped_deficit'],rows),
             'families.csv':csv_bytes(['indices','maxima','producer_identical','predicted_deficits','grouped_deficit'],details)}
    out.mkdir(mode=0o700,exist_ok=False)
    for k,v in payload.items():
        with (out/k).open('xb') as f:f.write(v)
        need((out/k).read_bytes()==v,'re-read')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('python3 -IBS placement.py OLD B5 NEW_OUT')
    main(*map(Path,sys.argv[1:]))
