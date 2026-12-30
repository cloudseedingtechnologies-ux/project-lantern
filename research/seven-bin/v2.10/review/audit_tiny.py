"""Independent arithmetic checks for the documented Lantern v2.9 tiny-query route.

Run python3 -IBS review/audit_tiny.py. No files, policy code, or panel required.
The large direct expressions, inequalities and grid search are offline oracles.
The modeled online operations are the small Horner, limb and rounding routines.
They are independent transcriptions, not tests of a linked production binary.
"""
from bisect import bisect_left
from math import factorial
import json

A = 1 << 149
S = 1 << 1936
U = 1 << 133
F = factorial(13)
J = F * A**13
K = 2 * F
SHIFT = 32
RADIX = 1 << 288
LAST = 0x3F80
GUARD = 1 << 342
MASS = 1 << 160


def require(value, label):
    if not value:
        raise ArithmeticError(label)


def grid(i):
    """Signed code rank -> BF16 value in units of 2**-133."""
    e, m = divmod(abs(i), 128)
    magnitude = m if e == 0 else (128 + m) << (e - 1)
    return -magnitude if i < 0 else magnitude


VALUES = [grid(i) for i in range(-LAST, LAST + 1)]


def nearest(n, d):
    """Independent binary search with integer distance and parity comparison."""
    k = bisect_left(VALUES, -((-n) // d))
    return min((i - LAST for i in (k - 1, k) if 0 <= i < len(VALUES)),
               key=lambda i: (abs(n - d * grid(i)), i & 1))


def rounded(n, d):
    """One online rounding divmod, returned as signed rank with canonical zero."""
    a = abs(n)
    shift = max(0, a.bit_length() - d.bit_length() - 7)
    if shift and a < d << (shift + 7):
        shift -= 1
    divisor = d << shift
    q, r = divmod(a, divisor)
    index = 128 * shift + q + int(2 * r + (q & 1) > divisor)
    return -index if n < 0 else index


def audit_grid():
    require(VALUES[0] == -U and VALUES[-1] == U, 'endpoints')
    require((grid(127), grid(128), grid(255), grid(256), grid(257)) ==
            (127, 128, 255, 256, 258), 'normal transitions')
    for i, v in enumerate(VALUES, -LAST):
        require(rounded(v, 1) == i, 'exact word')
    # Test one rational numerator increment either side of every true midpoint.
    # A non-power-of-two multiplier also exercises divisor normalization.
    for i in range(-LAST, LAST):
        a, b = grid(i), grid(i + 1)
        require(a < b, 'monotone')
        for offset, expected in ((-1, i), (0, i + (i & 1)), (1, i + 1)):
            n, d = 3 * (a + b) + offset, 6
            require(rounded(n, d) == nearest(n, d) == expected, 'rounding')
    return dict(legal_values=len(VALUES), adjacent_ties=2 * LAST,
                near_midpoints=4 * LAST, canonical_zero=True)


def weights(t):
    """Six Horner evaluations. Constants J and K are provisioned, not divided."""
    out = [J]
    for slope in range(1, 7):
        x = slope * t
        v = c = 1
        for step in range(1, 14):
            c *= 14 - step
            v = v * x + (c << (149 * step))
        out.append(v)
    return out


def direct(x):
    return sum((F // factorial(i)) * x**i * A**(13 - i) for i in range(14))


def seven_steps(w):
    require(w < RADIX**7, 'seven limbs')
    q = r = bits = 0
    for i in reversed(range(7)):
        limb = (w >> (288 * i)) & (RADIX - 1)
        n = (r << 288) | limb
        digit, r = divmod(n, K)
        bits = max(bits, n.bit_length())
        require(n < K * RADIX and digit < RADIX and 0 <= r < K, 'division width')
        q = (q << 288) | digit
        require(q * K + r == w >> (288 * i), 'prefix reconstruction')
    require((q, r) == divmod(w, K), 'direct division oracle')
    return q, bits


def tail_below(x, ticks, coarse=False):
    # J-scaled first omitted term x^14/(14*A), all later ratios <= x/(15*A).
    require(0 <= 2 * x < 15 * A, 'ratio')
    if coarse:
        return 2 * x**14 < ticks * 14 * A
    return x**14 * 15 * A < ticks * 14 * A * (15 * A - x)


def audit_weights():
    require(K * S == J and K.bit_length() == 34, 'grid scale')
    require((K * RADIX - 1).bit_length() == 322, 'dividend width')
    require(tail_below(6 * 306, 1, True) and not tail_below(6 * 307, 1, True),
            'factor two bound')
    for threshold, ticks in ((321, 1), (612, 1 << 13)):
        require(tail_below(6 * threshold, ticks), 'geometric bound')
        require((6 * (threshold + 1))**14 > ticks * 14 * A, 'first term exceeds budget')
    observed = 0
    for t in range(1, 613):
        w = weights(t)
        require(w == [direct(j * t) for j in range(7)], 'integer Taylor sum')
        q, bits = seven_steps(w[1])
        observed = max(observed, bits)
        require(tail_below(t, 1) and w[1] + 1 <= K * (q + 1), 'one tick')
        require(q >= S and q + 2 < 3 * S, 'local grid')
    largest = direct(6 * 612)
    den = MASS * (largest << SHIFT)
    outer_sum = U + grid(LAST + 1)
    bound = (2 * U + outer_sum) * MASS * (1 << 45)
    require(bound < GUARD, 'common nearest guard')
    bits = dict(raw=largest.bit_length(), shifted=(largest << SHIFT).bit_length(),
                denominator=den.bit_length(), numerator=(U * den).bit_length(),
                rounding_divisor=(den << 126).bit_length(),
                midpoint_product=(den * outer_sum).bit_length(),
                slack_triangle_bound=(den * (2 * U + outer_sum)).bit_length())
    require(bits['shifted'] <= 2048 and max(bits.values()) + 1 <= 2304, 'signed fit')
    return dict(original_cutoff=16, factor_two_bound=306, one_raw_tick=321,
                original_shifted_error_budget=612, tested_magnitudes=612,
                short_divisions_per_tiny_request=7, max_observed_dividend_bits=observed,
                magnitude_bits=bits)


def controls():
    # Reconstruct only the public analytic controls, directly from integer digits.
    c = (294, 5544, 15750, 0, -15750, -5544, -294)
    b = (60, 2160, 13500, 24000, 13500, 2160, 60)
    d = 2 * sum(1 << max(0, i - 133) for i in range(278))
    powers = [bisect_left(VALUES, 1 << i) - LAST for i in range(134)]
    w = [v << SHIFT for v in weights(1)]
    den = d * sum(w)
    # Independent degree-16 intervals for exp(j/A), all with common denominator
    # 16!*A^16. Their next-term majorant 2*6^17/(17*A) is below one tick.
    require(2 * 6**17 < 17 * A, 'independent tail')
    ref = [sum(factorial(16) // factorial(i) * j**i * A**(16 - i)
               for i in range(17)) for j in range(7)]
    diagnostics = []
    for z in (96, 100, 104, 108, 112):
        coeff = [((1 << z) - j) * (A * c[j] + b[j]) - A * b[j] for j in range(7)]
        for r in coeff:
            reconstructed = 0
            for i in range(278):
                exponent = max(0, i - 133) - 144
                rank = powers[min(133, i)] if (abs(r) >> i) & 1 else 0
                require(-144 <= exponent <= 0 and rank <= LAST, 'row bounds')
                reconstructed += grid(-rank if r < 0 else rank) << (144 + exponent)
            require(reconstructed == r, 'signed digit reconstruction')
        low = sum(r * v + min(0, r) for r, v in zip(coeff, ref))
        high = sum(r * v + max(0, r) for r, v in zip(coeff, ref))
        require(-d * sum(ref) < 100 * low <= 100 * high < 0, 'true residual range')
        # The perturbed half rounds down. The exact halves rely on the per-slope
        # identity, since a zero slack cannot clear the numerical threshold.
        for extras in (False, True):
            cols = [[d // 2 + r for r in coeff]]
            if extras:
                cols += [[d // 2] * 7] * 3 + [[v * d] * 7 for v in (9, 3, 3)]
            cols += [[0] * 7] * (64 - len(cols))
            for k, col in enumerate(cols):
                num = sum(n * v for n, v in zip(col, w))
                rank = rounded(num, den)
                require(rank == nearest(num, den), 'weighted rounding')
                require(rank == (9 if k == 4 else 3) if extras and 4 <= k <= 6
                        else rank == 0, 'analytic coordinate')
                left = grid(rank - 1) + grid(rank)
                right = grid(rank) + grid(rank + 1)
                slack = min(2 * num - den * left, den * right - 2 * num)
                if extras and 1 <= k <= 3:
                    require(slack == 0 and all(2 * n == right * d for n in col), 'tie')
                else:
                    require(slack > GUARD, 'midpoint guard')
                if k == 0:
                    first_bits = slack.bit_length()
        diagnostics.append(dict(z=z, first_rank=0, first_slack_bits=first_bits))
    return diagnostics


if __name__ == '__main__':
    print(json.dumps(dict(grid=audit_grid(), series=audit_weights(),
                          analytic_controls=controls()), indent=2, sort_keys=True))
