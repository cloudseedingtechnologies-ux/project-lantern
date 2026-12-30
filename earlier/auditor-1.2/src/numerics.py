"""Pure arithmetic for Lantern's two-lane Q8 profile. No producer or evidence I/O."""
from decimal import Decimal, Context, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as Q
from functools import lru_cache
from math import isfinite, isqrt
import struct

PASS, FAIL, HOLD, NA = 'PASS', 'FAIL', 'HOLD', 'NOT APPLICABLE'
TERMS = ('omitted_mass', 'score_approximation', 'decoded_value', 'exp_evaluation',
         'normalization', 'hot_accumulation', 'cold_accumulation', 'reduction_order',
         'fallback_arithmetic', 'final_output_rounding')


def need(ok, why):
    if not ok:
        raise ValueError(why)


def rational(text):
    """Canonical fractions, no tolerance or float conversion."""
    need(type(text) is str and 0 < len(text) <= 100 and
         all(c in '0123456789-/' for c in text), 'rational syntax')
    try:
        value = Q(text)
    except (ZeroDivisionError, ValueError):
        raise ValueError('invalid rational') from None
    need(text == str(value), 'noncanonical rational')
    return value


def interval(pair, *, nonnegative=False):
    need(type(pair) is list and len(pair) == 2, 'interval requires exactly two endpoints')
    lo, hi = map(rational, pair)
    need(lo <= hi, 'inverted interval')
    if nonnegative:
        need(lo >= 0, 'negative absolute error')
    return lo, hi


def classify(lo, hi):
    need(lo <= hi, 'inverted deficit interval')
    return PASS if hi <= 0 else FAIL if lo > 0 else HOLD


def reference(lo, hi, b):
    need(0 <= lo <= hi and b >= 0, 'invalid reference interval or bound')
    return 'contradiction' if lo > b else 'consistent' if hi <= b else 'unresolved'


def assess_reference(pair, error2=None, *, required=False, matched=True):
    """First check the interval itself, then compare only with its own delivery."""
    if pair is None:
        return dict(status=HOLD if required else NA, reason='absent', observed=False)
    try:
        lo, hi = interval(pair, nonnegative=True)
    except ValueError as exc:
        return dict(status=FAIL, reason=str(exc), observed=True, well_formed=False)
    item = dict(observed=True, well_formed=True, interval=pair)
    if not matched or error2 is None:
        return dict(item, status=HOLD, reason='no bound delivery for comparison')
    need(error2 >= 0, 'negative squared error')
    if error2 < lo ** 2:
        return dict(item, status=FAIL, reason='actual error below lower endpoint')
    if error2 > hi ** 2:
        return dict(item, status=FAIL, reason='actual error above upper endpoint')
    return dict(item, status=PASS, reason='contains actual error')


def gate(e, h2):
    need(e >= 0 and h2 >= 0, 'negative bound')
    return PASS if 121 * e * e <= h2 else HOLD


def sq(v):
    return sum(x*x for x in v)


def root_upper(v2, precision=24):
    """Exact ceil(sqrt(v2) * 2**precision) / 2**precision."""
    need(v2 >= 0 and 0 <= precision <= 256, 'upper root domain')
    x = v2.numerator << (2*precision)
    y = v2.denominator
    k = isqrt(x // y)
    return Q(k + (k*k*y < x), 1 << precision)


def unpack(raw):
    need(type(raw) is bytes and len(raw) == 128, 'a 128-byte output is required')
    h = struct.unpack('<64e', raw)
    need(all(map(isfinite, h)), 'non-finite response')
    return tuple(map(Q, h))


def round_grid(x, bits):
    return Q(round(x * (1 << bits)), 1 << bits)


def rne_half(x):
    """For centers in this profile, magnitude never exceeds 130."""
    mag = abs(x)
    need(mag <= 130, 'outside expected binary16 casting range')
    if mag < Q(1, 1 << 14):
        return round_grid(x, 24)
    # Normalize a rational by comparing with a power of two, then round once.
    e = mag.numerator.bit_length() - mag.denominator.bit_length()
    if mag < Q(2) ** e:
        e -= 1
    return round_grid(x, 10-e)


def point_gap(truth, delivered, precision):
    """Reproducible diagnostic. This rounded point never grants any credit."""
    with localcontext(Context(prec=precision, rounding=ROUND_HALF_EVEN)):
        def to_decimal(v):
            return Decimal(v.numerator) / Decimal(v.denominator)
        y = tuple(map(to_decimal, truth))
        h = tuple(map(to_decimal, delivered))
        return 100 * sq(x-z for x, z in zip(y, h, strict=True)) - sq(y)


def centers(a, b, c, dense):
    full = (4*a + 2*b + c) / 7
    if dense:
        return (full,)*9 + (round_grid(full, 16),)
    u, v = round_grid(a, 6), round_grid(b, 6)
    w = Q(255, 256)
    g = Q(65536 // (4+w), 65536)
    hot, cold = 4*u*g, w*v*g
    left, right = round_grid(hot, 14), round_grid(cold, 13)
    total = round_grid(left+right, 12)
    return (full, (4*a + 2*b)/6, (4*a + b)/5, (4*u+v)/5,
            (4*u+w*v)/(4+w), hot+cold, left+cold, left+right, total, total)


def origin(binary):
    need(type(binary) is bytes and len(binary) == 512, 'a 512-byte input is required')
    return struct.unpack_from('<h', binary, 258)[0]


def analyze(binary, out, dense, delta=0):
    """Exact reference for one actual or specified alternate completion."""
    first = origin(binary)
    need(type(dense) is bool, 'invalid route')
    need(type(delta) is int and -32768 <= first+delta <= 32767, 'inadmissible completion')
    need(type(out) is bytes, 'invalid output type')
    # Return a fresh mapping so edits to an audit cannot affect cached decisions.
    d = _calculate(binary, out, dense, delta)
    return dict(d, term2=dict(d['term2']), terms=dict(d['terms']))


@lru_cache(maxsize=64)
def _calculate(binary, out, dense, delta):
    h = unpack(out)
    vals = struct.unpack('<256h', binary)
    truth, ideal = [], []
    bound2 = [Q(0)]*len(TERMS)
    for j in range(64):
        a, b, c = (Q(vals[i*64+j], 256) for i in range(3))
        if j == 1:
            c += Q(delta, 256)
        path = centers(a, b, c, dense)
        truth.append(path[0])
        ideal.append(rne_half(path[-1]))
        for k, (x, y) in enumerate(zip(path, (*path[1:], h[j]), strict=True)):
            bound2[k] += (x-y)**2
    target2 = sq(truth)
    error2 = sq(x-y for x, y in zip(truth, h, strict=True))
    z = 7
    n = [t*z for t in truth]
    deficit = 100*sq(x-z*y for x, y in zip(n, h, strict=True)) - sq(n)
    need(deficit == z*z*(100*error2-target2), 'inconsistent arithmetic')
    fp_bytes = struct.pack('<64e', *ideal)
    gap70, gap120 = (point_gap(truth, h, k) for k in (70, 120))
    def argmax(v):
        return max(range(64), key=v.__getitem__)
    return dict(deficit=deficit, target2=target2, error2=error2, h2=sq(h),
                term2=tuple(zip(TERMS, bound2)), terms=tuple(zip(TERMS, map(root_upper, bound2))),
                decision=classify(deficit, deficit), fp=PASS if out == fp_bytes else FAIL,
                decimal70=PASS if gap70 <= 0 else FAIL, decimal120=PASS if gap120 <= 0 else FAIL,
                gap70=str(gap70), gap120=str(gap120), expected_label=argmax(truth),
                received_label=argmax(h))
