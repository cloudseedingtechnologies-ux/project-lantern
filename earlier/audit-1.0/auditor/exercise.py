"""Deterministic fixtures, negative controls and documented trust-boundary tests."""
import sys,runpy,json,hashlib,copy
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
if not __debug__:raise SystemExit('enable assertions')
A=SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('lantern.py'))))
H=lambda t:hashlib.sha256(t.encode()).hexdigest()
def make(n=5,reps=1,load=1000,profile='flat',methods=('Dense','V71.1','V72'),cache='cold',stress=False):
    duration=n*10**9//load
    c=dict(gate='certified',metric='max per-head relative L2, zero target requires zero',tolerance_ppm=100000,fp_spec='toy-fp64',oracle_spec='toy-exact',certificate_spec='toy-exact-bound')
    p=dict(schema='lantern/1',kind='synthetic',methods=list(methods),baseline=methods[0],contract=c,pairs=[])
    e=[];w=[];b=[]
    for rep in range(reps):
        pair=dict(workload_id='toy-32k',workload_sha256=H('eight-kv'),profile=profile,cache_mode=cache,
            seed=rep+200,pair_id='trial-%02d'%rep,cluster_id='session-%02d'%rep,count=n,duration_ns=duration,
            budget=dict(threads=8,cpu_budget_milli=8000,slots_per_worker=8,queue_depth=512,io_depth=512,memory_bytes=2147483648,
            locked_bytes=6291456,host='fiction',storage='model',affinity='0-7',device='none',queue_policy='open-loop'),
            offered_load=load,runs={})
        jobs={f'q{i}':dict(context_id='ctx'+str(i%8),input_sha256=H(str((i,rep))),arrival_ns=i*10**9//load) for i in range(n)}
        pair['schedule_sha256']=A.schedule(jobs)
        for j,method in enumerate(methods):
            rid=f'{rep}-{method}'
            run=dict(run_id=rid,build_sha256=H(method),minimum_stage0_bytes=4096 if cache=='cold' else 0,minimum_metadata_bytes=128 if cache=='cold' else 0)
            pair['runs'][method]=run
            meta={k:pair[k] for k in ['workload_id','cache_mode','offered_load','seed']}
            meta.update(method=method,run_id=rid)
            totals=Counter({k:0 for k in A.COUNTERS+['resident_bytes','stage0_bytes']});outcomes=Counter({k:0 for k in ('ok','dropped','failed','unfinished','correct','certified','fallback')})
            end=duration
            for i,(qid,v) in enumerate(jobs.items()):
                a=v['arrival_ns'];s=a+50000
                latency=[1600000,800000,3100000][j] if not stress else (400000+3000*i)
                f=a+latency;end=max(end,f)
                fallback=i%57==0
                reads=[]
                if cache=='cold':reads.append(['ordinary','stage0',3968,0,128,0,1,0])
                if cache!='resident':reads.append(['fixed','value',0,4096,0,0,1,0])
                resident=0 if cache=='cold' else 4096
                common=dict(query_id=qid,arrival_ns=a,start_ns=s,finish_ns=f,context_id=v['context_id'],
                    status='ok',output_sha256=H('answer'+str((i,rep))),rescues=int(fallback),fallback=fallback)
                counters=dict(K_bytes=3968 if cache=='cold' else 0,V_bytes=4096 if cache!='resident' else 0,
                    metadata_bytes=128 if cache=='cold' else 0,other_bytes=0,physical_blocks=len(reads),
                    fixed_operations=int(cache!='resident'),ordinary_operations=int(cache=='cold'),retries=0)
                req=dict(**meta,**common,**counters,correctness_status='pass',certification_status='certified',
                    spans=[dict(name='io',start_ns=s,finish_ns=s+200000),dict(name='cpu',start_ns=s+50000,finish_ns=s+250000)],busy_ns=250000)
                independent=dict(**common,record='query',run_id=rid,input_sha256=v['input_sha256'],reads=reads,
                    resident_bytes=resident,fallback_ns=50000 if fallback else 0,fallback_bytes=0,fp_agree=True,
                    hp_error_ppm=0,reference_sha256=H('oracle'+str(rep)),certificate='certified',proof_checked=True,
                    proof_sha256=H('demo-only'),bound_ppm=0)
                e.append(req);w.append(independent)
                totals.update(counters);totals.update(rescues=int(fallback),resident_bytes=resident,stage0_bytes=(4096 if cache=='cold' else 0))
                outcomes.update(ok=1,correct=1,certified=1,fallback=int(fallback))
            header=dict(**meta,budget=copy.deepcopy(pair['budget']),contract=copy.deepcopy(c),build_sha256=H(method),end_ns=end)
            b.append(dict(**copy.deepcopy(header),totals=dict(totals),outcomes=dict(outcomes)))
            w.append(dict(**header,record='run',peak_threads=8,peak_cpu_budget_milli=8000,peak_slots_per_worker=8,peak_queue_depth=16,peak_memory_bytes=50000000,peak_locked_bytes=4096,
                peak_io_depth=8,cache_verified=True,cache_receipt_sha256=H('toy only')))
        p['pairs'].append(pair)
    return p,e,w,b

def save(root,scenario,detached=None):
    root.mkdir(parents=True)
    p,e,w,b=scenario
    A.dump(root/'plan.json',p)
    for name,rows in [('events',e),('witness',w),('runs',b)]:A.write_jsonl(root/(name+'.jsonl'),rows)
    A.seal(root)
    A.dump(root/'observer-pins.json',detached or A.hashes(root,A.ANCHORS))
    assert A.js(root/'checksums.json')==A.hashes(root,A.SET)
    result=A.safe_audit(root,root/'observer-pins.json')
    A.dump(root/'result.json',result)
    return result
def reject_cases(dest):
    verdicts=[]
    def record(k,expected,result,reason):
        found=('reject' if not result['valid_structure'] else 'qualify' if result['has_qualified_point'] else 'hold')
        observed=result.get('reason') or sorted(set(s for r in result['comparisons'] for s in r['holds']))
        verdicts.append(dict(case=k,expected=expected,actual=found,checksums='valid',observed=observed,note=reason))
        if expected!=found:print('UNEXPECTED',k,found,observed)
    clean=make()
    for label in ('duplicate','missing','hidden_failure','slow_drop','time_reversal','queue_cut','drain_cut','seed_swap','memory_swap','no_meta','no_stage0','timer_sum','byte_lie','block_lie','rescue_lie','warm_as_cold','false_success','false_cert','omit_repeat','wrong_total','unbounded_cert','observer_changed','weaker_contract','same_run_twice','too_few','legitimate_failures','witness_metadata_gap','witness_stage0_gap','partial_trace','cache_no_proof','late_finish','status_omission','inconclusive','failed_cert','fp_vs_exact','over_memory','over_cpu','impossible_bound','bad_slot_peak','changed_schedule','bad_traffic_split','conceal_fallback','two_contracts','extra_query','bad_precision'):
        p,e,w,b=copy.deepcopy(clean) if label not in ('omit_repeat','same_run_twice') else make(reps=2)
        x=e[0];v=w[0];h=w[5];det=None
        if label=='duplicate':e.append(x)
        elif label=='missing':e.pop(1)
        elif label=='hidden_failure':v['status']='failed'
        elif label=='slow_drop':w[4]['finish_ns']+=20000000;e.pop(4)
        elif label=='time_reversal':x['finish_ns']=v['finish_ns']=20
        elif label=='queue_cut':e[1]['arrival_ns']=e[1]['start_ns']
        elif label=='drain_cut':b[0]['end_ns']=p['pairs'][0]['duration_ns']
        elif label=='seed_swap':b[1]['seed']+=1
        elif label=='memory_swap':b[1]['budget']['memory_bytes']*=2
        elif label=='no_meta':del x['metadata_bytes']
        elif label=='no_stage0':x['K_bytes']=0
        elif label=='timer_sum':x['busy_ns']=400000
        elif label=='byte_lie':x['V_bytes']+=32
        elif label=='block_lie':x['physical_blocks']-=1
        elif label=='rescue_lie':x['rescues']=0
        elif label=='warm_as_cold':h['cache_mode']='resident'
        elif label=='false_success':v.update(hp_error_ppm=1000000,certificate='failed',proof_checked=False)
        elif label=='false_cert':v.update(certificate='inconclusive',proof_checked=False);x['correctness_status']='unverified'
        elif label=='omit_repeat':b=b[:3];e=e[:15]
        elif label=='wrong_total':b[0]['totals']['physical_blocks']-=1
        elif label=='unbounded_cert':v['bound_ppm']=100001
        elif label=='observer_changed':
            det={'plan.json':hashlib.sha256((json.dumps(p,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()).hexdigest(),'witness.jsonl':hashlib.sha256(b''.join(A.canonical(t)+b'\n' for t in w)).hexdigest()}
            v['reference_sha256']=H('changed independent witness')
        elif label=='weaker_contract':b[2]['contract']['gate']='fp'
        elif label=='same_run_twice':p['pairs'][1]['cluster_id']=p['pairs'][0]['cluster_id']
        elif label=='legitimate_failures':
            for j,status in enumerate(['failed','dropped','unfinished'],1):
                a,c=e[j],w[j]
                for rec in [a,c]:
                    rec['status']=status
                    if status=='unfinished':rec['finish_ns']=None
                    if status=='dropped':rec.update(start_ns=None,finish_ns=rec['arrival_ns'])
                c.update(certificate='inconclusive',proof_checked=False)
                a.update(correctness_status='unverified',certification_status='inconclusive',spans=[],busy_ns=0)
                if status=='dropped':
                    for k in A.COUNTERS:b[0]['totals'][k]-=a[k];a[k]=0
                    b[0]['totals']['stage0_bytes']-=4096;c['reads']=[]
                for k in ['ok','correct','certified']:b[0]['outcomes'][k]-=1
                b[0]['outcomes'][status]+=1
        elif label=='witness_metadata_gap':
            v['reads'][0][2]=4096;v['reads'][0][4]=0;x.update(K_bytes=4096,metadata_bytes=0)
        elif label=='witness_stage0_gap':v['reads'][0][1]='other'
        elif label=='partial_trace':w.pop(1)
        elif label=='cache_no_proof':h['cache_verified']=False
        elif label=='late_finish':x['finish_ns']=v['finish_ns']=h['end_ns']+1
        elif label=='status_omission':del x['status']
        elif label in ['inconclusive','failed_cert','fp_vs_exact']:
            state='inconclusive' if label=='inconclusive' else 'failed'
            v.update(proof_checked=False,certificate=state)
            if label=='fp_vs_exact':v.update(hp_error_ppm=1000000,fp_agree=True)
            x.update(correctness_status='unverified' if state=='inconclusive' else 'fail',certification_status=state)
            b[0]['outcomes']['certified']-=1;b[0]['outcomes']['correct']-=1
        elif label=='over_memory':h['peak_memory_bytes']=2**32
        elif label=='over_cpu':h['peak_cpu_budget_milli']=8100
        elif label=='bad_slot_peak':h['peak_slots_per_worker']=9
        elif label=='changed_schedule':x['arrival_ns']=v['arrival_ns']=50000
        elif label=='impossible_bound':v['hp_error_ppm']=1
        elif label=='bad_traffic_split':v['reads'][1][5]=1
        elif label=='conceal_fallback':v['fallback']=x['fallback']=False
        elif label=='two_contracts':h['contract']['metric']='different norm'
        elif label=='extra_query':e.append(dict(x,query_id='late-addition'))
        elif label=='bad_precision':v['hp_error_ppm']=0.2
        result=save(dest/label,(p,e,w,b),det)
        expected='hold' if label in ['too_few','legitimate_failures','inconclusive','failed_cert','fp_vs_exact'] else 'reject'
        record(label,expected,result,'Honest but ineligible data' if expected=='hold' else 'Flag structural contradiction')
    return verdicts

def main():
    root=Path(sys.argv[1]);root.mkdir()
    trials=reject_cases(root)
    for name,cache in [('resident','resident'),('hybrid','hot_k_cold_v')]:
        d=save(root/name,make(cache=cache))
        assert d['valid_structure'] and d['runs'][0]['traffic_and_time']['resident_bytes']==5*4096
    data=make(n=1000,reps=6)
    good=save(root/'valid',data)
    assert good['valid_structure'],good.get('reason')
    for rep in good['runs']:
        assert rep['traffic_and_time']['busy_union_ns']==250000000 and rep['traffic_and_time']['overlap_excess_ns']==150000000
        assert rep['traffic_and_time']['cold_bytes']==8192000 and rep['traffic_and_time']['fallback_ns']==900000
    actual={k['method']:k['qualified_limits_ms'] for k in good['comparisons']}
    assert actual=={'Dense':[2,5],'V71.1':[1,2,5],'V72':[5]},actual
    # A coordinated false witness cannot be disproved by internal hashes.
    p,e,w,b=data
    for a,v in [(e[0],w[0])]:
        a['output_sha256']=v['output_sha256']=H('deliberately wrong answer with matching fabricated witness')
    compromised=save(root/'colluding_observer',data)
    assert compromised['has_qualified_point']
    trials.append(dict(case='colluding_observer',expected='outside trust model',actual='FALSE ACCEPT',checksums='valid',
        note='Falsified output and observer agree. Replacement pins trusted in the test. Independent proof replay and external custody are required.'))
    del data,p,e,w,b
    growing=save(root/'growing',make(n=1000,reps=1,methods=('Dense','V72'),stress=True))
    assert growing['valid_structure'] and 'growing sampled backlog' in growing['runs'][0]['holds']
    trials.append(dict(case='growing',expected='hold',actual='hold',checksums='valid',observed=growing['runs'][0]['holds']))
    for gate in ('fp','high_precision'):
        p,e,w,b=make()
        p['contract']['gate']=gate
        for obj in b+w:
            if 'contract' in obj:obj['contract']['gate']=gate
        w[0].update(certificate='inconclusive',proof_checked=False)
        e[0]['certification_status']='inconclusive'
        b[0]['outcomes']['certified']-=1
        test=save(root/(gate+'_gate'),(p,e,w,b))
        assert test['valid_structure'] and test['runs'][0]['counts']['correct']==5 and test['runs'][0]['counts']['certified']==4
    # Three measured grid points, one fails the tail cutoff. Exercise the ranker independently.
    design={};samples=[]
    for load,rate,tail in [(800,795,900000),(1000,991,1000000),(1200,1190,2000001)]:
        for j in range(6):
            pair=dict(p['pairs'][0],pair_id=str((load,j)),offered_load=load)
            for m in p['methods']:
                rid=str((load,j,m));v=rate-j*.1
                samples.append(dict(run_id=rid,pair_id=pair['pair_id'],holds=[],queue_inclusive_ns={'p99':tail},correct_qps=v,achieved_qps=v,certified_qps=0))
                design[rid]=(pair,m,pair['runs'][m])
    _,maxima=A.ranking(p,samples,design)
    assert len(maxima)==9 and all(r['point']['offered_qps']==(1200 if r['limit_ms']==5 else 1000) for r in maxima)
    assert A.ci(list(range(6)))==[0,5] and A.ci(list(range(10)))==[1,8] and A.ci(list(range(5))) is None
    assert A.stats(list(range(1,101)))=={'p50':50,'p95':95,'p99':99,'max':100}
    A.dump(root/'test-report.json',dict(negative_trials=trials,synthetic_valid_limits=actual,observed=Counter(x['actual'] for x in trials)))
    print(Counter(x['actual'] for x in trials),actual)
    assert all(x['expected']==x['actual'] for x in trials if x['case']!='colluding_observer')
if __name__=='__main__':main()
