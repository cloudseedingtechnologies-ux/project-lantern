"""Lantern evidence auditor v1. Python 3.10+, no dependencies. See SCHEMA.md."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from bisect import bisect_right
import argparse,hashlib,json,sys,math,re,shutil

class Invalid(ValueError):pass
def need(cond,why):
    if not cond:raise Invalid(why)
def integer(x,why='nonnegative integer required'):
    need(type(x) is int and 0<=x<2**63,why)
    return x
def string(x):
    need(type(x) is str and 0<len(x)<=512 and x.strip()==x and x.isprintable(),'bad identifier')
    return x
def digest(x):
    need(re.fullmatch('[0-9a-f]{64}',string(x)) is not None,'bad SHA256')
    return x
def obj(pairs):
    d=dict(pairs)
    need(len(d)==len(pairs),'duplicate JSON key')
    return d
def finite(s):
    v=float(s);need(math.isfinite(v),'nonfinite value')
    return v
def loads(line):
    return json.loads(line,object_pairs_hook=obj,parse_float=finite,parse_constant=finite)
def canonical(o):
    return json.dumps(o,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def dump(p,o):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(o,f,sort_keys=True,allow_nan=False,indent=2);f.write('\n')
def js(p):return loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf8') as f:
        for i,line in enumerate(f,1):
            try:
                row=loads(line)
                need(type(row)==dict,'expected object')
                yield row
            except (ValueError,TypeError) as e:raise Invalid(f'{p.name}:{i} {e}') from e
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
    return h.hexdigest()
def match(a,b,msg):
    need(canonical(a)==canonical(b),msg)
def schedule(entries):
    h=hashlib.sha256()
    for q,v in sorted(entries.items()):
        h.update(canonical([q,v['context_id'],v['arrival_ns'],digest(v['input_sha256'])])+b'\n')
    return h.hexdigest()
def unique(seq,field,why):
    result={}
    for item in seq:
        k=string(item[field]);need(k not in result,why+' '+k)
        result[k]=item
    return result
def stats(data):
    a=sorted(data);n=len(a)
    return {k:(a[math.ceil(n*p/100)-1] if n else None) for k,p in [('p50',50),('p95',95),('p99',99),('max',100)]}
def ci(values):
    """Central exact binomial order interval for a population median."""
    a=sorted(values);n=len(a)
    if n<6:return None
    s=k=0
    while k<n//2 and 40*(s+math.comb(n,k))<=2**n:
        s+=math.comb(n,k);k+=1
    return [a[k-1],a[n-k]] if k else None
def summarize(x):
    return dict(median=median(x),median_ci95=ci(x),runs=len(x),minimum=min(x),maximum=max(x))
def union(intervals):
    end=total=0
    for a,b in sorted(intervals):
        total+=max(0,b-max(a,end));end=max(end,b)
    return total
def area(events,duration):
    # Half-open outstanding intervals. Completion at the boundary resolves backlog.
    events=sorted(events);n=hi=0;changes=Counter()
    for t,v in events:changes[t]+=v
    times=[];counts=[]
    for t in sorted(changes):
        n+=changes[t];hi=max(hi,n);times.append(t);counts.append(n)
    cuts=[0]+[counts[bisect_right(times,i*duration//10)-1] if i*duration//10>=times[0] else 0 for i in range(1,11)]
    # Integrate the two comparison windows too. Point samples alone alias periodic drains.
    def mean_depth(left,right):
        if right<=left:return 0
        return sum(max(0,min(b,right)-max(a,left))*v for a,b,v in zip(times,times[1:]+[duration],counts))/(right-left)
    early=mean_depth(duration//10,4*duration//10)
    late=mean_depth(6*duration//10,9*duration//10)
    return dict(mean_early=early,mean_late=late,peak=hi,at_deciles=cuts,end=cuts[-1],after_drain=n,
                growth_per_s=cuts[-1]*1e9/duration,late_minus_early=median(cuts[7:10])-median(cuts[1:4]))
BYTES=['K_bytes','V_bytes','metadata_bytes','other_bytes']
COUNTERS=BYTES+['physical_blocks','retries','rescues','fixed_operations','ordinary_operations']
SET=['plan.json','witness.jsonl','runs.jsonl','events.jsonl']
ANCHORS=['plan.json','witness.jsonl']
LIMITS={'realistic':[1,2],'flat':[1,2,5],'spiky':[1,2]}
CONTRACTS=('fp','high_precision','certified')
def hashes(folder,files):
    for n in files:
        p=folder/n
        need(p.is_file() and not p.is_symlink(),'missing or linked '+n)
    return {n:sha(folder/n) for n in files}
def seal(folder):
    dump(folder/'checksums.json',hashes(folder,SET))
def plancheck(plan):
    need(plan['schema']=='lantern/1','schema')
    need(plan['kind'] in ('synthetic','measured'),'kind')
    methods=plan['methods']
    need(type(methods)==list and len(methods)>=2 and len(set(map(string,methods)))==len(methods),'need distinct matched methods')
    baseline=string(plan['baseline']);need(baseline in methods,'baseline')
    contract=plan['contract']
    need(contract['gate'] in CONTRACTS,'gate')
    for k in ('fp_spec','oracle_spec','certificate_spec','metric'):string(contract[k])
    need(integer(contract['tolerance_ppm'])<=100000,'tolerance exceeds 10 percent')
    need(type(plan['pairs'])==list and plan['pairs'],'no registered trials')
    runs={};groups=defaultdict(set);pairids=set()
    for p in plan['pairs']:
        pair=string(p['pair_id']);need(pair not in pairids,'duplicate pair');pairids.add(pair)
        for k in ('workload_id','profile','cache_mode','cluster_id'):string(p[k])
        need(p['profile'] in LIMITS and p['cache_mode'] in ('cold','resident','hot_k_cold_v'),'regime')
        digest(p['schedule_sha256']);digest(p['workload_sha256'])
        for k in ('count','duration_ns','offered_load'):need(integer(p[k])>0,'empty trial')
        need(p['count']*10**9==p['duration_ns']*p['offered_load'],'offered load does not match planned window')
        integer(p['seed']);b=p['budget']
        for k in ('host','storage','affinity','device','queue_policy'):string(b[k])
        for k in ('threads','slots_per_worker','queue_depth','memory_bytes','cpu_budget_milli','io_depth'):
            need(integer(b[k])>0,'resource budget')
        need(integer(b['locked_bytes'])<=b['memory_bytes'],'locked budget')
        need(set(p['runs'])==set(methods),'unmatched method in plan')
        key=(p['workload_id'],p['workload_sha256'],p['profile'],p['cache_mode'],canonical(b),p['offered_load'],p['duration_ns'])
        for tag in ('cluster_id','seed','schedule_sha256'):
            values=groups[key+(tag,)]
            need(p[tag] not in values,'reused repetition '+tag)
            values.add(p[tag])
        for m,r in p['runs'].items():
            rid=string(r['run_id']);need(rid not in runs,'duplicate planned run')
            digest(r['build_sha256'])
            for k in ('minimum_stage0_bytes','minimum_metadata_bytes'):integer(r[k])
            runs[rid]=(p,m,r)
    return runs

def spancheck(row,a,b):
    intervals=[];by_name=defaultdict(list)
    spans=row.get('spans',[])
    need(type(spans)==list,'spans must be a list')
    for s in spans:
        name=string(s['name'])
        x=integer(s['start_ns']);y=integer(s['finish_ns'])
        need(a<=x<=y<=b,'span outside service')
        intervals.append((x,y));by_name[name].append((x,y))
    u=union(intervals)
    if 'busy_ns' in row:need(integer(row['busy_ns'])==u,'double-counted or incorrect busy time')
    return u,{k:union(v) for k,v in by_name.items()},sum(y-x for x,y in intervals)-u

def traffic(q,w,r,p,done):
    reads=w['reads']
    need(type(reads)==list,'missing read ledger')
    total=Counter()
    for op in reads:
        need(type(op)==list and len(op)==8,'bad operation format')
        path,stage,*vec=op
        need(path in ('fixed','ordinary') and stage in ('stage0','value','other'),'operation class')
        k,v,md,other,blocks,retry=map(integer,vec)
        need(blocks>0 and k+v+md+other==4096*blocks and retry<=1,'operation byte/block reconciliation')
        total.update(dict(zip(BYTES,[k,v,md,other])))
        total['physical_blocks']+=blocks;total[path+'_operations']+=1;total['retries']+=retry
        if stage=='stage0':total['stage0_bytes']+=4096*blocks
    total['rescues']=integer(w['rescues'])
    for k in COUNTERS:need(integer(q[k])==total[k],'counter mismatch '+k)
    total['resident_bytes']=integer(w['resident_bytes'])
    if done:
        need(total['stage0_bytes']>=r['minimum_stage0_bytes'],'missing Stage-0 traffic')
        need(total['metadata_bytes']>=r['minimum_metadata_bytes'],'missing metadata')
        if p['cache_mode']=='cold':need(total['stage0_bytes']>0 and total['K_bytes']>0,'cold K or Stage-0 missing')
        if p['cache_mode']=='resident':need(total['resident_bytes']>0 and not reads,'inconsistent resident traffic')
        if p['cache_mode']=='hot_k_cold_v':need(total['resident_bytes']>0,'missing hot K')
    total['cold_bytes']=sum(total[k] for k in BYTES)
    return total

def correctness(q,w,c,done):
    if not done:
        need(w.get('certificate','inconclusive')=='inconclusive' and w.get('proof_checked',False) is False,'noncompletion has a proof')
        need(q['correctness_status']=='unverified' and q['certification_status']=='inconclusive','noncompletion counted as success')
        return False,False,False,False
    match(digest(q['output_sha256']),digest(w['output_sha256']),'wrong returned vector')
    digest(w['reference_sha256'])
    fp=w['fp_agree'];need(type(fp)==bool,'invalid FP comparison')
    hp=w['hp_error_ppm']
    high=hp is not None and integer(hp)<=c['tolerance_ppm']
    cert=w['certificate']
    need(cert in ('certified','failed','inconclusive'),'certificate state')
    proven=cert=='certified'
    if proven:
        digest(w['proof_sha256'])
        need(w['proof_checked'] is True and integer(w['bound_ppm'])<=c['tolerance_ppm'],'insufficient certificate')
        need(hp is None or (high and hp<=w['bound_ppm']),'bound conflicts with reference')
    else:
        need(w.get('proof_checked') is not True,'contradictory proof status')
    ok={'fp':fp,'high_precision':high,'certified':proven}[c['gate']]
    unknown=(c['gate']=='high_precision' and hp is None) or (c['gate']=='certified' and cert=='inconclusive')
    expected='pass' if ok else ('unverified' if unknown else 'fail')
    need(q['correctness_status']==expected,'fabricated correctness flag')
    need(q['certification_status']==cert,'certification mismatch')
    return ok,proven,fp,high

def audit_run(rid,plan,p,m,r,run,header,events,witness):
    for f in ['method','workload_id','seed','cache_mode','offered_load','budget','build_sha256']:
        expected={'method':m,'build_sha256':r['build_sha256']}.get(f,p.get(f))
        for rec in (run,header):match(rec[f],expected,'mismatched '+f)
    match(run['contract'],plan['contract'],'changed numerical contract')
    match(header['contract'],plan['contract'],'observer contract mismatch')
    match(header['end_ns'],run['end_ns'],'uncounted drain')
    duration=p['duration_ns'];end=integer(run['end_ns'])
    need(end>=duration,'capture shorter than offered window')
    need(header['cache_verified'] is True,'cache provenance missing')
    digest(header['cache_receipt_sha256'])
    for k in ('memory_bytes','locked_bytes','threads','io_depth','cpu_budget_milli','slots_per_worker','queue_depth'):
        need(integer(header['peak_'+k])<=p['budget'][k],'over budget '+k)
    need(len(events)==p['count'] and set(events)==set(witness),'missing or hidden queries')
    need(schedule(witness)==p['schedule_sha256'],'unmatched scheduled workload or arrivals')
    lat=[];wait=[];service=[];work=[];queued=[];fallback_lat=[]
    totals=Counter();spans=Counter();counts=Counter();last=0;correct_at=[]
    for qid,q in events.items():
        w=witness[qid]
        for f in ('method','workload_id','cache_mode','seed','offered_load'):match(q[f],run[f],'query mismatch '+f)
        for f in ('status','context_id','arrival_ns','start_ns','finish_ns'):match(q[f],w[f],'independent record mismatch '+f)
        string(q['context_id'])
        a=integer(q['arrival_ns']);s=q['start_ns'];f=q['finish_ns'];status=q['status']
        need(a<duration and status in ('ok','failed','dropped','unfinished'),'arrival or status invalid')
        done=status=='ok'
        need((f is None)==(status=='unfinished'),'missing completion time')
        if f is not None:need(a<=integer(f)<=end,'finish timestamp');last=max(last,f)
        until=f if f is not None else end
        if s is None:need(not done,'missing service start')
        else:need(a<=integer(s)<=until,'incorrect timestamp order')
        if status=='dropped':need(s is None,'drop after start must be a failure')
        counts[status]+=1
        work.append((a,1));queued.append((a,1))
        if f is not None:work.append((f,-1))
        if s is not None or f is not None:queued.append((s if s is not None else f,-1))
        if s is not None:wait.append(s-a)
        t=traffic(q,w,r,p,done)
        if s is None:need(not w['reads'] and not w['rescues'] and not t['resident_bytes'] and not w['fallback'],'traffic before start')
        totals.update(t)
        busy,named,overlap=spancheck(q,s if s is not None else until,until)
        spans.update(named);totals['busy_union_ns']+=busy;totals['overlap_excess_ns']+=overlap
        fallback=w['fallback'];need(type(fallback)==bool,'fallback missing')
        need(not (t['rescues'] or t['retries']) or fallback,'unreported fallback')
        match(q.get('fallback',fallback),fallback,'fallback mismatch')
        fb=integer(w['fallback_ns'])
        need(fb<=(until-s if s is not None else 0) and (fallback or fb==0),'fallback accounting')
        need(integer(w['fallback_bytes'])<=t['cold_bytes'] and (fallback or w['fallback_bytes']==0),'fallback bytes')
        if fallback:
            counts['fallback']+=1;totals['fallback_ns']+=fb;totals['fallback_bytes']+=w['fallback_bytes']
            if done:fallback_lat.append(f-a)
        ok,cert,fp,hp=correctness(q,w,plan['contract'],done)
        for k,v in [('correct',ok),('certified',cert),('fp_agree',fp),('high_precision_pass',hp)]:counts[k]+=int(v)
        if done:
            if w['hp_error_ppm'] is not None:counts['high_precision_checked']+=1
            if w['certificate']!='certified':counts['cert_'+w['certificate']]+=1
            lat.append(f-a);service.append(f-s)
            if ok:correct_at.append(f)
    for k in COUNTERS+['resident_bytes','stage0_bytes']:
        need(integer(run['totals'][k])==totals[k],'incorrect run totals '+k)
    for k in ['ok','dropped','failed','unfinished','correct','certified','fallback']:
        need(integer(run['outcomes'][k])==counts[k],'outcome mismatch '+k)
    n=p['count']; backlog=area(work,duration); queue=area(queued,duration)
    correct=counts['correct'];completed=counts['ok']
    deadlines={}
    for ms in LIMITS[p['profile']]:
        lim=ms*1000000
        deadlines[str(ms)]=dict(late_completed=sum(x>lim for x in lat),miss_or_noncompletion=n-sum(x<=lim for x in lat))
    reasons=[]
    if n<1000 or completed<1000:reasons.append('insufficient tail samples')
    if duration<10**9:reasons.append('window under 1 s')
    if completed<n:reasons.append('not all arrivals completed')
    if correct<n:reasons.append('not all correct under declared contract')
    if counts['high_precision_checked']>counts['high_precision_pass']:reasons.append('contradictory high-precision evidence')
    if counts['cert_failed']:reasons.append('failed certification')
    if len(correct_at) and sum(x<=duration for x in correct_at)*100<99*n:reasons.append('low in-window correct rate')
    if end*99>duration*100:reasons.append('drain exceeds throughput allowance')
    if backlog['late_minus_early']>0 or queue['late_minus_early']>0:reasons.append('growing sampled backlog')
    if any(x['mean_late']>x['mean_early']+1 for x in (backlog,queue)):reasons.append('sustained backlog growth')
    if backlog['after_drain'] or queue['after_drain']:reasons.append('incomplete drain')
    for k in COUNTERS+['resident_bytes','cold_bytes','stage0_bytes','fallback_bytes','fallback_ns']:totals[k]+=0
    for k in ['ok','failed','dropped','unfinished','correct','certified','fp_agree','high_precision_pass','high_precision_checked','cert_failed','cert_inconclusive','fallback']:counts[k]+=0
    return dict(run_id=rid,cache_mode=p['cache_mode'],workload_id=p['workload_id'],seed=p['seed'],pair_id=p['pair_id'],cluster_id=p['cluster_id'],method=m,n=n,counts=dict(counts),
        offered_qps=n*1e9/duration,achieved_qps=completed*1e9/end,correct_qps=correct*1e9/end,
        certified_qps=counts['certified']*1e9/end,fp_agreement_qps=counts['fp_agree']*1e9/end,
        high_precision_qps=counts['high_precision_pass']*1e9/end,
        in_window_correct_qps=sum(x<=duration for x in correct_at)*1e9/duration,
        queue_inclusive_ns=stats(lat),service_ns=stats(service),queue_wait_ns=stats(wait),
        deadlines_ms=deadlines,backlog=backlog,queue=queue,drain_ns=end-duration,
        last_terminal_tail_ns=max(0,last-duration),duration_ns=duration,censored=bool(counts['unfinished']),
        traffic_and_time=dict(totals),span_ns_by_name=dict(spans),fallback_fraction=counts['fallback']/n,
        fallback_latency_ns=stats(fallback_lat),holds=reasons)

def grouped(path,runs):
    groups={k:{} for k in runs}
    for row in rows(path):
        k=string(row['run_id']);need(k in groups,'unregistered run')
        q=string(row['query_id']);need(q not in groups[k],'duplicate query '+k+' '+q)
        groups[k][q]=row
    return groups

def ranking(plan,points,design):
    bucket=defaultdict(lambda:defaultdict(list))
    desc={}
    for run in points:
        p,m,r=design[run['run_id']]
        dim={k:p[k] for k in ('workload_id','workload_sha256','profile','cache_mode','duration_ns','budget')}
        dim['builds']={method:v['build_sha256'] for method,v in p['runs'].items()}
        dim['contract']=plan['contract']
        k=canonical(dim);desc[k]=dim
        bucket[(k,p['offered_load'])][m].append(run)
    comparisons=[];maxima={}
    for (key,load),group in bucket.items():
        base={r['pair_id']:r for r in group[plan['baseline']]}
        for m,reps in group.items():
            reasons=sorted({why for r in reps for why in r['holds']})
            if len(reps)<6:reasons.append('fewer than six independent run clusters')
            tails=[r['queue_inclusive_ns']['p99'] for r in reps]
            vals=[r['correct_qps'] for r in reps]
            delta=[r['correct_qps']-base[r['pair_id']]['correct_qps'] for r in reps]
            both_pass=not reasons and all(not b['holds'] for b in base.values())
            passed=[lim for lim in LIMITS[desc[key]['profile']] if not reasons and all(t is not None and t<=lim*1000000 for t in tails)]
            result=dict(stratum=desc[key],method=m,offered_qps=load,holds=reasons,qualified_limits_ms=passed,
                correct_qps=summarize(vals),achieved_qps=summarize([r['achieved_qps'] for r in reps]),
                certified_qps=summarize([r['certified_qps'] for r in reps]),
                run_p99_ns=summarize(tails) if None not in tails else None,
                paired_delta_correct_qps=summarize(delta) if both_pass else None,
                baseline_also_qualified_ms=[lim for lim in passed if both_pass and all(b['queue_inclusive_ns']['p99']<=lim*1000000 for b in base.values())])
            comparisons.append(result)
            for lim in LIMITS[desc[key]['profile']]:
                marker=(key,m,lim)
                best=maxima.setdefault(marker,dict(stratum=desc[key],method=m,limit_ms=lim,point=None))
                if lim in passed and (best['point'] is None or median(vals)>best['point']['median_correct_qps']):
                    best['point']=dict(offered_qps=load,median_correct_qps=median(vals),minimum_correct_qps=min(vals),
                        median_ci95=ci(vals),worst_run_p99_ns=max(tails))
    return comparisons,list(maxima.values())

def audit(folder,pinfile):
    checks=hashes(folder,SET)
    match(js(folder/'checksums.json'),checks,'transport/inventory digest')
    match(js(pinfile),{n:checks[n] for n in ANCHORS},'observer anchor mismatch')
    plan=js(folder/'plan.json');design=plancheck(plan)
    runs=unique(rows(folder/'runs.jsonl'),'run_id','duplicate run')
    need(set(runs)==set(design),'selective or missing repetition')
    headers={};obs={r:{} for r in design}
    for w in rows(folder/'witness.jsonl'):
        rid=string(w['run_id']);need(rid in design,'unexpected witness run')
        if w['record']=='run':
            need(rid not in headers,'duplicate run witness')
            headers[rid]=w
        else:
            need(w['record']=='query','witness type')
            k=string(w['query_id']);need(k not in obs[rid],'duplicate witness query')
            obs[rid][k]=w
    need(set(headers)==set(design),'missing run witness')
    events=grouped(folder/'events.jsonl',runs)
    results=[]
    for rid,(p,m,r) in design.items():
        try:results.append(audit_run(rid,plan,p,m,r,runs[rid],headers[rid],events[rid],obs[rid]))
        except Invalid as e:raise Invalid(rid+': '+str(e)) from e
    match(hashes(folder,SET),checks,'evidence changed during scoring')
    groups,maximum=ranking(plan,results,design)
    return dict(status='evaluated',scope=plan['kind'],baseline=plan['baseline'],contract=plan['contract'],
        warning='Synthetic estimates are test fixtures only.' if plan['kind']=='synthetic' else 'Conditional on independent, authentic capture and the chosen numerical contract.',
        valid_structure=True,has_qualified_point=any(row['point'] is not None for row in maximum),
        evidence=checks,runs=results,comparisons=groups,highest_observed=maximum)

def safe_audit(folder,pins):
    try:return audit(folder,pins)
    except (ValueError,KeyError,TypeError,OSError,OverflowError,IndexError,RecursionError,AttributeError) as e:
        return dict(status='rejected',valid_structure=False,has_qualified_point=False,reason=str(e),highest_observed=[])

def write_jsonl(p,records):
    with p.open('xb') as f:
        for rec in records:f.write(canonical(rec)+b'\n')
def export(raw,target):
    # File adapter. No interpolation, timing synthesis or implicit field conversion.
    target.mkdir()
    for name in SET[:3]:
        q=raw/name;need(q.is_file() and not q.is_symlink(),name)
        shutil.copyfile(q,target/name)
    def adapted():
        q=raw/'events.jsonl'
        need(q.is_file() and not q.is_symlink(),'missing events')
        for r in rows(q):
            for name in ('timing','traffic','verification'):
                if name in r:
                    part=r.pop(name)
                    need(type(part)==dict and not (set(r)&part.keys()),'ambiguous nested event')
                    r.update(part)
            yield r
    write_jsonl(target/'events.jsonl',adapted());seal(target)
def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    subs=ap.add_subparsers(required=True,dest='action')
    for name in ['audit','export','pin']:
        arg=subs.add_parser(name);arg.add_argument('folder',type=Path);arg.add_argument('--out',type=Path,required=True)
        if name=='pin':arg.add_argument('--plan-sha256',required=True)
        if name=='audit':arg.add_argument('--pins',type=Path,required=True)
    opt=ap.parse_args()
    if opt.action=='pin':
        pins=hashes(opt.folder,ANCHORS)
        need(opt.plan_sha256 is not None and pins['plan.json']==digest(opt.plan_sha256),'precommitted plan mismatch')
        dump(opt.out,pins);return 0
    if opt.action=='export':export(opt.folder,opt.out);return 0
    data=safe_audit(opt.folder,opt.pins)
    dump(opt.out,data)
    print(data['status'],data.get('reason','see '+str(opt.out)))
    return 2 if not data['valid_structure'] else (0 if data['has_qualified_point'] else 1)
if __name__=='__main__':sys.exit(main())
