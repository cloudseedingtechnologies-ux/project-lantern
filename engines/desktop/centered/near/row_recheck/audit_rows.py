#!/usr/bin/env python3
"""Independent exact Hermite row audit for the archived 3,041-tick list.

Reads only the three pinned passive upstream inputs. No upstream modules loaded.
Run python3 -IBS audit_rows.py ../upstream > receipt.json
Use --witnesses for a small direct cross-check at +/-113 and +/-126 only.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
import json
from math import factorial, gcd, lcm, prod
from pathlib import Path
import sys

PINS = {
    'DESKTOP.md': '992e08552146594fc5bd2f8410c39d79be3116fbb8ea8dbb69140ed68ecb5d77',
    'desktop_range.json': '9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f',
    'desktop_result.json': 'f887c51dd87adea71220761b416ff8e9d4a9d8798cbb54bc09ef5b3939530c58',
}
P = 2**31 - 1
C = {i: F(2**64, 2**64 - i) for i in (6, 12)}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def inputs(path):
    docs = {}
    for name, digest in PINS.items():
        data = (path / name).read_bytes()
        check(sha256(data).hexdigest() == digest, f"{name} hash")
        if name.endswith('.json'):
            docs[name] = json.loads(data)
    return docs['desktop_range.json'], docs['desktop_result.json']


def tick_hash(ticks):
    return sha256(b''.join(t.to_bytes(19, 'big') for t in sorted(ticks))).hexdigest()


def first_missing(ticks):
    t = 1
    while t in ticks:
        t += 1
    return t


def certificates(archive, added):
    known = {}
    for a, k, p, omitted in archive['proofs']:
        check(p == 12, "unexpected multiplicity")
        tick = a << (149 - k)
        check(tick not in known, "duplicate archive tick")
        known[tick] = (a, k, omitted, [])
    check(len(known) == archive['positive'] == added['original_positive'] == 1452, "old count")
    check(first_missing(known) == archive['first_missing'] == 113, "old gap")
    check(tick_hash(known) == archive['ticks_sha256'], "old digest")
    for tick, a, k, omitted, shapes in added['added']:
        check(tick not in known and shapes, "duplicate or empty addition")
        known[tick] = (a, k, omitted, shapes)
    check(tick_hash(known) == added['positive_sha256'], "extended digest")
    check(first_missing(known) == added['first_missing'] == 127, "new gap")
    check(len(known) == 1452 + added['added_positive'] == 1520, "new count")
    for tick, (a, k, omitted, shapes) in known.items():
        check(0 < a and a % 2 and 64 <= k <= 149 and a << 64 <= 1 << k,
              "invalid reduced tick")
        check(a << (149 - k) == tick, "tick mismatch")
        check(sorted(set(omitted)) == omitted and set(omitted) <= set(range(13)), "omissions")
        check(len(dict(shapes)) == len(shapes), "repeated shape node")
        for i, power in shapes:
            check(0 <= i <= 12 and i not in omitted and 1 <= power <= 3 and
                  2 * power <= len(omitted), "invalid shaping")
    return known


def poly_mul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return tuple(out)


def from_roots(roots):
    coeff = [1]
    for root in roots:
        coeff.append(0)
        for h in range(len(coeff) - 1, 0, -1):
            coeff[h] = coeff[h - 1] - root * coeff[h]
        coeff[0] *= -root
    return tuple(coeff)


def evaluate(poly, x):
    t = 0
    for w in reversed(poly):
        t = t * x + w
    return t


def primitive_radius(poly, points):
    """Unweighted half-oscillation. The caller provides all stationary points."""
    common = lcm(*range(1, len(poly) + 1))
    primitive = (0,) + tuple(c * (common // j) for j, c in enumerate(poly, 1))
    vals = [evaluate(primitive, x) for x in points]
    return F(max(vals) - min(vals), 2 * common)


@dataclass(frozen=True)
class Row:
    kind: str
    index: int
    degree: int
    m: int
    poly: tuple
    # Factorial-adjusted coefficients [u^r]R(i+u) r!/m!, r >= m.
    deriv: tuple
    column_gcd: tuple
    radius: F

    @property
    def name(self):
        return f"{self.kind}{self.index}"


@cache
def make_row(d, kind, index):
    p = {6: 4, 12: 12}[d]
    roots = [i for i in range(d + 1) for _ in range(p)]
    if kind == 'G':
        roots.remove(index)
    elif kind == 'H':
        roots += [d // 2] * index
    else:
        raise ValueError("unrecognized row")
    mult = [roots.count(i) for i in range(d + 1)]
    n, m = len(roots), min(mult)
    poly = from_roots(roots)
    deriv = []
    for i in range(d + 1):
        # Multiply shifted factors directly. An independent derivative recurrence
        # at witness ticks below starts from the unshifted coefficients instead.
        shifted = from_roots([x - i for x in roots])
        check(next(r for r, x in enumerate(shifted) if x) == mult[i], "root order")
        deriv.append(tuple(shifted[r] * (factorial(r) // factorial(m)) for r in range(m, n + 1)))
    g = tuple(gcd(*terms) for terms in zip(*deriv))
    return Row(kind, index, n, m, poly, tuple(deriv), g, primitive_radius(poly, range(d + 1)))


@cache
def shape(i, power):
    """Compute c_j by synthetic division in v=u-6 and verify the full identity."""
    L = (1,)
    for _ in range(power):
        L = poly_mul(L, (529, 0, -16))
    L_i = evaluate(L, i - 6)
    check(L_i != 0, "multiplier vanishes at retained node")
    q = [L[-1]]
    for c in L[-2:0:-1]:
        q.append(c + (i - 6) * q[-1])
    q.reverse()
    check(poly_mul((6 - i, 1), q) == (L[0] - L_i,) + L[1:], "multiplier division")
    G = make_row(12, 'G', i)
    # Construct L in u from its two roots without polynomial recentering.
    multiplier = (1,)
    for _ in range(power):
        multiplier = poly_mul(multiplier, (-1, 4))
        multiplier = poly_mul(multiplier, (47, -4))
    full = poly_mul(G.poly, multiplier)
    linear = [0] * len(full)
    for j, term in enumerate(G.poly):
        linear[j] = L_i * term
    for j, coefficient in enumerate(q):
        for h, term in enumerate(make_row(12, 'H', j).poly):
            linear[h] += coefficient * term
    check(tuple(linear) == full, "area identity coefficient mismatch")
    points = list(range(13)) + [F(1, 4), F(47, 4)]
    radius = primitive_radius(full, points) / abs(L_i)
    return tuple(F(z, L_i) for z in q), radius


@cache
def global_derivatives(poly, m, width):
    """Independently differentiate whole polynomials, then take finite differences.

    Integer forward differences of node values and the original values generate
    the same ideal. Their gcd is therefore a second way of checking the divisor.
    Accumulate exact unit-interval integrals as a cross-check on the radii.
    """
    ds = poly
    gs = []
    denominator = factorial(len(poly))
    increments = [0] * (width - 1)
    for r in range(len(poly)):
        values = [evaluate(ds, i) for i in range(width)]
        for i in range(width - 1):
            increments[i] += values[i] * (denominator // factorial(r + 1))
        if r < m:
            check(not any(values), "global polynomial multiplicity")
        else:
            g = 0
            while values:
                g = gcd(g, values[0])
                values = [y - x for x, y in zip(values, values[1:])]
            quotient, rem = divmod(g, factorial(m))
            check(rem == 0, "global factorial division")
            gs.append(quotient)
        ds = tuple(j * x for j, x in enumerate(ds) if j)
    primitive = [0]
    for increment in increments:
        primitive.append(primitive[-1] + increment)
    return tuple(gs), F(max(primitive) - min(primitive), 2 * denominator)


def global_equation(pieces, target, a, k):
    """Recompose t*f(tu) = P(u) from the signed area decomposition.

    Recover Q = F(tu) from Q - Q' / t = P/t by a top-down polynomial
    recurrence. This whole-polynomial test uses no local node expansion.
    """
    den = lcm(*(scale.denominator for scale, _ in pieces))
    N = max(len(poly) for _, poly in pieces) - 1
    P_int = [0] * (N + 1)
    for scale, poly in pieces:
        numerator = scale.numerator * (den // scale.denominator)
        for j, c in enumerate(poly):
            P_int[j] += numerator * c
    # Z = den * a^(N+1) * Q / q, so Z = a^N * P_int + (q/a)*Z'.
    Z = [0] * (N + 1)
    aN = a**N
    Z[N] = aN * P_int[N]
    for j in reversed(range(N)):
        shifted, rem = divmod(Z[j + 1], a)
        check(rem == 0, "global coefficient division")
        Z[j] = aN * P_int[j] + (((j + 1) * shifted) << k)
    multiplier = den * aN * a
    for i, x in enumerate(target):
        check((evaluate(Z, i) << k) == x * multiplier, "global equation entry")


def weighted_row(row, a):
    """Reusable across all k for this odd a. Gcd commutes with common factors."""
    powers = [a**r for r in range(row.degree - row.m, -1, -1)]
    adjusted = tuple(tuple(x * y for x, y in zip(entry, powers)) for entry in row.deriv)
    D = 0
    for index, (g, power) in enumerate(zip(row.column_gcd, powers)):
        D = gcd(D, (g * power) << (64 * index))
    gs, radius = global_derivatives(row.poly, row.m, len(row.deriv))
    check(radius == row.radius, "piecewise radius")
    alternative = 0
    for j, g in reversed(list(enumerate(gs))):
        alternative = gcd(alternative, (g * a**(len(gs) - 1 - j)) << (64 * j))
    check(D > 0 and D == alternative, "independent row divisor")
    return adjusted, D


def integer_vectors(weighted, k):
    adjusted, D = weighted
    raw, normalized = [], []
    for entry in adjusted:
        t = 0
        for x in reversed(entry):
            t = (t << k) + x
        u, r = divmod(t, D)
        check(r == 0 and u > 0, "nonintegral or nonpositive entry")
        raw.append(t)
        normalized.append(u)
    return tuple(raw), tuple(normalized)


def direct_vectors(row, a, k):
    """Witness-only independent route. Repeated differentiation, no shifted factors."""
    q = 1 << k
    # F_R = q^(n-m)t^n/m! sum_r t^(-r) R^(r)(x/t).
    # Multiply by m! q^m to avoid fractions and evaluate at x=i*t.
    d = len(row.deriv) - 1
    amplitudes = [0] * (d + 1)
    poly = row.poly
    divisor = 0
    for r in range(row.degree + 1):
        scale = a**(row.degree - r)
        for i in range(d + 1):
            c = evaluate(poly, i)
            amplitudes[i] += c * scale * q**r
            if r >= row.m:
                divisor = gcd(divisor, (c * scale // factorial(row.m)) << (64 * (r - row.m)))
        poly = tuple(j * x for j, x in enumerate(poly) if j)
    scale_out = factorial(row.m) * q**row.m
    vals = [divmod(x, scale_out) for x in amplitudes]
    check(all(r == 0 for _, r in vals), "witness scale")
    return tuple(v for v, _ in vals), divisor


def determinant(A):
    """Exact modular elimination on a square matrix, checking every pivot."""
    rows = [[x % P for x in row] for row in A]
    n = len(rows)
    det = 1
    for j in range(n):
        pivot = next((i for i in range(j, n) if rows[i][j]), None)
        check(pivot is not None, "zero modular determinant")
        if pivot != j:
            rows[j], rows[pivot] = rows[pivot], rows[j]
            det = -det
        row = rows[j]
        det = (det * row[j]) % P
        rec = pow(row[j], -1, P)
        for i in range(j + 1, n):
            other = rows[i]
            mult = (other[j] * rec) % P
            for l in range(j + 1, n):
                other[l] = (other[l] - mult * row[l]) % P
    return det


def nearest(x):
    # Independent half-to-even definition including negative values.
    n, r = divmod(x.numerator, x.denominator)
    return n + int(2 * r > x.denominator or (2 * r == x.denominator and n % 2))


def parameters(d, a, k):
    if d == 6:
        return 1 << 296, F(1, 1 << 4450)
    B = 102 << 592
    b = (6 * a).bit_length()
    M = min(168, 2 * (820 // b))
    tail = F(2 * B * C[6], factorial(M) << (M.bit_length() - 1)) * F(1 << b, 1 << k)**(M + 1)
    return B, tail


def charges(row, D, a, k, B, limit):
    n, m = row.degree, row.m
    U = C[12] * limit * (factorial(n) // factorial(m)) * (1 << (k * (n - m))) / D
    A = F(C[12] * B * a**(n + 1), factorial(m) * D * (1 << (k * (m + 1))))
    check(A > 0 and U > 0, "charge signs")
    return A, U


def encode_integer(x):
    """Signed two's complement with a length prefix, all big endian."""
    b = x.to_bytes((x.bit_length() + 8) // 8, 'big', signed=True)
    return len(b).to_bytes(4, 'big') + b


def feed(stream, *vectors):
    for vect in vectors:
        stream.update(encode_integer(len(vect)))
        for x in vect:
            stream.update(encode_integer(x))


def bounds(x):
    """An exact enclosing interval in integer multiples of 10^-18."""
    floor, r = divmod(x.numerator * 10**18, x.denominator)
    return [floor, floor + int(bool(r))]


def matrix(tick, a, k, d, omit, shaped, reused, counts, maxima, sha, witnesses):
    width = d + 1
    kept = [i for i in range(width) if i not in omit]
    rows = [make_row(d, 'G', i) for i in kept]
    rows += [make_row(d, 'H', j) for j in range(len(omit))]
    check(len(rows) == width, "matrix not square")
    B, limit = parameters(d, a, k)
    raw, norm, divisors, charge = [], [], [], []
    witness = tick in (113, 126)
    for row in rows:
        key = (d, row.kind, row.index)
        if key not in reused:
            reused[key] = weighted_row(row, a)
            counts['divisor_cases_two_methods'] += 1
        coefficients, D = reused[key]
        X, Y = integer_vectors((coefficients, D), k)
        if witness:
            check((X, D) == direct_vectors(row, a, k), "independent derivative witness")
            counts['direct_witness_rows'] += 1
        raw.append(X)
        norm.append(Y)
        divisors.append(D)
        charge.append(charges(row, D, a, k, B, limit))
    corrected = list(norm)
    shape_info = {}
    cost_records = {}
    for ri, row in enumerate(rows):
        A, U = charge[ri]
        cost = A * row.radius + U
        # These area coefficients determine the complete actual matrix row
        # once their known positive common factor B*C[12] is removed.
        pieces = [(A, row.poly)]
        label = 'midpoint' if d == 6 else 'plain_margin'
        if row.kind == 'G' and row.index in shaped:
            label = 'shaped_margin'
            cs, radius = shape(row.index, shaped[row.index])
            counts['shaped'] += 1
            exponent = shaped[row.index]
            J_num = row.poly
            for _ in range(exponent):
                J_num = poly_mul(J_num, (-47, 192, -16))
            J_den = (529 - 16 * (row.index - 6)**2)**exponent
            pieces = [(A / J_den, J_num)]
            counts['plain_shaped_ge_one'] += int(cost >= 1)
            plain_cost = cost
            cost = U + radius * A
            Z = []
            anchor_sum, residual_sum = F(0), F(0)
            for j, c in enumerate(cs):
                h = len(kept) + j
                AH, UH = charge[h]
                ratio = c * A / AH
                z = nearest(ratio)
                check(z == round(ratio), "signed nearest mismatch")
                Z.append(z)
                residual = z * AH - c * A
                pieces.append((residual, rows[h].poly))
                counts['nonzero_residuals'] += int(residual != 0)
                check(2 * abs(residual) <= AH, "residual exceeds half step")
                anchor_sum += abs(z) * UH
                residual_sum += 2 * rows[h].radius * abs(residual)
                counts['nonzero_shears'] += int(z != 0)
                counts['negative_shears'] += int(z < 0)
                counts['half_step_shears'] += int(2 * abs(residual) == AH)
            cost += anchor_sum + residual_sum
            # Integer matrix addition, followed by an inverse check.
            shifts = [sum(z * norm[len(kept) + j][i] for j, z in enumerate(Z))
                      for i in range(width)]
            corrected[ri] = tuple(x + y for x, y in zip(norm[ri], shifts))
            check(tuple(x - y for x, y in zip(corrected[ri], shifts)) == norm[ri],
                  "inverse shear")
            if witness:
                shape_info[row.name] = {
                    'z': Z,
                    'plain_q18': bounds(plain_cost),
                    'shaped_area_q18': bounds(radius * A),
                    'base_anchor_q18': bounds(U),
                    'added_anchor_q18': bounds(anchor_sum),
                    'full_residual_q18': bounds(residual_sum),
                    'total_q18': bounds(cost),
                }
        global_equation([(scale / (B * C[12]), poly) for scale, poly in pieces],
                        corrected[ri], a, k)
        counts['global_reconstruction_entries'] += width
        check(0 < cost < 1, f"row bound at tick {tick} {row.name}")
        if witness:
            cost_records[row.name] = bounds(cost)
        for kind in [label, f'd{d}']:
            if kind not in maxima or cost > maxima[kind][0]:
                maxima[kind] = (cost, tick, row.name)
        counts['inequalities'] += 1
    check(corrected[len(kept):] == norm[len(kept):], "auxiliary row changed")
    det_raw, det_norm, det_new = map(determinant, (raw, norm, corrected))
    check(det_raw == (det_norm * prod(divisors)) % P, "scaling determinant")
    check(det_norm == det_new, "integer operations altered determinant")
    counts['matrices'] += 1
    counts['entries_per_stage'] += width**2
    counts['negative_final_entries'] += sum(x < 0 for row in corrected for x in row)
    counts['zero_final_entries'] += sum(x == 0 for row in corrected for x in row)
    for stage, ints in zip(('raw', 'normalized', 'final'), (raw, norm, corrected)):
        feed(sha[stage], (tick, d), divisors, *ints)
    if witness:
        witnesses[f'{tick}/{d}'] = {
            'signed_ticks': [tick, -tick], 'a': a, 'k': k,
            'omissions': omit, 'shapes': shape_info,
            'cost_q18': cost_records, 'D': divisors,
            'det_mod': [det_raw, det_norm, det_new]
        }


def audit(directory, only_witnesses):
    archive, added = inputs(directory)
    known = certificates(archive, added)
    if only_witnesses:
        known = {t: known[t] for t in (113, 126)}
    signed = sorted({0, *known, *(-t for t in known)})
    by_a = defaultdict(list)
    for t, (a, k, omit, shaped) in known.items():
        by_a[a].append((t, k, omit, shaped))
    counts, maxima, witnesses = Counter(), {}, {}
    sha = {stage: sha256() for stage in ('raw', 'normalized', 'final')}
    for a, group in sorted(by_a.items()):
        reused = {}
        for t, k, omit, shaped in sorted(group):
            matrix(t, a, k, 6, [], {}, reused, counts, maxima, sha, witnesses)
            matrix(t, a, k, 12, omit, dict(shaped), reused, counts, maxima, sha, witnesses)
    check(counts['matrices'] == 2 * len(known), "matrix count")
    check(counts['inequalities'] == 20 * len(known), "inequality count")
    if not only_witnesses:
        check(len(signed) == added['signed_ticks'] == 3041, "signed count")
        check(counts['matrices'] == added['full_rank_matrices'], "reported matrices")
        check(counts['inequalities'] == added['inequalities'], "reported inequalities")
        check(counts['shaped'] == 139 and counts['nonzero_shears'] == 789, "modification counts")
    return {
        'scope': 'two-witness' if only_witnesses else '3041-list',
        'pins': PINS,
        'modulus': P,
        'matrix_order': 'odd ascending, tick ascending, d=6 then d=12, kept G then auxiliary H',
        'counts': dict(counts),
        'positive_sha256': tick_hash(known),
        'signed_ticks': len(signed),
        'signed_json_sha256': sha256(json.dumps(signed, separators=(',', ':')).encode()).hexdigest(),
        'matrix_sha256': {k: v.hexdigest() for k, v in sha.items()},
        'max_cost_q18': {key: {'bounds': bounds(cost), 'tick': t, 'row': row}
                         for key, (cost, t, row) in maxima.items()},
        'witnesses': witnesses,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--witnesses', action='store_true')
    args = parser.parse_args()
    json.dump(audit(args.directory, args.witnesses), sys.stdout, sort_keys=True, indent=2)
    print()


if __name__ == '__main__':
    main()
