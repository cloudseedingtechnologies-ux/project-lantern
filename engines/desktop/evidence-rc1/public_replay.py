"""Replay synthetic references and reconcile public RC1 observations, without a router.

The register holds offline witness words, not the actual native output words.
Only use delivered coordinates where a separate public table supplies them.
"""
from collections import Counter
import csv
from fractions import Fraction as F
from hashlib import sha256
import gzip
import io
import json
import struct

import analysis13
import controls
import crosscheck
import judge
import metrics as M
import reference as R
from reference import need, rat
import records
import weights
import wire

SCOPE = ("Synthetic references and attainability recomputed. Native verdicts recounted "
         "from public records. Deliveries checked only where values survive. No router run.")
OUTCOME = {'PASS': 'accurate', 'FAIL': 'wrong', 'NA': 'refused'}


def read(path):
    return json.loads(path.read_bytes())


def table(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def match(actual, expected, label):
    for key, value in expected.items():
        need(actual[key] == value, f'{label}: inconsistent {key}')


def check_witness(observed, target, mode, tag):
    status, nearest = M.attainable(target, mode)
    need(status != 'HOLD' and observed['attainable'] == status, f'{tag}: attainability')
    words = [observed[k] for k in ('witness_f64le', 'radius_f64le')]
    if status == 'FAIL':
        need(words == ['', ''], f'{tag}: unexpected witness')
        return None
    value, radius = (F(struct.unpack('<d', bytes.fromhex(word))[0]) for word in words)
    need(value == F(nearest) and 0 <= 11*radius <= abs(value), f'{tag}: witness')
    need(M.contains(target, value-radius, value+radius) == 'PASS', f'{tag}: radius')
    return max((abs(value/t - 1) if t else F(0)) for t in target)


def q112(spec, gaps):
    """Recompute interval order and mass under both upper-division evaluation orders."""
    tags = [r[3] for r in R.canonical(spec)]
    totals = []
    inversions = set()
    for early in (False, True):
        # No basis-vector observations are supplied or assumed in this replay.
        q, _ = weights.qcenters(tags, gaps, (), early)
        inversions.add(sum(q[t][1] > q[t][2] for t in tags))
        totals.append(sum(q[t][0] for t in tags))
    low, high = totals
    need(len(inversions) == 1 and low <= high, 'Q112 reconstruction')
    verdict = M.status(low == 1) if low == high else ('HOLD' if low <= 1 <= high else 'FAIL')
    return inversions.pop(), low, verdict


def regenerate(review, reconciled):
    calls = (review/'observed/calls.csv').read_bytes()
    receipt = read(review/'observed/check.json')
    need(sha256(calls).hexdigest() == receipt['register_sha256'], 'RC1 register digest')
    register = csv.DictReader(io.StringIO(calls.decode('utf-8')))
    evidence = iter(table(reconciled/'all-requests.csv'))
    rows, errors, distinct = [], [], set()
    stream = sha256(struct.pack('<I', 618))
    for i, spec in enumerate(R.specs()):
        tensor = R.tensor(spec)
        stream.update(tensor)
        gaps, _ = crosscheck.audit(spec, tensor)
        axis, target, _ = R.reference(spec)
        stored = R.sha(tensor)
        distinct.add(stored)
        query = R.sha(R.query32(tensor))
        q = q112(spec, gaps) if spec['family'] == 'max' else None
        for mode, fb in R.ROUTES:
            a, b = next(register, None), next(evidence, None)
            tag = f'{i}/{mode}/{int(fb)}'
            need(a and b, f'{tag}: missing request')
            common = dict(index=str(i), fallback=str(int(fb)), stored_sha256=stored)
            match(a, dict(common, mode=mode, family=spec['family'], axis=str(axis)), tag)
            match(b, dict(common, format=mode, query_sha256=query,
                          route=a['route'], accuracy=a['accuracy'], proxy=a['proxy'],
                          feasible=a['attainable'], reversed_weight_count=a['reversed_weights'],
                          signed_zero_refusal=a['negative_zero_refusal']), tag)
            # The wire digest here is an archived commitment. Some display
            # names are redacted. Bind by regenerated request identity instead.
            key = judge.identity(spec, dict(mode=mode, fallback=fb), judge.PINS[judge.CARBON][1], b)
            need(R.sha(R.line(key)) == b['rc1_request'], f'{tag}: request binding')
            err = check_witness(a, target, mode, tag)
            if err is not None:
                errors.append(err)
            refused = a['route'] == 'refused'
            need(a['route'] in ('fast', 'tier1b', 'refused') and a['accuracy'] in OUTCOME
                 and (a['accuracy'] == 'NA') == refused
                 and a['proxy'] in (('NA',) if refused else ('PASS', 'FAIL')), f'{tag}: verdict')
            need(b['outcome'] == {'PASS':'A', 'FAIL':'W', 'NA':'R'}[a['accuracy']], tag)
            need(a['negative_zero_refusal'] in (('0', '1') if refused else ('0',)), tag)
            mass, verdict = None, b['w_sum_exact']
            reversed_count = 'NA' if refused else '0'
            if a['route'] == 'tier1b':
                need(fb and q is not None, f'{tag}: unexpected fallback')
                count, mass, verdict = q
                reversed_count = str(count)
                need(b['w_sum_exact'] == M.status(mass == 1), f'{tag}: midpoint mass')
            need(a['reversed_weights'] == reversed_count, f'{tag}: weight order')
            order = 'NA' if refused else M.status(reversed_count == '0')
            need(b['w_order'] == order, f'{tag}: interval order')
            low, high, kind = R.interval(target)
            rows.append(dict(a, index=i, fallback=int(fb), axis=axis, fixture=b['fixture'],
                             target_lo=low, target_hi=high, target_kind=kind, key=b['rc1_request'],
                             gap=spec.get('gap'), raw_sha256=b['rc1_raw'],
                             wire_sha256=b['wire_sha256'],
                             refusal=int(refused), delivered=int(not refused),
                             fixture_evidence=b['rc1_full_pass_status'], w_order=b['w_order'],
                             w_contains=b['w_contains'], w_sum_all_orders=verdict,
                             w_sum=rat(mass) if mass is not None else None))
    need(next(register, None) is None and next(evidence, None) is None, 'extra requests')
    need(len(rows) == receipt['rows'] == 3708 and len(distinct) == 570, 'fixture counts')
    # Ordered synthetic tensor stream in earlier/review-rc1/inputs.py.
    need(stream.hexdigest() == '28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167',
         'synthetic tensor stream')
    match(receipt, dict(distinct_stored_inputs=len(distinct), offline_pairs_with_radius=len(errors),
                        offline_worst_percent=float(100*max(errors))), 'offline witnesses')
    return rows, receipt, len(errors), stream.hexdigest()


def summarize(rows, summary, receipt, results):
    counts = analysis13.count(rows)
    need(counts == summary['all'], 'Desktop totals')
    unique = {(r['stored_sha256'], r['mode'], r['fallback']): r for r in rows}
    need(analysis13.count(list(unique.values())) == summary['unique_input_settings'], 'distinct calls')
    modes = []
    for mode, fb in R.ROUTES:
        group = [r for r in rows if r['mode'] == mode and r['fallback'] == fb]
        modes.append(dict(mode=mode, fallback=int(fb), **analysis13.count(group)))
    need(modes == summary['by_mode'], 'mode counts')
    for stored, expected in zip(table(results/'modes.csv'), modes, strict=True):
        match(stored, {k:str(v) for k,v in expected.items()}, 'modes.csv')
    for gap in R.GAPS:
        group = [r for r in rows if r['family'] == 'tail' and r['gap'] == rat(gap)]
        need(analysis13.count(group) == summary['by_gap'][rat(gap)], 'gap counts')

    totals = {k:counts[k] for k in ('accurate', 'wrong', 'refused', 'reversed', 'false_proxy')}
    totals['representable'] = len(rows) - counts['no_legal_output']
    families = Counter()
    for r in rows:
        available = 'possible' if r['attainable'] == 'PASS' else 'excluded'
        families[f"{r['family']} {OUTCOME[r['accuracy']]} {available}"] += 1
    pairs = analysis13.fallback_rows(rows)
    transitions = Counter(f"{OUTCOME[p['on']]} -> {OUTCOME[p['off']]}" for p in pairs)
    disabled = {k:sum(p[k] for p in pairs) for k in summary['fallback_disabled']}
    match(summary, dict(fallback_disabled=disabled, comparisons=len(pairs), real_V72='HOLD'), 'Desktop')
    match(receipt, dict(totals=totals, by_family=dict(families), fallback_on_to_off=dict(transitions),
                        accurate_false_proxy=counts['accurate_false_proxy'],
                        inferred_negative_zero_underbounds=sum(int(r['negative_zero_refusal']) for r in rows)),
          'independent review')
    return counts, totals, dict(transitions)


def target(r):
    return F(r['target_lo']), F(r['target_hi'])


def coordinate(r, z):
    """Check the published axis alone. Missing off-axis components are not observed."""
    value = F(z)
    need(M.rounding(value, r['mode']) == value, 'output grid')
    need(M.quadratic(target(r), 1-M.TAU**2, -2*value, value**2) == r['accuracy'],
         'active-coordinate verdict')
    need(r.setdefault('z_axis', z) == z, 'conflicting coordinate')


def check_outputs(rows, results, reconciled, specs):
    # The maxima table has only the untransformed FP64 fallback-on answers.
    maxima = table(results/'maxima.csv')
    need(len(maxima) == 64, 'maxima cardinality')
    for i, observed in enumerate(maxima):
        r = rows[i*6]
        match(observed, {k:str(specs[i][k]) for k in ('m','b','S','d_exp','v')}, 'max fixture')
        match(observed, dict(default_accuracy=r['accuracy'], default_proxy=r['proxy'],
                             default_weight=r['w_contains']), 'max verdict')
        coordinate(r, observed['default_z'])
        r['E_pre'] = observed['default_E']

    for entry, gap in zip(read(results/'tail-transition.json'), R.GAPS, strict=True):
        r = rows[entry['index']*6]
        need(r['gap'] == rat(gap) and specs[r['index']]['amplitude'] == rat(1<<20), 'transition input')
        match(entry, dict(gap=r['gap'], truth=R.interval(target(r)), accuracy=r['accuracy'],
                          proxy=r['proxy'], status=r['route'], delivered=r['delivered']), 'transition')
        if r['delivered']:
            coordinate(r, entry['z'])
        else:
            need(entry['z'] == 'NA', 'refusal has output')

    failures = [r for r in rows if r['accuracy'] == 'PASS' and r['proxy'] == 'FAIL']
    need(len(failures) == 36, 'accurate false bound count')
    cases = table(results/'accurate-false-bound.csv')
    independent = table(reconciled/'false-proxy.csv')
    for r, entry, comparison in zip(failures, cases, independent, strict=True):
        match(entry, {k:str(r[k]) for k in ('index','mode','fallback','axis','key','target_lo',
              'target_hi','accuracy','proxy','reversed_weights','w_sum')}, 'false bound')
        coordinate(r, entry['z_axis'])
        need(r.setdefault('E_pre', entry['E_pre']) == entry['E_pre'], 'budget mismatch')
        r['proxy_axis'] = entry['proxy_axis']
        t, upper = target(r)
        y, z, e = (F(r[k]) for k in ('proxy_axis', 'z_axis', 'E_pre'))
        need(t == upper and 0 < e < abs(y-t), 'active coordinate refutes proxy bound')
        ratio = abs(y-t)/e
        match(comparison, dict(request=f"{r['index']}/{r['mode']}/on", target=str(t),
              final=str(z), nominal=str(y), pre_bound=str(e), actual_abs_error=str(abs(z-t)),
              proxy_error_over_bound=str(ratio), ratio_floor=str(int(ratio))), 'bound comparison')
        if r['index'] == 28 and r['mode'] == 'FP64':
            r['fixture28'] = dict(target=str(t), proxy=str(y), delivered=str(z), radius=str(e),
                                  ratio=str(ratio), ratio_floor=int(ratio))


def check_receipts(rows, review, specs):
    """Decode the two delivered vector pairs and verify absence on three refusals."""
    for i in (28, 77, 88, 89, 90):
        packet = read(review/f'receipts/row-{i}.json')
        r = rows[6*i]
        source = packet['row']
        match(source, {k:r[k] for k in ('index','mode','fallback','axis','key','stored_sha256',
              'raw_sha256','route','target_lo','target_hi','accuracy','attainable','proxy')},
              f'receipt {i}')
        need(source['reference_sha256'] == R.sha(R.line(R.info(specs[i]))), 'reference digest')
        if r['refusal']:
            need(all(packet[k] in ('', []) for k in ('exact_proxy','exact_return',
                     'proxy_bits_le','returned_bits_le')), 'nonempty refusal')
            continue
        vectors = []
        for kind, bits in [('return','returned_bits_le'), ('proxy','proxy_bits_le')]:
            vector = tuple(map(F, struct.unpack('<64d', bytes.fromhex(packet[bits]))))
            need(list(map(rat, vector)) == packet['exact_'+kind], 'vector bytes')
            vectors.append(vector)
        z, y = vectors
        axis = r['axis']
        coordinate(r, rat(z[axis]))
        need(r['z_axis'] == source['z_axis'], 'delivered observation')
        need(M.format_ok(z, r['mode']) == 'PASS' and M.delivery(target(r), axis, z) == r['accuracy'],
             'full-vector verdict')
        need(r.setdefault('E_pre', source['E_pre']) == source['E_pre'] and
             r.setdefault('proxy_axis', rat(y[axis])) == rat(y[axis]) == source['proxy_axis'],
             'proxy observation')
        need(M.ball(target(r), axis, y, F(r['E_pre'])) == r['proxy'], 'full-vector proxy')
        r['full_vector'] = True


def check_tails(rows, repo):
    """Recheck nonzero targets against archived zero-delivery classification."""
    folder = repo/'research/seven-bin/v2.3/crew/referee'
    prior = read(folder/'referee_check.json')
    pins = b''.join(bytes.fromhex(r['raw_sha256']) for r in rows)
    need(R.sha(pins) == prior['all_ordered_raw_pin_digest'], 'ordered observation commitments')
    missing = [r for r in rows if r['route']=='fast' and r['accuracy']=='FAIL']
    need(len(missing) == 864 and prior['all_misses_zero_delivery_nonzero_target'], 'tail count')
    for r, item in zip(missing, table(folder/'missed864.csv'), strict=True):
        match(item, dict(fixture=str(r['index']), format=r['mode'], fallback=str(r['fallback']),
                         raw_sha256=r['raw_sha256'], stored_sha256=r['stored_sha256']), 'tail key')
        a, b = target(r)
        need(r['family']=='tail' and a*b > 0, 'zero cannot satisfy the 10% test')
    return len(missing)


def prior_comparisons(repo, rows, specs):
    """Prior transcripts are cross-checks, never replacements for RC1 vectors."""
    prior = repo/'earlier/132-token/results'
    pages = (prior/'cross/original.txt').read_bytes().splitlines()
    cases = {pages[i].split()[1].decode(): pages[i:i+16] for i in range(0, len(pages), 16)}
    delivered = 0
    for i, label in records.PRIOR.items():
        case = cases[label]
        packets = [bytes.fromhex(x.split(b' ',3)[3].decode()) for x in case[1:9]]
        query = bytes.fromhex(case[0].split()[-1].decode())
        wire.checkwire(specs[i], R.tensor(specs[i]), query, packets)
        need(R.sha(wire.frame(packets)) == rows[i*6]['wire_sha256'], 'prior packets')
        for r, line in zip(rows[i*6:i*6+6], case[10:], strict=True):
            parts = line.split()
            need((R.MODES[int(parts[1])], int(parts[2]), judge.ROUTE[int(parts[4])]) ==
                 (r['mode'], r['fallback'], r['route']), 'prior setting')
            if r['delivered']:
                budget, y, z = (wire.doubles(bytes.fromhex(x.decode()), n)
                                for x,n in zip(parts[9:], (6,64,64), strict=True))
                need(M.delivery(target(r), r['axis'], z) == r['accuracy'] and
                     M.ball(target(r), r['axis'], y, budget[-1]) == r['proxy'], 'prior verdict')
                delivered += 1

    maxima = {(s['m'],s['b'],s['S'],s['d_exp'],s['v']): i for i,s in enumerate(specs[:64])}
    with gzip.open(prior/'mix/wire.bin.gz', 'rb') as stream:
        for old in table(prior/'mix/original-O3.csv'):
            query = stream.read(256)
            packets = [stream.read(struct.unpack('<I', stream.read(4))[0]) for _ in range(8)]
            delta = int(old['delta_bits'])
            key = (int(old['maxima']), int(old['near']), int(old['shift_2p52']) << 26,
                   56-delta if delta else 0, int(old['other_V']))
            if key in maxima:
                i = maxima.pop(key)
                r = rows[6*i]
                need(query == R.query32(R.tensor(specs[i])) and
                     R.sha(wire.frame(packets)) == r['wire_sha256'], 'prior mix input')
                y, z, e = (F(float.fromhex(old[k])) for k in ('proxy','delivered','pre_bound'))
                need(z == F(r['z_axis']) and e == F(r['E_pre']) and
                     M.contains(target(r), y-e, y+e) == r['proxy'], 'prior mix observation')
        need(not maxima and not stream.read(1), 'prior mix coverage')
    need(delivered == 33, 'prior deliveries')
    return dict(settings=len(records.PRIOR)*6, prior_vector_pairs=delivered, maxima_coordinates=64)


def run(root, row=None):
    """Always validate the complete public grid before returning a single request."""
    root = root.resolve()
    results = root/'results'
    repo = root.parents[2]
    review = repo/'earlier/review-rc1'
    reconciled = repo/'earlier/rc2-resume/reconciled'
    preflight = controls.tests()
    need(preflight == read(results/'controls.json')['preflight'], 'preflight controls')
    rows, receipt, witnesses, stream = regenerate(review, reconciled)
    counts, totals, transitions = summarize(rows, read(results/'summary.json'), receipt, results)
    specs = list(R.specs())
    check_outputs(rows, results, reconciled, specs)
    check_receipts(rows, review, specs)
    tails = check_tails(rows, repo)
    overlap = prior_comparisons(repo, rows, specs)
    example = rows[28*6]['fixture28']
    need(example == receipt['fixture28'], 'fixture 28 discrepancy')
    report = dict(scope=SCOPE, real_V72='HOLD', native_run=False, release='1.3.0-rc1')
    if row is not None:
        index, mode, setting = row
        need(0 <= index < len(specs) and mode in R.MODES and setting in ('on','off'), 'row setting')
        r = rows[index*6 + R.ROUTES.index((mode, setting == 'on'))]
        keys = ('index','mode','fallback','family','fixture','axis','route','accuracy','proxy',
                'attainable','target_lo','target_hi','target_kind','reversed_weights',
                'fixture_evidence','z_axis','proxy_axis','E_pre')
        report['row'] = {k:r[k] for k in keys if k in r}
        report['checks'] = dict(input_digest=True, attainable=True, witness_radius=bool(r['witness_f64le']),
                                active_coordinate='z_axis' in r, full_vector=r.get('full_vector', False))
        if 'fixture28' in r:
            report['fixture28'] = example
        return report
    report.update(fixtures=len(specs), distinct_stored_inputs=receipt['distinct_stored_inputs'],
                  calls=len(rows), all=counts, totals=totals, fallback_on_to_off=transitions,
                  preflight_controls=len(preflight), synthetic_input_sha256=stream,
                  witness_checks=witnesses, fixture28=example,
                  active_coordinate_checks=sum('z_axis' in r for r in rows),
                  full_vector_checks=sum(r.get('full_vector', False) for r in rows),
                  nonzero_targets_with_recorded_zero=tails, prior_v12_comparisons=overlap)
    return report
