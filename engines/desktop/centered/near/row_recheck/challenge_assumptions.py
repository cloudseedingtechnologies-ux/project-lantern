#!/usr/bin/env python3
"""Mutation tests and mathematical counterexamples for the documented audit.
Loads our own companion module only and reads passive pinned JSON inputs.
"""
from fractions import Fraction as F
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import sys

spec = spec_from_file_location('row_recheck_own_math', Path(__file__).with_name('audit_rows.py'))
m = module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)


def reject(thunk, message):
    try:
        thunk()
    except ValueError as error:
        m.check(str(error) == message, f'unexpected rejection {error}')
        return str(error)
    raise ValueError(f'mutation escaped {message}')


def test_113(upstream):
    a, k, omit, shapes = m.certificates(*m.inputs(upstream))[113]
    m.check((a, k) == (113, 149) and dict(shapes)[2] == 3, 'fixture')
    B, lam = m.parameters(12, a, k)
    G = m.make_row(12, 'G', 2)
    H = [m.make_row(12, 'H', j) for j in range(6)]
    weights = [m.weighted_row(row, a) for row in [G, *H]]
    vectors = [m.integer_vectors(w, k)[1] for w in weights]
    charges = [m.charges(row, w[1], a, k, B, lam) for row, w in zip([G, *H], weights)]
    cs, radius = m.shape(2, 3)
    A = charges[0][0]
    J = G.poly
    for _ in range(3):
        J = m.poly_mul(J, (-47, 192, -16))
    main = A / (529 - 16 * 4**2)**3, J
    delta, z = [], []
    for j, c in enumerate(cs):
        aux = charges[j + 1][0]
        z.append(m.nearest(c * A / aux))
        delta.append((z[j] * aux - c * A, H[j].poly))
    residual = sum(2 * abs(value) * row.radius for (value, _), row in zip(delta, H))
    m.check(0 < residual < F(1, 10**18), 'residual fixture')

    def adjust(signed):
        return [sum(i * x for i, x in zip([1, *signed], column)) for column in zip(*vectors)]

    def recover(parts, actual):
        return m.global_equation([(s / (B * m.C[12]), p) for s, p in parts], actual, a, k)

    normalized = adjust(z)
    recover([main, *delta], normalized)
    missing = reject(lambda: recover([main], normalized), 'global equation entry')
    sign = reject(lambda: recover([main, *[(-v, p) for v, p in delta]], normalized),
                  'global equation entry')
    bad_z = [-z[0], *z[1:]]
    wrong_z = reject(lambda: recover([main, *delta], adjust(bad_z)), 'global equation entry')
    bad_D = weights[0][1] + 1
    divisor = reject(lambda: m.integer_vectors((weights[0][0], bad_D), k),
                     'nonintegral or nonpositive entry')
    rank = reject(lambda: m.determinant([normalized[:2], normalized[:2]]),
                  'zero modular determinant')
    # Exact narrow dyadic enclosure of the nonzero residual.
    r = residual.numerator.bit_length() - residual.denominator.bit_length()
    r -= int(residual < F(2)**r)
    m.check(F(2)**r <= residual < F(2)**(r + 1), 'residual log interval')
    return {'missing_residual_rejected': missing, 'residual_sign_rejected': sign,
            'first_shear_sign_rejected': wrong_z, 'wrong_divisor_rejected': divisor,
            'singular_matrix_rejected': rank, 'G2_full_residual_log2_floor': r}


def hypotheses():
    # Signed-anchor counterexample. P1=2, P2=2u-4 on [0,2].
    A1 = [2 * u for u in range(3)]
    A2 = [u**2 - 4 * u for u in range(3)]
    combined = [x + y for x, y in zip(A1, A2)]
    radius = F(max(combined) - min(combined), 2)
    actual = F(abs(sum(2 * p[1] - min(p) - max(p) for p in (A1, A2))), 2)
    # For t in (0,2^-64], each primitive and each midrange changes by
    # <= 2*t*integral |P_i| = 8*t. There are four quantities.
    m.check(actual == 1 and radius == F(1, 2) and F(1) - F(32, 2**64) > radius,
            'anchoring counterexample')
    # Legal bank with 2^16 copies of all +1, all mass exponents 0, same bin.
    # Contrast a deliberately non-nearest all -1 proposal to the exact all +1.
    D, U = 1 << 160, 1 << 133
    wrong = 64 * ((D * U)**2 - 100 * (2 * D * U)**2)
    nearest = 64 * (D * U)**2
    m.check(-wrong == 399 << 592 and -wrong > 102 << 592 and nearest > 0,
            'nearestness counterexample')
    return {'wrong_proposal_height_multiple_2pow592': 399,
            'correct_proposal_margin_multiple_2pow592': 1,
            'separate_midrange_magnitude_t0': 1, 'combined_half_range_t0': '1/2',
            'separate_midrange_lower_bound_positive_t': '1-32*2^-64'}


print(json.dumps({'mutations_at_113': test_113(Path(sys.argv[1])),
                  'counterexamples': hypotheses()}, sort_keys=True, indent=2))
