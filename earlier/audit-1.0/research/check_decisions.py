"""Cross-check the toy verdicts using closed forms, without importing the auditor."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction

if not __debug__:
    raise SystemExit('Enable assertions')
root = Path(__file__).resolve().parents[1] / 'fixtures'

def load(case, file='result.json'):
    return json.loads((root / case / file).read_bytes())

cases = [x.name for x in root.iterdir() if x.is_dir()]
for case in cases:
    checks = load(case, 'checksums.json')
    assert set(checks) == {'events.jsonl','plan.json','witness.jsonl','runs.jsonl'}
    for name, reference in checks.items():
        assert hashlib.sha256((root / case / name).read_bytes()).hexdigest() == reference

trials = load('', 'test-report.json')['negative_trials']
assert len(cases) == 52 and len(trials) == 47
assert sum(not load(c)['valid_structure'] for c in cases) == 40
assert sorted(c for c in cases if load(c)['has_qualified_point']) == ['colluding_observer','valid']
assert all(load(c)['scope']=='synthetic' for c in cases if load(c)['valid_structure'])

clean = load('valid')
assert len(clean['runs']) == 18
latency = {'Dense':1600000, 'V71.1':800000, 'V72':3100000}
for r in clean['runs']:
    delta = latency[r['method']]
    drain = max(0, delta - 1000000)
    rate = float(Fraction(10**12, 10**9 + drain))
    assert r['drain_ns'] == drain
    assert r['offered_qps'] == 1000
    assert r['correct_qps'] == r['achieved_qps'] == r['certified_qps'] == rate
    assert set(r['queue_inclusive_ns'].values()) == {delta}
    assert set(r['queue_wait_ns'].values()) == {50000}
    assert set(r['service_ns'].values()) == {delta-50000}
    assert r['backlog']['end'] == (drain + 999999)//1000000
    assert r['backlog']['after_drain'] == 0
    assert r['fallback_fraction'] == 18/1000
    assert r['traffic_and_time']['stage0_bytes'] == 4096000
    for ms in [1,2,5]:
        assert r['deadlines_ms'][str(ms)]['miss_or_noncompletion'] == 1000*(delta>10**6*ms)
for item in clean['highest_observed']:
    assert (item['point'] is not None) == (latency[item['method']] <= item['limit_ms']*1000000)
    if item['point']:
        assert item['point']['median_ci95'] == [item['point']['median_correct_qps']]*2
loss = load('legitimate_failures')['runs'][0]
assert loss['censored'] and loss['backlog']['after_drain'] == 1
assert [loss['counts'][k] for k in ['ok','failed','dropped','unfinished']] == [2,1,1,1]
assert [loss['deadlines_ms'][k]['miss_or_noncompletion'] for k in ['1','2','5']] == [5,3,3]
contradiction = load('fp_vs_exact')['runs'][0]['counts']
assert [contradiction[k] for k in ['fp_agree','high_precision_pass','certified','cert_failed']] == [5,4,4,1]
assert load('colluding_observer','observer-pins.json') != load('valid','observer-pins.json')
print('Verified all 52 synthetic inventories, 18 positive run calculations and loss/contradiction controls.')
