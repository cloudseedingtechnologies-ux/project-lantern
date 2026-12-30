"""Fresh receiver for two synthetic archives. No upstream code is executed.

Inputs are inspected, pinned archives unpacked by the caller. The archived
classifications enter the comparison only after independent arithmetic.
See ARCHIVED.md for the derivation and limits of scope.
"""
import csv
import json
import math
import struct
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import cache
from hashlib import sha256
from itertools import product

S = 1 << 224
D = 99 * S**2
CONTRACT = 'T10-A8-D64-f32le-L2-1over10-v1'
UNIFORM = 'uniform/1|Q:1x64|K,V:544x64|KVQ:f32le|out:1x64:f64le|L2:1/10|zero:exact'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, separators=(',', ':'), allow_nan=False).encode('ascii')


def ceildiv(a, b):
    return -((-a) // b)


def inputs(index):
    """Reconstruct the published test recipe. All four arrays use units 1/64."""
    state = 2654435761 * (1 + index)
    block = []
    for width in [161] * 8 + [25] * 2 + [129] * 640:
        state = (state * 1664525 + 1013904223) % 2**32
        block.append(state * width // 2**32)
    logits = [i - 80 for i in block[:8]]
    logits.extend(i - (512, 256, 96, 0, 768)[index % 5] for i in block[8:10])
    flat = [x - 64 + 24 * (index % 3) for x in block[10:]]
    values = [flat[j:j+64] for j in range(0, 640, 64)]
    step = 2 ** (index // 5 % 4)

    def quantize(row):
        # Nearest grid, exact ties go up, also for negative inputs.
        return [step * ((2 * x + step) // (2 * step)) for x in row]
    return logits, values, quantize(logits[:8]), [quantize(row) for row in values[:8]]


@cache
def expminus(gap):
    """Positive-term series for exp(gap/64), reciprocal enclosure of exp(-gap/64)."""
    require(0 <= gap <= 1024, 'score outside finite fixture')
    # P / Q is the partial sum through degree j, Q = j! * 64**j.
    p = q = power = 1
    for j in range(1, 145):
        power *= gap
        q *= j * 64
        p = p * (j * 64) + power
    # Tail <= term_145 / (1 - gap/(146*64)).
    den = (145 * 64) * (146 * 64 - gap)
    top = p * den + power * gap * (146 * 64)
    lo, hi = (S * q * den) // top, ceildiv(S * q, p)
    require(0 < lo <= hi <= S, 'nonpositive mass')
    return lo, hi


def weights(logits):
    return [expminus(max(logits) - x) for x in logits]


def mean_box(logits, values):
    """Exact outer box on normalized coordinates, endpoints in units 2^-224."""
    w = weights(logits)
    za, zb = (64 * sum(side) for side in zip(*w))
    box = []
    for column in zip(*values, strict=True):
        a = b = 0
        for x, (lo, hi) in zip(column, w, strict=True):
            a += min(x * lo, x * hi)
            b += max(x * lo, x * hi)
        lower = (a * S) // (zb if a >= 0 else za)
        upper = ceildiv(b * S, za if b >= 0 else zb)
        box.append((lower, upper))
    return box


def decoded(raw):
    require(len(raw) == 256, 'incomplete binary32 return')
    h = []
    for x in struct.unpack('<64f', raw):
        require(math.isfinite(x), 'nonfinite binary32 return')
        a, b = x.as_integer_ratio()
        require(S % b == 0, 'inexact return conversion')
        h.append(a * (S // b))
    return h


def decide(box, h):
    """99*(100||y-h||^2 - ||y||^2) = ||99y-100h||^2 - 100||h||^2."""
    lo = hi = -100 * sum(x*x for x in h)
    for (l, u), x in zip(box, h, strict=True):
        a, b = 99*l - 100*x, 99*u - 100*x
        lo += 0 if a <= 0 <= b else min(a*a, b*b)
        hi += max(a*a, b*b)
    require(lo <= hi, 'inverted interval')
    return ('correct' if hi <= 0 else 'incorrect' if lo > 0 else 'hold'), [str(lo), str(hi)]


def binary32(x):
    """Nearest-even rounding of a rational, restricted to zero and finite normals."""
    if x == 0:
        return Fraction(0)
    a, b = abs(x.numerator), x.denominator
    e = a.bit_length() - b.bit_length()
    if (a << max(-e, 0)) < (b << max(e, 0)):
        e -= 1
    require(-126 <= e <= 127, 'outside normal FP32 inputs')
    unit = Fraction(2)**(e-23)
    value = round(x / unit) * unit
    require(abs(value) < 2**128, 'FP32 overflow')
    return value


def fp_candidates(t, u):
    """Compare with a specified FP32 model, with and without the final +1/4."""
    m = []
    for a, b in weights(t):
        w = binary32(Fraction(a, S))
        require(w == binary32(Fraction(b, S)), 'ambiguous FP32 weight')
        m.append(w)
    denominator = Fraction(0)
    for w in m:
        denominator = binary32(denominator + w)
    base = []
    for column in zip(*u, strict=True):
        z = Fraction(0)
        for w, x in zip(m, column, strict=True):
            z = binary32(z + binary32(w * Fraction(x, 64)))
        base.append(binary32(z / denominator))
    shifted = [binary32(z + Fraction(1, 4)) for z in base]
    return struct.pack('<64f', *base), struct.pack('<64f', *shifted)


def decimal_check(s, v, raw):
    """Separate point diagnostic, no use in certification."""
    with localcontext() as ctx:
        ctx.prec = 96
        w = [(Decimal(x) / 64).exp() for x in s]
        total = 64 * sum(w)
        y = [sum(x*r for x, r in zip(c, w, strict=True)) / total for c in zip(*v)]
        h = list(map(Decimal.from_float, struct.unpack('<64f', raw)))
        err = sum((a-b)**2 for a, b in zip(y, h, strict=True))
        return 'correct' if 100*err <= sum(x*x for x in y) else 'incorrect'


def distance2(a, b, identical=False):
    if identical:
        return 0
    return sum(max(abs(i-n), abs(j-m))**2
               for (i, j), (m, n) in zip(a, b, strict=True))


def proof_bounds(s, v, t, u, y, h):
    a = mean_box(s[:8], v[:8])
    c = mean_box(t, v[:8])
    b = mean_box(t, u)
    returned = [(x, x) for x in h]
    return {
        'omission': distance2(y, a),
        'score': distance2(a, c, s[:8] == t),
        'eta': distance2(c, b, v[:8] == u),
        'rho': distance2(b, returned),
        'total': distance2(y, returned),
    }


def reconstruct_heads(folder):
    raw = (folder / 'returns.f32le').read_bytes()
    require(len(raw) == 60 * 256, 'head inventory')
    rows = []
    for k in range(60):
        data = raw[k*256:(k+1)*256]
        s, v, t, u = inputs(k)
        y, h = mean_box(s, v), decoded(data)
        verdict, enclosure = decide(y, h)
        base, shifted = fp_candidates(t, u)
        fp = 'base' if data == base else 'offset' if data == shifted else 'neither'
        actual = {
            'trial': k, 'input_id': digest(canonical([s, v, t, u])),
            'returned_id': digest(data), 'decision': verdict,
            'normalized_margin': enclosure, 'fp32_match': fp,
            'without_offset': decide(y, decoded(base))[0],
            'scheduled_fp_agreement': fp == ('offset' if k % 7 == 0 else 'base'),
            'decimal_96': decimal_check(s, v, data),
            'component_upper_squared': {key: str(value) for key, value in
                                        proof_bounds(s, v, t, u, y, h).items()},
            'h_norm_squared': str(sum(x*x for x in h)),
        }
        rows.append(actual)
    return rows


def ceiling_checks(squared, caps):
    # Endpoints and caps are all non-rounded integers in units 2^-224.
    require(set(squared) == set(caps) == {'score','eta','rho','omission','total'}, 'component inventory')
    return {k: caps[k] >= 0 and int(sq) <= caps[k]**2 for k, sq in squared.items()}


def head_results(folder, rows):
    receipt = json.loads((folder / 'receipt.json').read_bytes())
    proofs = receipt['proofs']
    require(len(proofs) == 60, 'source head receipt inventory')
    valid = True
    for row, ref in zip(rows, proofs, strict=True):
        require(all(canonical(row[k]) == canonical(ref[k])
                    for k in ('trial', 'input_id', 'returned_id')), 'head binding')
        require(ref['contract'] == CONTRACT and ref['L_exp'] == 149 and ref['S_exp'] == 144,
                'contract or scale mismatch')
        row['archived_decision'] = {'pass':'correct', 'fail':'incorrect', 'hold':'hold'}[ref['direct']]
        unit = S // (1 << 149)
        caps = {k: int(x) * unit for k, x in ref['upper_units'].items()}
        tests = ceiling_checks(row['component_upper_squared'], caps)
        row['component_checks'] = tests
        row['sum_check'] = caps['total'] == sum(caps[k] for k in ('score','eta','rho','omission'))
        row['budget_accepts'] = 121 * caps['total']**2 <= int(row['h_norm_squared'])
        row['pass'] = (row['archived_decision'] == row['decision'] == row['decimal_96']
                       and row['decision'] != 'hold' and row['scheduled_fp_agreement']
                       and all(tests.values()) and row['sum_check']
                       and row['budget_accepts'] is ref['split_budget']
                       and (not row['budget_accepts'] or row['decision'] == 'correct'))
        valid &= row['pass']
    counts = {key: sum(r['decision'] == key for r in rows)
              for key in ('correct', 'incorrect', 'hold')}
    offsets = [r['trial'] for r in rows if r['fp32_match'] == 'offset']
    flips = [r['trial'] for r in rows if r['decision'] != r['without_offset']]
    counts.update(offsets=len(offsets), flips=len(flips),
                  offset_failures=sum(r['decision'] == 'incorrect' and r['fp32_match'] == 'offset'
                                      for r in rows),
                  fp_agree=sum(r['scheduled_fp_agreement'] for r in rows),
                  decimal_agree=sum(r['decimal_96'] == r['decision'] for r in rows),
                  ceilings_checked=sum(sum(r['component_checks'].values()) for r in rows),
                  budget_accepts=sum(r['budget_accepts'] for r in rows))
    expected = {'correct':38, 'incorrect':22, 'hold':0, 'offsets':9, 'offset_failures':9,
                'fp_agree':60, 'decimal_agree':60, 'ceilings_checked':300, 'budget_accepts':21}
    return {'counts': counts, 'expected': expected, 'offset_ids': offsets, 'flip_ids': flips,
            'normalized_margin_denominator': str(D), 'norm_squared_denominator': str(S*S),
            'pass': valid and all(counts[k] == v for k, v in expected.items()), 'rows': rows}


def uniform_input(capsule, key):
    _, text, swap, _, _ = key
    scale = Fraction(text)
    expected = input_digest(scale, swap)
    data = (capsule / (expected + '.kvq')).read_bytes()
    require(digest(data) == expected, 'uniform input digest')
    require(len(data) == 278784, 'uniform shape')
    matrix = 544*64*4
    require(not any(data[:matrix]) and not any(data[2*matrix:]), 'uniform attention requires Q=K=0')
    # Binary32 is dyadic. 2^149 clears every finite value's denominator.
    totals = [0]*64
    for i, (x,) in enumerate(struct.iter_unpack('<f', data[matrix:2*matrix])):
        a, b = x.as_integer_ratio()
        totals[i % 64] += a * ((1 << 149) // b)
    y = [Fraction(t, 544 << 149) for t in totals]
    require(all(x == scale for x in y), 'uniform exact sum')
    return digest(data), y


def input_digest(scale, swap):
    row = [(1 << 65) * scale, 544 * scale, -(1 << 65) * scale]
    if swap:
        row[1], row[2] = row[2], row[1]
    payload = bytearray(278784)
    for j, x in enumerate(row):
        struct.pack_into('<64f', payload, (544+j)*64*4, *([x]*64))
    return digest(payload)


def inventory():
    for s, swap in product(('1', str(Fraction(1, 1 << 65))), range(2)):
        for t, fmt in product((0, 2), range(3)):
            yield ('carbon', s, swap, t, fmt)
        for way, hot, dispatch in product(('cobalt', 'dense'), range(2), (0, 64)):
            yield (way, s, swap, hot, dispatch)


def reconstruct_uniform(folder):
    capsule = folder / 'capsule'
    captures = (capsule / 'capture.jsonl').read_bytes().splitlines()
    want = {canonical(key): key for key in inventory()}
    require(len(captures) == len(want) == 56, 'uniform roster')
    models, rows = {}, []
    for line in captures:
        rec = json.loads(line)
        require(set(rec) == {'key', 'kvq', 'response'}, 'capture fields')
        encoded = canonical(rec['key'])
        require(encoded in want, 'unknown or duplicate uniform condition')
        key = want.pop(encoded)
        if key[1:3] not in models:
            models[key[1:3]] = uniform_input(capsule, key)
        identity, y = models[key[1:3]]
        require(rec['kvq'] == identity, 'uniform input binding')
        row = {'condition': list(key), 'input_sha256': identity, 'response_sha256': None,
               'decision': 'declined', 'response_scalar': None}
        if rec['response'] is not None:
            raw = bytes.fromhex(rec['response'])
            require(raw.hex() == rec['response'] and len(raw) == 512, 'uniform return shape')
            h = [Fraction(x) for x in struct.unpack('<64d', raw)]
            norm2 = sum(x*x for x in y)
            err2 = sum((x-r)**2 for x, r in zip(h, y, strict=True))
            margin = 100*err2 - norm2
            row.update(response_sha256=digest(raw), target_norm2=str(norm2),
                       error_norm2=str(err2), margin_times_100=str(margin),
                       decision='correct' if margin <= 0 else 'incorrect',
                       response_scalar=str(h[0]) if len(set(h)) == 1 else 'nonuniform')
        rows.append(row)
    require(not want and len(models) == 4, 'missing uniform cases')
    return rows


def legacy_csv(folder):
    """Translate v1 CSV columns into keyed scalar summaries, without using row order."""
    records = {}
    for family in ('carbon', 'cobalt'):
        with (folder / (family + '.csv')).open(newline='') as stream:
            for rec in csv.DictReader(stream):
                swap = ('cancellation', 'control').index(rec['order'])
                if family == 'carbon':
                    key = (family, rec['scale'], swap, {'0':0, '174':2}[rec['trailer_B']],
                           ('FP64', 'FP32', 'BF16').index(rec['format']))
                    returned = rec['ok'] == '1'
                    scalar = Fraction(rec['value_per_coord']) if returned else None
                else:
                    key = ({'V71':'cobalt', 'dense':'dense'}[rec['path']], rec['input_scale'],
                           swap, int(rec['hot_k']), {'auto':0,'force_scalar':64}[rec['dispatch']])
                    returned = rec['success'] == '1'
                    scalar = Fraction(float(rec['value_per_coord'])) if returned else None
                verdict = {'':'declined','0':'incorrect','1':'correct'}[rec['within_10pct']]
                require(key not in records, 'duplicate v1 CSV condition')
                records[key] = (str(scalar) if returned else None, verdict)
    require(set(records) == set(inventory()), 'v1 CSV inventory')
    return records


def uniform_results(folder, legacy, rows):
    records = legacy_csv(legacy / 'evidence')
    receipt = json.loads((folder / 'receiver-results.json').read_bytes())['proofs']
    proofs = {canonical(r['condition']): r for r in receipt}
    require(len(receipt) == len(proofs) == 56, 'uniform reference inventory')
    for row in rows:
        ref = proofs[canonical(row['condition'])]
        row['archived_decision'] = {'outside':'incorrect', 'within':'correct',
                                    'declined':'declined'}[ref['verdict']]
        row['csv_match'] = records[tuple(row['condition'])] == (row['response_scalar'], row['decision'])
        row['pass'] = (row['csv_match'] and row['archived_decision'] == row['decision']
                       and ref['contract'] == UNIFORM
                       and all(row.get(k) == ref.get(k) for k in (
                           'input_sha256', 'response_sha256', 'target_norm2',
                           'error_norm2', 'margin_times_100')))
    counts = dict(Counter(r['decision'] for r in rows))
    expected = {'correct':20, 'incorrect':20, 'declined':16}
    return {'counts': counts, 'expected': expected, 'rows': rows,
            'pass': counts == expected and all(r['pass'] for r in rows)}


def evaluate(astra_dir, v1_dir):
    num, continuity = astra_dir / 'numerics', astra_dir / 'continuity'
    raw_heads = reconstruct_heads(num)
    raw_uniform = reconstruct_uniform(continuity)
    heads = head_results(num, raw_heads)
    cancellations = uniform_results(continuity, v1_dir, raw_uniform)
    return {'heads': heads, 'cancellations': cancellations,
            'pass': heads['pass'] and cancellations['pass'],
            'scope': 'Synthetic full-input arithmetic. Hidden-completion and historical provenance claims HOLD.'}


def tests():
    """Tiny independent checks with analytic expectations. No file mutations."""
    out = []

    def record(name, expected, actual):
        out.append({'id': 'archive_' + name, 'expected': expected,
                    'actual': actual, 'pass': canonical(actual) == canonical(expected)})

    def rejects(name, fn, *args):
        try:
            fn(*args)
        except ValueError:
            record(name, 'rejected', 'rejected')
        else:
            record(name, 'rejected', 'accepted')

    record('exp_zero', [S, S], list(expminus(0)))
    # 2 < e < 3 from its defining series.
    a, b = expminus(64)
    record('exp_one', True, S < 3*a and 2*b < S)
    rejects('gap_limit', expminus, 1025)
    rejects('nan', decoded, struct.pack('<64f', *([math.nan] * 64)))
    rejects('short', decoded, bytes(255))
    for i, target in [(1, 0), (3, 2)]:
        # FP32 spacing is 2^-23 around 1.
        got = binary32(1 + Fraction(i, 1 << 24))
        record('round_tie_' + str(i), target, int((got-1) * (1 << 23)))
    for name, interval, x, expected in [
            ('zero', (0,0), 0, 'correct'),
            ('zero_nonzero', (0,0), 1, 'incorrect'),
            ('endpoint', (10*S,10*S), 11*S, 'correct'),
            ('adjacent', (10*S,10*S), 11*S + (S >> 20), 'incorrect'),
            ('straddle', (10*S-1,10*S+1), 11*S, 'hold')]:
        record(name, expected, decide([interval], [x])[0])
    for draw in ([3,-6,0], [-6,0,3]):
        record('uniform_first_' + str(draw[0]), [[-S//64, -S//64]],
               [list(b) for b in mean_box([0]*3, [[x] for x in draw])])
    terms = dict(score=0, eta=0, rho=1, omission=0, total=1)
    record('understated_rho', False, ceiling_checks(terms, dict(terms, rho=0))['rho'])
    rejects('missing_term', ceiling_checks, terms, {k:v for k,v in terms.items() if k != 'eta'})
    return out
