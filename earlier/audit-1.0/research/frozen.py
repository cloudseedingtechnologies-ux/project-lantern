"""Adapt the aggregate-only, SHA-pinned V71 receipt. No request rows are inferred."""
import hashlib,sys,zipfile,json,csv,math
from fractions import Fraction as F
from pathlib import Path
if not __debug__:raise SystemExit('assertions must be enabled')
base=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
out.mkdir(exist_ok=False)
src=base/'originals'
f=next(src.glob('Lantern_V71_Frozen*.zip'))
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(f.read_bytes())=='b39cd25df54d70cda138747613eca3f9f8c6d9aa2fd1204a28ef14dc4e460c1e'
z=zipfile.ZipFile(f); rd=lambda n:z.read('v71_suite/'+n)
r=json.loads(rd('results/v71_benchmark_receipt.json'))
det=json.loads(rd('results/v71_deterministic_receipt.json'))
rep=zipfile.ZipFile(src/'Lantern_V71_Independent_Replay.zip')
for n in ('lantern_v71.cpp','lantern_v71_core.hpp','lantern_v71_io.hpp'):
    assert rd(n)==rep.read('Lantern_V71_Independent_Replay/cobalt/'+n)
q1=r['track2_long_context_q1_odirect']
d=r['track3_concurrent_pipelined_odirect']
assert len(d)==27 and len(q1)==12
seen=set()
for x in d:
    t=x['n_threads'];p=x['P'];b=x['B']
    key=p,t,x['regime'],x['mode']
    assert key not in seen;seen.add(key)
    assert x['W_pipe']==8 and x['tau']==.10 and x['H']==3 and x['T']==128*p+36
    assert x['lantern_fixed_ops']==0 and x['lantern_plain_ops']>0
    for method in ['dense','lantern']:
        ms=x[method+'_batch_ms'];qps=x[method+'_qps']
        # The exported times and rates are independently rounded.
        assert b*1000/(ms+.000501)-.0501 <= qps <= b*1000/(ms-.000501)+.0501
    db=x['dense_total_4k_blks'];lb=x['lantern_total_4k_blks']
    assert abs(100*(1-lb/db)-x['blk_reduction_pct'])<.00501
    assert db==b*math.ceil(x['T']*(128 if x['mode']=='HOT_K_COLD_V' else 256)/4096)
    x['delta_qps_pct']=100*(x['lantern_qps']/x['dense_qps']-1)
    x['batch_gap_ms']=round(x['lantern_batch_ms']-x['dense_batch_ms'],3)
    x['plain_ops_per_query']=x['lantern_plain_ops']/b
    x['blocks_per_plain_op_proxy']=lb/x['lantern_plain_ops']
    x['slot_limit_KiB']=6144//t//8
    x['modeled_dense_kib_per_slot']=db*4//b
    # Same store and fixture. Stage-0 size is invariant across the query perturbations.
    item=next(v for v in q1 if v['P']==p and v['regime']==x['regime'])
    st=item['methods']['v71_cold_lazy_uring_fixed']['stage0_4k_blks']
    x['stage0_capacity_required_KiB']=4*st
    assert st*4>x['slot_limit_KiB'] and db*4//b>x['slot_limit_KiB']
    x['derived_v_blocks']=lb-(0 if x['mode']=='HOT_K_COLD_V' else b*st)
    assert x['derived_v_blocks']>=0
    x['end_to_end_p99_ns']=None
    x['correct_qps']=None
    x['certified_qps']=None
with (out/'track3.csv').open('x',newline='') as h:
    w=csv.DictWriter(h,fieldnames=list(d[0]));w.writeheader();w.writerows(d)
# Check earlier arithmetic work with an independent sum of exact fractions and order reversal.
obs={}
for arm in ['carbon','cobalt']:
    f=base/'evidence'/(arm+'.csv')
    assert f.read_bytes()==rep.read('Lantern_V71_Independent_Replay/observed/'+f.name)
    rows=list(csv.DictReader(f.read_text().splitlines()))
    for x in rows:
        key=arm+' '+x.get('path',x.get('format'))+' '+x['order']
        g=obs.setdefault(key,dict(rows=0,declined=0,exact=0,wrong=0))
        g['rows']+=1
        scale=F(x.get('scale',x.get('input_scale')))
        vals=[2**65,544,-2**65]
        # Reordered control in replay has the cancelling terms adjacent.
        if x['order']=='control':vals=[2**65,-2**65,544]
        y=sum(scale*v for v in vals)/544
        assert y==scale
        if x.get('ok',x.get('success'))=='0':g['declined']+=1;continue
        v=F(float(x['value_per_coord'])) if arm=='cobalt' else F(x['value_per_coord'])
        assert abs(v-y)/abs(y)==(1 if x['order']=='cancellation' else 0)
        g['wrong' if v!=y else 'exact']+=1
assert sum(t['rows'] for t in obs.values())==56
assert sum(t['wrong'] for t in obs.values())==20
supp=zipfile.ZipFile(next(src.glob('Lantern_Eight*.zip')))
assert set('payload/'+p for p in json.loads(supp.read('HANDOFF.json'))['plan']['files'])=={n for n in supp.namelist() if n.startswith('payload/')}
assert supp.read('payload/observed.json')==(base/'evidence/score-check.json').read_bytes()
assert (base/'evidence/ledger_comparison.csv').read_bytes()==rep.read('Lantern_V71_Independent_Replay/observed/ledger_comparison.csv')
assert not any(t['mismatches']!='none' for t in csv.DictReader((base/'evidence/ledger_comparison.csv').read_text().splitlines()))
summary={'host_reported':r['host'],'reported_caps':r['io_uring_caps'],'cancellation':obs,'track3_rows':len(d),'lantern_faster':sum(x['delta_qps_pct']>0 for x in d),'eight_thread_rows':[x for x in d if x['n_threads']==8],'Q1_realistic':[x for x in q1 if x['regime']=='LC_Realistic'],'deterministic_totals':det['totals'],'status':'aggregate_only','supported_p99_points':[]}
(out/'frozen.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Verified',len(d),'concurrent conditions and 56 arithmetic outcomes. No per-query rows generated.')
