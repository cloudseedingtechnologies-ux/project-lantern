"""Check the archived 407 weight tables and compare the resulting physical key set.
Use the saved reference intervals and the *archived* model of hidden tier1b values.
This is a conditional recheck, never a source of native evidence for another column.
"""
import csv,json,hashlib,struct
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def verdict(x):return 'PASS' if x else 'FAIL'
def inclusion(a,b,l,h):
    if l>h:return 'FAIL'
    if l<=a<=b<=h:return 'PASS'
    if a<b and (h<=a or l>=b):return 'FAIL'
    if h<a or b<l:return 'FAIL'
    return 'HOLD'
def group_names(r):
    q=r['parameters']
    if q['family']=='max':
        order=['max']*q['m']+['near']*q['b']+['far']*(132-q['m']-q['b'])
    else:order=['tail']+['other']*131
    check(sorted(r['order'])==list(range(132)),'permutation')
    return [order[i] for i in r['order']]
def evaluate(r,groups,report,route,helpers):
    count=Counter(groups)
    check(sum(count.values())==132 and set(count)==set(report['groups']),'class names')
    mass=F(0);L=F(0);U=F(0);inversions=0;miss=0;badball=0;endpoints={};representable=True
    for name,n in count.items():
        g=report['groups'][name];check(g['count']==n,'class multiplicity')
        c,l,h,d=[F(g[k]) for k in ('mid','lower','upper','radius')]
        target=r['weights'][name];a,b=map(F,target[:2])
        check(F(0)<=a<=b<=1 and ((a==b)==(target[2]=='point')),'reference endpoints')
        check(0<=c<=1 and d>=0,'center or radius')
        if route=='fast':
            check((l,h)==(c-d,c+d),'radius endpoints')
        else:
            check(all((v*(1<<112)).denominator==1 and 0<=v*(1<<112)<1<<128 for v in (l,h,c,d)),'archived endpoint quantization')
            q=F(report['reconstruction']['by_group'][name]['gap'])
            if 0<q<65536 and -((-q*(1<<112))//1)>=1<<128:representable=False
        endpoints[name]=(c,d)
        direct=inclusion(a,b,l,h);rad=inclusion(a,b,c-d,c+d)
        check(direct==g['true_weight'] and rad==g['center_radius'] and 'HOLD' not in (direct,rad),'coordinate weight decision')
        miss+=n*(direct=='FAIL');badball+=n*(rad=='FAIL');inversions+=n*(l>h)
        mass+=n*c
        if l<=h:L+=n*max(0,l);U+=n*min(1,h)
    if route=='fast':
        centers,radii=helpers['fast']
        check(all((centers[i],radii[i])==endpoints[tag] for i,tag in enumerate(groups)),'raw public helper')
        upper=mass
    else:
        # The exposed basis can check rounded centers. It cannot identify every
        # internal endpoint or which order was taken on equal returned words.
        check(all(float(endpoints[tag][0])==helpers['basis'][i] for i,tag in enumerate(groups)),'basis mismatch')
        alt=report['read_before_call']['groups']
        upper=sum(n*F(alt[name]['mid']) for name,n in count.items())
        check(mass<=upper and [mass,upper]==list(map(F,report['midpoint_mass_envelope'])),'order mass bracket')
    feasible='NA' if not representable or inversions else verdict(L<=1<=U)
    check(feasible==report['feasible_normalization'] and mass==F(report['center_sum']),'simplex')
    order_mass='PASS' if mass==upper==1 else 'HOLD' if mass<=1<=upper else 'FAIL'
    return dict(w_repr=verdict(representable),w_order=verdict(inversions==0),w_contains=verdict(miss==0),
      w_radius_contains=verdict(badball==0),w_sum_exact=verdict(mass==1),w_normalization_feasible=feasible,
      w_sum_all_orders=order_mass,invalid_weights=str(miss),reversed_weights=str(inversions))
def main():
    root=Path('verified/rc1')
    get=lambda p:(root/p).read_bytes()
    refs=get('frozen/reference.jsonl');check(sha(refs)=='6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976','reference pin')
    w=get('results/weights.jsonl').splitlines(keepends=True);rr=refs.splitlines(keepends=True)
    idx=[json.loads(b) for b in get('results/index.jsonl').splitlines()]
    with (root/'results/rows.csv').open() as f:rows=list(csv.DictReader(f))
    check(len(w)==len(idx)==len(rr)==618 and len(rows)==3708,'counts')
    keys=[];seen=Counter();mix=Counter();center=Counter();sources=Counter();order=Counter()
    with (root/'evidence/raw.txt').open('rb') as f:
        for i,(wb,rb) in enumerate(zip(w,rr,strict=True)):
            check(sha(wb)==idx[i]['weights_sha256'] and sha(rb)==idx[i]['reference_sha256'],'weight and reference binding')
            obs=json.loads(wb);spec=json.loads(rb);classes=group_names(spec)
            check(obs['index']==i and classes==obs['physical_weight_class'],'physical tags')
            allraw=[next(f) for _ in range(19)]
            check(sha(b''.join(allraw))==idx[i]['raw']['raw_sha256'],'basis and center records')
            bits=[b.decode('ascii').split() for b in allraw[-4:]]
            centers=[list(map(F,struct.unpack('<132d',bytes.fromhex(x)))) for x in bits[0][3:5]]
            basis=sum((struct.unpack('<64d',bytes.fromhex(t[4])) for t in bits[1:]),())
            helpers=dict(fast=centers,basis=basis[:132])
            cache={}
            for row in rows[i*6:i*6+6]:
                check(int(row['index'])==i and row['stored_sha256']==spec['stored_sha256'],'row identity')
                if row['refusal']=='1':continue
                rt=row['route']
                if rt not in cache:cache[rt]=evaluate(spec,classes,obs[rt],rt,helpers)
                flags=cache[rt]
                for v,y in flags.items():check(row[v]==y,(i,rt,v,row[v],y))
                seen[rt]+=1
                mix['reversed' if flags['w_order']=='FAIL' else 'outside' if flags['w_contains']=='FAIL' else 'contained']+=1
                full=all(flags[x]=='PASS' for x in ['w_repr','w_order','w_contains','w_radius_contains','w_normalization_feasible'])
                if full:
                    check(all(row[x]=='PASS' for x in ('bounded_return','record_binding','accuracy','proxy','format','output_diagnostic','fixture_evidence')),'remaining archived conjuncts')
                    keys.append([i,spec['stored_sha256'],row['mode'],row['fallback']=='1'])
                    center[flags['w_sum_exact']]+=1;order[flags['w_sum_all_orders']]+=1;sources[row['proof_source']]+=1
                else:check(row['fixture_evidence']=='FAIL','false pass')
        check(f.read()==b'','extra rows')
    claimed=Path('reconciled/full-pass-keys.jsonl').read_bytes()
    regenerated=''.join(json.dumps(k,separators=(',',':'))+'\n' for k in keys).encode()
    check(regenerated==claimed and len(keys)==324,'independent rederived full-pass identities')
    return dict(scope='Consistency of archived 407 tables with pinned mathematical weight intervals, logged public helpers and rounded basis centers. Internal tier1b endpoints remain rc1 reconstruction. No native proof or exact execution order inferred.',
                calls=sum(seen.values()),weight_positions=sum(seen.values())*132,physical_cases=618,routes=seen,
                partition=mix,matched_full_key_sha256=sha(regenerated),full_key_count=len(keys),sources_for_passing_calls=sources,
                interval_normalization_feasible_on_passes=324,reported_center_equals_one_on_primary_model=dict(center),
                archived_order_envelope_equals_one=dict(order),
                interpretation='Center sum is a separate diagnostic. The primary model has 324 nonunit sums. The archived envelope excludes one for 180 and leaves 144 unresolved. Neither an exact center sum nor a separate experimental rule has been added to the frozen gates.')
if __name__=='__main__':print(json.dumps(main(),indent=2))
