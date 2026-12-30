"""Derive the case ledger, source matches and scope from verified bytes only."""
from collections import Counter
import json, math
from trace import gate, key, cases, CPU, MACHINES, VERSIONS, math_audit, streams, vector, table
from sealed import need, dump, save, sha

def ambiguity(file_rows):
    """Exhaust the observation map only, without simulating executions.

    Fix replay identities and the same per-file T2 counts as the historical table.
    Hold one certified GPU contribution at each file's published maximum, all
    other errors below it, and no accepted refinement. This is an accounting
    counterexample, not a claim about the actual numerical values.
    """
    counts=[]; bounds=[]
    for f in sorted(file_rows,key=lambda v:v['file']):
        n=f['t2_esc']
        need(n>0 and f['s1_cert']>=1 and f['t3_esc']==f['sound_violations']==0 and
             .00225<f['max_true_rel_err']<.10,'witness prerequisites')
        counts.append(n);bounds.append(f['max_true_rel_err'])
    seen=Counter()
    for mask in range(1<<sum(counts)):
        offset=0
        for n,peak in zip(counts,bounds):
            accepts=((mask>>offset)&((1<<n)-1)).bit_count()
            refusals=n-accepts
            t2=accepts+refusals
            # The only output-dependent summary fields are maximum and violations.
            # Pick 0.001 as a synthetic error on every fast success and omit refusals.
            mx=max(peak,0.001 if accepts else 0)
            bad=int(peak>0.10+1e-12) + accepts*int(.001>0.10+1e-12)
            need(t2==n and mx==peak and bad==0,'witness summary')
            offset+=n
        seen[mask.bit_count()]+=1
    need(all(seen[i]==math.comb(15,i) for i in range(16)),'accounting combinatorics')
    return dict(assignments=sum(seen.values()),by_fast_returns={str(i):seen[i] for i in range(16)},
        meaning='Synthetic observation-map witness with replay identities held fixed. Counts, category tokens, maxima and violation totals agree. No inference about probabilities or feasibility on fixed inputs.')

def run(root,out):
    a,b,files,selected,prior,src,refs,lines,rows=cases(root)
    data={}; truths={}
    for d,device in MACHINES.items():
        t=json.loads(a['results/'+d+'_real_llm_eval.json'])
        extra=json.loads(a['results/'+d+'_32k_energy_eval.json'])
        f=[v for v in t['files'] if v['t2_esc']]
        records=[v for v in extra['files'] if v['t2_esc']]
        need(len(records)==1 and extra['gpu']==t['gpu']==device,'energy source')
        e=records[0]
        primary=next(v for v in f if v['file']==e['file'])
        need(all(e[k]==primary[k] for k in ['file','T','H_q','H_kv','s1_cert','t2_esc','t3_esc','max_true_rel_err','sound_violations']) and
             e['T']==32772 and e['t2_esc']==1,'supplemental count')
        need({v['file']:v['t2_esc'] for v in f}==prior,'baseline count')
        truths[d]=ambiguity(f)
        data[d]=dict(original_head_returns_observed=0,historical_status='UNRESOLVED',original_T2_entries=15,
            replay_fast_CPU=15,replay_refinement_attempts=0,replay_refusals=0,
            replay_gpu_accept=sum(v['gpu_certified'] for v in refs.values()),verified_gpu_thresholds=len(refs),
            supplemental_32k_count=e['t2_esc'],file_peak_errors_reported={v['file']:v['max_true_rel_err'] for v in f})
    need(truths['jag']==truths['cth'],'same image of the counters')
    versions={}; summary={}
    for desc in VERSIONS[1:]:
        tag=desc[1]
        s,_=streams(b,files,desc)
        versions[tag]=s
        shared={k for k in rows if not s[k]['gpu_certified']}
        moved=set(rows)-shared
        entered={k for k in s if not s[k]['gpu_certified']}-set(rows)
        same={k for k,r in rows.items() if r['delivered_f64_hex']==s[k]['delivered_f64_hex']}
        need(shared==same and all(rows[k]['nominal_f64_hex']==s[k]['nominal_f64_hex'] for k in shared),'word recurrence')
        summary[tag]=dict(also_CPU=len(shared),to_GPU=len(moved),other_CPU=len(entered),
            unchanged_outputs_in_prior_15=len(same),recorded_routes=dict(Counter(v['final_status'] for v in s.values())),
            former_fallbacks_now_GPU=sorted(moved),new_fallbacks=sorted(entered))
    rowdata=[];metrics=[]
    for k,r in rows.items():
        n,l,h=k; m=selected[n]
        s=versions['v72_4'][k]; t=versions['v72_4_1'][k]
        q=math_audit(r)
        need(q['ties']==0,'unexpected midpoint')
        kv=h//(m['H_q']//m['H_kv'])
        rowdata.append(dict(file=n,layer=l,query_head=h,kv_head=kv,original_fast_or_refused='UNOBSERVED',
            replay_jag=r['final_status'],replay_cth=r['final_status'],replay_refinement_attempted='NO',
            bf16_conversion='PASS_64',output_charge='CONTAINS_CONVERSION',cpu_gate_given_logged_terms='PASS',
            recorded_jag_referee=r['desktop_exact_referee']['status'],independent_attention='HOLD_MISSING_RKV1',
            v72_4_replay=s['final_status'],v72_4_same_final=s['delivered_f64_hex']==r['delivered_f64_hex'],
            v72_4_1_spectral=t['final_status'],v72_4_1_same_final=t['delivered_f64_hex']==r['delivered_f64_hex'],
            reported_input_sha256=m['sha256'],nominal_le_sha256=sha(vector(r['nominal_f64_hex'])),
            delivered_le_sha256=r['delivered_z64le_sha256'],jag_line_sha256=lines['jag'][k],
            cth_line_sha256=lines['cth'][k]))
        metrics.append(dict(file=n,layer=l,query_head=h,kv_head=kv,gpu_11E_over_lower_exact=str(gate(r)),**q))
    nbytes=sum(m['bytes'] for m in selected.values())
    need(len(rowdata)==15 and nbytes==48266656,'case scope')
    out.mkdir(mode=0o700)
    save(out/'FIVE_INPUTS.sha256',''.join(m['sha256']+'  '+n+'\n' for n,m in selected.items()).encode())
    save(out/'HEADS.csv',table(rowdata))
    dump(out/'metrics.json',metrics)
    dump(out/'expected_inputs.json',dict(bytes=nbytes,hash_provenance='V72.3 manifest, raw inputs not in the four archives',files=[
        dict(m,queries=[h for n,l,h in rows if n==name]) for name,m in selected.items()]))
    report=dict(verified_sources=src,device_tables=data,scope='Per-device results, matching pairs counted once',
        distinct_replay_queries=15,recorded_referee_labels_jag=626,independent_target_verified=0,
        original_input_payloads_within_four_releases=0,required_input_bytes=nbytes,
        all_fallback_delivery_words_checked_per_device=len(rowdata)*64,
        maximum_movement_percent_display=max(x['movement_pct_display'] for x in metrics),
        original_counter_model_per_device=truths['jag'],separate_later_versions=summary,
        qualification='HOLD',issue_426='PAUSED')
    dump(out/'finding.json',report)
    return report
