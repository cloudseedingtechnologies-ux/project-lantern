"""Independent, key-addressed reconciliation of the frozen 407 observations only.
Reads existing reports. Creates a new directory, refuses to replace any output.
"""
import csv, hashlib, io, json, os, struct, sys
from collections import Counter, defaultdict
from pathlib import Path
from fractions import Fraction as F
R=Path('verified/rc1/results')
A=Path('verified/review/payload/observed/calls.csv')
def check(test,why):
    if not test: raise ValueError(str(why))
def sha(b):return hashlib.sha256(b).hexdigest()
def lines(a):return ''.join(json.dumps(x,separators=(',',':'))+'\n' for x in a).encode('ascii')
def records(p):
    with Path(p).open(newline='') as f:
        c=csv.DictReader(f)
        check(len(c.fieldnames)==len(set(c.fieldnames)),'duplicate CSV heading')
        return list(c)
def load(p):return json.loads(Path(p).read_bytes())
def readl(p):return [json.loads(x) for x in Path(p).read_bytes().splitlines()]
def write(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    check(p.read_bytes()==b,p)
    return sha(b)
def csvout(p,fields,rows):
    f=io.StringIO();c=csv.writer(f,lineterminator='\n');c.writerow(fields);c.writerows(rows)
    return write(p,f.getvalue().encode('utf8'))
def csvkey(r):
    check(r['fallback'] in ('0','1'),'nonbinary')
    return int(r['index']),r['stored_sha256'],r.get('mode',r['format'] if 'format' in r else None),r['fallback']=='1'
def jsonkey(r):
    check(type(r['fallback']) is bool and type(r['index']) is int,'identity types')
    return r['index'],r['stored'],r['format'],r['fallback']
def indexed(rows,k=csvkey,n=3708):
    idx={}
    for r in rows:
        v=k(r)
        check(v not in idx,('duplicate',v))
        idx[v]=r
    check(len(idx)==n,('count',len(idx)))
    return idx
def ident(k):return f"{k[0]}/{k[2]}/"+('on' if k[3] else 'off')
def matrix(pairs):
    e=Counter(pairs)
    return {a+'->'+b:e[(a,b)] for a in 'AWR' for b in 'AWR'}
def fmt(k):return [k[0],k[1],k[2],int(k[3])]
def main(dest):
    os.umask(0o077)
    req=indexed(records('pinned-intake/REQUESTS.csv'))
    frames=indexed(readl('pinned-intake/FRAME-IDENTITIES.jsonl'),lambda r:r['index'],618)
    expected=[(i,frames[i]['stored_sha256'],m,b) for i in range(618) for m in ('FP64','FP32','BF16') for b in [True,False]]
    check(list(req)==expected,'request schedule order')
    archive=indexed(records(R/'rows.csv'));astra=indexed(records(A))
    schedule=indexed(readl('fresh-rc2/replay/results/schedule.jsonl'),jsonkey)
    compare=indexed(readl('original-scores/results.jsonl'),jsonkey)
    watch=load('reports/rc2-watch.json')['watch']
    rawledger=indexed(readl(R/'index.jsonl'),lambda l:l['index'],618)
    pairs=indexed(records(R/'fallback-pairs.csv'),lambda z:(int(z['index']),z['mode']),1854)
    on_other=set(req)
    for version,d in [('rc1',archive),('Astra observed',astra),('rc2 schedule',schedule),('frozen compare',compare)]:
        check(set(d)==on_other,('missing or extra identities',version))
    agreed=sorted(set(next(iter(archive.values()))) & set(next(iter(astra.values()))))
    byid={};collisions=defaultdict(list);baseline={};ratios=[];shared_values=0
    focus={28,29,30,31,64,65,77,90,88,89}
    false=set();neg=set();badw=set();passes=set();rawkeys=set();unique_input=set()
    observations=[]
    for j,k in enumerate(req):
        i,s,m,b=k
        x=archive[k];a=astra[k];z=compare[k]['archived407'];h=schedule[k]
        check(jsonkey(z)==k and z['id']==ident(k)==h['id'],('frozen key',k))
        check(x['key'] not in rawkeys and x['key']==rawledger[i]['records'][j%6]['key'],('archive request binding',k))
        check(x['raw_sha256']==z['raw']==rawledger[i]['raw']['row_sha256'][j%6],('archived raw',k))
        rawkeys.add(x['key']);byid[ident(k)]=k;unique_input.add(s);collisions[k[1:]].append(k)
        check(h['query']==req[k]['query_sha256']==frames[i]['query_sha256'] and req[k]['reference_wire_sha256']==frames[i]['wire_sha256'] and h['reference']==x['reference_sha256'],('source identity',k))
        for v in agreed:check(x[v]==a[v],('review field',v,k))
        for left,right in [('fixture_evidence','full'),('accuracy','accuracy'),('proxy','proxy'),('attainable','feasible'),('w_contains','w_contains'),('w_sum_exact','w_center_unit'),('w_normalization_feasible','w_feasible'),('w_proof','proof'),('output_diagnostic','output_charge'),('format','format_ok'),('route','route')]:
            check(x[left]==z[right],(k,left,right))
        check(z['feasible']==h['feasible'],('format feasibility',k))
        outcome={'PASS':'A','FAIL':'W','NA':'R'}[x['accuracy']]
        check(outcome==z['outcome'] and (x['refusal']=='1')==(outcome=='R')==(x['delivered']=='0'),('outcome',k))
        baseline[k]=outcome
        # Astra's witness is a separate constructive format-feasibility example.
        # It is present for some refusals and is never a candidate vector or charge.
        if a['attainable']=='PASS':
            w,rad=[F(struct.unpack('<d',bytes.fromhex(a[v]))[0]) for v in ('witness_f64le','radius_f64le')]
            lo,hi=F(x['target_lo']),F(x['target_hi'])
            check(lo<=hi and max(abs(w-lo),abs(w-hi))<=rad and 11*rad<=abs(w),'witness endpoint enclosure')
            check(all(10*abs(w-v)<=abs(v) for v in (lo,hi)),'witness exact tenth')
            if m!='FP64':
                fw=struct.pack('<f',float(w))
                check(F(struct.unpack('<f',fw)[0])==w and (m!='BF16' or fw[:2]==bytes(2)),'witness grid')
            shared_values+=1
        else:check(a['witness_f64le']==a['radius_f64le']=='','infeasible placement')
        if x['accuracy']=='PASS' and x['proxy']=='FAIL':
            false.add(k)
            target=F(x['target_lo'])
            check(target==F(x['target_hi']) and F(x['z_other_norm2'])==F(x['proxy_other_norm2'])==0,'fixture geometry')
            err=abs(F(x['z_axis'])-target)
            errp=abs(F(x['proxy_axis'])-target)
            rad=F(x['E_pre'])
            check(10*err<=abs(target) and errp>rad>0,('exact conflict',k))
            ratios.append([ident(k),str(target),x['z_axis'],x['proxy_axis'],x['E_pre'],str(err),str(errp/rad),int(errp//rad)])
        if a['negative_zero_refusal']=='1':neg.add(k);check(outcome=='R','diagnostic credited')
        if x['accuracy']==x['proxy']=='PASS' and x['w_contains']=='FAIL':badw.add(k)
        full=(x['fixture_evidence']=='PASS')
        check(full==(x['accuracy']==x['proxy']==x['bounded_return']==x['w_proof']==x['w_contains']=='PASS'),('evidence gates',k))
        if full:passes.add(k)
        observations.append(fmt(k)+[x['fixture'],x['key'],x['raw_sha256'],h['query'],frames[i]['wire_sha256'],x['route'],outcome,x['accuracy'],x['proxy'],x['attainable'],x['w_order'],x['w_contains'],x['w_normalization_feasible'],x['w_sum_exact'],x['w_proof'],x['reversed_weights'],x['format'],x['output_diagnostic'],z['rounding'],x['fixture_evidence'],a['negative_zero_refusal']])
    check(len(byid)==len(req)==len(rawkeys)==3708 and len(unique_input)==570 and len(collisions)==3420,'coverage')
    negatives={r['key'] for r in records(R/'refusal-diagnostics.csv') if r['inferred_negative_zero']==r['arithmetic_underbound']=='1' and r['delivered']=='0'}
    contradictory={r['key'] for r in records(R/'accurate-false-bound.csv')}
    check({archive[k]['key'] for k in neg}==negatives and {archive[k]['key'] for k in false}==contradictory,'diagnostic IDs')
    check(len(false)==len(neg)==36 and not neg&false and len(badw)==1224,'distinct problems')
    check({byid[x] for x in watch['falseBounds']}==false and {byid[x] for x in watch['inferred_diagnostic']}==neg,'original oversight lists')
    for k,group in collisions.items():
        check(len({tuple(archive[j][f] for f in ('accuracy','proxy','fixture_evidence','w_proof','attainable','route')) for j in group})==1,('inconsistent repeat',k))
    seq=[k for k in req if k in passes]; noindex=sorted({k[1:] for k in passes})
    guarded=[byid[x] for x in watch['guard_ids']]
    physical={k for k in req if (k[0]%103==78) or (k[3] and k[0]%103<64 and (k[0]%103)%16 in (8,9,10,11))}
    direct={k for k,r in compare.items() if r['archived407']['full']=='PASS'}
    counts=Counter(len(collisions[k]) for k in noindex)
    check(seq==guarded and passes==direct==physical and noindex==sorted({k[1:] for k in guarded}),'key disagreement')
    check(len(seq)==324 and len(noindex)==watch['guard_unique']==252 and counts=={1:180,2:72},'full pass coverage')
    check(sha(lines(seq))==watch['guardHash']=='af0e4a88eb9f2193c2eaf581860f7472f8516b1b721ae054bb80f96e3059411a','archived identity digest')
    paired=[];changes=[];tables={}
    for k,v in req.items():
        if not k[3]:continue
        o=(*k[:3],False);row=pairs[k[0],k[2]]
        x=archive[k];y=archive[o]
        for s,r in [('on',x),('off',y)]:
            check((row[s+'_key'],row[s],row[s+'_proxy'])==(r['key'],r['accuracy'],r['proxy']),'archived switch pair')
        a,b=baseline[k],baseline[o]
        paired.append((k,a,b))
        flags=[a!='R' and b=='R',a=='A' and b!='A',a=='W' and b=='R',a!='W' and b=='W',a!='A' and b=='A',a==b=='W',a==b=='R']
        check([int(row[c]) for c in ('new_refusal','lost_accurate','wrong_withheld','new_wrong','newly_accurate','still_wrong','both_refuse')]==list(map(int,flags)),'pair flag')
        changes.append([*k[:3],a,b,x['fixture_evidence'],y['fixture_evidence'],x['key'],y['key'],int(k in false),int(k in neg)])
    for mode in ['all','FP64','FP32','BF16']:
        tuples=[(a,b) for k,a,b in paired if mode=='all' or k[2]==mode]
        tables[mode]=dict(ON_to_OFF=matrix(tuples),OFF_to_ON=matrix([(b,a) for a,b in tuples]))
    check(len(changes)==1854 and sum(k in passes and (*k[:3],False) not in passes for k,a,b in paired)==288,'switch effect')
    keys=['index','stored_sha256','format','fallback']
    header=keys+'fixture rc1_request rc1_raw query_sha256 wire_sha256 route outcome accuracy proxy feasible w_order w_contains w_norm_feasible w_sum_exact w_proof reversed_weight_count output_format output_charge rc2_rounding_status rc1_full_pass_status signed_zero_refusal'.split()
    info=dict(scope='Archived 407 finite grid. A is accurate, W wrong and R refused. All status labels and full passes refer to rc1. New provenance and rounding are separate.',
      counts=dict(fixtures=618,tensors=len(unique_input),indexed_requests=len(req),settings=len(collisions),full_passes=len(seq),full_settings=len(noindex),settings_by_multiplicity=dict(counts),full_on=sum(k[3] for k in seq),full_off=sum(not k[3] for k in seq),full_by_family=dict(Counter(archive[k]['family'] for k in seq)),unique_full_by_family=dict(Counter(archive[collisions[k][0]]['family'] for k in noindex)),outcomes=dict(Counter(baseline.values())),outcomes_unique=dict(Counter(baseline[g[0]] for g in collisions.values())),accurate_false_proxy=len(false),negative_zero_refusal=len(neg),intersection=len(neg&false),accurate_proxy_bad_weights=len(badw)),
      coverage=dict(compare='actual full keys from rc1 rows, archived keys re-read by frozen receiver, precommitted guard keys and independent fixture slots',missing=sorted(passes-set(guarded)),extra=sorted(set(guarded)-passes),duplicate_indexed_keys=0,repeated_status_disagreements=0,
        comparison_unique_settings='exact set equality on stored SHA-256, format and boolean fallback',indexed_key_sha256=sha(lines(seq)),setting_key_sha256=sha(lines(noindex)),indexed_order='request order',setting_order='lexicographic [stored, format, fallback] with false before true',encoding='Compact JSON arrays ending with LF, boolean switches. Unique settings omit index.'),
      astra=dict(input_sha256=sha(A.read_bytes()),matched=3708,shared_fields=agreed,constructive_format_witnesses=shared_values,negative_zero_ids_matched=len(neg),scope='Astra calls.csv supplies request keys and individual checks, without a separate full-pass label. The full-pass set is from verified rc1 evidence.'),
      digest_rc1_rows=sha((R/'rows.csv').read_bytes()),receipt_rc2_rounding='HOLD on the 2700 archived deliveries. The old fixture evidence label does not answer this new question.',
      switches=tables,paired_calls=len(changes),full_to_no_delivery=288,accurate_false_proxy_to_refusal=36,full_both=18,newly_full_when_off=0,
      methods='Merge on all four fields, including index despite repeated stored words. Independently compare rc1 opaque keys to its raw ledger and archived raw transcript row commitments. Exact fractions for the 36 false bounds.')
    dest.mkdir(mode=0o700)
    write(dest/'full-pass-keys.jsonl',lines(seq));write(dest/'full-pass-settings.jsonl',lines(noindex))
    csvout(dest/'all-requests.csv',header,observations)
    csvout(dest/'priority-rows.csv',header,[r for r in observations if r[0]%103 in focus])
    csvout(dest/'full-pass-keys.csv',header,[r for r in observations if r[-2]=='PASS'])
    csvout(dest/'full-pass-groups.csv',['stored_sha256','format','fallback','count','indices'],[[s,m,int(b),len(collisions[s,m,b]),' '.join(str(i[0]) for i in collisions[s,m,b])] for s,m,b in noindex])
    csvout(dest/'switch-pairs.csv',['index','stored_sha256','format','ON','OFF','ON_evidence','OFF_evidence','ON_key','OFF_key','ON_accurate_false_proxy','ON_signed_zero_refusal'],changes)
    csvout(dest/'false-proxy.csv',['request','target','final','nominal','pre_bound','actual_abs_error','proxy_error_over_bound','ratio_floor'],ratios)
    csvout(dest/'refused-diagnostics.csv',header,[r for r in observations if r[-1]=='1'])
    write(dest/'comparison.json',(json.dumps(info,indent=2)+'\n').encode())
    print(json.dumps(info['counts']),info['coverage']['indexed_key_sha256'],info['coverage']['setting_key_sha256'])
if __name__=='__main__':main(Path(sys.argv[1]))
