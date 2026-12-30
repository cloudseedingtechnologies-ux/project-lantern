"""Offline source review. Python 3.10+, standard library. No archive code is imported.
Usage: python3 -I -B check.py /path/to/crew
Without a directory, print the self-contained width witness only.
"""
import collections, functools, hashlib, json, math, operator, sys, zipfile
from pathlib import Path
from fractions import Fraction as F

T4 = 'Lantern_V72_6_Colab_Tesla_T4_Qwen7B_D128_Receipts_20261228T082014Z.zip'
CAR = 'Lantern_W142_1R5_V2_8_Audit_And_V2_9_Fixed_Cost_Sign_Package.zip'
T4HASH = '013a1c9feadc0c2276d07106a49c70371cc417dbe8dbdd21df19592c63075957'
CARHASH = '627749f398fe99c996fd810ea34469b64003d641a4b0661f39fd28731a11c9c3'
def check(ok, what):
    if not ok:
        raise ValueError(what)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def audit_zip(path, expected):
    check(sha(path.read_bytes()) == expected, path.name)
    with zipfile.ZipFile(path) as z:
        files = {n:z.read(n) for n in z.namelist()}
        check(len(files) == len(z.namelist()), 'duplicate member')
    manifest = files.pop('SHA256SUMS').decode().splitlines()
    pairs = dict(reversed(line.split(None,1)) for line in manifest)
    check(len(manifest) == len(files) and pairs == {k:sha(v) for k,v in files.items()}, 'manifest')
    return files, dict(file=path.name, sha256=expected, verified_payloads=len(files))

def primitive(p):
    p = list(p)
    while p and not p[-1]:
        p.pop()
    if not p:
        return []
    content = math.gcd(*p) * (1 if p[-1]>0 else -1)
    return [x//content for x in p]

def gcd_trace(p):
    """Instrument each primitive pseudo-division cancellation, including pre-content widths."""
    a = primitive(p)
    b = primitive([j*a[j] for j in range(1,len(a))])
    trace = []
    width = lambda xs: max(map(int.bit_length,xs),default=0)
    while b:
        r = a
        group = []
        while len(r) >= len(b):
            common = math.gcd(r[-1], b[-1])
            u, v = b[-1]//common, r[-1]//common
            lhs = [u*x for x in r]
            rhs = [0]*(len(r)-len(b)) + [v*x for x in b]
            raw = [x-y for x,y in zip(lhs,rhs)]
            r = primitive(raw)
            group.append([width(lhs+rhs), width(raw), width(r)])
        trace.append(dict(divisor_degree=len(b)-1, cancellations=group, remainder_bits=width(r)))
        a,b = b,r
    return a, trace

def width_witness():
    # Values in BF16 subnormal units. One token in each bin, all other coordinates zero.
    vals = [1<<133, 3<<131, 1,2,3,4,5]
    z = 1<<131
    # exp(j/2^149) in [1, A/(A-6)], j<=6, by comparison with a geometric series.
    # Also covers a normalized positive weight error <= 2^-900 in either direction.
    A = 1<<149
    lo,hi = 1-F(1,1<<900), F(A,A-6)+F(1,1<<900)
    m = F(sum(vals),7)
    check(z-(1<<122) < m*lo/hi <= m*hi/lo < z+(1<<123), 'nearest 1/4')
    p = [sum(x*y - 100*(x-z)*(y-z)
             for i,x in enumerate(vals) for j,y in enumerate(vals) if i+j==k)
         for k in range(13)]
    g,trace = gcd_trace(p)
    rows = [a for t in trace for a in t['cancellations']]
    peaks = list(map(max,zip(*rows)))
    check(g==[1] and peaks == [11472,11467,7557], 'GCD witness')
    return dict(model='seven bins, one token per bin, 64 coordinates, T=1',
                coordinate0_bf16_hex=['3f80','3f40','0001','0002','0003','0004','0005'],
                other_coordinates='all zero', proposal0_bf16_hex='3e80',
                coefficient_units='2^-266', margin_coefficients_ascending=list(map(str,p)),
                gcd=g, columns=['product_bits','subtraction_bits','primitive_bits'], peaks=peaks,
                first_cancellation_exceeding_2560=next(i for i,r in enumerate(rows,1) if max(r)>2560),
                max_completed_remainder_bits=max(t['remainder_bits'] for t in trace), trace=trace)

def check_t4(root):
    files,info = audit_zip(root/T4,T4HASH)
    check((root/(T4+'.sha256')).read_text().split()==[T4HASH,T4], 'sidecar')
    sname = next(k for k in files if k.startswith('SUMMARY_'))
    check((root/sname).read_bytes()==files[sname], 'detached summary')
    info.update(sidecar=True, detached_summary=True)
    load = lambda prefix:json.loads(next(v for k,v in files.items() if k.startswith(prefix)))
    summ = load('SUMMARY_')
    report = load('v72_6_')
    data = report['summary']
    table = load('qwen7b_d128_L_n')
    affine = load('qwen7b_d128_v26')
    check(summ['qwen7b_d128_L_n_scaling']==table and summ['qwen7b_v26_affine_rope_study']==affine,
          'scaling and affine summaries')
    check(affine['model']==table['model']=='Qwen/Qwen2.5-3B-Instruct' and
          report['gpu']==summ['gpu']=='Tesla T4' and summ['sm_arch']=='sm_75', 'metadata')
    check('HOLD' in summ['real_v72_gate'], 'custody')
    heads = [json.loads(line) for line in files['perhead_qwen7b_le32k.jsonl'].splitlines()]
    status = {0:'STAGE0_CERT',1:'STAGE1_CERT',15:'TIER1_5_GPU_FP32_RESCUE_CERT'}
    layers = [0,8,17,26,35]
    lengths = [4100,8196,16388,32772]
    expected = {(t,l,h) for t in lengths for l in layers for h in range(16)}
    check(len(heads)==320 and {(r['T'],r['layer'],r['head']) for r in heads}==expected, 'head grid')
    ties = []
    groups = collections.defaultdict(list)
    for r in heads:
        T,l,h = r['T'],r['layer'],r['head']
        check(r['file']==f'qwen2_5-3b-instruct_needle_haystack_T{T}_L{l:02}.rkv' and
              r['machine']=='Tesla T4' and r['kv_group']==h//8 and 'D128' in r['engine'], 'head identity')
        tier = r['gpu_tier']
        check(r['delivered'] and r['fmt']=='BF16' and r['gpu_certified'] and
              r['final_status']==status[tier] and r['gpu_t15_fp32_rescue_attempted']==
              r['gpu_t15_fp32_rescue_certified']==(tier==15) and not any(
              r[k+'_attempted'] for k in ('gpu_t2_dekker','cpu_b5','cpu_kulisch')), 'route')
        check(r['gpu_budget']['K_hi']<=r['gpu_budget']['rhs_lo'], 'reported budget')
        mask = int.from_bytes(bytes.fromhex(r['gpu_active_page_mask_hex']),'little')
        cold = r['gpu_total_cold_pages']
        check(mask.bit_length()<=cold and
              (mask.bit_count()==r['gpu_active_pages'] if tier!=15 else
               mask.bit_count()<r['gpu_active_pages']==cold), 'mask')
        r['mask_before'] = mask
        r['mask_final'] = (1<<cold)-1 if tier==15 else mask
        nom,out = r['nominal_f64_hex'],r['delivered_f64_hex']
        check(len(nom)==len(out)==128, 'head dimension')
        for i,(n,y) in enumerate(zip(nom,out)):
            raw = int(n,16)
            # Only ordinary BF16-range normals, 52-7=45 binary64 fraction bits dropped.
            check(897<=((raw>>52)&2047)<=1150, 'normal range')
            q,rem = divmod(raw,1<<45)
            if rem == 1<<44:
                ties.append(dict(T=T,layer=l,head=h,coordinate=i,nominal=n,delivered=y))
            q += int(rem>1<<44 or (rem==1<<44 and q%2==1))
            check(q<<45==int(y,16),'BF16 round-to-nearest-even')
        groups[r['file']].append(r)
    D,L,S = 'hbm_dense_fast_p50_ms','hbm_v72_5_incl_gput2_p50_ms','one_time_seal_ms'
    fs = report['files']
    check(len(fs)==20 and {f['file'] for f in fs}==set(groups), 'layer grid')
    for f in fs:
        group = groups[f['file']]
        cold = f['P_cold']
        check((f['H_q'],f['H_kv'],f['B_seq'])==(16,2,16) and
              all(r['gpu_total_cold_pages']==cold and r['T']==f['T'] for r in group),'shapes')
        tiers = collections.Counter(r['gpu_tier'] for r in group)
        check([tiers[k] for k in (0,1,15)]==[f[k] for k in ('s0_instant','s1_cert','t15_gpu_fp32_rescue_cert')]
              and not (f['sound_violations'] or f['refused'] or f['t2_gpu_dekker_cert']), 'per-file totals')
        def skips(key):
            return sum(cold-functools.reduce(operator.or_,(r[key] for r in group if r['kv_group']==k)).bit_count()
                       for k in range(2))
        f['pre'] = skips('mask_before')
        f['post'] = skips('mask_final')
        f['hs'] = sum(cold-r['gpu_active_pages'] for r in group)
        check(f['post']==f['exact_untouched_kv_pages'] and f['common_denom_kv_pages']==2*(cold+1)
              and abs(f['cold_hSkip_pct']-100*f['hs']/(16*cold))<0.00006
              and abs(f['cold_kvSkip_pct']-100*f['pre']/(2*cold))<0.00006, 'skip consistency')
    series = []
    for T,row in zip(lengths,table['L_n_table']):
        g = [f for f in fs if f['T']==T]
        total = lambda field:sum((F(str(f[field])) for f in g), F(0))
        d,l,s = [total(k)/len(g) for k in (D,L,S)]
        cost = s/(d-l) if d>l else None
        scale = [row[k] for k in ('C_arith_dense_p50_ms','C_arith_lantern_p50_ms','speedup_vs_dense')]
        check(row['T']==T and all(abs(float(x)-v)<=.00051 for x,v in zip([d,l,d/l],scale))
              and abs(float(s)-row['C_update_omp_seal_ms_mean'])<=.0051, 'layer means')
        tiers = [int(total(k)) for k in ('s0_instant','s1_cert','t15_gpu_fp32_rescue_cert')]
        check(tiers==[row['tiers'][k] for k in ('S0','S1','T15_GPU')], 'tiers')
        series.append(dict(T=T,counts_S0_S1_T15=tiers,dense_mean_p50_ms=float(d),
              lantern_mean_p50_ms=float(l),ratio_of_sums=float(d/l),layers_faster=sum(f[D]>f[L] for f in g),
              seal_mean_ms=float(s),first_strict_win_same_seal_batch_calls=math.floor(cost)+1 if cost else None,
              savings_per_call_ms=float(d-l), exact_untouched=int(total('post')),
              denominator=int(total('common_denom_kv_pages')), max_reported_rel_error=max(f['max_true_rel_err'] for f in g)))
    check(len(series)==4 and data['max_true_rel_err']==max(f['max_true_rel_err'] for f in fs), 'peak error')
    cold = sum(f['P_cold'] for f in fs)
    kv = [sum(f['post'] for f in fs),sum(f['common_denom_kv_pages'] for f in fs)]
    check(kv==[data['exact_untouched_kv_pages_after_all_t2'],data['common_denom_kv_pages']], 'exact pages')
    ab = []
    for case in ['real_escalated_layer','real_32772_L00_q3p5x_fp64_stress']:
        ta,va = [load('exp_ab_'+case+'_'+mode) for mode in ['taylor','v26table']]
        t,v = ta['files'][0],va['files'][0]
        digest = va['summary']['cross_gpu_digest_hex']
        check(digest==ta['summary']['cross_gpu_digest_hex'] and digest and t['file']==v['file']
              and t['B_seq']==v['B_seq'] and t['t2_gpu_dekker_cert']==v['t2_gpu_dekker_cert'],'A/B pairing')
        ab.append(dict(case=case,B=v['B_seq'],t2=v['t2_gpu_dekker_cert'],matched_digest=digest,
                  dense_ms=v[D],taylor_ms=t[L],v26_ms=v[L],taylor_over_v26=t[L]/v[L],v26_over_dense=v[L]/v[D]))
    log = files['ptxas_d128_Tesla_T4_sm_75.log'].decode()
    check(log.count("for 'sm_75'")==log.count("0 bytes spill stores, 0 bytes spill loads")==9, 'ptxas')
    g1 = load('g1_d128_tay')
    check(g1==load('g1_d128_v26') and load('centroid')['all_pass'],'G1 and centroid')
    for tool in ('memcheck','initcheck','racecheck'):
        pre = 'san_d128_'+tool
        check(json.loads(files[pre+'.json'])==g1 and b'0 errors' in files[pre+'.log'],'sanitizer')
    return dict(source=info, model=table['model'], GPU='Tesla T4 sm_75', layers=layers, B=16,
          D=128,Hq=16,Hkv=2,head_rows=len(heads),RNE_coordinates=128*len(heads),ties=ties,
          head_skips=[sum(f['hs'] for f in fs),16*cold], KV_before_rescue=[sum(f['pre'] for f in fs),2*cold],
          exact_KV_common_denom=kv,reported_violations=data['total_sound_violations'],
          reported_refusals=data['refused_heads'], max_reported_rel_error=data['max_true_rel_err'],
          by_length=series, separate_FP64_AB=ab, affine_report_only=affine,
          G1=g1,zero_spill_kernels=9,sanitizer_logs_zero_errors=3,
          gate=summ['real_v72_gate'])

def exp_bounds(z,m):
    """For 0<z<=1 the tail above order m is below (z^m/m!)/m."""
    term=s=F(1)
    for i in range(1,m+1):
        term*=z/i
        s+=term
    return s,s+term/m

def hermite_bounds(records):
    """Conservative integer interval checks for the listed (d,n,z,p) only. See NOTES.md."""
    B=1<<144
    def ln0(num,den):
        # 1 <= num/den <= 2. Truncate after 64 terms, atanh argument <= 1/3.
        check(den<=num<=2*den,'log range')
        a,b=num-den,num+den
        lo=sum((2*B*a**k)//(k*b**k) for k in range(1,128,2))
        return lo,lo+65
    l2,u2=ln0(2,1)
    @functools.lru_cache(None)
    def ln(x):
        k=x.bit_length()-1
        l,h=ln0(x,1<<k)
        return l+k*l2,h+k*u2
    def logfac(x):
        if x<16:
            return ln(math.factorial(x))
        l,h=ln(x)
        # Stirling bounds, 6 < 2 pi < 7, remainder between 0 and 1/(12x).
        lo=((2*x+1)*l+ln(6)[0])//2-x*B
        hi=((2*x+1)*h+ln(7)[1]+1)//2-x*B+B//(12*x)+1
        return lo,hi
    ticks={'T_eq_1_page8_tick':(1,1<<149),'T_eq_2pow149_X_eq_e':(1,1),
           'anchor_t_1_2':(1,2),'anchor_t_1_4':(1,4),'anchor_t_3_4':(3,4)}
    verified=[]
    for key,(u,A) in ticks.items():
        for d in (1,6,12):
            entry=records[key]['deg_'+str(d)]
            n,p=entry['n_order'],entry['zero_gap_p_max_bits']
            check(n>=4, 'integral bound')
            rem=601*u2+ln(d)[1]+(d*u*B+A-1)//A+n*(
                ln(math.factorial(d))[1]-2*l2+(d+1)*ln(u)[1]-ln(A)[0])-logfac(n-1)[0]
            phi=d*n*ln(A)[1]+logfac((d+1)*n)[1]-logfac(n-1)[0]+n*ln(math.factorial(d+1))[1]
            check(rem < -u2 and phi < (p-602)*l2, 'precision insufficient')
            verified.append(dict(z=key,d=d,n=n,p=p))
    return verified

def check_carbon(root):
    files,info=audit_zip(root/CAR,CARHASH)
    data=json.loads(next(v for k,v in files.items() if k.startswith('452_')))
    for rec in data['deliverables_449_450_451_453']:
        raw=files[rec['filename']]
        check(rec['sha256']==sha(raw) and rec['bytes']==len(raw),'Carbon receipt inventory')
    rows=list(data['cohorts'].values())
    counts={k:sum(r[k] for r in rows) for k in
            ('n','feas','infeas','v27_feas','atlas_feas','v28poly_feas','v29_feas','v29_cert_infeas')}
    counts['hold']=counts['n']-counts['v29_feas']-counts['v29_cert_infeas']
    check(counts['n']==8980 and counts['hold']==2 and all(r['n']==r['feas']+r['infeas'] for r in rows),'cohorts')
    coeff=list(map(int,data['lll_7bin_same_cell_obstruction']['pinned_coeffs_a0_to_a6']))
    lo,hi=exp_bounds(F(1),320)
    low=sum(c*(lo if c>=0 else hi)**i for i,c in enumerate(coeff))
    high=sum(c*(hi if c>=0 else lo)**i for i,c in enumerate(coeff))
    check(F(1,1<<1276)<low<=high<F(1,1<<1275),'seven-bin residual sign')
    anchors=data['v2_8_analytic_audit']['farey_2pow160_anchors']
    for j in range(1,5):
        rec=anchors[f't_{j}_4']
        p,q,r,s=(int(rec[k]) for k in 'pqrs')
        a,b=exp_bounds(F(j,4),100)
        check(F(p,q)<a<=b<F(r,s) and r*q-p*s==1 and 0<max(q,s)<=1<<160<q+s,'anchor')
    check(next(k for k in range(320) if (p<<k)//q!=(r<<k)//s)==315,'dyadic split')
    checks=hermite_bounds(data['hermite_type2_simultaneous_determinant_zero_gap_bounds']['bounds_by_query_tick'])
    return dict(source=info, reported_cohort_sums=counts,reported_contact_cohort=data['cohorts']['unseen_nonradial_96'],
                reported_peak_evaluation_bits=max(r['max_lane_bits'] for r in rows),
                independent_anchor_checks=4,first_split_t1=315,
                independent_seven_bin_residual='2^-1276 < residual < 2^-1275',
                sufficient_absolute_monomial_precision_checks=checks)

if __name__=='__main__':
    result={'independent_width_witness':width_witness()}
    if len(sys.argv)==2:
        root=Path(sys.argv[1])
        result.update(T4=check_t4(root),Carbon=check_carbon(root))
    else:
        check(len(sys.argv)==1, 'pass one directory or no arguments')
    print(json.dumps(result,indent=2,sort_keys=True))
