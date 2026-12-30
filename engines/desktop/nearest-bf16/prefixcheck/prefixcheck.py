#!/usr/bin/env python3
"""Run with python3 -IBS prefixcheck.py EXTRACTED_RELEASE > results.json.

Takes only the eight observed words of each archived replacement and the
Desktop output as candidate data. All math below uses integers. Only RNG
stream regeneration is delegated to the release's pinned independent oracle.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from hashlib import sha256
import io
import json
from math import isqrt
from pathlib import Path
import re
import types
from zipfile import ZipFile

ORACLE = 'independent/oracle.py'
MATCHED = 'reports/matched50.csv'
ORIGINAL = 'drive/Lantern_V2_4_OrderIndep_50Miss_And_TrueE2E_2026-12-28.zip'
EXP_B = 'v24_experiments/expB_50_strict_misses_replacement.json'
OLDER = 'drive/Lantern_v2_3_Portable.zip'
NESTED = 'Lantern_v2_2_Portable.zip'
PINS = {
    ORACLE: '796d2410e095e45bfdf0bdc3fcd7963eb9145c43e9cc9ae48e85aa5c052a5b1d',
    MATCHED: '1ee5b98c48ca601f9fabec53f2f662946c90b6b5bba0c1169a27253710da1ac6',
    ORIGINAL: 'f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac',
    EXP_B: 'ce73f5f0170b8f280cd108e3ce330a9ee14e10812bad660a3df3781dc69fe870',
    OLDER: '517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17',
    NESTED: '41502b9258dbbf490832f2218cce6c3e2f3b286b08c5fc404fd68269c107435d',
}
W, S, PPQ = 1 << 224, 1 << 200, 10**15


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(name, data):
    require(sha256(data).hexdigest() == PINS[name], 'pin mismatch ' + name)
    return data


def inputs(root):
    # Exactly one trusted module, verified in memory before execution.
    oracle = types.ModuleType('independent_rng')
    code = pinned(ORACLE, (root / ORACLE).read_bytes())
    exec(compile(code, ORACLE, 'exec'), oracle.__dict__)
    with ZipFile(io.BytesIO(pinned(OLDER, (root / OLDER).read_bytes()))) as z:
        nested = pinned(NESTED, z.read(NESTED))
    with ZipFile(io.BytesIO(nested)) as z:
        fixtures = {name: z.read(name[4:]) for name in (
            'v22/fixtures.json', 'v22/observations/transfer.json')}
        keys = [tuple(json.loads(s)[:6]) for s in
                z.read('observations/directional.jsonl').splitlines()]
    blocks, latent = oracle.streams([], fixtures)
    originals = {}
    with ZipFile(io.BytesIO(pinned(ORIGINAL, (root / ORIGINAL).read_bytes()))) as z:
        archive = json.loads(pinned(EXP_B, z.read(EXP_B)))
    for r in archive['records']:
        k = tuple(r['key'])
        line = r['receipt_line']
        prefix = r['new_bf16_hex']
        require(k not in originals and 1 <= line <= len(keys) and
                keys[line-1] == k, 'archive identity')
        require(re.fullmatch(r'[a-f0-9]{32}\.\.\.', prefix), 'prefix length')
        originals[k] = (line, prefix[:32])
    outputs = {}
    data = pinned(MATCHED, (root / MATCHED).read_bytes())
    for r in csv.DictReader(io.StringIO(data.decode())):
        k = (r['batch'], r['family'], *(int(r[n]) for n in ('rows', 'draw', 'T', 'gain')))
        require(k not in outputs and originals[k][0] == int(r['line']), 'Desktop identity')
        outputs[k] = r['desktop_64']
    require(len(outputs) == 50 and outputs.keys() == originals.keys(), 'incomplete inputs')
    return blocks, latent, originals, outputs


@lru_cache(None)
def expneg(gap):
    """Enclose exp(-gap/256) using odd and even Taylor truncations."""
    require(0 <= gap <= 1536, 'logit range')
    numerator = denominator = power = 1
    for k in range(1, 129):
        power *= -gap
        denominator *= 256 * k
        numerator = numerator * (256 * k) + power
    lo = (numerator - power) * W // denominator
    hi = -(-numerator * W // denominator)
    require(0 < lo <= hi <= W and hi - lo <= 2, 'Taylor enclosure')
    return lo, hi


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def ticks(rows, query):
    _, _, g, u, r = query
    return [8*dot(a, u) + g*dot(b, r) for a, b, _ in rows]


def target(route, rows, query):
    logits = ticks(rows, query)
    require(max(map(abs, logits)) <= 768, 'score ticks')
    top = max(logits)
    low, high = [0]*64, [0]*64
    d, D = 0, 0
    for i, ((_, _, v), t) in enumerate(zip(rows, logits, strict=True)):
        m = 256 if route == 'two_cell' and i < 2 else 1
        a, b = expneg(top-t)
        a *= m
        b *= m
        d += 16*a
        D += 16*b
        for j, x in enumerate(v):
            low[j] += x * (a if x >= 0 else b)
            high[j] += x * (b if x >= 0 else a)
    require(D >= d > 0, 'denominator')
    boxes = [(a*S // (D if a >= 0 else d), -(-b*S // (d if b >= 0 else D)))
             for a, b in zip(low, high, strict=True)]
    require(all(-S <= a <= b <= S for a, b in boxes), 'value bounds')
    return boxes


def bf(code):
    """Exact BF16 value in units of 2^-200. Canonicalize signed zero."""
    require(0 <= code < 65536 and (code & 0x7f80) != 0x7f80, 'bad BF16 word')
    exponent = (code >> 7) & 255
    mantissa = (code & 127) + (128 if exponent else 0)
    value = mantissa * (S >> 133) * (1 << max(0, exponent-1))
    return -value if code & 32768 else value


POSITIVE = [bf(i) for i in range(0x7f80)]
GRID = [-x for x in POSITIVE[:0:-1]] + POSITIVE


def nearest(x):
    i = bisect_left(POSITIVE, abs(x))
    require(i < len(POSITIVE), 'out of finite grid')
    if i:
        delta = 2*abs(x) - POSITIVE[i] - POSITIVE[i-1]
        if delta < 0 or (delta == 0 and i % 2):
            i -= 1
    return i | (32768 if i and x < 0 else 0)


def exact_nearest_hex(boxes):
    # Require a single common rounding decision and strictly rule out midpoints.
    codes = []
    for a, b in boxes:
        code = nearest(a)
        require(code == nearest(b), 'ambiguous full-vector rounding')
        x = bf(code)
        i = bisect_left(GRID, x)
        require(0 < i < len(GRID)-1 and GRID[i] == x and
                GRID[i-1]+x < 2*a <= 2*b < x+GRID[i+1], 'possible midpoint')
        codes.append(code)
    require(len(codes) == 64, 'nearest vector length')
    return ''.join(f'{c:04x}' for c in codes)


def parse(words, count):
    require(re.fullmatch('[a-f0-9]{%d}' % (4*count), words), 'word count')
    return [bf(int(words[i:i+4], 16)) for i in range(0, len(words), 4)]


def loss(boxes, z):
    # Squared distance in units of S^-2.
    lo = hi = 0
    for (a, b), c in zip(boxes, z, strict=True):
        lo += max(0, a-c, c-b)**2
        hi += max(abs(a-c), abs(b-c))**2
    return lo, hi


def relative_ppq(err, norm):
    lo, hi = err
    L, U = norm
    require(L > 0, 'target may vanish')
    return [isqrt(lo*PPQ**2 // U), 1 + isqrt((hi*PPQ**2-1) // L) if hi else 0]


def gap(boxes, best, desktop):
    # Exact signed difference of squared distances is affine in each target
    # when both candidates are fixed. Real tail can match the target exactly.
    A = B = 0
    for (a, b), x, y in zip(boxes[:len(best)], best, desktop[:len(best)], strict=True):
        u, v = (x-y)*(x+y-2*a), (x-y)*(x+y-2*b)
        A += min(u, v)
        B += max(u, v)
    l, h = loss(boxes[len(best):], desktop[len(best):])
    A -= h
    B -= l
    if A > 0:
        verdict = 'desktop_strict'
    elif B < 0:
        verdict = 'completion_strict'
    elif A == B == 0:
        verdict = 'exact_tie'
    else:
        raise ValueError('unresolved gap')
    return dict(verdict=verdict, gap_units_2m400=[A, B])


def comparison(boxes, prefix, desktop):
    require(len(boxes) == len(desktop) == 64 and len(prefix) == 8, 'shape')
    codes = []
    for a, b in boxes[8:]:
        require(nearest(a) == nearest(b), 'rounding cell not determined')
        codes.append(nearest(a))
    best = prefix + [bf(c) for c in codes]
    norm = loss(boxes, [0]*64)
    real = gap(boxes, prefix, desktop)
    finite = gap(boxes, best, desktop)
    require(real['verdict'] != 'desktop_strict' or
            finite['verdict'] == 'desktop_strict', 'domain inclusion')
    hybrid = prefix + desktop[8:]
    return dict(real=real, finite_bf16=finite,
                observed_prefix_with_desktop_tail_ppq=relative_ppq(loss(boxes, hybrid), norm),
                real_best_ppq=relative_ppq(loss(boxes[:8], prefix), norm),
                finite_best_ppq=relative_ppq(loss(boxes, best), norm),
                desktop_ppq=relative_ppq(loss(boxes, desktop), norm),
                best_finite_equals_desktop=(best == desktop),
                hypothetical_nearest_tail_hex=''.join(f'{c:04x}' for c in codes))


def pivot_ticks(matrix):
    """Select an independent set of rows over the field with three elements."""
    pivots = {}
    chosen = []
    for tick, original in sorted(matrix.items()):
        row = [x % 3 for x in original]
        for j, x in enumerate(row):
            if not x:
                continue
            if j not in pivots:
                # Every nonzero element of F3 is its own inverse.
                pivots[j] = [x * y % 3 for y in row]
                chosen.append(tick)
                break
            for i, y in enumerate(pivots[j]):
                row[i] = (row[i] - x*y) % 3
    return chosen


def determinant(matrix):
    """Bareiss fraction-free elimination on a square integer matrix."""
    a = [list(row) for row in matrix]
    n = len(a)
    sign = divisor = 1
    for j in range(n-1):
        k = next((i for i in range(j, n) if a[i][j]), None)
        if k is None:
            return 0
        if k != j:
            a[j], a[k] = a[k], a[j]
            sign = -sign
        for i in range(j+1, n):
            for k in range(j+1, n):
                value, rem = divmod(a[j][j]*a[i][k] - a[i][j]*a[j][k], divisor)
                require(not rem, 'inexact elimination')
                a[i][k] = value
        divisor = a[j][j]
    return sign * a[-1][-1]


def exclude_finite_tie(route, rows, q, boxes, prefix, desktop, verdict):
    """Exclude equal loss even when the best completion is strictly better."""
    optimum = prefix + [bf(nearest(a)) for a, _ in boxes[8:]]
    slack = -verdict['gap_units_2m400'][0]
    free = []
    for j in range(8, 64):
        a, b = boxes[j]
        dist = max(abs(a-optimum[j]), abs(b-optimum[j]))
        radius = isqrt(dist**2 + slack)
        left = bisect_left(GRID, a - radius)
        right = bisect_right(GRID, b + radius)
        require(left < right and GRID[left] <= optimum[j] <= GRID[right-1],
                'lost minimizer')
        if right - left > 1:
            free.append(j)
    # An exact tie must cancel independently at each distinct integer logit.
    # Last column records all differences already fixed by the distance bound.
    fixed = [j for j in range(64) if j not in free]
    width = len(free) + 2
    matrix = defaultdict(lambda: [0]*width)
    for i, (t, (_, _, v)) in enumerate(zip(ticks(rows, q), rows, strict=True)):
        m = 256 if route == 'two_cell' and i < 2 else 1
        known = sum((optimum[j]-desktop[j])*v[j] for j in fixed)
        vector = [1] + [v[j] for j in free] + [known]
        for k, c in enumerate(vector):
            matrix[t][k] += m*c
    chosen = pivot_ticks(matrix)
    require(len(chosen) == width, 'tie feasibility unresolved')
    det = determinant([matrix[t] for t in chosen])
    require(det % 3 != 0, 'rank certificate inconsistent')
    return dict(free_indices_zero_based=free, forced_tail_count=56-len(free),
                distinct_scores=len(matrix), matrix_width=width,
                minor_ticks=chosen, minor_determinant=det)


def controls():
    require(bf(0x3f80) == S and bf(0xbf80) == -S and bf(0x8000) == 0, 'decode')
    require(nearest(1 << 66) == 0 and nearest(-(1 << 67)) == 0x8001,
            'subnormal control')
    require(nearest(S + S//256) == 0x3f80 and
            nearest(-S - 3*S//256) == 0xbf82, 'midpoint tie control')
    require(expneg(0) == (W, W) and expneg(1536)[0] > 0, 'weight range')
    # One ULP corruption of a synthetic exact tie must change each verdict.
    boxes = [(S, S)]*64
    d = [S]*64
    p = d[:8]
    for replacement, expected in ((d, 'exact_tie'),
                                  (d[:-1] + [bf(0x3f81)], 'completion_strict')):
        test = comparison(boxes, p, replacement)
        require(all(test[k]['verdict'] == expected for k in ('real', 'finite_bf16')),
                'mutated Desktop')
    p[0] = bf(0x3f7f)
    test = comparison(boxes, p, d)
    require(all(test[k]['verdict'] == 'desktop_strict' for k in ('real', 'finite_bf16')),
            'mutated archive')
    mid = [(S+S//256, S+S//256)]*64
    test = comparison(mid, d[:8], d)
    for bounds in (mid, [(S, S + S//128)]*64):
        try:
            exact_nearest_hex(bounds)
        except ValueError as e:
            require(str(e) in ('ambiguous full-vector rounding', 'possible midpoint'),
                    'unexpected rounding check error')
        else:
            raise ValueError('did not catch ambiguous grid cell')
    require((test['real']['verdict'], test['finite_bf16']['verdict']) ==
            ('completion_strict', 'exact_tie'), 'finite versus real')
    require(determinant([[0,1],[3,1]]) == -3 and
            determinant([[1,2],[2,4]]) == 0 and
            len(pivot_ticks({1:[1,2],2:[2,4]})) == 1, 'rank controls')
    return ['ambiguous_rounding_rejected', 'rank_controls', 'signed_zero_and_unit', 'subnormal', 'midpoint_ties_even', 'weight_range',
            'exact_tie', 'mutated_desktop', 'mutated_prefix', 'finite_versus_real']


def run(root):
    tests = controls()
    blocks, latent, originals, outputs = inputs(root)
    results = []
    for block_id, rows, queries in blocks:
        for q in queries:
            k = block_id + q[:3]
            if k not in originals:
                continue
            line, prefix = originals[k]
            boxes = target(k[0], rows, q)
            p, desktop = parse(prefix, 8), parse(outputs[k], 64)
            r = comparison(boxes, p, desktop)
            whole = exact_nearest_hex(boxes)
            require(whole[32:] == r['hypothetical_nearest_tail_hex'], 'nearest tail')
            r['nearest_64'] = whole
            r['nearest_64_ppq'] = relative_ppq(loss(boxes, parse(whole, 64)),
                                               loss(boxes, [0]*64))
            real, finite = r['real'], r['finite_bf16']
            real['tie_possible'] = real['verdict'] != 'desktop_strict'
            finite['tie_possible'] = finite['verdict'] == 'exact_tie'
            if finite['verdict'] == 'completion_strict':
                finite['tie_exclusion'] = exclude_finite_tie(
                    k[0], rows, q, boxes, p, desktop, finite)
            results.append(dict(line=line, key=k, observed_prefix_hex=prefix, **r))
    results.sort(key=lambda r: r['line'])
    require(len({r['line'] for r in results}) == len(results) == 50, 'case coverage')
    summary = {}
    for domain in ('real', 'finite_bf16'):
        summary[domain] = dict(tie_possible_lines=[r['line'] for r in results
                                                   if r[domain]['tie_possible']],
                               counts=Counter(r[domain]['verdict'] for r in results),
                               exceptions={str(r['line']):r[domain]['verdict']
                                           for r in results
                                           if r[domain]['verdict'] != 'desktop_strict'})
    result = dict(summary=summary, controls=tests, pins=PINS, latent=latent, cases=results,
                endpoint_agreement_and_strict_interior=64*len(results),
                gap_definition='best possible squared L2 error minus Desktop squared L2 error, times 2^400',
                ppq_definition='outward relative L2 bounds times 10^15',
                synthetic_only=True, v72='HOLD')
    return result


def vectors(result):
    for r in result['cases']:
        yield json.dumps(dict(line=r['line'], key=r['key'], hex=r['nearest_64']),
                         separators=(',', ':'), sort_keys=True) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--nearest-jsonl', type=Path, help='New file for reference vectors')
    args = parser.parse_args()
    result = run(args.root)
    if args.nearest_jsonl is not None:
        with args.nearest_jsonl.open('x', encoding='ascii', newline='') as f:
            f.writelines(vectors(result))
    print(json.dumps(result, indent=2, sort_keys=True))
