"""Integer differential oracle for the synthetic two-lane Q8/binary16 profile.

No auditor, producer or hardware imports. No floating arithmetic, including the
binary16 codec. See ORACLE.md for the edge identities and evidence boundaries.
"""
import json
import struct
from fractions import Fraction
from math import gcd, isqrt

D = (1 << 30) * 3 * 5 * 7 * 1279      # exact common denominator
D2 = D * D
ULP24 = D >> 24
RECIP = (1 << 24) // 1279
RESIDUE = RECIP * 1279 - (1 << 24)
EDGES = (
    'omitted_mass', 'score_approximation', 'decoded_value', 'exp_evaluation',
    'normalization', 'hot_accumulation', 'cold_accumulation', 'reduction_order',
    'fallback_arithmetic', 'final_output_rounding',
)


def _nearest(n, d):
    """Round n/d to the nearer integer, with both signs of a tie going to even."""
    q, r = divmod(n, d)
    twice = r + r
    return q + int(twice > d or (twice == d and q & 1))


def _half(bits):
    """Finite little-endian binary16 word to an integer in units of 2^-24."""
    exponent, mantissa = divmod(bits & 32767, 1024)
    if exponent == 31:
        raise ValueError('non-finite binary16')
    n = ((1024 + mantissa) << (exponent - 1)) if exponent else mantissa
    return -n if bits & 32768 else n


def _word(micros):
    """Nearest binary16 word for an integer count of 2^-24 units. Zero is +0."""
    magnitude = abs(micros)
    shift = max(0, magnitude.bit_length() - 11)
    significand = _nearest(magnitude, 1 << shift)
    # A carry into 2048 automatically rolls into the next exponent field.
    word = (shift << 10) + significand
    if word >= 0x7c00:
        raise ValueError('binary16 overflow')
    return word | (0x8000 if micros < 0 else 0)


def _inputs(binary, route, delta):
    if type(binary) is not bytes or len(binary) != 512:
        raise ValueError('expected a 512-byte Q8 input')
    if route not in ('active', 'dense'):
        raise ValueError('unknown arithmetic route')
    if type(delta) is not int or not -65535 <= delta <= 65535:
        raise ValueError('invalid completion delta')
    a = list(struct.unpack('<256h', binary))
    a[129] += delta
    if not -32768 <= a[129] <= 32767:
        raise ValueError('inadmissible completion')
    return zip(a[:64], a[64:128], a[128:192], strict=True)


def _lanes(a, b):
    # Signed 1/64 units, then hot 1/16384, cold 1/8192 and merged 1/4096.
    u, v = _nearest(a, 4), _nearest(b, 4)
    hot = _nearest(u * RECIP, 64)
    cold = _nearest(255 * v * RECIP, 1 << 17)
    merged = _nearest(hot + 2 * cold, 4)
    return u, v, hot, cold, merged


def expected_output(binary, route, delta=0):
    """Reconstruct all 128 expected output bytes from the integer input."""
    samples = _inputs(binary, route, delta)
    if route == 'active':
        words = [_word(_lanes(a, b)[4] << 12) for a, b, _ in samples]
    else:
        words = [_word(_nearest((4*a + 2*b + c) << 8, 7) << 8) for a, b, c in samples]
    return struct.pack('<64H', *words)


def _residuals(a, b, c, h, dense):
    """Independent closed forms for each signed edge, in units of 1/D."""
    if dense:
        k = (4*a + 2*b + c) << 8
        f = _nearest(k, 7)
        return (0,) * 8 + ((7*f-k)*(D//(7 << 16)), h - f*(D >> 16))
    u, v, hot, cold, merged = _lanes(a, b)
    return (
        (4*a + 2*b - 6*c) * (D // (42*256)),
        4*(a - b) * (D // (30*256)),
        (16*u + 4*v - 4*a - b) * (D // (5*256)),
        4*(u - v) * (D // (5*1279*64)),
        (1024*u + 255*v) * RESIDUE * (D // (1279 << 30)),
        (64*hot - u*RECIP) * (D >> 20),
        ((cold << 17) - 255*v*RECIP) * (D >> 30),
        (4*merged - hot - 2*cold) * (D >> 14),
        0,
        h - merged * (D >> 12),
    )


def _unsigned_ratio(text):
    # Parse under the published 100-character reduced nonnegative ratio grammar.
    if type(text) is not str or not 0 < len(text) <= 100 or not text.isascii():
        raise ValueError('reference syntax')
    pieces = text.split('/')
    if len(pieces) > 2 or any(not x.isdigit() or (len(x) > 1 and x[0] == '0')
                              for x in pieces):
        raise ValueError('reference syntax')
    n = int(pieces[0])
    if len(pieces) == 1:
        return n, 1
    d = int(pieces[1])
    if d < 2 or gcd(n, d) != 1:
        raise ValueError('reference is not reduced')
    return n, d


def _reference(reference, e2):
    if reference is None:
        return 'NOT APPLICABLE', 'absent'
    if type(reference) is not list or len(reference) != 2:
        return 'FAIL', 'malformed'
    try:
        l, ld = _unsigned_ratio(reference[0])
        u, ud = _unsigned_ratio(reference[1])
    except ValueError:
        return 'FAIL', 'malformed'
    if l * ud > u * ld:
        return 'FAIL', 'inverted'
    if (l*D)**2 > e2*ld*ld:
        return 'FAIL', 'error below lower endpoint'
    if (u*D)**2 < e2*ud*ud:
        return 'FAIL', 'error above upper endpoint'
    return 'PASS', 'contains actual error'


def _ceiling(square):
    # ceil(sqrt(square) / ULP24) using integer square roots only.
    n = (isqrt(square - 1) // ULP24 + 1) if square else 0
    return Fraction(n, 1 << 24)


def analyze(binary, out, route, reference=None, delta=0):
    """Return exact oracle values and statuses. All numerical fields are Fractions.

    The reference belongs to the supplied delivery on the actual input (delta 0).
    A delta applies to the reported completion's target, stage model and labels.
    Input encoding or range violations raise ValueError. An invalid reference
    instead produces a separate FAIL so other arithmetic is still evaluated.
    """
    if type(out) is not bytes or len(out) != 128:
        raise ValueError('expected a 128-byte binary16 output')
    received = [_half(w) * ULP24 for w in struct.unpack('<64H', out)]
    targets = []
    terms2 = [0] * len(EDGES)
    dot = 0
    for j, (a, b, c) in enumerate(_inputs(binary, route, delta)):
        t = (4*a + 2*b + c) * (D // (7*256))
        h = received[j]
        targets.append(t)
        dot += t*h
        edge = _residuals(a, b, c, h, route == 'dense')
        if sum(edge) != h - t:
            raise ArithmeticError('edge identity')
        for k, x in enumerate(edge):
            terms2[k] += x*x
    y2 = sum(v*v for v in targets)
    h2 = sum(v*v for v in received)
    err = sum((t-h)**2 for t, h in zip(targets, received, strict=True))
    # Expanded form, independently compared with the direct norm calculation.
    gap = 49 * (99*y2 - 200*dot + 100*h2)
    if gap != 49 * (100*err - y2):
        raise ArithmeticError('deficit identity')
    true_err = err
    if delta:
        diff = targets[1] - received[1]
        true_err += (diff - delta*(D // (7*256)))**2 - diff**2
    status, why = _reference(reference, true_err)
    return dict(
        error2=Fraction(err, D2), actual_error2=Fraction(true_err, D2),
        target2=Fraction(y2, D2), h2=Fraction(h2, D2), deficit=Fraction(gap, D2),
        term2={k: Fraction(q, D2) for k, q in zip(EDGES, terms2, strict=True)},
        terms={k: _ceiling(q) for k, q in zip(EDGES, terms2, strict=True)},
        decision='PASS' if 100*err <= y2 else 'FAIL',
        fp='PASS' if expected_output(binary, route, delta) == out else 'FAIL',
        expected_label=targets.index(max(targets)), received_label=received.index(max(received)),
        reference_consistency=status, reference_reason=why,
    )


def tests():
    """Deterministic, JSON-serializable self-checks. Expected outcomes are explicit."""
    rows = []

    def check(name, expected, actual):
        rows.append({'id': 'oracle.'+name, 'expected': expected, 'actual': actual,
                     'pass': json.dumps(expected, sort_keys=True) == json.dumps(actual, sort_keys=True)})

    def rejects(f):
        try:
            f()
        except ValueError:
            return True
        return False

    def constant(a=0, b=0, c=0, masked=0):
        return struct.pack('<256h', *([a]*64 + [b]*64 + [c]*64 + [masked]*64))

    def half(word):
        return word.to_bytes(2, 'little')*64

    check('signed_ties', [-2, -2, 0, 0, 2, 2], [_nearest(k, 2) for k in (-5, -3, -1, 1, 3, 5)])
    check('codec_edges', [0, 1, 1023, 1024, 1 << 24, -(1 << 24), 65504 << 24],
          [_half(k) for k in (0x8000, 1, 1023, 1024, 0x3c00, 0xbc00, 0x7bff)])
    finite = nonfinite = mismatches = 0
    for word in range(65536):
        try:
            x = _half(word)
        except ValueError:
            nonfinite += 1
            mismatches += (word & 0x7c00) != 0x7c00
        else:
            finite += 1
            mismatches += _word(x) != (0 if word == 0x8000 else word)
    check('all_binary16_words', [63488, 2048, 0], [finite, nonfinite, mismatches])
    # Nearest-even at a significand carry, then canonical +0 versus received -0.
    check('binade_carry', [0x3fff, 0x4000, 0xc000],
          [_word(n) for n in ((2 << 24)-8193, (2 << 24)-8192, 8192-(2 << 24))])
    zero = constant()
    sign = analyze(zero, half(0x8000), 'active', ['0', '0'])
    check('signed_zero', ['PASS', 'FAIL', 'PASS', 0],
          [sign['decision'], sign['fp'], sign['reference_consistency'], sign['received_label']])
    check('subnormal_at_zero_target', 'FAIL', analyze(zero, half(1), 'dense')['decision'])
    for w in (0x7c00, 0xfc00, 0x7c01, 0x7e00):
        check('nonfinite_'+hex(w), True, rejects(lambda: analyze(zero, half(w), 'active')))
    check('input_length', True, rejects(lambda: expected_output(bytes(511), 'dense')))
    check('return_length', True, rejects(lambda: analyze(zero, bytes(127), 'active')))
    check('unknown_route', True, rejects(lambda: expected_output(zero, 'other')))
    check('masked_row', True, expected_output(constant(1, 2, 3, -32768), 'dense') ==
          expected_output(constant(1, 2, 3, 32767), 'dense'))
    ten = constant(2560, 2560, 2560)
    for word, want in [(0x487f, 'FAIL'), (0x4880, 'PASS'), (0x4980, 'PASS'), (0x4981, 'FAIL')]:
        result = analyze(ten, half(word), 'dense', ['8', '8'])
        check('ten_'+hex(word), [want, want], [result['decision'], result['reference_consistency']])
    for raw, word in [(2049, 0x4800), (2051, 0x4802), (-2049, 0xc800), (-2051, 0xc802),
                      (-32768, 0xd800), (32767, 0x5800)]:
        check('dense_round_'+str(raw), True,
              expected_output(constant(raw, raw, raw), 'dense') == half(word))
    omission = constant(c=256)
    exposed = analyze(omission, bytes(128), 'active', ['8/7', '8/7'])
    check('faithful_omission', ['PASS', 'FAIL', 'PASS', '64/49', '6336'],
          [exposed['fp'], exposed['decision'], exposed['reference_consistency'],
           str(exposed['term2']['omitted_mass']), str(exposed['deficit'])])
    dense = analyze(omission, half(0x3092), 'dense')
    check('dense_retry', ['PASS', 'PASS', str(Fraction(64, (7*32768)**2)), str(Fraction(64, 32768**2))],
          [dense['fp'], dense['decision'], str(dense['term2']['fallback_arithmetic']),
           str(dense['term2']['final_output_rounding'])])
    check('dense_only_two_debits', 2, sum(x != 0 for x in dense['term2'].values()))
    altered = analyze(omission, bytes(128), 'active', ['8/7', '8/7'], 1)
    check('reference_belongs_to_actual', ['PASS', True, 1, 0],
          [altered['reference_consistency'], altered['actual_error2'] < altered['error2'],
           altered['expected_label'], altered['received_label']])
    active = analyze(constant(1061, -711, 126), half(0x4185), 'active')
    edges = ['1033/5376', '443/480', '-1/256', '443/102320', '-64740405/686657896448',
             '27/1048576', '25803/536870912', '-1/16384', '0', '-3/4096']
    check('active_all_debits', [str(64 * Fraction(q)**2) for q in edges],
          [str(active['term2'][key]) for key in EDGES])
    check('active_return', 'PASS', active['fp'])
    check('smallest_outward_ceiling', True, all(
        (b == 0 and v == 0) or ((b - Fraction(1, 1 << 24))**2 < v <= b*b)
        for key, b in active['terms'].items() for v in [active['term2'][key]]))
    for j, (reference, status) in enumerate([
            (None, 'NOT APPLICABLE'), (['0', '10'], 'PASS'), (['1000', '1000'], 'FAIL'),
            (['8/7', '2'], 'PASS'), (['0', '8/7'], 'PASS'), (['0', '1'], 'FAIL'),
            (['2', '3'], 'FAIL'), (['10', '1'], 'FAIL'), (['-1', '1'], 'FAIL'),
            (['0', '16/14'], 'FAIL'), (['0', '02'], 'FAIL'), (['0', '2/1'], 'FAIL'),
            (['0', '1/0'], 'FAIL'), ([False, 3], 'FAIL'), (['0', '9'*101], 'FAIL'),
            (['0', '9'*100], 'PASS'), ({'0': '10'}, 'FAIL'), (['0'], 'FAIL')]):
        check('reference_'+str(j), status, analyze(omission, bytes(128), 'active', reference)['reference_consistency'])
    for start, step in [(-32768, 65535), (32767, -65535)]:
        ans = analyze(constant(c=start), bytes(128), 'active', delta=step)
        check('wide_displacement_'+str(step), 1 if step > 0 else 0, ans['expected_label'])
        check('outside_i16_'+str(step), True,
              rejects(lambda: expected_output(constant(c=start), 'active', step+(1 if step > 0 else -1))))
    check('interior_delta_overflows', True, rejects(lambda: expected_output(constant(c=32767), 'active', 1)))
    check('boolean_delta', True, rejects(lambda: expected_output(zero, 'active', True)))
    # At the exact 10% boundary all three rational targets repeat in decimal.
    source = bytes(256) + struct.pack('<3h', 6, 30, 108) + bytes(250)
    got = struct.pack('<3H', 0x1c00, 0x2400, 0x2c40) + bytes(122)
    boundary = analyze(source, got, 'active')
    check('non_dyadic_equality', ['0', 'PASS', 2, 2],
          [str(boundary['deficit']), boundary['decision'], boundary['expected_label'], boundary['received_label']])
    return rows


if __name__ == '__main__':
    report = tests()
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if all(x['pass'] for x in report) else 1)
