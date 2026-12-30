"""Cobalt V2.4 receipt arithmetic and source-scope cross-check. No producer execution.

Run from the replay package root with 'python3 -IBS review/audit_claims.py drive'.
"""
import csv, json, sys, re
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING
from collections import Counter
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_pages import readpack, require, digest, V24, AUX, DEV

V23='517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17'
PFX='v24_experiments/'
LIMIT=10**14
SCALE=D(10)**13

def doc(pack, path):
    return json.loads(pack[path],parse_float=D)

def ledger(old,main):
    v=list(map(json.loads,old['independent/verdicts.jsonl'].splitlines()))
    a=list(map(json.loads,old['results/adapt/adaptive.jsonl'].splitlines()))
    require(len(v)==len(a)==len({tuple(x['key']) for x in v})==1728,'coverage')
    for i,(x,(key,h,*_)) in enumerate(zip(v,a,strict=True),1):
        require(i==x['receipt_line'] and key==x['key'] and len(h)==256 and
                digest(bytes.fromhex(h))==x['d64_sha256'],'adaptive identity')
        l,r=x['lower_ppq'],x['upper_ppq']
        require(0<=l<=r<=l+1 and (r<=LIMIT if x['accurate'] else l>LIMIT),
                'accuracy bounds')
        require(x['gate'] in (0,1) and x['accurate'] in (0,1) and x['gate']<=x['accurate'],'gate')
    csvrows=list(csv.DictReader(old['Lantern_v2_3_TwoWay.csv'].decode().splitlines()))
    deferred={int(r['receipt_line']):r for r in csvrows}
    require(len(csvrows)==len(deferred)==385 and
            set(deferred)=={x['receipt_line'] for x in v if not x['gate']},'deferred identity')
    for i,r in deferred.items():
        x=v[i-1]
        key=[r['batch'],r['family'],*(int(r[k]) for k in ('prefix','draw','T','gain'))]
        require(x['key']==key and r['bf16_sha256']==x['d64_sha256'] and
                D(r['lo_pct'])*SCALE==x['lower_ppq'] and D(r['hi_pct'])*SCALE==x['upper_ppq']
                and r['decision']==('PASS' if x['accurate'] else 'MISS'),'two-way alignment')
    f=doc(main,PFX+'expB_50_strict_misses_replacement.json')
    records=f['records']
    require(len(records)==50 and {r['receipt_line'] for r in records}==
            {i for i,x in deferred.items() if x['decision']=='MISS'},'strict misses')
    tops=[];terms=[]
    for r in records:
        i=r['receipt_line'];x=v[i-1];h=a[i-1][1]
        require(x['key']==r['key'] and r['route']==deferred[i]['route']=='contrast'
                and r['old_d64_rel_err_interval']==[x['lower_ppq'],x['upper_ppq']]
                and r['old_bf16_hex']==h[:32]+'...' and
                r['replacement_certified'] is True and r['old_d64_accurately_rejected'] is True,'replacement join')
        require(re.fullmatch('[0-9a-f]{32}[.]{3}',r['new_bf16_hex']) and
                r['new_bf16_hex']!=r['old_bf16_hex'],'new eight-word prefix')
        lo,hi=r['replacement_rel_err_interval']
        require(int(lo)==lo and int(hi)==hi and 0<=lo<=hi<=lo+1 and hi<=LIMIT,
                'reported bounds')
        k=r['replacement_terms']
        require(k==r['replacement_rung_cap'] and 0<=k<=320,'cap equals selected count')
        tops.append((hi/SCALE,i));terms.append((k,i))
    tops.sort();terms.sort()
    caps={str(k):sum(u<=k for u,_ in terms) for k in [0,16,32,64,96,128,160,192,256,320]}
    require({k:c for k,c in caps.items() if k!='160'}==f['replacement_certified_by_cap'],'coarse counts')
    def summary(items):
        return dict(minimum=items[0],middle_pair=items[24:26],
                    midpoint_median=(D(items[24][0])+D(items[25][0]))/2,maximum=items[-1])
    return dict(frozen_join=len(v),original_accepted=sum(x['gate'] for x in v),
                followup_pass=sum(r['decision']=='PASS' for r in csvrows),strict_miss_join=len(records),
                prefix_words=8,omitted_words=56,reported_caps=caps,
                reported_upper_endpoint_pct=summary(tops),selected_terms=summary(terms),
                pairs_are='value, receipt_line',scope='Checks preserved figures and eight-word excerpts. No independent truth evaluation here.')

def sensitivity(main):
    data=doc(main,PFX+'expA_order_independent_ablation.json')
    result={}
    for tag,obj in data.items():
        summary=obj['summary']
        a,b=(summary[k] for k in ('original','permuted'))
        require(a['calls']==b['calls']==a['accurate']+a['wrong']==b['accurate']+b['wrong'],'sensitivity coverage')
        def curve(x):
            c=[x['pass_by_'+str(k)] for k in (0,64,128,192,256,320)]
            require(c==sorted(c) and 0<=c[0]<=c[-1]<=x['accurate'],'cumulative coverage')
            return c
        a1,b1=curve(a),curve(b)
        same,count=map(int,obj['exact_orig_vs_perm_term_matches'].split('/'))
        require(count==a['calls'] and 0<=same<=count and all(abs(i-j)<=count-same for i,j in zip(a1,b1)), 'match counts')
        result[tag]=dict(first_count_or_both_missing_equal=same,original=a1,permuted=b1,
                         attempts=count,no_success_at_320=[count-a1[-1],count-b1[-1]])
    b2=doc(main,PFX+'expB2_288_sensitivity_with_replacement.json')
    require(b2['summary']['original']==b2['summary']['permuted'] and
            b2['exact_orig_vs_shuf_delivered_vector_and_rung_matches']=='288/288' and
            set(b2)=={'wall_s','summary','exact_orig_vs_shuf_delivered_vector_and_rung_matches'},'B2 aggregate')
    return dict(caps=[0,64,128,192,256,320],reported_A=result,
                reported_B2_each=b2['summary']['original'],
                scope='Original and permuted orders use the same queries. B2 JSON supplies no per-query records.')

def ratio(dense,lan,display):
    require(dense>0 and lan>0 and abs(dense/lan-display)<=D('.000016')*display,
            'printed ratio within six significant digit input rounding')
    return str((dense/lan).quantize(D('0.000001')))

def bench(main,aux):
    latest='results_v72_4_1/'
    require(aux['gpu_v72_4_1/feature_e_build5_engine.hpp']==main['true_e2e_bench/feature_e_build5_engine.hpp'],'engine')
    referee=list(map(json.loads,aux[latest+'v72_4_1_exact_referee_626heads.jsonl'].splitlines()))
    l07=[];out=[]
    for x in referee:
        words=x['delivered_f64_hex']
        require(len(words)==64 and all(re.fullmatch('[0-9a-f]{16}',w) for w in words) and
                x['delivered_z64le_sha256']==digest(b''.join(bytes.fromhex(w)[::-1] for w in words)),'word binding')
        require(x['delivered'] and x['desktop_exact_referee']['status']=='PASS','reported per-head status')
        if x['file'].endswith('T8196_L07.rkv') and not x['gpu_certified']:
            require(x['final_status']=='TIER2_CPU_B5_CERT','auxiliary disambiguation')
            l07.append(x['head'])
    require(len(referee)==len({(x['file'],x['head']) for x in referee})==626 and len(l07)==7,'auxiliary count')
    for name in sorted(main):
        if not re.fullmatch('true_e2e_bench/results(?:_interleaved)?/(?:cth|jag)_(?:true|kv32)_e2e_.*[.]json',name):
            continue
        x=doc(main,name);i=x['integrity'];pc=x['pcie'];d=x['true_nvme_o_direct_e2e']
        dev=name.split('/')[-1][:3]
        require(DEV[dev]==x['gpu'] and i['short_reads']==0 and i['cold_gpu_poisoned_every_iter'] and
                all(i['pcie_'+s+'_digest_matches']=='21/21' for s in ('dense','lan','zc')),'PCIe receipt')
        row=dict(file=x['rkv_file'],device=dev,layout='interleaved' if 'interleaved' in name else 'split',
                 registered_cpu_attempts=x['t2_cpu_fallback_heads'],seal_ms=x['one_time_seal_ms'],
                 measured_disk=d['measured'],per_head_status_present=False)
        for how in ('copy','zc'):
            for q in ('p50','p99'):
                key='speedup_'+how+'_'+q
                row[key]=ratio(pc['dense_'+q+'_ms'],pc['v741_'+how+'_'+q+'_ms'],pc[key])
        require(d['measured']==i['o_direct_strict']==(dev=='jag') and
                all(i['nvme_'+s+'_digest_matches']==('21/21' if d['measured'] else '0/0') for s in ('dense','lan')),
                'disk receipt')
        if d['measured']:
            for q in ('p50','p99'):
                row['disk_speedup_'+q]=ratio(d['dense_'+q+'_ms'],d['v741_'+q+'_ms'],d['speedup_'+q])
            row.update(dense_p50_ms=d['dense_p50_ms'],lantern_p50_ms=d['v741_p50_ms'],
                       t2_phase_p50_ms=d['v741_t2_cpu_p50_ms'])
            delta=d['dense_p50_ms']-d['v741_p50_ms']
            row['illustrative_calls_to_amortize_seal']=int((x['one_time_seal_ms']/delta).to_integral_value(rounding=ROUND_CEILING)) if delta>0 else None
        out.append(row)
    require(len(out)==12 and sum(x['measured_disk'] for x in out)==8,'benchmark count')
    energy=doc(main,'true_e2e_bench/results_interleaved/jag_separate_gpu_board_power_energy.json')
    reductions={}
    for f,e in energy.items():
        r=100*(1-e['v72_4_1']['board_mJ_per_batch']/e['dense']['board_mJ_per_batch'])
        require(abs(r-e['board_energy_reduction_pct'])<=D('.0051'),'printed power reduction')
        reductions[f]=r.quantize(D('.0001'))
    return dict(disk_records=8,pcie_records=12,comparison=out,board_only_reduction_pct=reductions,
                separate_prior_v7241=dict(reported_PASS_bound_to_word_sha256=len(referee),
                    t2_cpu_b5_cert_l07_ids=l07,feature_e_header_sha256=digest(aux['gpu_v72_4_1/feature_e_build5_engine.hpp'])),
                scope='Ratios of rounded medians. Prior V72.4.1 output records are separate from these benchmark runs. No raw data or timing samples checked.')

if __name__=='__main__':
    root=Path(sys.argv[1])
    old=readpack(root,'Lantern_v2_3_Portable.zip',V23,89)
    main=readpack(root,'Lantern_V2_4_OrderIndep*zip',V24,114)
    aux=readpack(root,'Lantern_V72_4_1*zip',AUX,113)
    result=dict(inputs=dict(v23=V23,v24=V24,aux=AUX),ledger=ledger(old,main),
                sensitivity=sensitivity(main),timing=bench(main,aux))
    print(json.dumps(result,sort_keys=True,indent=2,default=str))
