"""Read one pinned V72.3 evidence ZIP as data only. Use an absent output path."""
from fractions import Fraction as F
from pathlib import Path
import hashlib, io, json, math, os, re, struct, sys, zipfile

ZIP = '66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90'
CU = 'gpu_v72_3/lantern_v72_3_gpu.cu'
def sha(b):
    return hashlib.sha256(b).hexdigest()

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def inspect(blob):
    check(sha(blob) == ZIP, 'wrong V72.3 archive')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        check(len(set(names)) == len(names) == 97, 'member set')
        parts = {k:z.read(k) for k in names}
    hashes = {k:sha(v) for k,v in parts.items()}
    inventory = parts['SHA256SUMS'].decode('ascii').splitlines()
    check(len(inventory) == 96 and
          {s[66:]:s[:64] for s in inventory} == {k:h for k,h in hashes.items() if k!='SHA256SUMS'}, 'inventory')
    check(hashes[CU]=='d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7', 'source')
    src = parts[CU].decode().splitlines()
    for n,phrase in {
        1817:'Z += w[t]',1825:'out_y[c] += p *',1953:'fmt < 3',1954:'fb < 2',
        1987:'++fp64_t3_esc',1988:'if (fb != 0)',1991:'run_verified_refinement_head_b5',
        2003:'expect_refuse_always && final_cert',2010:'0.10 * std::sqrt(cnorm) + 1e-12',
        2013:'(!final_cert && cpu_ok) ++fp64_cpu_match',2016:'&final_z[0]',
        2091:'rel <= 0.10 + 1e-12',2093:'++bf16_sound_ok',2095:'ho.active_pages',
        2225:'rel > 0.10 + 1e-12',2226:'ho.active_pages',2237:'run_fast_certified_head_b5',
        2247:'b5_ok = true; used_kul = true',2252:'++f_t2',2253:'if (b5_ok)',
        2259:'rel > 0.10 + 1e-12',2261:'used_kul ? 3 : 2'
    }.items():
        check(phrase in src[n-1], 'reviewed source line %d'%n)
    fp = [x.strip() for x in src if 'add_fp64("' in x]
    bf = [x.strip() for x in src if x.strip().startswith('bf16_attacks.push_back(')]
    mandatory = [x.split('"')[1] for x in fp if ', true)' in x]
    bf_mandatory = [x.split('"')[1] for x in bf if ', true}' in x]
    check((len(fp),len(mandatory),len(bf),len(bf_mandatory))==(12,3,6,2), 'fixture matrix')
    m = json.loads(parts['real_kv_capture/real_kv_manifest.json'])
    inputs = {r['file']:r for r in m['records']}
    check(len(inputs)==len(m['records'])==m['total_files']==44, 'manifest file keys')
    raw = {v['sha256'] for v in inputs.values()}
    check(len(raw)==44 and all(re.fullmatch('[a-f0-9]{64}',d) for d in raw), 'RKV identifiers')
    check(not raw.intersection(hashes.values()) and not any(k.endswith('.rkv') for k in parts), 'changed raw scope')
    fields = 'file T H_q H_kv cold_pages s0_instant s1_cert t2_esc t3_esc per_head_skip_pct phys_gqa_kv_skip_pct mean_entropy_bits mean_sink_mass max_true_rel_err sound_violations'.split()
    terms = 's0_instant s1_cert t2_esc t3_esc'.split()
    observations = {}
    normalized = []
    for tag in ('jag','cth'):
        gname = 'results/'+tag+'_g1_adversarial.json'
        rname = 'results/'+tag+'_real_llm_eval.json'
        g = json.loads(parts[gname])
        r = json.loads(parts[rname])
        summary = r['summary']
        check(g['fp64_total_calls']==72 and g['fp64_tier2_gpu_certified']==54 and
              g['fp64_tier3_cpu_escalated']==18 and g['fp64_cpu_parity_matches']==72 and
              g['bf16_attack_calls']==g['bf16_sound_pass']==18 and
              g['fp64_false_accepts']==g['bf16_false_accepts']==g['total_false_accepts']==0, 'G1 counters')
        rows = r['files']
        check(len(rows)==44 and {a['file'] for a in rows}==set(inputs), 'manifest/report join')
        for a in rows:
            item = inputs[a['file']]
            check(all(item[k]==a[k] for k in ('T','H_q','H_kv','cold_pages')), 'shape')
            check(sum(a[k] for k in terms)==a['H_q'] and a['sound_violations']==0, 'file counters')
        totals = [sum(a[k] for a in rows) for k in terms]
        check(totals==[0,611,15,0]==[summary[k] for k in
              ['s0_instant_heads','s1_active_fp32_heads','t2_fp64_escalated_heads','t3_cpu_kulisch_heads']], 'tiers')
        check(sum(totals)==summary['total_real_heads']==m['total_real_heads']==626 and
              summary['total_sound_violations']==0 and r['deliv_fmt']==2 and
              max(a['max_true_rel_err'] for a in rows)==summary['max_true_rel_err'], 'summary')
        normalized.append([{k:a[k] for k in fields} for a in rows])
        observations[tag]=dict(files=len(rows),g1_receipt=g,real_summary=summary,
            t2_counts_by_file={a['file']:a['t2_esc'] for a in rows if a['t2_esc']},
            g1_receipt_sha256=hashes[gname],real_receipt_sha256=hashes[rname])
    check(normalized[0]==normalized[1] and observations['jag']['g1_receipt']['cross_gpu_digest_hex']==
          observations['cth']['g1_receipt']['cross_gpu_digest_hex'] and
          observations['jag']['real_summary']==observations['cth']['real_summary'], 'receipt agreement')
    evidence = dict(scope='Producer text and receipts. No execution or validation of head values.',
        original_zip_sha256=ZIP,archive_members=len(names),inventory_hashes=len(inventory),
        source_sha256=hashes[CU],raw_files_present=0,rkv_manifest_bytes=sum(q['bytes'] for q in inputs.values()),
        comparison_fields=fields,field_agreements=len(fields)*len(normalized[0]),records=observations,
        mandatory_fp64_refusals=mandatory,mandatory_bf16_refusals=bf_mandatory)
    # Each prescribed FP64 refusal consumes a non-T2 result if the FA count really is zero.
    refusals = len(mandatory)*3*2
    check(refusals==g['fp64_tier3_cpu_escalated'], 'mandatory saturation')
    # Deduced from summaries and source. This does not invert or interpret a digest as a transcript.
    inferred = dict(scope='Per receipt, conditional on cited source and counters describing the same run.',
        g1_fp64=dict(deliveries=72-refusals,refusals=refusals,
                    disabled_fallback_nonattempts=refusals//2,enabled_fallback_attempts=refusals//2,
                    successful_fallbacks=0),
        g1_bf16=dict(required_refusals=len(bf_mandatory)*3,other_calls_unresolved_by_counters=18-len(bf_mandatory)*3),
        head_eval=dict(reported_s1=totals[1],unresolved_t2=totals[2],
            possible_delivery_counts_from_counters=[sum(totals)-totals[2],sum(totals)],
            unresolved_files=len(observations['jag']['t2_counts_by_file'])))
    return evidence, inferred

def bf16_word(x):
    b = struct.pack('>f', x)
    check(b[2:]==b'\0\0' and F(struct.unpack('>f',b)[0])==F(x), 'value not exact BF16')
    return b[:2].hex()

def controls():
    check(sys.float_info.radix==2 and sys.float_info.mant_dig==53 and
          sys.float_info.rounds==1, 'requires binary64 nearest')
    # T=132. Q and K zero, values along e0 only, unspecified V entries zero.
    # Scores vanish, exp(0)=1, uniform exact probability 1/132.
    def compare(tag, values, proposed, host_pass, exact_pass):
        ref = sum(map(F,values),F())/132
        z = F(proposed)
        exact = 10*abs(z-ref)<=abs(ref)
        host = 0.
        for v in values:
            host += (1./132)*float(v)
        norm = math.sqrt(host*host)
        err = float(z)-host
        score = math.sqrt(err*err)/(norm if norm>0 else 1.)
        accepted = score<=0.10+1e-12
        check((accepted,exact)==(host_pass,exact_pass),tag)
        return dict(test=tag,values_bf16=[bf16_word(v) for v in values],proposed_bf16=bf16_word(z),
                    true_target=str(ref),actual_relative_error=str(abs(z-ref)/abs(ref)) if ref else None,
                    true_one_tenth=exact,modeled_reference=host.hex(),modeled_score=score.hex(),
                    modeled_no_violation=accepted)
    d = F(1,2**30)
    tiny = F(1,2**60)
    grid = [
        compare('inside',[1320,d],11,True,True),
        compare('boundary',[1320],11,True,True),
        compare('slack',[1320,-d],11,True,False),
        compare('far',[1320],12,False,False),
        compare('zero_ok',[],0,True,True),
        compare('zero_wrong',[],F(1,16),True,False),
        compare('cancel_then_small',[1,-1,tiny],0,False,False),
        compare('small_then_cancel',[1,tiny,-1],0,True,False),
        compare('small_then_cancel_legal',[1,tiny,-1],F(1,128*2**60),True,True)]
    check(F(grid[2]['actual_relative_error'])-F(1,10)==F(11,14173392076790),'slack margin')
    check(grid[6]['true_target']==grid[7]['true_target'] and
          grid[7]['modeled_reference']=='0x0.0p+0' and grid[8]['actual_relative_error']=='1/32', 'cancellation')
    y,candidate_cpu,candidate_gpu = F(1),F(35,32),F(19,16)
    check(10*abs(candidate_cpu-y)<=y and 10*abs(candidate_gpu-candidate_cpu)<=candidate_cpu and
          10*abs(candidate_gpu-y)>y,'CPU proxy control')
    return dict(scope='Synthetic evaluator tests only. No producer deliveries.',
                shape='132 uniform tokens, Q and K zero, 64 dimensions, e0 only, sequential V prefix then zeros',
                uniform_controls=grid,
                g1_proxy=dict(true_target=str(y),cpu=str(candidate_cpu),gpu=str(candidate_gpu),
                      cpu_within_tolerance=True,accepted_by_cpu_comparison=True,gpu_within_tolerance=False,
                      gpu_true_relative_error=str(abs(candidate_gpu-y)/y)))

def main():
    if len(sys.argv)!=3:
        raise SystemExit('usage: python3 -IBS check.py ZIP NEW-OUTPUT-DIR')
    os.umask(0o077)
    src,dst = map(Path,sys.argv[1:])
    check(not dst.exists() and not dst.is_symlink(), 'output must be absent')
    evidence,conditional = inspect(src.read_bytes())
    tests = controls()
    dst.mkdir(mode=0o700)
    for name,record in [('receipts',evidence),('conditional',conditional),('synthetic',tests)]:
        data = (json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
        file = dst/(name+'.json')
        with file.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        check(file.read_bytes()==data, 'reread mismatch')

if __name__=='__main__':
    main()
