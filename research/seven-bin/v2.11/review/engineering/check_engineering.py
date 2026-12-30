#!/usr/bin/env python3
"""Independent CPU timing arithmetic and synthetic controls. Reads data only."""
import gzip
import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(name, pin):
    raw = (HERE/name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == pin, name)
    return raw


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise ValueError('negative control escaped')


def digest(rows):
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()


def timing(data, expected):
    require(data['clock']=='process_time_ns' and len(data['build'])==4 and
            len(data['timings'])==384, 'timing coverage')
    methods = ['direct','resident','ordinary','weighted']
    totals = {m:[[n]*6 for n in data['build']] for m in methods}
    for ordinal,row in enumerate(data['timings']):
        turn,offset = divmod(ordinal,96)
        stream,stage = divmod(offset,4)
        method = methods[(turn+stream+(0,1,3,2)[stage])%4]
        require([turn,stage,method]==[row['turn'],row['stage'],row['method']], 'order')
        require((row['stream'],row['digests'])==expected[stream], 'answer block mismatch')
        samples = row['answers']
        require(len(samples)==6 and row['setup']>0 and
                all(a<b for a,b in zip([0]+samples,samples)), 'nonmonotone cumulative time')
        for j,v in enumerate(samples):
            totals[method][turn][j] += row['setup']+v
    med2 = {m:[sum(sorted(col)[1:3]) for col in zip(*runs)] for m,runs in totals.items()}
    require(data['summary']=={m:dict(runs=totals[m],twice_median=med2[m]) for m in methods},
            'summary inconsistency')
    def faster(m,j):
        return sum(x[j]<y[j] for x,y in zip(totals[m],totals['direct']))
    def saving(m,j):
        return round(100*(med2['direct'][j]-med2[m][j])/med2['direct'][j],5)
    rows = [dict(queries_per_stream=12*(j+1),
                 median_seconds={m:med2[m][j]/2e9 for m in methods},
                 median_reduction_pct_vs_direct={m:saving(m,j) for m in methods[1:]},
                 faster_rotations_vs_direct={m:faster(m,j) for m in methods[1:]})
            for j in range(6)]
    return dict(python=data['version'],rotations=4,timing_rows=384,digest_comparisons=2304,
                first_sample_below_direct={m:[next((12*(j+1) for j in range(6)
                  if row[j]<totals['direct'][t][j]),None) for t,row in enumerate(totals[m])]
                  for m in methods[1:]},prefixes=rows)


def check_timing():
    calls = gzip.decompress(read('records.jsonl.gz',
        '5dfdfffb702942179e0299a9aeb1279df9e0b12361670ab09fe3c9bc311ee19b'))
    require(hashlib.sha256(calls).hexdigest()=='8a1c71cdcb354f446a80ce1ac7c01e7f80569bbb72874094a460d7e15df7eaa3',
            'answer record pin')
    expected = []
    for j,r in enumerate(map(json.loads,calls.splitlines())):
        require(r['head']==['reuse',7131800+j,128<<(j//8)] and len(r['rows'])==72,'source')
        expected.append((r['head'],[digest(r['rows'][k:k+12]) for k in range(0,72,12)]))
    require(len(expected)==24,'streams')
    local = json.loads(read('cpu.json','96a640b543f97863b49646d6a96b1e6c5ecf144d50b3b9d1bb7fb888d5c93c4c'))
    archive = json.loads(read('reuse_timing.json','a10356cc78e6c080751c1b18475661e317968adb1bb27f1b203a876a34e16fec'))
    result = dict(local=timing(local,expected),archive=timing(archive,expected))
    local['timings'][0]['digests'][0]='0'*64
    reject(lambda: timing(local,expected))
    return result


def contract(rows, pairs, declared=None):
    require(sorted(k for pair in pairs for k in pair)==list(range(len(rows))), 'incomplete partition')
    require(all(len(v)==64 and all(abs(x)<=16 for x in v) and m>0 for m,r,v in rows),
            'domain')
    raw = [sum(m*r*v[k] for m,r,v in rows) for k in range(64)]
    representative, known, charge = [0]*64, [0]*64, 0
    for i,j in pairs:
        m,r,x = rows[i]
        n,s,y = rows[j]
        delta = [u+v for u,v in zip(x,y)]
        require(sum(map(abs,delta))<=1,'illegal pair symbol')
        diff = m*r-n*s
        charge += 16*abs(diff)
        for k in range(64):
            representative[k] += diff*x[k]
            known[k] += n*s*delta[k]
    require(all(raw[k]==representative[k]+known[k] and abs(representative[k])<=charge
                for k in range(64)),'weighted contraction')
    if declared is not None:
        require(declared==charge,'wrong residual charge')
    return raw,charge


def pair_tests():
    count = 0
    for symbol in range(129):
        v = [(-1)**k * (k%15+1) for k in range(64)]
        y = [-x for x in v]
        if symbol:
            y[(symbol-1)%64] += 1 if symbol<=64 else -1
        for m,n in ((2,1022),(3,5),(7,7)):
            for r,s in ((-11,3),(0,0),(5,5),(n,m),(1,-1)):
                rows = [(m,r,v),(n,s,y)]
                forward = contract(rows,[(0,1)])
                require(forward==contract(rows[::-1],[(0,1)]),'pair reversal')
                count += 1
    a = [16]+[0]*63
    b = [-16]+[0]*63
    rows = [(3,5,a),(1,5,b),(1,5,b),(3,5,a)]
    edges = [(0,1),(2,3)]
    gold = contract(rows,edges)
    for order in itertools.permutations(range(4)):
        reverse = {k:j for j,k in enumerate(order)}
        require(contract([rows[k] for k in order],
                         [(reverse[x],reverse[y]) for x,y in edges[::-1]])==gold, 'shuffled')
    # Same residuals with unequal masses defeat differencing before weighting.
    # Opposite signed differences defeat taking abs only after summation.
    require(gold[0][0]==gold[1]==320 and
            contract(rows[:2],[(0,1)])[0][0]==160,'tight counterexamples')
    reject(lambda:contract(rows,edges[:1]))
    reject(lambda:contract(rows,[(0,1),(1,3)]))
    reject(lambda:contract(rows,[(0,3),(1,2)]))
    reject(lambda:contract(rows,edges,0))
    reject(lambda:contract(rows,edges,319))
    require(contract([(1,3,a),(3,1,b)],[(0,1)],0)==([0]*64,0),'balanced product')
    return dict(symbols=129,forward_and_reverse_cases=count,
                four_row_permutations=24,rejected=['missing pair','duplicate index',
                'illegal signed unit','zero charge','one unit undercharge'],
                exact_zero_charge='accepted',unequal_mass_single_lane=160,
                two_pair_single_lane=320,incorrect_signed_sum_charge=0)


def mask_result(generation, valid_pages, expected_heads, receipts):
    """Synthetic contract. Each completed head supplies its final touched
    pages as a bitset, or declares a full rescue. No historical data."""
    require(valid_pages>0 and len(set(expected_heads))==len(expected_heads)>0, 'domain')
    seen = set()
    touched = 0
    for head,gen,phase,bits,rescue in receipts:
        require(head in expected_heads and head not in seen, 'head membership')
        require(gen==generation and phase=='final', 'stale or provisional evidence')
        require(type(bits) is int and bits>=0 and bits & ~valid_pages==0, 'invalid page')
        require(type(rescue) is bool, 'rescue flag')
        seen.add(head)
        touched |= valid_pages if rescue else bits
    require(seen==set(expected_heads), 'missing coverage')
    return valid_pages & ~touched


def mask_tests():
    # Densely enumerate all pairs of 5-page masks and require exact set equality.
    valid = 31
    def ask(a,b):
        return mask_result(7,valid,[0,1],[(0,7,'final',a,False),(1,7,'final',b,False)])
    for a,b in itertools.product(range(32),repeat=2):
        want = sum(1<<p for p in range(5) if not (a>>p)&1 and not (b>>p)&1)
        require(ask(a,b)==want,'page union')
    first = (0,7,'final',3,False)
    def call(rows):
        return mask_result(7,valid,[0,1],rows)
    require(ask(3,6)==24 and call([first,(1,7,'final',6,True)])==0,'rescue')
    reject(lambda:call([first]))
    reject(lambda:call([first,first]))
    reject(lambda:call([first,(1,6,'final',6,False)]))
    reject(lambda:call([first,(1,7,'provisional',6,False)]))
    reject(lambda:call([first,(1,7,'final',32,False)]))
    return dict(scope='synthetic only',two_head_five_page_cases=1024,
                regular_untouched=[3,4],full_rescue_untouched=[],
                rejected=['incomplete','duplicate','stale generation','provisional','out of range'])


if __name__=='__main__':
    print(json.dumps(dict(status='PASS',timings=check_timing(),weighted_pairs=pair_tests(),
                          page_masks=mask_tests()),sort_keys=True,indent=2))
