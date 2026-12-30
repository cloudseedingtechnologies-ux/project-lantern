"""Offline V72.4.1 evidence reconciliation. Reads ZIP members as inert data.

python3 -IBS cobalt_audit.py NEW.zip NEW.zip.sha256 V724.zip DESKTOP.zip

The cohorts are re-instrumented captures. No numerical target is inferred from
a status string, a hash, or a bound whose numerical premises are missing.
"""
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
from fractions import Fraction as F
from zipfile import ZipFile
from io import BytesIO
import sys, hashlib, re, json, struct

PINS=('34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c',
      '3672c0c343937c5724c1d5d887c979fa67325ed79759937c1afb68413fb7a33c',
      '0e266c6751a234682e734ee50e928bae0663646dc8ddac382bbac9ee70814f89',
      '6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34')
ST0,ST1,T2='STAGE0_CERT','STAGE1_CERT','TIER2_CPU_B5_CERT'
GPU=('NVIDIA GeForce RTX 3090','NVIDIA GeForce RTX 3080 Ti')
def need(cond,*msg):
    if not cond:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def check_zip(z,pref='',complete=True):
    names={pref+'SHA256SUMS'}
    for x in z.read(pref+'SHA256SUMS').decode().splitlines():
        h,n=x.split(None,1)
        path=pref+n.removeprefix('./')
        need(path not in names and sha(z.read(path))==h,'manifest',path)
        names.add(path)
    if complete:need(len(z.namelist())==len(names) and set(z.namelist())==names,'inventory')
    return len(names)-1
def rows(z,p):return [json.loads(x) for x in z.read(p).splitlines()]
def key(r):return r['file'],r['head']
def vec(a):
    need(len(a)==64 and all(re.fullmatch('[0-9a-f]{16}',x) and
        (int(x,16)>>52)&2047!=2047 for x in a),'f64 words')
    return b''.join(bytes.fromhex(x)[::-1] for x in a)
def exact(a):return [F(x) for x in struct.unpack('<64d',vec(a))]
def cpu(r):
    b=r['cpu_b5_budget']
    w,a,o=(F(b[x]) for x in ('b_weight_hi','b_arith_hi','b_output_hi'))
    y=exact(r['nominal_f64_hex']);z=exact(r['delivered_f64_hex'])
    need(min(w,a,o)>=0 and sum((q-t)**2 for q,t in zip(y,z))<=o**2,'output charge')
    need(121*(w+a+o)**2<=sum(t*t for t in z),'sufficient gate')
def identity(r):
    return (r['file'],r['T'],r['layer'],r['head'],r['fmt'],r['rkv_sha256'])
def digest(data,new):
    d=0xCBF29CE484222325
    for r in data:
        labels=[r['gpu_tier']+(r['gpu_active_pages']<<8)] if r['gpu_certified'] else [0xff02]
        v=[int(x,16) for x in r['delivered_f64_hex']] if new else []
        for x in (v+labels if r['gpu_certified'] else labels+v):
            d=((d^x)*0x100000001B3)&((1<<64)-1)
    return f'{d:016x}'
def inspect(z,v):
    name='v'+v.replace('.','_')
    new=v=='72.4.1'
    root='results_v72_4_1/' if new else 'audit_results/'
    j,c=(rows(z,root+g+'_'+name+'_perhead_626.jsonl') for g in ('jag','cth'))
    ref=rows(z,root+name+'_exact_referee_626heads.jsonl')
    fb=json.loads(z.read(root+name+'_fallback_heads_complete.json'))
    need(len(j)==len(c)==len(ref)==len(set(map(key,j)))==626,'keys')
    need(fb==[r for r in ref if r['final_status']==T2],'tier 2 export')
    cnt=Counter();files={};identical=0
    for a,b,r in zip(j,c,ref):
        f,h=key(a)
        need((a['machine'],b['machine'])==GPU and a==dict(b,machine=GPU[0]),'machine pair',f,h)
        need(set(r)-set(a)=={'rkv_sha256','desktop_exact_referee','delivered_z64le_sha256'} and
            all(r.get(k)==val for k,val in a.items()),'referee join')
        need(re.fullmatch('[0-9a-f]{64}',r['rkv_sha256']) and
            files.setdefault(f,r['rkv_sha256'])==r['rkv_sha256'],'RKV identity')
        need(r['engine']=='V'+v+('-Spectral' if new else '-Audit') and r['fmt']=='BF16'
            and f.endswith(f"_T{r['T']}_L{r['layer']:02d}.rkv") and r['delivered'] is True,'tags')
        out=r['delivered_f64_hex']
        need(sha(vec(out))==r['delivered_z64le_sha256'],'output digest')
        need(all(struct.pack('>d',struct.unpack('>f',bytes.fromhex(s[:4]+'0000'))[0]).hex()==w
              for w in out for s in [struct.pack('>f',struct.unpack('>d',bytes.fromhex(w))[0]).hex()]),'BF16')
        phi=r['desktop_exact_referee']
        need(phi['status']=='PASS' and phi['bits']==64 and re.fullmatch('[0-9a-f]{64}',phi['interval_sha256']),'recorded vote')
        status=r['final_status'];cnt[status]+=1
        need(0<=r['gpu_active_pages']<=r['gpu_total_cold_pages'] and r['gpu_tier'] in (0,1),'GPU metadata')
        need(status==((ST0,ST1)[r['gpu_tier']] if r['gpu_certified'] else T2),'route')
        if status==ST0:need(r['gpu_active_pages']==0,'instant')
        if r['gpu_certified']:
            need(vec(r['nominal_f64_hex'])==vec(out),'GPU nominal alias')
            identical+=1
        if new:
            need('gpu_budget' not in r and 'cpu_b5_budget' not in r,'no per-head budgets expected')
        else:
            bgt=r['gpu_budget']
            test=(11*F(bgt['E_total_hi'])<=F(bgt['h_norm_lo'])) if v=='72.3' else (F(bgt['K_hi'])<=F(bgt['rhs_lo']))
            need(test==r['gpu_certified'] and not r['gpu_poisoned'] and
                r['cpu_b5_attempted']==r['cpu_b5_certified']==(status==T2) and
                not r['cpu_kulisch_attempted'] and not r['cpu_kulisch_certified'],'logged budget vs decision')
            if status==T2:cpu(r)
    need(len(files)==len(set(files.values()))==44,'files')
    fbd=defaultdict(list)
    for r in fb:fbd[r['file']].append(r['head'])
    return ref,dict(route_counts=dict(cnt),recorded_votes_PASS_64bits=len(ref),
         recomputed_delivered_vector_hashes=len(ref),bit_equal_delivered_words_between_devices=64*len(j),
         GPU_nominal_copies_of_delivered=identical,per_head_GPU_budget_decision_checks=0 if new else len(j),
         CPU_charge_and_gate_checks=0 if new else len(fb),fallback_heads=dict(fbd),
         reconstructed_digest=digest(j,new),RKV_hash_labels=len(files))

def perf(files,old):
    def ratio(sub):
        den='hbm_dense_fast_bf16_p50_ms' if old else 'hbm_dense_fast_p50_ms'
        test='hbm_v72_3_v3_p50_ms' if old else 'hbm_v72_4_p50_ms'
        pairs=[(f[den],f[test]) for f in sub]
        a=sum(x for x,y in pairs);b=sum(y for x,y in pairs)
        return dict(dense_ms=round(a,7),candidate_ms=round(b,7),dense_over_candidate=round(a/b,7),
                    wins=sum(x>y for x,y in pairs),files=len(sub),batch=sorted(set(f['B_seq'] for f in sub)))
    all44=ratio(files)
    qwen=ratio([r for r in files if r['T']==32772])
    tier2=ratio([r for r in files if r.get('t2_cert',r.get('t2_esc'))])
    return dict(all_files=all44,seven_32K=qwen,files_with_T2=tier2,
        projected_32K_only_switch_dense_over_mixed=round(all44['dense_ms']/(all44['dense_ms']-qwen['dense_ms']+qwen['candidate_ms']),7))

def summary(v,caps,data,result,g):
    old=v=='72.3';new=v=='72.4.1';alias='v'+v.replace('.','_')
    if new:
        docs=[json.loads(caps[0].read('results_v72_4_1/'+g+'_real_llm_bf16.json'))]
    else:
        base=caps[2] if old else caps[1]
        docs=[json.loads(caps[0].read('audit_results/'+g+'_'+alias+'_audit_sum.json')),
              json.loads(base.read('results/'+g+('_real_llm_eval.json' if old else '_real_llm_bf16.json')))]
    by=defaultdict(list)
    for r in data:by[r['file']].append(r)
    totals=[]
    for doc in docs:
        need(doc['summary']['cross_gpu_digest_hex']==result['reconstructed_digest'],'digest',v,g)
        need({f['file'] for f in doc['files']}==set(by) and len(doc['files'])==44,'file labels')
        stats=Counter()
        for f in doc['files']:
            q=by[f['file']]
            h,k=f['H_q'],f['H_kv']
            gqa=h//k;P=f['cold_pages' if old else 'P_cold']
            need([r['head'] for r in q]==list(range(h)) and h==k*gqa and
                all(r['T']==f['T']==P*128+(4 if old else 132) and r['gpu_total_cold_pages']==P for r in q),'shape')
            nt=Counter(r['final_status'] for r in q)
            need((nt[ST0],nt[ST1],nt[T2])==(f['s0_instant'],f['s1_cert'],f['t2_cert' if new else 't2_esc']),'route total')
            head=sum(P-r['gpu_active_pages'] for r in q if r['gpu_certified'])
            pct=f['per_head_skip_pct' if old else 'cold_hSkip_pct']
            need(abs(head*100/(P*h)-pct)<0.0001,'heads')
            pct=f['phys_gqa_kv_skip_pct' if old else 'cold_kvSkip_pct']
            S=round(pct*P*k/100)
            need(abs(S*100/(P*k)-pct)<0.0001,'physical')
            stats.update(head_skipped=head,head_cold=P*h,physical_mask_skipped=S,physical_cold=P*k,
                         all_physical=k*((f['T']-4)//128),all_head=h*((f['T']-4)//128))
            # In a GQA group, only active counts are recorded. Its mask union
            # ranges from the largest member count to the capped sum of counts.
            # Eliminate full groups read by CPU fallback, using the shared file
            # skip total to constrain the remaining groups.
            lo=[0,0];hi=[0,0]
            for j in range(k):
                group=q[j*gqa:(j+1)*gqa]
                affected=any(r['final_status']==T2 for r in group)
                active=[r['gpu_active_pages'] for r in group]
                lo[affected]+=max(0,P-sum(active));hi[affected]+=P-max(active)
                stats['groups_read_by_fallback']+=int(affected)
            low=max(lo[0],S-hi[1]);high=min(hi[0],S-lo[1])
            need(low<=high,'physical overlap')
            stats.update(after_cpu_lo=low,after_cpu_hi=high)
        totals.append(stats)
    need(totals[0]==totals[-1],'aggregate difference')
    return totals[0],perf(docs[-1]['files'],old)

def compare(a,b):
    need(list(map(identity,a))==list(map(identity,b)),'cross-version keys')
    nt=Counter();changed_cpu=[]
    for x,y in zip(a,b):
        p,q=x['final_status'],y['final_status']
        nt[p+' -> '+q]+=1
        if p!=q and T2 in (p,q):changed_cpu.append([x['file'],x['head'],p,q])
        same=x['delivered_f64_hex']==y['delivered_f64_hex']
        need(same==(x['desktop_exact_referee']['interval_sha256']==y['desktop_exact_referee']['interval_sha256']),'vote change')
    return dict(transitions=dict(nt),changed_CPU_routes=changed_cpu,
                unchanged_vectors=sum(x['delivered_f64_hex']==y['delivered_f64_hex'] for x,y in zip(a,b)))

def run():
    need(len(sys.argv)==5,'need new ZIP, sidecar, prior Cobalt ZIP and Desktop referee ZIP')
    blobs=[Path(p).read_bytes() for p in sys.argv[1:]]
    need(tuple(map(sha,blobs))==PINS and blobs[1].decode().split()[0]==PINS[0],'archive bindings')
    new,prev,desktop=[ZipFile(BytesIO(blobs[i])) for i in (0,2,3)]
    prior=ZipFile(BytesIO(desktop.read(next(p for p in desktop.namelist() if p.endswith('Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28.zip')))))
    inventory=dict(cobalt_7241=check_zip(new),cobalt_724=check_zip(prev),cobalt_723_nested=check_zip(prior),
        desktop=check_zip(desktop,'Lantern-Desktop-Exact-Referee.1/'),
        checkpoint_000013=check_zip(new,'.astralis/lantern-v72-closure/000013/',False))
    output=dict(sha256=PINS,manifest_entries=inventory,real_V72='HOLD',tolerance='1/10',
        independent_real_RKV_accuracy='PENDING_RAW_BYTES')
    source={}
    for v in ('72.3','72.4','72.4.1'):
        data,res=inspect(new,v);source[v]=data
        by_gpu=[summary(v,(new,prev,prior),data,res,g) for g in ('jag','cth')]
        stats=by_gpu[0][0]
        need(stats==by_gpu[1][0] and stats['all_physical']==10656 and stats['all_head']==64992,'GPU masks')
        res['pages']=dict(stats)
        res['HBM']={k:q[1] for k,q in zip(('jag','cth'),by_gpu)}
        output[v]=res
    output['comparisons']={a+' -> '+b:compare(source[a],source[b]) for a,b in combinations(source,2)}
    output['distinct_input_output_pairs']=len({(identity(r),r['delivered_z64le_sha256']) for data in source.values() for r in data})
    names={r['file'] for r in source['72.4.1']}
    need(not any(Path(n).name in names for z in (new,prev,prior,desktop) for n in z.namelist()),'new real input present')
    return output

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
