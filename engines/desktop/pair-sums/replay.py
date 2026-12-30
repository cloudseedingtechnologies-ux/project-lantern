"""Offline replay, always into a fresh private directory. No producer code is run."""
import argparse,hashlib,json,os,sys,tempfile,gzip,subprocess,stat,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN='7592f8e063821b3bbb3d482d453a16bd3073ee0c6060a8799f018b3baa9e9b10'
def need(ok,why):
    if not ok:raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def manifest(p,base,complete=False):
    b=p.read_bytes()
    if p.name=='FROZEN.sha256':need(digest(b)==PIN,'policy freeze')
    seen=set()
    for line in b.decode().splitlines():
        h,sep,k=line.partition('  ')
        need(sep and re.fullmatch('[0-9a-f]{64}',h) and not Path(k).is_absolute()
            and all(z not in ('','.','..') for z in k.split('/')) and k not in seen,'manifest member')
        file=base/k
        need(file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(base)
            and digest(file.read_bytes())==h,'digest '+k)
        seen.add(k)
    if complete:
        actual={t.relative_to(base).as_posix() for t in base.rglob('*') if t.is_file() and t!=p}
        need(seen==actual,'use a fresh extraction with no extra files')
    return len(seen)
def data(p):return json.loads(p.read_bytes())
def raw(p):return gzip.decompress(p.read_bytes()) if p.name.endswith('.gz') else p.read_bytes()
def eq(a,b):need(raw(a)==raw(b),'replay difference in '+str(b))
def invoke(script,args=(),expected=None,numpy=False,code=None):
    cmd=[sys.executable,'-IB' if numpy else '-IBS']
    cmd+=['-c',code] if code else [str(ROOT/script)]
    p=subprocess.run(cmd+list(map(str,args)),capture_output=True,cwd=ROOT)
    if p.returncode:
        raise RuntimeError(str(script)+' failed\n'+p.stdout[-700:].decode(errors='replace')+
                           p.stderr[-1400:].decode(errors='replace'))
    if expected:need(p.stdout==(ROOT/expected).read_bytes(),'output differs '+str(script))
    return p.stdout
def check_streams(d,arm):
    for k in ('states.jsonl','decisions.jsonl','witness.jsonl.gz'):
        eq(d/k,ROOT/'decisions'/arm/k)
def oracle(source,out,candidates,full=True):
    args=['--sources',ROOT/'drive','--out',out,'--candidates',candidates,'--seeds',ROOT/'receipts/extension.json']
    if full:args.append('--require-full')
    invoke('independent/oracle.py',args)
def branch_check(scratch,src):
    records=scratch/'decisions';records.mkdir()
    invoke('pair_sum',[src,records/'primary',ROOT/'decisions/primary/witness.jsonl.gz'],
        code="import sys;from pathlib import Path;sys.path.insert(0,'scripts');from pair_sum import pipeline;pipeline(Path(sys.argv[1]),Path(sys.argv[2]),'all',Path(sys.argv[3]),dictionary='base',target=200)")
    check_streams(records/'primary','primary')
    print('Rebuilt 4,032 primary records from the integer witnesses.',flush=True)
    return records

def check_oracle(work,src,records,all_arms):
    if all_arms:
        for arm in ('quick','keep','precision'):
            invoke('scripts/receiver.py',[src,records/arm,'all',arm,ROOT/'decisions'/arm/'witness.jsonl.gz'])
            check_streams(records/arm,arm)
        invoke('study/batch.py',[records,work/'sealed'])
        eq(work/'sealed/decision_lock.json',ROOT/'sealed/decision_lock.json')
        c=work/'sealed/candidates.jsonl'
        print('Matched all four decision streams and their decompressed witnesses.',flush=True)
    else:
        c=work/'primary_candidates.jsonl'
        with c.open('xb') as f:
            for x in map(json.loads,(records/'primary/decisions.jsonl').read_bytes().splitlines()):
                f.write((json.dumps(dict(key=x['key'],hex=x['hex'],variant='primary'),separators=(',',':'),sort_keys=True)+'\n').encode())
    oracle(src,work/'dense',c)
    eq(work/'dense/original.jsonl',ROOT/'dense/original.jsonl')
    expected=(ROOT/'dense/checked.jsonl').read_bytes()
    if all_arms:
        need(expected==(work/'dense/checked.jsonl').read_bytes(),'all dense joins')
        invoke('study/compare.py',[work/'dense',records,ROOT,work/'result'])
        for file in ('scores.json','per_query.jsonl','per_query.csv'):eq(work/'result'/file,ROOT/'result'/file)
    else:
        observed=(work/'dense/checked.jsonl').read_bytes()
        need(observed==b''.join(t for t in expected.splitlines(True) if json.loads(t)['variant']=='primary'),'dense join')
    rows=list(map(json.loads,(work/'dense/checked.jsonl').read_bytes().splitlines()))
    v=[x for x in rows if x['variant']=='primary' and x['key'][0]!='permuted']
    need(len(v)==2880 and sum(x['changed'] for x in v)==119 and all(x['status']=='PASS' for x in rows),
         'wrong outcomes')
    need(max(x['upper_ppq'] for x in v if x['changed'])==2028463630565,'strongest changed error')
    print('Independent dense intervals confirmed all deliveries.',flush=True)

def history(s,src,records):
    v=s/'history';v.mkdir()
    for k in ('main','sensitivity'):
        invoke('scripts/witness.py',[src,v/k,k])
    invoke('scripts/parity.py',[src,ROOT/'history/cobalt_rebuilt.jsonl.gz',v/'canonical'])
    for k in ('main','sensitivity','canonical'):
        eq(v/k/'decisions.jsonl',ROOT/'history'/k/'decisions.jsonl')
    invoke('study/direct.py',[src,s/'direct'])
    for k in ('raw_keep.jsonl','raw_new.jsonl'):eq(s/'direct'/k,ROOT/'direct'/k)
    invoke('study/history.py',['prepare',src,v,s/'direct',s/'histprep'])
    eq(s/'histprep/frozen.json',ROOT/'reports/frozen.json')
    oracle(src,s/'histcheck',s/'histprep/candidates.jsonl',False)
    invoke('study/history.py',['join',src,v,s/'direct',s/'histcheck',records,s/'comparisons'])
    for k in ('same50.jsonl','history.json'):eq(s/'comparisons'/k,ROOT/'comparisons'/k)
    print('Rebuilt the archived proposal baselines, all matched cases and direct CPU comparisons.',flush=True)
def more(s,src,records):
    for sc,receipt in [('proof/check_guards.py','proof/guard_receipt.json'),
                       ('proof/check_spectral.py','proof/spectral_receipt.json'),
                       ('proof/ties/control.py','proof/ties/receipt.json'),
                       ('residualcheck/check.py','residualcheck/receipt.json'),
                       ('review/fill_plan.py','review/fill.json')]:
        invoke(sc,expected=receipt)
    for key in ('claims','pages'):invoke('review/audit_'+key+'.py',['drive'],'review/'+key+'.json')
    for key in ('replay','independent'):
        invoke('exactfit/'+key+'.py',[src,ROOT/'exactfit/tilt240'])
    print('Verified negative controls, fixed-vector witnesses, archival claims and page limits.',flush=True)
    history(s,src,records)
def portfolio(s,src):
    invoke('integration/assemble.py',[src,s/'selected'])
    for name in ('decisions.jsonl.gz','traces.jsonl.gz','states.jsonl','lock.json'):
        eq(s/'selected'/name,ROOT/'integration/run'/name)
    print('Selected the receiver from the input. Its stored proofs and 12,096 output records matched.',flush=True)
    invoke('integration/score.py',[ROOT/'drive',s/'selected',s/'scored'])
    for name in ('summary.json','cases.csv','rows.jsonl.gz'):
        eq(s/'scored'/name,ROOT/'integration/score'/name)
    r=data(s/'scored/summary.json')
    print('Independent full-vector scoring passed. Matched',r['parity'],'order pairs.',flush=True)
    out=r['case_ids']
    return dict(case_ids=out['n'],preserved=out['action']['kept'],replaced=out['action']['replaced'],
        refused=out['action'].get('HOLD',0),paired_orders=r['parity'],effective_inputs=r['effective_inputs']['n'],
        digest=r['lock']['decisions'])

def additional(s,src):
    invoke('masscheck/verify_mass.py',expected='masscheck/mass_receipt.json')
    invoke('folded/controls.py',[src],expected='folded/controls.json')
    invoke('folded/evaluation.py',[s/'folded','--source',src])
    eq(s/'folded/qualification.json',ROOT/'folded/qualification.json')
    print('Matched lossless storage, mass identities and adverse controls.',flush=True)
    expected=data(ROOT/'anglecheck/receipt.json')
    for k,script,items in [('synthetic','controls',[]),('development','audit',[src]),
                ('challenge','audit',[src,'--seeds','confirm/streams.json','--rows','confirm/new'])]:
        actual=json.loads(invoke('anglecheck/'+script+'.py',items))
        need(expected[k]==actual,'independent directional certificate audit '+k)
        print('Checked direction and precision proofs for',k,flush=True)
    invoke('anglecheck/refusals.py',expected='anglecheck/refusals.jsonl')
    invoke('weightedcheck/audit_weighted.py',[src],expected='weightedcheck/receipt.json')
    invoke('weightedcheck/compare_summary.py',expected='weightedcheck/comparison.txt')
    print('Matched all 14,976 weighted proof records using the separate verifier.',flush=True)
    invoke('study/post_eval.py',['prepare',ROOT,s/'postinput'])
    oracle(src,s/'postscore',s/'postinput/candidates.jsonl')
    invoke('study/post_eval.py',['join',ROOT,ROOT,s/'postscore',s/'postresult'])
    for file in ('summary.json','rows.jsonl'):eq(s/'postresult'/file,ROOT/'followup'/file)
    invoke('confirm/development.py',[ROOT/'confirm/seen',s/'postresult',s/'known'])
    for file in ('summary.json','same50.csv'):eq(s/'known'/file,ROOT/'confirm/development'/file)
    invoke('confirm/check.py',[ROOT/'drive',ROOT/'confirm/new',s/'challenge'])
    for file in ('scores.json','rows.jsonl','cases.csv'):
        eq(s/'challenge'/file,ROOT/'confirm/verification'/file)
    print('Recomputed the 50 comparisons and preserved the 23 initial refusals.',flush=True)
    for k,z,arms in [('imbalance','recovery',('repair0','repair4')),('external','dense',('test0','test4','unc0','unc4'))]:
        invoke('weighted/judge.py',[ROOT/'drive',k,s/z,*[ROOT/'weighted'/a for a in arms]])
        for file in ['summary.json']+[a+'.jsonl' for a in arms]:eq(s/z/file,ROOT/'weighted'/z/file)
    print('Recomputed both weighted panels, including controls without projection.',flush=True)
def limits(s):
    invoke('limitscheck/check.py',expected='limitscheck/receipt.json')
    for name in ('trial','packed_trial','anchor_trial','sparse_trial','factor_test','final_test'):
        result=invoke('limits/'+name+'.py')
        print('Checked stress evidence',name,flush=True)
    need(json.loads(result)==data(ROOT/'limits/final64/summary.json'),'budget records')
    invoke('limits/all_costs.py',[s/'all_costs.json','-',s/'dictionary.json'])
    eq(s/'all_costs.json',ROOT/'limits/factor_coverage.json')
    eq(s/'dictionary.json',ROOT/'limits/dictionary_coverage.json')
    print('Checked optional record sizes across all 168 stream presentations.',flush=True)

def storage():
    invoke('rankcheck/check.py',expected='rankcheck/receipt.json')
    invoke('rankcheck/decode.py',expected='rankcheck/decode.json')
    print('Independent integer decoder recovered every weighted key total.',flush=True)
    invoke('rank/controls.py',expected='rank/controls.json')
    invoke('rank/verify.py',expected='rank/recovery.json')
    print('Decoded the selected moment residues and regenerated every D64 lane.',flush=True)
    need(json.loads(invoke('condition/audit.py'))==data(ROOT/'condition/summary.json'),'conditional audit')
    invoke('condition/pairing.py',expected='condition/pairing.json')
    need(json.loads(invoke('conditioncheck/test.py'))==data(ROOT/'conditioncheck/run/summary.json'),'conditional challenge')
    print('Verified the conditional records, deliberately mismatched sources and separate test.',flush=True)

def shorter(s):
    invoke('capcheck/directions.py',expected='capcheck/directions.json')
    for name in ('prior','further','wider'):
        d=ROOT/'cap'/name
        if name=='wider':invoke('cap/wider.py')
        else:
            invoke('cap/batch.py',[name])
            invoke('capcheck/verify.py',[name],'capcheck/'+name+'.json')
        print('Replayed saved supports for',name,flush=True)
        out=s/('short-'+name)
        invoke('cap/evaluate.py',[name,d,out])
        for file in ('cases.csv','scores.jsonl.gz','summary.json','retries.csv'):
            eq(out/file,ROOT/'cap'/(name+'_scores')/file)
        print('Independently rechecked all BF16 output vectors for',name,flush=True)
    invoke('cap/compare.py',expected='cap/comparison.json')

def guarded():
    invoke('live/examples.py',expected='live/guards.json')
    invoke('live/independent.py',expected='live/independent.json')
    invoke('live/sweep.py')
    invoke('live/judge_high.py',expected='live/high.json')
    print('Rechecked the separate post hoc witnesses and locked high-gain panel.',flush=True)

def main():
    os.umask(0o077);os.chdir(ROOT)
    for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true',help='include every frozen arm and development comparison')
    p.add_argument('--extras',action='store_true',help='also rerun NumPy-only pairing and CPU tail controls')
    p.add_argument('--portfolio',action='store_true',help='integrated receiver and full dense scoring')
    p.add_argument('--limits',action='store_true',help='information limits, stress cases and 64-byte recovery')
    p.add_argument('--storage',action='store_true',help='D64 rank, two independent decoders, conditional 64-byte record')
    p.add_argument('--short',action='store_true',help='128-term proof comparisons and their independent audits')
    p.add_argument('--guarded',action='store_true',help='guarded search, two later corrections and final high-gain check')
    p.add_argument('--audits',action='store_true',help='independent proof audits and all follow-up arm comparisons')
    p.add_argument('--demo',action='store_true',help='only pins, the tiny example and its negative controls')
    p.add_argument('--complete',action='store_true',help='all standard-library suites, may take tens of minutes')
    p.add_argument('--output-parent',type=Path,help='existing private directory outside the extraction')
    args=p.parse_args()
    if args.complete:args.full=args.portfolio=args.audits=args.limits=args.storage=args.short=args.guarded=True
    if args.demo and any([args.full,args.portfolio,args.audits,args.extras,args.limits,args.storage,args.short,args.guarded]):p.error('use --demo alone')
    counts=manifest(ROOT/'SHA256SUMS',ROOT,True)
    frozen=manifest(ROOT/'receipts/FROZEN.sha256',ROOT)
    for name,pin in [('SECOND','57c9e132cec9fc014f82358b775a97dd8dcbf034691bbff5e6a625807672ce33'),
                     ('CAP','e8db3d78f3ffc96342ef175872978a13a3696d50def67e7f384079bd85e0fefa'),
                     ('LIVE','385ee3cbed9b30d7ed8c96a65cb167e1678c6e77bcd9ddc1ce046a695803c3d6'),
                     ('LIMITS','b344054153ff78d1414b3b334122287891de8188bc74dcf7d3fcb2a55e468586'),
                     ('FACTOR','327d686d5da156845c40d5b5a33f83afd95d03180de6702e2e5c1bcd32f40206'),
                     ('FINAL','d29e119f9d3baaf319c0179174ff8860be611cf073bf963b820f2d16bb8aef9b'),
                     ('WEIGHTED','17d861d3d29fd174114becece22479ab5c0bc5e831db7a4f564f05c7ec7fe6d8')]:
        file=ROOT/'receipts'/(name+'.sha256')
        need(digest(file.read_bytes())==pin,'secondary program pin')
        manifest(file,ROOT)
    for m in ('proof/PROOF.sha256','proof/ties/TIES.sha256','exactfit/EXACTFIT.sha256','residualcheck/SHA256SUMS','crosscheck/SHA256SUMS','anglecheck/SHA256SUMS','weightedcheck/SHA256SUMS'):
        manifest(ROOT/m,(ROOT/m).parent)
    for m in (ROOT/'.astralis/lantern-desktop-mixed').glob('*/SHA256SUMS'):
        manifest(m,m.parent,True)
    print('Release files',counts,' / frozen inputs',frozen,flush=True)
    parent=args.output_parent.resolve() if args.output_parent else Path(tempfile.gettempdir()).resolve()
    need(not parent.is_relative_to(ROOT),'pick a scratch location outside the package')
    s=Path(tempfile.mkdtemp(prefix='lantern-check-',dir=parent))
    print('Private replay directory',s,flush=True)
    sys.path.insert(0,str(ROOT/'scripts'))
    from intake import intake
    src=s/'sources';src.mkdir()
    need(intake(ROOT/'drive',src)==data(ROOT/'receipts/intake.json'),'source mismatch')
    invoke('review/audit_pages.py',['drive'],'review/pages.json')
    print(invoke('study/matched.py').decode().strip(),flush=True)
    demo=json.loads(invoke('lantern.py',['demo']))
    need(demo==data(ROOT/'integration/control_receipt.json')['demo'],'example')
    invoke('integration/controls.py',expected='integration/control_receipt.json')
    invoke('rescue.py',['demo'],expected='integration/rescue_demo.jsonl')
    invoke('compact128.py',['demo'],expected='live/demo.json')
    print('Replayed three demo queries and rejected 23 changed transcripts or inputs.',flush=True)
    result=dict(status='PASS',scope='synthetic',full=args.full,extras=args.extras,real_V72='HOLD',
        python=sys.version.split()[0],policy_sha256=PIN,demo=demo)
    if args.full or not any([args.portfolio,args.audits,args.demo,args.limits,args.storage,args.short,args.guarded]):
        d=branch_check(s,src)
        invoke('crosscheck/recheck.py',[src,d/'primary',ROOT/'receipts/extension.json','--rows',s/'cross.jsonl.gz'],'crosscheck/receipt.json')
        eq(s/'cross.jsonl.gz',ROOT/'crosscheck/rows.jsonl.gz')
        invoke('crosscheck/slack.py',[s/'cross.jsonl.gz'],'crosscheck/slack.json')
        print('Independent proof arithmetic and degree-72 checks passed.',flush=True)
        check_oracle(s,src,d,args.full)
        if args.full:more(s,src,d)
        result.update(distinct=2880,preserved=2761,replaced=119,refused=0,pairs=1152,
            primary_sha256=digest((d/'primary/decisions.jsonl').read_bytes()))
    if args.portfolio:result['portfolio']=portfolio(s,src)
    if args.audits:
        additional(s,src)
        result['audits']='PASS'
    if args.limits:
        limits(s)
        result['limits_replayed']=True
    if args.storage:
        storage()
        result['storage_replayed']=True
    if args.short:
        shorter(s)
        result['short_replayed']=True
    if args.guarded:
        guarded()
        result['guarded_replayed']=True
    if args.extras:
        invoke('review/test_pair_index.py',expected='review/matching.json',numpy=True)
        invoke('tail/qualify.py',expected='tail/qualification.json',numpy=True)
        print('CPU tail and pairing controls matched.',flush=True)
    with (s/'verified.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
