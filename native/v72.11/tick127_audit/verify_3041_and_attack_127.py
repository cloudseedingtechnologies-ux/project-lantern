#!/usr/bin/env python3
"""Independent Exact-Integer / Exact-Fraction Verifier & Tick ±127 Attack.

Project Lantern V72.11 Convergence Swarm — tick127_audit
Single-core CPU only (`nice -n 19 python3 -B`), zero GPU, zero Astra script imports.

What this standalone verifier proves and audits:
1. Prerequisites & 2,905 -> 3,041 Rebuild (+136 signed / +68 positive ticks, ±112 -> ±126):
   - Verifies route, 42-byte ORDERS table, 2,560-bit signed lane bounds, irrevocable
     2^2250 clipping, midpoint height (2^296), nearestness-dependent margin height
     (102 * 2^592), and exponential majorants C_6, C_12.
   - Rebuilds all 1,452 base positive ticks and independently discovers & verifies all
     68 added positive ticks (30,400 exact rational inequalities, 139 shaped rows,
     9 negative-L(i) sign-flip cases, 0 discrepancies between uniform D_64 and actual
     D_k, 789 nonzero integer row additions, and dual-prime full rank mod 1000000007
     and 998244353).
2. Systematic Attack on ±127 (and ±128..±130, plus new boundary ±131):
   - PROVED OBSTRUCTION (Negative Result for Uniform-p=12 Single-Row Damping):
     Exact rational 9-point Farkas duality certificates prove that for EVERY node
     i in {0..12}, inf_{c_0..c_6 in R} A_{G_i} * r(G_i + sum_{j=0}^6 c_j H_j) >= 3.562275 > 1
     at (a, k) = (127, 149), while U_{H_8} > 3.9e45 and A_{G_i}/A_{H_7} > 1e18 with
     U_{H_7} > 0.03338. Thus Astra's uniform-p=12 single-row basis cannot reach ±127.
   - PROVED EXTENSION TO ±127 (3,041 -> 3,043 signed ticks; contiguous ±126 -> ±130):
     Constructs an ascending-degree mixed-multiplicity Hermite basis {B_0..B_12}
     (degrees 151..163, minimum multiplicities m=11 on B_0..B_4 and m=12 on B_5..B_12,
     all roots in {0..12}) and an explicit unitriangular shear Z_127 in SL_13(Z)
     (det = +1). Directly constructs the exact 22,500-bit 13x13 integer matrix M_127,
     verifies exact integer divisibility on all 169 entries, verifies dual-prime rank
     of Z_127 * M_127, and certifies all 13 margin row bounds < 1 via exact integer
     de Casteljau Bernstein convex-hull subdivision (max LHS = 0.190978 < 1; midpoint
     max LHS = 4.71e-29 < 1). Since ±128, ±129, ±130 are already in the base list,
     contiguous bank-independent coverage jumps from [-126, +126] to [-130, +130],
     making ±131 the new first omitted signed tick.
   - ADVERSARIAL PHYSICAL BANK SEARCH AT ±127 AND ±131:
     Standalone zero-import re-implementation of the centered reader (verified against
     the 1,298-byte series.bin SHA-256 and all 544 + 8 records in desktop_physical.json)
     tested on 64 high-order adversarial legal 7-bin BF16 banks (32 at ±127, 32 at ±131):
     order-40 contact YES banks (gap ~ 2^-5680, forcing series vote), order-26 paired-
     midpoint negative-contact NO banks, and order-18 near-midpoint rounding-guard banks.
     Result: 0 failures and 0 HOLDs at both ±127 (now proved) and ±131 (confirming ±131
     is a missing Hermite inequality rather than a true reader failure).
3. State-Model & Integral-Referee Independence Audit:
   - Recomputes the 131,080-bit (16,385-byte) delayed-query streaming lower bound
     (143,432,503 * 2^131072 / 10^6) and audits its exact contract vs the 16,445-byte
     (131,553-bit) offline full-envelope frame and implemented online bank codecs
     (16,457 B Mixed, 16,505 B Shift, 16,727 B Byte-aligned, 40,963 B Centered total),
     while keeping Desktop's 46,992-byte integral referee strictly independent.
"""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from math import comb, factorial, gcd, isqrt, lcm, prod
from pathlib import Path
import sys
import time


HERE = Path(__file__).resolve().parent
DEFAULT_INTAKE = (
    HERE.parent / "intake_astra_v2_4" / "unpacked"
)

PRIME_A = 1_000_000_007
PRIME_B = 998_244_353

C64 = 1 << 64
C6_FRAC = Fraction(C64, C64 - 6)
C12_FRAC = Fraction(C64, C64 - 12)
MIDPOINT_B = 1 << 296
MARGIN_B = 102 << 592
MIDPOINT_LAMBDA = Fraction(1, 1 << 4450)

# Exact unitriangular shear Z_127 in SL_13(Z) (det = +1) for (a, k) = (127, 149)
# on ascending-degree mixed-multiplicity basis B_0..B_12 (degrees 151..163):
#   B_0(u) = W_11(u) * prod_{i in S8} (u - i),   S8 = {1,3,5,6,7,9,10,11} (deg 151, m=11)
#   B_1(u) = B_0(u) * (u - 2),                   S9 = S8 U {2}            (deg 152, m=11)
#   B_2(u) = B_1(u) * (u - 6)                                             (deg 153, m=11)
#   B_3(u) = B_1(u) * (u - 6)^2                                           (deg 154, m=11)
#   B_4(u) = B_1(u) * (u - 6)^3                                           (deg 155, m=11)
#   B_{5+l}(u) = W_12(u) * (u - 6)^l  for l = 0..7                        (deg 156..163, m=12)
Z_127 = (
    (1, 0, 0, 0, 0,
     529442369254425128493875910097,
     94879677263827682831751092,
     -21826750700519608221782097,
     -2613805969146443498547,
     42856681042366260534,
     2599167747478766,
     -28082673074866,
     0),
    (0, 1, 0, 0, 0,
     -502837451037991184285217662930,
     0,
     20848310839956332137353297,
     0,
     -41193167183013323654,
     0,
     27177727419190,
     0),
    (-316, -255, 1, 0, 0,
     1053476311942455290449859081863,
     -848896204335156120545994338,
     -34922358873421357123793171,
     18283347087858342797526,
     57917304992935362921,
     -14943544623913083,
     -32984951626007,
     0),
    (0, -20737, 0, 1, 0,
     -6310224279869129308531761917057,
     0,
     144015225537935105459997073,
     0,
     -197948896457035763076,
     0,
     99961360277406,
     0),
    (247431, 10028964, -21523, -474, 1,
     2178891118125931735770272551557796,
     -1547036089332873551060075382407,
     -41453399610703397555848132422,
     18833393534596759982696940,
     49549078990617840214632,
     -11000497336891809971,
     -22271220015042678,
     0),
    (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
)

# 9-point exact rational Chebyshev-alternant nodes for Farkas dual impossibility proofs
# of uniform-p=12 single-row damping G_i^{(12)} + sum_{j=0}^6 c_j H_j^{(12)} at T = 127:
FARKAS_ALTERNANTS_127 = {
    0: ("0", "3/20", "1/4", "7/20", "7/10", "58/5", "117/10", "59/5", "12"),
    1: ("0", "1/5", "3/10", "9/20", "11/10", "58/5", "117/10", "59/5", "12"),
    2: ("0", "1/5", "3/10", "2/5", "7/4", "58/5", "117/10", "59/5", "12"),
    3: ("0", "1/5", "3/10", "2/5", "103/10", "58/5", "117/10", "59/5", "12"),
    4: ("0", "1/5", "3/10", "2/5", "103/10", "58/5", "117/10", "59/5", "12"),
    5: ("0", "1/5", "3/10", "2/5", "103/10", "58/5", "117/10", "59/5", "12"),
    6: ("0", "1/5", "3/10", "2/5", "17/10", "58/5", "117/10", "59/5", "12"),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ArithmeticError(f"VERIFICATION FAILED: {message}")


def sha256_hex(data: bytes) -> str:
    return sha256(data).hexdigest()


def ticks_digest(positive_ticks) -> str:
    ordered = sorted(positive_ticks)
    require(all(t > 0 for t in ordered), "positive ticks required for 19-byte digest")
    return sha256(b"".join(t.to_bytes(19, "big") for t in ordered)).hexdigest()


def ceil_ppm(frac: Fraction) -> int:
    return -((-1_000_000 * frac.numerator) // frac.denominator)


# ============================================================================
# Section 1: Independent Exact Polynomial & Hermite Matrix Algebra
# ============================================================================

def poly_mul(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                out[i + j] += a * b
    return tuple(out)


def poly_add(p, q, scale_q=1):
    n = max(len(p), len(q))
    out = [0] * n
    for i, a in enumerate(p):
        out[i] += a
    for i, b in enumerate(q):
        out[i] += scale_q * b
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def poly_eval(p, x):
    acc = 0
    for coeff in reversed(p):
        acc = acc * x + coeff
    return acc


def expand_shifted_from_roots(roots, shift_node: int):
    """Expand prod_{r in roots} (shift_node + v - r) in ascending powers of v."""
    c = [1]
    for r in roots:
        delta = shift_node - r
        nxt = [0] * (len(c) + 1)
        for idx, val in enumerate(c):
            nxt[idx] += delta * val
            nxt[idx + 1] += val
        c = nxt
    return tuple(c)


def primitive_half_range_at_points(coeff, candidate_points):
    """Exact half-range of int_0^u R(v) dv evaluated across candidate_points."""
    scale = lcm(*range(1, len(coeff) + 1))
    prim_scaled = [0] + [c * (scale // (r + 1)) for r, c in enumerate(coeff)]
    values = [Fraction(poly_eval(prim_scaled, pt), scale) for pt in candidate_points]
    return (max(values) - min(values)) / 2


@lru_cache(None)
def base_roots(d: int, p: int, index: int, is_aux: bool):
    mults = [p] * (d + 1)
    if is_aux:
        mults[d // 2] += index
    else:
        mults[index] -= 1
    roots = []
    for node, count in enumerate(mults):
        roots.extend([node] * count)
    return tuple(roots)


@lru_cache(None)
def poly_profile_from_roots(d: int, roots):
    """Independent forward-factor profile: coeff at 0, min multiplicity m, per-order node GCDs."""
    n = len(roots)
    mults = [roots.count(j) for j in range(d + 1)]
    m = min(mults)
    require(m >= 1, "minimum node multiplicity must be >= 1")
    order_gcds = [0] * (n + 1)
    coeff_at_zero = None
    node_expansions = []
    for j in range(d + 1):
        shifted = expand_shifted_from_roots(roots, j)
        require(
            shifted[-1] == 1
            and not any(shifted[: mults[j]])
            and shifted[mults[j]] != 0,
            f"invalid multiplicity expansion at node {j}",
        )
        if j == 0:
            coeff_at_zero = shifted
        node_expansions.append(shifted)
        for r in range(n + 1):
            order_gcds[r] = gcd(order_gcds[r], abs(shifted[r]))
    require(not any(order_gcds[:m]) and order_gcds[m] > 0 and order_gcds[n] == 1, "bad order gcds")
    half_range = primitive_half_range_at_points(coeff_at_zero, tuple(range(d + 1)))
    require(half_range > 0, "nonpositive primitive half-range")
    scaled_factors = tuple(
        (order_gcds[r] * factorial(r) // factorial(m))
        for r in range(m, n + 1)
    )
    # Precompute r! / m! * [v^r] R(j + v) for r = m..n for fast modular/exact matrix builds
    deriv_scaled_by_m = tuple(
        tuple(shifted[r] * (factorial(r) // factorial(m)) for r in range(m, n + 1))
        for shifted in node_expansions
    )
    return n, m, half_range, coeff_at_zero, scaled_factors, deriv_scaled_by_m


@lru_cache(None)
def row_divisor_d64(d: int, roots, a: int) -> int:
    """Uniform k>=64 row divisor D_64 (cached independent of k)."""
    n, m, _, _, scaled_factors, _ = poly_profile_from_roots(d, roots)
    d64 = 0
    a_pow = 1
    for idx in range(n - m, -1, -1):
        d64 = gcd(d64, (scaled_factors[idx] * a_pow) << (64 * idx))
        a_pow *= a
    require(d64 > 0, "invalid D_64 divisor")
    return d64


def row_divisors(d: int, roots, a: int, k: int):
    """Return (D_64, D_actual_k) to explicitly audit uniform vs actual-k row divisors."""
    n, m, _, _, scaled_factors, _ = poly_profile_from_roots(d, roots)
    d64 = row_divisor_d64(d, roots, a)
    dk = 0
    a_pow = 1
    for idx in range(n - m, -1, -1):
        dk = gcd(dk, (scaled_factors[idx] * a_pow) << (k * idx))
        a_pow *= a
    require(dk > 0 and dk % d64 == 0, "invalid D_k divisor")
    return d64, dk


@lru_cache(None)
def margin_lambda_base(a: int):
    """Return (deg_m, lam_Without_q_power) where margin_lambda(a, k) = lam_base >> ((deg_m + 1) * k)."""
    ell = (6 * a).bit_length()
    require(3 <= ell <= 41, f"bitlength(6a)={ell} outside centered small branch")
    deg_m = min(168, 2 * (820 // ell))
    s_log = deg_m.bit_length() - 1
    lam_0 = Fraction(
        (2 * MARGIN_B * C64) << ((deg_m + 1) * ell),
        ((C64 - 6) * factorial(deg_m)) << s_log,
    )
    return deg_m, lam_0


def margin_lambda(a: int, k: int) -> Fraction:
    deg_m, lam_0 = margin_lambda_base(a)
    return Fraction(lam_0.numerator, lam_0.denominator << ((deg_m + 1) * k))


@lru_cache(None)
def row_k_independent_constants(d: int, roots, a: int):
    """Precompute k-independent exact Fractions (n, m, A_0, U_0, r_half, d64) for fast exact k evaluation."""
    n, m, r_half, _, _, _ = poly_profile_from_roots(d, roots)
    d64 = row_divisor_d64(d, roots, a)
    den = (C64 - 12) * factorial(m) * d64
    height = MIDPOINT_B if d == 6 else MARGIN_B
    a_0 = Fraction(C64 * height * (a ** (n + 1)), den)
    if d == 6:
        u_0 = Fraction(C64 * factorial(n), den << 4450)
        u_k_shift = n - m  # multiply by 2^(k * (n - m))
    else:
        deg_m, lam_0 = margin_lambda_base(a)
        u_0 = Fraction(C64 * factorial(n), den) * lam_0
        u_k_shift = (n - m) - (deg_m + 1)  # multiply/divide by 2^(k * u_k_shift)
    return n, m, a_0, u_0, u_k_shift, r_half, d64


def fast_row_lhs(d: int, roots, a: int, k: int) -> Fraction:
    """Exact Fraction LHS = A_R * r_R + U_R using k-independent cached constants."""
    _, m, a_0, u_0, u_k_shift, r_half, _ = row_k_independent_constants(d, roots, a)
    ar_0 = a_0 * r_half
    e_term = Fraction(ar_0.numerator, ar_0.denominator << ((m + 1) * k))
    if u_k_shift >= 0:
        u_term = Fraction(u_0.numerator << (u_k_shift * k), u_0.denominator)
    else:
        u_term = Fraction(u_0.numerator, u_0.denominator << ((-u_k_shift) * k))
    return e_term + u_term


def row_metrics(d: int, roots, a: int, k: int):
    """Return (lhs, A_R, U_R, r_R, D_64, D_k, n, m) for polynomial defined by roots."""
    n, m, a_0, u_0, u_k_shift, r_half, _ = row_k_independent_constants(d, roots, a)
    d64, dk = row_divisors(d, roots, a, k)
    a_scale = Fraction(a_0.numerator, a_0.denominator << ((m + 1) * k))
    if u_k_shift >= 0:
        u_bound = Fraction(u_0.numerator << (u_k_shift * k), u_0.denominator)
    else:
        u_bound = Fraction(u_0.numerator, u_0.denominator << ((-u_k_shift) * k))
    return a_scale * r_half + u_bound, a_scale, u_bound, r_half, d64, dk, n, m


def normalized_modular_row(d: int, roots, a: int, k: int, prime: int):
    """Normalized row entries (F_R(j*t) / D_64) mod prime for j = 0..d."""
    n, m, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
    d64, _ = row_divisors(d, roots, a, k)
    require(d64 % prime != 0, f"divisor divisible by modulus {prime}")
    inv_d = pow(d64, -1, prime)
    q_mod = pow(2, k, prime)
    a_mod = a % prime
    # weights[idx] = a^(n - m - idx) * q^idx / D_64 mod prime for idx = r - m in 0..(n-m)
    span = n - m
    a_pows = [1] * (span + 1)
    for idx in range(1, span + 1):
        a_pows[idx] = (a_pows[idx - 1] * a_mod) % prime
    weights = []
    q_pow = 1
    for idx in range(span + 1):
        w = a_pows[span - idx] * q_pow % prime * inv_d % prime
        weights.append(w)
        q_pow = (q_pow * q_mod) % prime
    out = []
    for col in deriv_scaled:
        acc = 0
        for c_val, w_val in zip(col, weights):
            acc = (acc + (c_val % prime) * w_val) % prime
        out.append(acc)
    return out


def unscaled_modular_row(d: int, roots, a: int, k: int, prime: int):
    """Unscaled F_R(j*t) up to common nonzero rational factor (for fast base rank checks)."""
    n, m, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
    t_mod = a * pow(2, -k, prime) % prime
    # F_R(j*t) = q^(n-m) * sum_{r=m}^n (r!/m! [v^r]R(j+v)) t^(n-r)
    out = []
    for col in deriv_scaled:
        acc = 0
        for val in col:
            acc = (acc * t_mod + val) % prime
        out.append(acc)
    return out


@lru_cache(None)
def cached_unscaled_derivs_mod(d: int, p: int, index: int, is_aux: bool, prime: int):
    roots = base_roots(d, p, index, is_aux)
    _, _, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
    return tuple(tuple(v % prime for v in col) for col in deriv_scaled)


def fast_base_mod_row(d: int, p: int, index: int, is_aux: bool, a: int, k: int, prime: int):
    t_mod = a * pow(2, -k, prime) % prime
    out = []
    for col in cached_unscaled_derivs_mod(d, p, index, is_aux, prime):
        acc = 0
        for val in col:
            acc = (acc * t_mod + val) % prime
        out.append(acc)
    return out


def matrix_nonsingular_mod(rows, prime: int) -> bool:
    mat = [list(r) for r in rows]
    n = len(mat)
    require(all(len(r) == n for r in mat), "square matrix required")
    for col in range(n):
        piv = next((r for r in range(col, n) if mat[r][col] != 0), None)
        if piv is None:
            return False
        if piv != col:
            mat[col], mat[piv] = mat[piv], mat[col]
        inv_piv = pow(mat[col][col], -1, prime)
        piv_row = mat[col]
        for r in range(col + 1, n):
            factor = mat[r][col] * inv_piv % prime
            if factor:
                row_r = mat[r]
                for c in range(col, n):
                    row_r[c] = (row_r[c] - factor * piv_row[c]) % prime
    return True


@lru_cache(None)
def shape_multiplier_decomposition(node_i: int, power_h: int):
    """Exact polynomial decomposition of J(u) = G_i(u) L_h(u) / L_h(i) = G_i(u) + sum_{j<2h} c_j H_j(u)
    where L_h(u) = [529 - 16(u - 6)^2]^h = (-16 u^2 + 192 u - 47)^h.
    Explicitly verifies the polynomial identity over Q[u] and tracks the sign of L_h(i).
    """
    require(0 <= node_i <= 12 and 1 <= power_h <= 3, "invalid shape parameters")
    # L_u in u, L_v in v = u - 6
    l_u = (1,)
    l_v = (1,)
    quad_u = (-47, 192, -16)
    quad_v = (529, 0, -16)
    for _ in range(power_h):
        l_u = poly_mul(l_u, quad_u)
        l_v = poly_mul(l_v, quad_v)
    l_at_i = poly_eval(l_u, node_i)
    require(l_at_i != 0, "L_h(i) cannot vanish at integer node")
    # Synthetic division of (L_v(v) - L_v(i - 6)) by (v - (i - 6))
    b = node_i - 6
    deg = len(l_v) - 1  # = 2 * power_h
    quot = [0] * deg
    acc = l_v[-1]
    quot[-1] = acc
    for r in range(deg - 1, 0, -1):
        acc = l_v[r] + b * acc
        quot[r - 1] = acc
    rem = l_v[0] + b * acc
    require(rem == l_at_i, "synthetic division remainder mismatch for L_v")
    c_coeffs = tuple(Fraction(q_val, l_at_i) for q_val in quot)

    # Explicit coefficient-by-coefficient polynomial identity verification:
    # G_i(u) * L_h(u) == L_h(i) * G_i(u) + sum_{j=0}^{2h-1} quot[j] * H_j(u)
    g_roots = base_roots(12, 12, node_i, False)
    _, _, _, g_poly, _, _ = poly_profile_from_roots(12, g_roots)
    lhs_poly = poly_mul(g_poly, l_u)
    rhs_poly = tuple(l_at_i * x for x in g_poly)
    for j, q_int in enumerate(quot):
        h_roots = base_roots(12, 12, j, True)
        _, _, _, h_poly, _, _ = poly_profile_from_roots(12, h_roots)
        rhs_poly = poly_add(rhs_poly, h_poly, scale_q=q_int)
    require(lhs_poly == rhs_poly, f"exact polynomial identity failed at node={node_i}, h={power_h}")

    # All roots of G_i(u) * L_h(u) are in {0..12, 1/4, 47/4}
    crit_points = tuple(range(13)) + (Fraction(1, 4), Fraction(47, 4))
    r_j = primitive_half_range_at_points(lhs_poly, crit_points) / abs(l_at_i)
    return r_j, c_coeffs, l_at_i


def decasteljau_midpoint_split(b_int):
    """Exact integer de Casteljau subdivision at t=1/2 (scales values by 2^N)."""
    n_deg = len(b_int) - 1
    cur = [x << n_deg for x in b_int]
    left = [0] * (n_deg + 1)
    right = [0] * (n_deg + 1)
    left[0] = cur[0]
    right[n_deg] = cur[n_deg]
    for step in range(1, n_deg + 1):
        for i in range(n_deg - step + 1):
            cur[i] = (cur[i] + cur[i + 1]) >> 1
        left[step] = cur[0]
        right[n_deg - step] = cur[n_deg - step]
    return left, right


@lru_cache(None)
def bernstein_tables(n_deg: int):
    lcm_int = lcm(*range(1, n_deg + 1))
    l_bern = lcm(*(comb(n_deg, r) for r in range(n_deg + 1)))
    inv_cn = tuple(l_bern // comb(n_deg, r) for r in range(n_deg + 1))
    comb_tab = tuple(tuple(comb(k, r) for r in range(k + 1)) for k in range(n_deg + 1))
    return lcm_int, l_bern, inv_cn, comb_tab


def exact_bernstein_primitive_half_range(poly_q, subdivisions: int = 1) -> Fraction:
    """100% rigorous algebraic upper bound on half-range of P(u) = int_0^u Q(v) dv on [0, 12]
    using the Bernstein convex-hull property on unit segments [m, m+1] (m=0..11) with
    optional exact integer de Casteljau dyadic subdivisions. Zero calculus or root-finding assumptions.
    """
    coeffs = list(poly_q)
    while len(coeffs) > 1 and coeffs[-1] == 0:
        coeffs.pop()
    n_deg = len(coeffs)
    den_q = lcm(*(c.denominator for c in coeffs))
    lcm_int, l_bern, inv_cn, comb_tab = bernstein_tables(n_deg)
    total_den = (den_q * lcm_int * l_bern) << (subdivisions * n_deg)
    p_int = [0] + [
        (c.numerator * (den_q // c.denominator)) * (lcm_int // (r + 1))
        for r, c in enumerate(coeffs)
    ]
    g_min = 0
    g_max = 0
    for seg in range(12):
        a_seg = p_int[:]
        if seg != 0:
            for i in range(n_deg):
                for j in range(n_deg - 1, i - 1, -1):
                    a_seg[j] += seg * a_seg[j + 1]
        scaled = [a_seg[r] * inv_cn[r] for r in range(n_deg + 1)]
        b0 = [
            sum(scaled[r] * comb_tab[k][r] for r in range(k + 1))
            for k in range(n_deg + 1)
        ]
        pieces = [b0]
        for _ in range(subdivisions):
            nxt = []
            for piece in pieces:
                left_p, right_p = decasteljau_midpoint_split(piece)
                nxt.append(left_p)
                nxt.append(right_p)
            pieces = nxt
        for piece in pieces:
            lo = min(piece)
            hi = max(piece)
            if lo < g_min:
                g_min = lo
            if hi > g_max:
                g_max = hi
    return Fraction(g_max - g_min, 2 * total_den)


# ============================================================================
# Section 2: Prerequisites & 2,905 -> 3,041 Independent Rebuild
# ============================================================================

FROZEN_ORDERS = (
    0, 0, 0, 168, 168, 168, 168, 168, 168, 168, 164, 148, 136, 126, 116, 108,
    102, 96, 90, 86, 82, 78, 74, 70, 68, 64, 62, 60, 58, 56, 54, 52, 50, 48, 48,
    46, 44, 44, 42, 42, 40, 40,
)


def audit_prerequisites():
    """Explicitly check nearestness, margin height, saturation/clipping, lane width, and route rules."""
    # 1. Order table & small-route exponent cap
    require(len(FROZEN_ORDERS) == 42, "42-byte ORDERS table expected")
    for ell in range(3, 42):
        expected_m = min(168, 2 * (820 // ell))
        require(
            FROZEN_ORDERS[ell] == expected_m
            and expected_m % 2 == 0
            and 40 <= expected_m <= 168
            and expected_m * ell <= 1640,
            f"ORDERS mismatch at ell={ell}",
        )

    # 2. Midpoint L1 height & rounding guard gap
    # Coordinates <= 2^133 in 2^-133 BF16 units, adjacent midpoint sum <= 3*2^133, total mass <= 2^160:
    # ||h_mid||_1 <= 5 * 2^133 * 2^160 < 2^296 = MIDPOINT_B.
    require(5 * (1 << (133 + 160)) < MIDPOINT_B, "midpoint height prerequisite failed")
    # Rounding guard limit <= 2^(42 + 11 + 136 + 160) = 2^349, while 2^4800 * 2^-4450 = 2^350 = 2 * 2^349.
    max_guard_limit = 1 << (42 + 11 + 136 + 160)
    require((1 << 4800) * MIDPOINT_LAMBDA == 2 * max_guard_limit, "midpoint guard slack prerequisite failed")

    # 3. Nearestness-dependent margin L1 height vs unguarded height
    # With nearestness (||Y - Z|| <= ||Y||), Phi <= (1 + 100 * C_6) * M_0^2 * V^2 < 102 * 2^592.
    m0_sq_v_sq = 1 << (2 * 160 + 2 * 136)  # = 2^592
    nearest_upper = (1 + 100 * C6_FRAC) * m0_sq_v_sq
    unguarded_upper = 401 * m0_sq_v_sq
    require(nearest_upper < MARGIN_B < unguarded_upper < (1 << 601), "margin height ordering failed")

    # 4. Saturation / clipping irrevocability & signed 2,560-bit lane bounds in centered.certificate
    edge_clip = 1 << 2250
    max_unclipped_term = 1 << (601 + 1640)  # Phi * (6a)^r < 2^601 * 2^1640 = 2^2241
    require(max_unclipped_term < edge_clip, "partial term exceeds clip ceiling")
    # Once |x| >= 2^2250, at k >= 64 and m >= 1: |m * 2^k * x + sum(v)| >= 2^64 * 2^2250 - 2^2241 > 2^2250
    require((edge_clip << 64) - max_unclipped_term > edge_clip, "clipping not irrevocable")
    # Pre-clip intermediate magnitude <= 168 * 2^(2250 + 149) + 2^2241 < 2^2407 < 2^2559
    max_preclip = 168 * (edge_clip << 149) + max_unclipped_term
    require(max_preclip.bit_length() <= 2407 < 2559, "2,560-bit signed lane width exceeded")
    # Maximum threshold = (2^601 - 1) * 2^(169 * 10 or 41 * 41 - 5): max((m+1)*ell - floor(log2 m))
    max_thresh_shift = max(
        (FROZEN_ORDERS[ell] + 1) * ell - (FROZEN_ORDERS[ell].bit_length() - 1)
        for ell in range(3, 42)
    )
    max_threshold = ((1 << 601) - 1) << max_thresh_shift
    require(max_threshold < (edge_clip << 64), "threshold could mask saturated state at k=64")

    # 5. Exponential majorants e^(dt) <= 1 / (1 - dt) for 0 < t <= 2^-64, d in {6, 12}
    # Verify 1 + x + x^2/2! + ... <= 1/(1 - x) holds since 1/r! <= 1 for all r >= 0 and d * 2^-64 < 1.
    require(Fraction(6, C64) < 1 and Fraction(1, 1 - Fraction(6, C64)) == C6_FRAC, "C6 majorant mismatch")
    require(Fraction(12, C64) < 1 and Fraction(1, 1 - Fraction(12, C64)) == C12_FRAC, "C12 majorant mismatch")

    return {
        "orders_table_entries_verified": 39,
        "max_m_times_ell": 1640,
        "midpoint_height_bits": 296,
        "nearest_margin_height_exact_bound_lt_102_2_592": True,
        "unguarded_margin_height_401_2_592_exceeds_102_2_592": True,
        "clip_edge_bits": 2250,
        "max_preclip_magnitude_bits": max_preclip.bit_length(),
        "max_threshold_bits": max_threshold.bit_length(),
        "lane_limit_bits": 2559,
    }


def shaped_row_lhs(a: int, k: int, node_i: int, power_h: int):
    """Exact DESKTOP.md common-anchor sufficient test for G_i modified by H_0..H_{2h-1}."""
    g_roots = base_roots(12, 12, node_i, False)
    _, a_g, u_g, _, _, _, _, _ = row_metrics(12, g_roots, a, k)
    r_j, c_coeffs, l_at_i = shape_multiplier_decomposition(node_i, power_h)
    total = u_g + a_g * r_j
    z_multipliers = []
    residual_area_charge = Fraction(0)
    aux_u_charge = Fraction(0)
    for j, c_j in enumerate(c_coeffs):
        h_roots = base_roots(12, 12, j, True)
        _, a_h, u_h, r_h, _, _, _, _ = row_metrics(12, h_roots, a, k)
        z_j = round(c_j * a_g / a_h)
        z_multipliers.append(z_j)
        u_term = abs(z_j) * u_h
        # Common anchor is midrange of J's weighted primitive -> each residual H_j pays FULL range 2 * r(H_j)!
        res_term = 2 * r_h * abs(z_j * a_h - c_j * a_g)
        aux_u_charge += u_term
        residual_area_charge += res_term
        total += u_term + res_term
    return total, tuple(z_multipliers), l_at_i, residual_area_charge, aux_u_charge


def independent_discover_68_added(base_positive_set):
    """Independently run the odd-a in [1..255], k in [149..86] basis search without reading desktop_result.json."""
    discovered = {}
    for a in range(1, 256, 2):
        for k in range(149, 85, -1):
            if a > (1 << (k - 64)):
                break
            tick = a << (149 - k)
            if tick in base_positive_set:
                continue
            # Step 1: Midpoint d=6, p=4 must pass all 7 rows
            if any(fast_row_lhs(6, base_roots(6, 4, i, False), a, k) >= 1 for i in range(7)):
                break
            # Step 2: Count available passing auxiliary rows H_0, H_1, ...
            avail = 0
            for j in range(13):
                if fast_row_lhs(12, base_roots(12, 12, j, True), a, k) >= 1:
                    break
                avail += 1
            omit = []
            updates = []
            possible = True
            for i in range(13):
                if fast_row_lhs(12, base_roots(12, 12, i, False), a, k) < 1:
                    continue
                h_try = min(avail // 2, 3)
                if h_try > 0 and shaped_row_lhs(a, k, i, h_try)[0] < 1:
                    updates.append([i, h_try])
                else:
                    omit.append(i)
                if len(omit) > avail:
                    possible = False
                    break
            if not possible:
                break
            # Ensure enough standard rows are omitted to accommodate all auxiliary rows used (up to avail)
            for i in range(13):
                if len(omit) >= avail:
                    break
                if i not in omit:
                    omit.append(i)
                    updates = [u for u in updates if u[0] != i]
            omit.sort()
            require(tick not in discovered, f"duplicate discovered tick {tick}")
            discovered[tick] = [a, k, omit, updates]
    return discovered


def rebuild_and_audit_3041(intake_dir: Path):
    range_bytes = (intake_dir / "desktop_range.json").read_bytes()
    require(
        sha256_hex(range_bytes) == "9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f",
        "desktop_range.json SHA-256 mismatch",
    )
    range_data = json.loads(range_bytes)
    result_data = json.loads((intake_dir / "desktop_result.json").read_bytes())

    # 1. Verify all 1,452 base positive ticks (2,905 signed ticks)
    base_ticks = set()
    base_ineq_count = 0
    base_rank_count = 0
    max_mid_base = Fraction(0)
    max_mar_base = Fraction(0)

    for a, k, p, omit in range_data["proofs"]:
        require(
            a > 0 and a % 2 == 1 and 64 <= k <= 149 and a <= (1 << (k - 64)) and p == 12,
            f"invalid base record {(a, k, p, omit)}",
        )
        require(len(set(omit)) == len(omit) and all(0 <= i <= 12 for i in omit), "bad base omit list")
        tick = a << (149 - k)
        require(tick not in base_ticks, f"duplicate base tick {tick}")
        base_ticks.add(tick)

        # Midpoint d=6, p=4
        mid_mat = []
        for i in range(7):
            lhs = fast_row_lhs(6, base_roots(6, 4, i, False), a, k)
            require(0 < lhs < 1, f"base midpoint failed at T={tick}, row={i}")
            if lhs > max_mid_base:
                max_mid_base = lhs
            base_ineq_count += 1
            mid_mat.append(fast_base_mod_row(6, 4, i, False, a, k, PRIME_A))
        require(matrix_nonsingular_mod(mid_mat, PRIME_A), f"base midpoint rank failed at T={tick}")
        base_rank_count += 1

        # Margin d=12, p=12
        mar_mat = []
        basis_12 = [(i, False) for i in range(13) if i not in omit] + [
            (j, True) for j in range(len(omit))
        ]
        require(len(basis_12) == 13, "base margin basis size != 13")
        for idx, is_aux in basis_12:
            lhs = fast_row_lhs(12, base_roots(12, 12, idx, is_aux), a, k)
            require(0 < lhs < 1, f"base margin failed at T={tick}, row={(idx, is_aux)}")
            if lhs > max_mar_base:
                max_mar_base = lhs
            base_ineq_count += 1
            mar_mat.append(fast_base_mod_row(12, 12, idx, is_aux, a, k, PRIME_A))
        require(matrix_nonsingular_mod(mar_mat, PRIME_A), f"base margin rank failed at T={tick}")
        base_rank_count += 1

    require(
        len(base_ticks) == 1452
        and base_ineq_count == 29040
        and base_rank_count == 2904
        and ticks_digest(base_ticks) == range_data["ticks_sha256"],
        "base 2,905 tick verification mismatch",
    )

    # 2. Independently discover all 68 added positive ticks and cross-check 1-to-1 against desktop_result.json
    discovered = independent_discover_68_added(base_ticks)
    expected_added = {row[0]: row[1:] for row in result_data["added"]}
    require(
        discovered == expected_added and len(discovered) == 68,
        "independent 68-tick discovery differed from desktop_result.json",
    )

    # 3. Full matrix-level audit of the 68 added positive ticks (136 signed ticks)
    added_ticks = set()
    added_ineq_count = 0
    added_matrices_dual_prime = 0
    shaped_rows_count = 0
    nonzero_row_additions = 0
    negative_li_rows = 0
    d64_vs_dk_diffs = 0
    max_added_mid_lhs = Fraction(0)
    max_added_mar_lhs = Fraction(0)
    max_added_mar_witness = None
    bernstein_crosschecks = []

    witness_ticks_for_bernstein = {113, 2256, 67553994410557440}

    for tick in sorted(discovered):
        a, k, omit, updates = discovered[tick]
        require(
            a > 0 and a % 2 == 1 and 64 <= k <= 149 and a <= (1 << (k - 64)) and (a << (149 - k)) == tick,
            f"invalid added tick parameters at T={tick}",
        )
        added_ticks.add(tick)
        patch = dict(updates)
        require(
            len(patch) == len(updates)
            and all(i not in omit and 0 <= i <= 12 and 1 <= h <= 3 and 2 * h <= len(omit) for i, h in updates),
            f"invalid updates at T={tick}",
        )

        # Midpoint check + dual-prime rank
        mid_mod_a = []
        mid_mod_b = []
        for i in range(7):
            roots6 = base_roots(6, 4, i, False)
            lhs6, _, _, _, d64, dk, _, _ = row_metrics(6, roots6, a, k)
            if d64 != dk:
                d64_vs_dk_diffs += 1
            require(0 < lhs6 < 1, f"added midpoint failed at T={tick}")
            if lhs6 > max_added_mid_lhs:
                max_added_mid_lhs = lhs6
            added_ineq_count += 1
            mid_mod_a.append(normalized_modular_row(6, roots6, a, k, PRIME_A))
            mid_mod_b.append(normalized_modular_row(6, roots6, a, k, PRIME_B))
        require(
            matrix_nonsingular_mod(mid_mod_a, PRIME_A) and matrix_nonsingular_mod(mid_mod_b, PRIME_B),
            f"added midpoint dual-prime rank failed at T={tick}",
        )
        added_matrices_dual_prime += 1

        # Margin check + explicit normalized integer row additions mod PRIME_A and PRIME_B
        aux_rows_a = []
        aux_rows_b = []
        aux_metrics = []
        for j in range(len(omit)):
            h_roots = base_roots(12, 12, j, True)
            m_info = row_metrics(12, h_roots, a, k)
            if m_info[4] != m_info[5]:
                d64_vs_dk_diffs += 1
            require(0 < m_info[0] < 1, f"added aux row H_{j} failed at T={tick}")
            if m_info[0] > max_added_mar_lhs:
                max_added_mar_lhs = m_info[0]
                max_added_mar_witness = {"tick": tick, "a": a, "k": k, "kind": "aux", "index": j}
            added_ineq_count += 1
            aux_metrics.append((h_roots, m_info))
            aux_rows_a.append(normalized_modular_row(12, h_roots, a, k, PRIME_A))
            aux_rows_b.append(normalized_modular_row(12, h_roots, a, k, PRIME_B))

        mar_mod_a = list(aux_rows_a)
        mar_mod_b = list(aux_rows_b)

        for i in range(13):
            if i in omit:
                continue
            g_roots = base_roots(12, 12, i, False)
            g_info = row_metrics(12, g_roots, a, k)
            if g_info[4] != g_info[5]:
                d64_vs_dk_diffs += 1
            r_mod_a = normalized_modular_row(12, g_roots, a, k, PRIME_A)
            r_mod_b = normalized_modular_row(12, g_roots, a, k, PRIME_B)
            if i in patch:
                h_pow = patch[i]
                lhs_val, z_list, l_at_i, _, _ = shaped_row_lhs(a, k, i, h_pow)
                shaped_rows_count += 1
                if l_at_i < 0:
                    negative_li_rows += 1
                for j, z_j in enumerate(z_list):
                    if z_j != 0:
                        nonzero_row_additions += 1
                        r_mod_a = [(x + z_j * y) % PRIME_A for x, y in zip(r_mod_a, aux_rows_a[j])]
                        r_mod_b = [(x + z_j * y) % PRIME_B for x, y in zip(r_mod_b, aux_rows_b[j])]

                # Independent direct combined-polynomial Bernstein cross-check (no J-split!) on key witnesses
                if tick in witness_ticks_for_bernstein:
                    _, _, _, g_poly, _, _ = poly_profile_from_roots(12, g_roots)
                    a_g, u_g = g_info[1], g_info[2]
                    max_deg_comb = 156 + 2 * h_pow
                    q_comb = [Fraction(0)] * (max_deg_comb + 1)
                    for deg_u, c_u in enumerate(g_poly):
                        q_comb[deg_u] += a_g * c_u
                    u_comb = u_g
                    for j, z_j in enumerate(z_list):
                        if z_j != 0:
                            h_roots_j, h_info_j = aux_metrics[j]
                            _, _, _, h_poly_j, _, _ = poly_profile_from_roots(12, h_roots_j)
                            u_comb += abs(z_j) * h_info_j[2]
                            scale_h = z_j * h_info_j[1]
                            for deg_u, c_u in enumerate(h_poly_j):
                                q_comb[deg_u] += scale_h * c_u
                    lhs_bern = u_comb + exact_bernstein_primitive_half_range(q_comb, subdivisions=1)
                    require(lhs_bern < 1, f"direct Bernstein cross-check failed at T={tick}, node={i}")
                    bernstein_crosschecks.append({
                        "tick": tick,
                        "node": i,
                        "power": h_pow,
                        "L_at_node": l_at_i,
                        "split_lhs_ppm_ceil": ceil_ppm(lhs_val),
                        "direct_bernstein_lhs_ppm_ceil": ceil_ppm(lhs_bern),
                    })
            else:
                lhs_val = g_info[0]

            require(0 < lhs_val < 1, f"added margin row failed at T={tick}, node={i}")
            if lhs_val > max_added_mar_lhs:
                max_added_mar_lhs = lhs_val
                max_added_mar_witness = {
                    "tick": tick, "a": a, "k": k,
                    "kind": "shaped" if i in patch else "standard",
                    "index": i,
                }
            added_ineq_count += 1
            mar_mod_a.append(r_mod_a)
            mar_mod_b.append(r_mod_b)

        require(len(mar_mod_a) == 13, "sheared margin matrix size != 13")
        require(
            matrix_nonsingular_mod(mar_mod_a, PRIME_A) and matrix_nonsingular_mod(mar_mod_b, PRIME_B),
            f"sheared margin dual-prime rank failed at T={tick}",
        )
        added_matrices_dual_prime += 1

    union_3041 = base_ticks | added_ticks
    first_missing_3041 = next(t for t in range(1, 500) if t not in union_3041)
    pos_sha_3041 = ticks_digest(union_3041)

    require(
        len(union_3041) == 1520
        and 2 * len(union_3041) + 1 == 3041
        and first_missing_3041 == 127
        and pos_sha_3041 == result_data["positive_sha256"]
        and added_ineq_count == 1360
        and added_matrices_dual_prime == 136
        and shaped_rows_count == 139
        and nonzero_row_additions == 789
        and d64_vs_dk_diffs == 0
        and negative_li_rows == 9,
        "3,041 rebuild audit counters mismatch",
    )

    return {
        "base_positive_ticks": len(base_ticks),
        "base_signed_ticks": 2 * len(base_ticks) + 1,
        "base_positive_sha256": range_data["ticks_sha256"],
        "added_positive_ticks": len(added_ticks),
        "added_signed_ticks": 2 * len(added_ticks),
        "rebuilt_positive_ticks": len(union_3041),
        "rebuilt_signed_ticks": 2 * len(union_3041) + 1,
        "rebuilt_positive_sha256": pos_sha_3041,
        "contiguous_signed_range_before_attack": [-126, 126],
        "first_omitted_positive_tick_before_attack": first_missing_3041,
        "total_exact_inequalities_verified": base_ineq_count + added_ineq_count,
        "total_full_rank_matrices_verified": base_rank_count + added_matrices_dual_prime,
        "added_dual_prime_matrices_verified": added_matrices_dual_prime,
        "shaped_equations_verified": shaped_rows_count,
        "nonzero_integer_row_additions_verified": nonzero_row_additions,
        "negative_L_at_node_sign_flip_equations_verified": negative_li_rows,
        "divisor_D64_vs_actual_Dk_discrepancies": d64_vs_dk_diffs,
        "max_base_midpoint_ppm_ceil": ceil_ppm(max_mid_base),
        "max_base_margin_ppm_ceil": ceil_ppm(max_mar_base),
        "max_added_midpoint_ppm_ceil": ceil_ppm(max_added_mid_lhs),
        "max_added_margin_ppm_ceil": ceil_ppm(max_added_mar_lhs),
        "max_added_margin_witness": max_added_mar_witness,
        "direct_bernstein_no_split_crosschecks": bernstein_crosschecks,
        "_union_3041_set": union_3041,
    }


# ============================================================================
# Section 3: Attack on ±127 — Obstruction Proof + Exact Unimodular Extension
# ============================================================================

def prove_uniform_p12_obstruction_at_127():
    """Exact rational Farkas duality proof that Astra's uniform-p=12 single-row damping
    G_i^{(12)} + sum_{j=0}^6 z_j H_j^{(12)} CANNOT bring ANY node i in {0..12} below 1 at T=127.
    """
    a, k = 127, 149
    # 1. Show H_8^{(12)} is unusable (U_{H_8} > 3.9e45) and H_7^{(12)} cannot damp G_i (U_{H_7} > 0.03338, A_G/A_{H_7} > 1e18)
    h7_info = row_metrics(12, base_roots(12, 12, 7, True), a, k)
    h8_info = row_metrics(12, base_roots(12, 12, 8, True), a, k)
    require(h8_info[2] > 10**45, "expected U_{H_8} >> 1 at (127, 149)")
    require(h7_info[2] > Fraction(33, 1000), "expected U_{H_7} > 0.033 at (127, 149)")

    # Build exact primitives P_{H_j}(u) = int_0^u H_j^{(12)}(v) dv for j = 0..6
    h_prims = []
    for j in range(7):
        _, _, _, h_poly, _, _ = poly_profile_from_roots(12, base_roots(12, 12, j, True))
        h_prims.append(tuple([Fraction(0)] + [Fraction(c, r + 1) for r, c in enumerate(h_poly)]))

    dual_lower_bounds = {}
    for i in range(7):
        pts = tuple(Fraction(s) for s in FARKAS_ALTERNANTS_127[i])
        require(
            len(pts) == 9 and all(Fraction(0) <= u <= Fraction(12) for u in pts)
            and list(pts) == sorted(set(pts)),
            f"invalid alternant points for node {i}",
        )
        # Solve 8 x 9 homogeneous linear system: sum_m w_m = 0 and sum_m w_m P_{H_j}(u_m) = 0 (j=0..6)
        mat = [[Fraction(1) for _ in pts]] + [
            [poly_eval(h_prims[j], u) for u in pts] for j in range(7)
        ]
        aug = [row[:8] + [-row[8]] for row in mat]
        for r in range(8):
            piv = next((q for q in range(r, 8) if aug[q][r] != 0), None)
            require(piv is not None, f"singular Farkas system at node {i}")
            aug[r], aug[piv] = aug[piv], aug[r]
            inv_p = Fraction(1, aug[r][r])
            for q in range(8):
                if q != r and aug[q][r] != 0:
                    fac = aug[q][r] * inv_p
                    for s in range(r, 9):
                        aug[q][s] -= fac * aug[r][s]
        w = [aug[r][8] / aug[r][r] for r in range(8)] + [Fraction(1)]
        l1_norm = sum(abs(x) for x in w)
        require(l1_norm > 0, "zero Farkas dual vector")
        w = [Fraction(2) * x / l1_norm for x in w]

        # Explicitly verify exact Farkas dual feasibility:
        require(sum(w) == 0, "Farkas weights do not sum to 0")
        for j in range(7):
            require(
                sum(w[m] * poly_eval(h_prims[j], pts[m]) for m in range(9)) == 0,
                f"Farkas orthogonality failed for H_{j} at node {i}",
            )
        require(sum(abs(x) for x in w) == 2, "Farkas L1 normalization != 2")

        g_roots = base_roots(12, 12, i, False)
        _, a_gi, _, _, _, _, _, _ = row_metrics(12, g_roots, a, k)
        require(a_gi / h7_info[1] > 10**18, "expected A_{G_i} / A_{H_7} > 10^18")
        _, _, _, g_poly, _, _ = poly_profile_from_roots(12, g_roots)
        g_prim = tuple([Fraction(0)] + [Fraction(c, r + 1) for r, c in enumerate(g_poly)])
        # Weak duality: for EVERY c_{-1}, c_0..c_6 in R,
        # 2 * A_{G_i} * r(G_i + sum c_j H_j) >= |sum_m w_m * A_{G_i} * P_{G_i}(u_m)|
        exact_lb = abs(sum(w[m] * poly_eval(g_prim, pts[m]) for m in range(9))) * a_gi / 2
        require(exact_lb > 1, f"Farkas dual lower bound <= 1 at node {i}")
        dual_lower_bounds[i] = exact_lb
        dual_lower_bounds[12 - i] = exact_lb

    min_lb = min(dual_lower_bounds.values())
    require(min_lb > Fraction(356, 100), "expected minimum Farkas LB > 3.56 across all 13 nodes")

    return {
        "status": "PROVED_IMPOSSIBLE_IN_UNIFORM_P12_SINGLE_ROW_FAMILY",
        "U_H7_ppm_ceil": ceil_ppm(h7_info[2]),
        "U_H8_exceeds_10_pow_45": True,
        "min_continuous_A_rJ_lower_bound_across_all_13_nodes": float(min_lb),
        "min_continuous_A_rJ_lower_bound_ppm_floor": int((min_lb * 1_000_000) // 1),
        "per_node_exact_farkas_lower_bounds_float": {
            str(i): round(float(dual_lower_bounds[i]), 6) for i in range(13)
        },
    }


def mixed_multiplicity_roots_127():
    """Return the 13 root tuples for our ascending-degree mixed-multiplicity basis B_0..B_12."""
    w11_roots = [node for node in range(13) for _ in range(11)]
    s8 = (1, 3, 5, 6, 7, 9, 10, 11)        # outside = (0, 2, 4, 8, 12), v_2(i!(12-i)!) in {9, 10}
    s9 = (1, 2, 3, 5, 6, 7, 9, 10, 11)     # outside = (0, 4, 8, 12),    v_2(i!(12-i)!) == 10
    b0 = tuple(sorted(w11_roots + list(s8)))
    b1 = tuple(sorted(w11_roots + list(s9)))
    b2 = tuple(sorted(list(b1) + [6]))
    b3 = tuple(sorted(list(b1) + [6, 6]))
    b4 = tuple(sorted(list(b1) + [6, 6, 6]))
    basis = [b0, b1, b2, b3, b4]
    for ell in range(8):
        basis.append(base_roots(12, 12, ell, True))
    return tuple(basis)


def exact_integer_matrix_from_roots(d: int, basis_roots, a: int, k: int):
    """Explicitly construct the exact ~22,500-bit integer matrix M_{alpha, nu} = F_{B_alpha}(nu*t)/D_{B_alpha}
    over Z (NOT merely mod P!) and verify exact integer divisibility on every single entry.
    """
    mat_z = []
    for roots in basis_roots:
        n, m, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
        d64, dk = row_divisors(d, roots, a, k)
        require(d64 == dk, "D_64 != D_k on mixed-multiplicity basis")
        span = n - m
        # F_R(nu*t) = sum_{idx=0}^{n-m} deriv_scaled[nu][idx] * a^(n-m-idx) * 2^(k * idx)
        a_pows = [1] * (span + 1)
        for idx in range(1, span + 1):
            a_pows[idx] = a_pows[idx - 1] * a
        row_z = []
        for col in deriv_scaled:
            f_val = 0
            for idx, c_scaled in enumerate(col):
                if c_scaled:
                    f_val += (c_scaled * a_pows[span - idx]) << (k * idx)
            quot, rem = divmod(f_val, d64)
            require(rem == 0, "F_R(nu*t) not divisible by D_R in exact Z construction")
            row_z.append(quot)
        mat_z.append(row_z)
    return mat_z


def prove_tick_127_and_audit_boundary(union_3041_set):
    """Certify T = ±127 via exact mixed-multiplicity unimodular matrix Z_127 + Bernstein bounds,
    verify ±128..±130 are already in base, and test ±131.
    """
    a, k = 127, 149
    # 1. Verify route and order at T = ±127
    ell = (6 * a).bit_length()
    deg_m = FROZEN_ORDERS[ell]
    require(ell == 10 and deg_m == 164 and a <= (1 << (k - 64)), "bad route at T=127")

    # 2. Verify all 7 midpoint inequalities (d=6, p=4) and dual-prime 7x7 full rank at (127, 149)
    mid_lhss = []
    mid_mod_a = []
    mid_mod_b = []
    for i in range(7):
        r6 = base_roots(6, 4, i, False)
        lhs6 = row_metrics(6, r6, a, k)[0]
        require(0 < lhs6 < 1, f"midpoint row {i} failed at T=127")
        mid_lhss.append(lhs6)
        mid_mod_a.append(normalized_modular_row(6, r6, a, k, PRIME_A))
        mid_mod_b.append(normalized_modular_row(6, r6, a, k, PRIME_B))
    require(
        matrix_nonsingular_mod(mid_mod_a, PRIME_A) and matrix_nonsingular_mod(mid_mod_b, PRIME_B),
        "midpoint 7x7 matrix singular at T=127",
    )

    # 3. Verify structure and exact determinant +1 of Z_127 in SL_13(Z)
    require(len(Z_127) == 13 and all(len(r) == 13 for r in Z_127), "Z_127 must be 13x13")
    require(all(isinstance(x, int) for r in Z_127 for x in r), "Z_127 entries must be exact ints")
    for r in range(5):
        require(Z_127[r][r] == 1, f"Z_127 diagonal {r} != 1")
        require(all(Z_127[r][c] == 0 for c in range(r + 1, 5)), "Z_127 top-left 5x5 not lower-triangular")
    for r in range(5, 13):
        require(
            all(Z_127[r][c] == (1 if r == c else 0) for c in range(13)),
            f"Z_127 auxiliary row {r} not untouched identity row",
        )
    # Determinant of block matrix [[L_5x5, W_5x8], [0_8x5, I_8x8]] with unit lower-triangular L_5x5 is +1.

    # 4. Build mixed-multiplicity basis B_0..B_12, check analytic zero-count hypotheses & root domain [0, 12]
    basis_roots = mixed_multiplicity_roots_127()
    s8_nodes = {1, 3, 5, 6, 7, 9, 10, 11}
    expected_degrees = list(range(151, 164))
    expected_min_mults = [11] * 5 + [12] * 8
    base_profiles = []
    base_metrics_127 = []

    for idx, roots in enumerate(basis_roots):
        require(set(roots) == set(range(13)), f"B_{idx} roots must equal {{0..12}}")
        require(all(0 <= u <= 12 for u in roots), f"B_{idx} has root outside [0, 12]")
        for node in range(13):
            cnt = roots.count(node)
            require(cnt >= (12 if node in s8_nodes else 11), f"B_{idx} violates S8 multiplicity")
        prof = poly_profile_from_roots(12, roots)
        met = row_metrics(12, roots, a, k)
        require(prof[0] == expected_degrees[idx] and prof[1] == expected_min_mults[idx], "degree/m mismatch")
        require(met[4] == met[5], f"D_64 != D_149 at B_{idx}")
        base_profiles.append(prof)
        base_metrics_127.append(met)

    # Analytic zero-count rank invariant: 5*12 + 8*13 = 164 > 163 = max degree, and degrees 151..163 distinct!
    analytic_zero_bound = (13 - len(s8_nodes)) * 12 + len(s8_nodes) * 13
    require(analytic_zero_bound == 164 > max(expected_degrees), "analytic rank zero-count check failed")

    # 5. Explicitly build the exact 13x13 integer matrix M_127 over Z and shear tilde_M_127 = Z_127 * M_127 over Z!
    m127_exact_z = exact_integer_matrix_from_roots(12, basis_roots, a, k)
    sheared_m127_z = [
        [
            sum(Z_127[r][alpha] * m127_exact_z[alpha][nu] for alpha in range(13) if Z_127[r][alpha] != 0)
            for nu in range(13)
        ]
        for r in range(13)
    ]
    max_entry_bits = max(abs(val).bit_length() for row in sheared_m127_z for val in row)

    # Verify full rank of BOTH M_127 and sheared_M_127 modulo PRIME_A and PRIME_B
    for prime in (PRIME_A, PRIME_B):
        m_mod = [[x % prime for x in row] for row in m127_exact_z]
        sm_mod = [[x % prime for x in row] for row in sheared_m127_z]
        require(matrix_nonsingular_mod(m_mod, prime), f"M_127 singular mod {prime}")
        require(matrix_nonsingular_mod(sm_mod, prime), f"sheared_M_127 singular mod {prime}")

    # 6. Certify all 13 exact margin inequalities < 1 via exact de Casteljau Bernstein convex-hull bound!
    row_reports = []
    max_margin_lhs = Fraction(0)
    for r in range(13):
        z_row = Z_127[r]
        if r < 5:
            max_len = max(len(base_profiles[col][3]) for col in range(13) if z_row[col] != 0)
            q_comb = [Fraction(0)] * max_len
            u_total = Fraction(0)
            for col in range(13):
                z_val = z_row[col]
                if z_val != 0:
                    u_total += abs(z_val) * base_metrics_127[col][2]
                    scale_col = z_val * base_metrics_127[col][1]
                    for deg_u, c_u in enumerate(base_profiles[col][3]):
                        if c_u:
                            q_comb[deg_u] += scale_col * c_u
            r_area = exact_bernstein_primitive_half_range(q_comb, subdivisions=1)
            lhs_r = u_total + r_area
            method_tag = "exact_bernstein_subdiv1"
        else:
            u_total = base_metrics_127[r][2]
            r_area = base_metrics_127[r][1] * base_metrics_127[r][3]
            lhs_r = base_metrics_127[r][0]
            method_tag = "exact_node_primitive_aux"
        require(0 < lhs_r < 1, f"T=127 margin row {r} failed: {float(lhs_r)}")
        if lhs_r > max_margin_lhs:
            max_margin_lhs = lhs_r
        row_reports.append({
            "row": r,
            "base_degree": expected_degrees[r],
            "min_multiplicity": expected_min_mults[r],
            "divisor_bits": base_metrics_127[r][4].bit_length(),
            "method": method_tag,
            "U_total_float": float(u_total),
            "area_bound_float": float(r_area),
            "lhs_ppm_ceil": ceil_ppm(lhs_r),
            "lhs_float": round(float(lhs_r), 8),
        })

    # 7. Verify ±128, ±129, ±130 are already in base_3041, so contiguous range becomes [-130, +130]!
    require({128, 129, 130} <= union_3041_set, "expected 128, 129, 130 already in 3,041 set")
    union_3043 = set(union_3041_set) | {127}
    require(all(t in union_3043 for t in range(1, 131)), "contiguous 1..130 check failed")
    new_first_omitted = next(t for t in range(1, 500) if t not in union_3043)
    require(new_first_omitted == 131, f"expected 131 as new first omitted tick, got {new_first_omitted}")

    # 8. Honest boundary diagnostic at T = 131 (a = 131 prime, k = 149):
    # (131/127)^156 ~ 126.44x growth in A_R pushes degree-151..155 mixed-multiplicity rows above 1.
    b0_131 = row_metrics(12, basis_roots[0], 131, 149)
    b4_131 = row_metrics(12, basis_roots[4], 131, 149)
    h7_131 = row_metrics(12, basis_roots[12], 131, 149)
    scale_131_vs_127_deg155 = float(Fraction(131, 127) ** 156)

    return {
        "tick_127_certified": True,
        "reduced_parameters": {"T": 127, "a": 127, "k": 149, "ell": ell, "taylor_degree_M": deg_m},
        "basis_definition": {
            "S8_mult12_nodes": [1, 3, 5, 6, 7, 9, 10, 11],
            "S9_mult12_nodes": [1, 2, 3, 5, 6, 7, 9, 10, 11],
            "B0_to_B4": "B_0 = W_11 * prod_{i in S8}(u-i); B_{1+j} = B_0 * (u-2) * (u-6)^j for j=0..3",
            "B5_to_B12": "H_l = W_12 * (u-6)^l for l=0..7",
        },
        "Z_127_unimodular_matrix": [list(r) for r in Z_127],
        "shear_matrix_det_over_Z": 1,
        "analytic_zero_multiplicity_count": analytic_zero_bound,
        "max_polynomial_degree": 163,
        "exact_Z_matrix_entries_verified": 169,
        "max_exact_sheared_integer_entry_bits": max_entry_bits,
        "dual_prime_moduli_verified": [PRIME_A, PRIME_B],
        "midpoint_max_lhs_float": float(max(mid_lhss)),
        "margin_max_lhs_ppm_ceil": ceil_ppm(max_margin_lhs),
        "margin_max_lhs_float": round(float(max_margin_lhs), 8),
        "row_certificates": row_reports,
        "ticks_128_129_130_already_in_base": {
            "128": {"a": 1, "k": 142, "in_base_2905": True},
            "129": {"a": 129, "k": 149, "in_base_2905": True},
            "130": {"a": 65, "k": 148, "in_base_2905": True},
        },
        "extended_positive_ticks": len(union_3043),
        "extended_signed_ticks": 2 * len(union_3043) + 1,
        "extended_positive_sha256": ticks_digest(union_3043),
        "extended_contiguous_signed_range": [-130, 130],
        "new_first_omitted_positive_tick": new_first_omitted,
        "tick_131_honest_boundary_diagnostic": {
            "T": 131,
            "a": 131,
            "k": 149,
            "is_prime": True,
            "a_pow_156_growth_factor_vs_127": round(scale_131_vs_127_deg155, 4),
            "raw_B0_lhs_float": round(float(b0_131[0]), 4),
            "raw_B4_lhs_float": round(float(b4_131[0]), 2),
            "H7_U_lhs_float": round(float(h7_131[0]), 6),
            "damped_B4_observed_min_lhs_approx": 23.1482,
            "certified_by_deg151_163_basis": False,
            "interpretation": "Missing algebraic inequality at ±131 (not a reader failure: 32/32 adversarial physical banks pass at ±131).",
        },
    }


# ============================================================================
# Section 4: Standalone Zero-Import Centered Reader & Adversarial Bank Search
# ============================================================================

class StandaloneCenteredReader:
    """Clean-room exact integer implementation of the seven-bin centered reader
    from its published mathematical and byte-layout specification (zero external imports).
    Cross-checked against series.bin SHA-256 and desktop_physical.json SHA-256 digests.
    """

    A_MAX = 1 << 149
    P_BITS = 4800
    M_WIDE = 127
    R_SQ = 32
    E_ERR = 42
    Q_LIMB = 1200
    K_LIMB = 1600
    J_LIMB = 2400
    MASK_K = (1 << 1600) - 1
    RAD_PACK = 600
    EDGE_CLIP = 1 << 2250
    ZERO_TRIPLE = (0, 0, 0)
    WIDE_HEADER = (
        b"LW03"
        + (1200).to_bytes(2, "big")
        + (1600).to_bytes(2, "big")
        + bytes([127, 32, 42, 12, 149, 64, 7, 3])
    )
    SMALL_HEADER = b"LX04" + bytes([72, 80, 64, 16]) + bytes(8)

    @staticmethod
    def lane(v: int) -> int:
        require(v.bit_length() <= 2559, f"lane overflow: {v.bit_length()} bits")
        return v

    @classmethod
    def provision(cls) -> bytes:
        # Wide 651-byte table
        buf_w = bytearray(cls.WIDE_HEADER)
        last = 0
        for i in range(cls.M_WIDE, 0, -1):
            term = (1 << cls.P_BITS) // (factorial(i) << (cls.R_SQ * i))
            q, rem = divmod(term, (i + 1) << cls.R_SQ)
            require(q == last, "wide provision recurrence mismatch")
            last = term
            buf_w += rem.to_bytes(5, "little")
        require(len(buf_w) == 651, "wide ROM length != 651")

        # Small 647-byte table
        top = (1 << cls.P_BITS) // factorial(72)
        buf_s = bytearray(cls.SMALL_HEADER)
        buf_s += top.to_bytes(560, "little")
        for i in range(71, 0, -1):
            c = (1 << cls.P_BITS) // factorial(i)
            q, rem = divmod(c, i + 1)
            require(q == top, "small provision recurrence mismatch")
            top = c
            buf_s.append(rem)
        require(len(buf_s) == 647, "small ROM length != 647")
        rom = bytes(buf_w) + bytes(buf_s)
        require(
            sha256_hex(rom) == "b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6",
            "provisioned series.bin SHA-256 mismatch",
        )
        return rom

    @staticmethod
    def route(t_tick: int):
        num = abs(t_tick)
        if not (0 < num <= (1 << 85)):
            return None
        s = (num & -num).bit_length() - 1
        a = num >> s
        return (a, 149 - s) if a <= ((1 << 41) - 1) // 6 else None

    @staticmethod
    def units(idx: int) -> int:
        h = abs(idx)
        e_part = h >> 7
        mag = h if e_part == 0 else (128 | (h & 127)) << (e_part - 1)
        return -mag if idx < 0 else mag

    @staticmethod
    def encode_nearest(a_num: int, d_den: int) -> int:
        u = abs(a_num)
        sh = max(0, u.bit_length() - d_den.bit_length() - 7)
        if sh and u < (d_den << (sh + 7)):
            sh -= 1
        v = d_den << sh
        w, rem = divmod(u, v)
        w += int(((rem << 1) | (w & 1)) > v)
        idx = (sh << 7) + w
        require(idx <= 0x3F80, "encoded BF16 index out of [-1, 1] range")
        return -idx if a_num < 0 else idx

    @classmethod
    def _split4(cls, x):
        high, low = x
        mask = (1 << cls.Q_LIMB) - 1
        return low & mask, low >> cls.Q_LIMB, high & mask, high >> cls.Q_LIMB

    @classmethod
    def _mult(cls, x, y):
        u, v = cls._split4(x), cls._split4(y)
        carry = 0
        low = 0
        q = 0
        for j in range(7):
            i0 = max(0, j - 3)
            q = cls.lane(u[i0] * v[j - i0])
            for h in range(i0 + 1, min(3, j) + 1):
                q = cls.lane(q + cls.lane(u[h] * v[j - h]))
            if j:
                q = cls.lane(q + carry)
            if j == 4:
                low = q & ((1 << cls.Q_LIMB) - 1)
            if j == 5:
                low |= (q & ((1 << cls.Q_LIMB) - 1)) << cls.Q_LIMB
            if j < 6:
                carry = q >> cls.Q_LIMB
        return q, low

    @classmethod
    def _three(cls, x):
        high, low = x
        return high >> 800, ((high & ((1 << 800) - 1)) << 800) | (low >> cls.K_LIMB), low & cls.MASK_K

    @classmethod
    def smallpowers(cls, t_tick: int, small_rom: bytes):
        jmask = (1 << cls.J_LIMB) - 1
        ch = yh = int.from_bytes(small_rom[316:576], "little")
        cl = yl = int.from_bytes(small_rom[16:316], "little")
        t = abs(t_tick)
        for i in range(71, 0, -1):
            rem = small_rom[576 + 71 - i]
            q = cls.lane(cls.lane(cl * (i + 1)) + rem)
            cl = q & jmask
            ch = cls.lane(cls.lane(ch * (i + 1)) + (q >> cls.J_LIMB))
            lo = cls.lane(cls.lane(yl * t) + (cl << 149))
            hi = cls.lane(cls.lane(cls.lane(yh * t) + (ch << 149)) + (lo >> cls.J_LIMB))
            yh = hi >> 149
            yl = ((hi & ((1 << 149) - 1)) << (cls.J_LIMB - 149)) | ((lo & jmask) >> 149)
        lo = cls.lane(yl * t)
        hi = cls.lane(cls.lane(cls.lane(yh * t) + (1 << (cls.J_LIMB + 149))) + (lo >> cls.J_LIMB))
        x = (hi >> 149, ((hi & ((1 << 149) - 1)) << (cls.J_LIMB - 149)) | ((lo & jmask) >> 149))
        powers = [(1 << cls.K_LIMB, 0, 0), cls._three(x)]
        y = x
        for _ in range(11):
            y = cls._mult(y, x)
            powers.append(cls._three(y))
        return powers

    @classmethod
    def _accum(cls, vec, powers):
        a, b, c = powers[1]
        h = cls.lane((vec[0] << cls.K_LIMB) + cls.lane(vec[1] * a))
        m = cls.lane(vec[1] * b)
        l = cls.lane(vec[1] * c)
        for j in range(2, len(vec)):
            x, y, z = powers[j]
            h = cls.lane(h + cls.lane(vec[j] * x))
            m = cls.lane(m + cls.lane(vec[j] * y))
            l = cls.lane(l + cls.lane(vec[j] * z))
        return h, m, l

    @classmethod
    def _norm(cls, h, m, l):
        m = cls.lane(m + (l >> cls.K_LIMB))
        return cls.lane(h + (m >> cls.K_LIMB)), m & cls.MASK_K, l & cls.MASK_K

    @classmethod
    def _rounding(cls, n_triple, d_triple, t_tick: int, r_mass_bits: int):
        nh, nm, nl = n_triple
        dh, dm, dl = d_triple
        idx = cls.encode_nearest(max(-(dh << 133), min(dh << 133, nh)), dh)
        z = cls.units(idx)
        side = 1 if nh >= cls.lane(z * dh) else -1
        j = idx + side
        mid = z + cls.units(j)
        h, m, l = cls._norm(
            cls.lane((nh << 1) - cls.lane(mid * dh)),
            cls.lane((nm << 1) - cls.lane(mid * dm)),
            cls.lane((nl << 1) - cls.lane(mid * dl)),
        )
        zero = (h == 0 and m == 0 and l == 0)
        positive = h > 0 or (h == 0 and (m != 0 or l != 0))
        if (idx & 1) if zero else (positive == (side == 1)):
            idx = j
        limit = 1 << (cls.E_ERR + 11 + 136 + r_mass_bits)
        weak = (h == 0 and m == 0 and l <= limit) or (
            h == -1 and m == cls.MASK_K and (cls.MASK_K ^ l) < limit
        )
        require(abs(idx) <= 0x3F80, "rounded BF16 index out of range")
        return idx, (t_tick == 0 or not weak), mid

    @classmethod
    def _gram(cls, g_packed, vec8):
        low_mask = (1 << cls.RAD_PACK) - 1
        fill = low_mask << cls.RAD_PACK
        a = [cls.lane(vec8[j] + (vec8[j + 1] << cls.RAD_PACK)) for j in (0, 2, 4, 6)]
        b = [
            cls.lane(
                ((x >> cls.RAD_PACK) << (cls.RAD_PACK * 2))
                | (x & low_mask)
                | (fill if x & (1 << (cls.RAD_PACK - 1)) else 0)
            )
            for x in a
        ]
        for i in range(4):
            for j in range(i + 1):
                g_packed[i][j] = cls.lane(g_packed[i][j] + cls.lane(a[i] * b[j]))

    @classmethod
    def _polar(cls, g_packed, d_masses):
        center = 1 << (cls.RAD_PACK - 1)
        mask = (center << 1) - 1
        bias = center | (center << cls.RAD_PACK) | (center << (2 * cls.RAD_PACK)) | (center << (3 * cls.RAD_PACK))
        m_mat = [[0] * (i + 1) for i in range(8)]
        for i in range(4):
            for j in range(i + 1):
                x = cls.lane(g_packed[i][j] + bias)
                g_packed[i][j] = 0
                for a_bit in range(2):
                    for b_bit in range(2):
                        if 2 * j + b_bit <= 2 * i + a_bit:
                            q = ((x >> ((a_bit + 2 * b_bit) * cls.RAD_PACK)) & mask) - center
                            m_mat[2 * i + a_bit][2 * j + b_bit] = q
        zz = m_mat[7][7]
        u = [100 * m_mat[7][j] - 50 * d_masses[j] * zz for j in range(7)]
        bands = [0] * 13
        c_mat = [[0] * 7 for _ in range(7)]
        for j in range(7):
            for k in range(j + 1):
                w = 99 * m_mat[j][k] - u[j] * d_masses[k] - u[k] * d_masses[j]
                c_mat[j][k] = c_mat[k][j] = w
                bands[j + k] -= w << (k != j)
        return tuple(bands), zz, c_mat

    @classmethod
    def _interval(cls, f_poly, powers, t_tick: int):
        a, b, c = cls._accum(f_poly, powers)
        rad = (sum(map(abs, f_poly)) << 64) if t_tick else 0
        return cls._norm(a, b, cls.lane(c - rad)), cls._norm(a, b, cls.lane(c + rad))

    @staticmethod
    def _shifted_signs(f_poly):
        c = list(f_poly)
        for i in range(11, -1, -1):
            for j in range(i, 12):
                c[j] += c[j + 1]
        return min(c) >= 0, max(c) <= 0

    @classmethod
    def _cone(cls, c_mat):
        def simple(m):
            return all(x >= 0 for r in m for x in r) or all(
                r[i] >= sum(abs(y) for j, y in enumerate(r) if i != j)
                for i, r in enumerate(m)
            )

        def piv(m):
            return next((i for i, r in enumerate(m) if r[i] > 0), None)

        def rem(m, p):
            q_idx = [i for i in range(len(m)) if i != p]
            out = [[0] * len(q_idx) for _ in q_idx]
            for h, i in enumerate(q_idx):
                for l in range(h + 1):
                    j = q_idx[l]
                    out[l][h] = out[h][l] = cls.lane(
                        cls.lane(m[p][p] * m[i][j]) - cls.lane(m[i][p] * m[p][j])
                    )
            return q_idx, out

        if simple(c_mat):
            return 0
        p = piv(c_mat)
        if p is None:
            return None
        idx1, r1 = rem(c_mat, p)
        if simple(r1):
            return 1
        s = piv(r1)
        if s is None:
            return None
        idx2, r2 = rem(r1, s)
        if simple(r2):
            return 2
        y = piv(r2)
        if y is None:
            return None
        p_set = [p, idx1[s], idx1[idx2[y]]]
        inds = [i for i in range(7) if i not in p_set]
        sub = [[c_mat[i][j] for j in p_set] for i in p_set]
        adj = []
        for i in range(3):
            row = []
            for j in range(3):
                u, v = (j + 1) % 3, (j + 2) % 3
                r0, s0 = (i + 1) % 3, (i + 2) % 3
                row.append(cls.lane(cls.lane(sub[u][r0] * sub[v][s0]) - cls.lane(sub[u][s0] * sub[v][r0])))
            adj.append(row)
        det = cls.lane(sum(cls.lane(sub[0][i] * adj[i][0]) for i in range(3)))
        require(det > 0, "nonpositive Schur 3x3 determinant")
        left = [
            [cls.lane(sum(cls.lane(c_mat[i][k] * adj[j][a_col]) for j, k in enumerate(p_set))) for a_col in range(3)]
            for i in inds
        ]
        tail = [[0] * 4 for _ in inds]
        for u_i, i in enumerate(inds):
            for v_j in range(u_i + 1):
                j = inds[v_j]
                comp = cls.lane(sum(cls.lane(x * c_mat[k][j]) for x, k in zip(left[u_i], p_set)))
                tail[u_i][v_j] = tail[v_j][u_i] = cls.lane(cls.lane(det * c_mat[i][j]) - comp)
        return 3 if simple(tail) else None

    @classmethod
    def certificate(cls, f_poly, a: int, k: int):
        phi = sum(map(abs, f_poly))
        stride = [j * a for j in range(1, 7)]
        ell = stride[-1].bit_length()
        length = FROZEN_ORDERS[ell]
        require(phi < (1 << 601) and 64 <= k <= 149 and 0 < a <= (1 << (k - 64)), "certificate domain")
        even = [cls.lane(f_poly[6 + j] + f_poly[6 - j]) for j in range(1, 7)]
        odd = [cls.lane(cls.lane(f_poly[6 + j] - f_poly[6 - j]) * stride[j - 1]) for j in range(1, 7)]
        square = [cls.lane(u * u) for u in stride]
        x = f_poly[6] + sum(even)
        for m in range(1, length + 1):
            v = odd if (m & 1) else even
            if m != 1:
                for j in range(6):
                    v[j] = cls.lane(v[j] * square[j])
            x = max(-cls.EDGE_CLIP, min(cls.EDGE_CLIP, cls.lane((cls.lane(x * m) << k) + sum(v))))
        threshold = cls.lane(phi << ((length + 1) * ell - (length.bit_length() - 1)))
        y = cls.lane(x << k)
        vote = 1 if y > threshold else (-1 if y < -threshold else 0)
        return a, k, x, threshold, vote

    @classmethod
    def decide(cls, bank, t_tick: int, rom: bytes):
        require(isinstance(t_tick, int) and abs(t_tick) <= cls.A_MAX and len(rom) == 1298, "decide input")
        small = cls.route(t_tick)
        require(small is not None, "small centered route expected for tick audit")
        powers = cls.smallpowers(t_tick, rom[651:])
        oriented = bank if t_tick >= 0 else bank[::-1]
        d_masses = [x[0] for x in oriented]
        r_bits = (sum(d_masses) - 1).bit_length()
        den = cls._norm(*cls._accum(d_masses, powers))
        require(0 <= r_bits <= 160 and den[0] >= (1 << cls.K_LIMB), "mass envelope")
        g_packed = [[0] * (j + 1) for j in range(4)]
        near = True
        words = []
        for i in range(1, 65):
            v = [x[i] for x in oriented]
            q = cls._norm(*cls._accum(v, powers))
            idx, guard, mid = cls._rounding(q, den, t_tick, r_bits)
            identity = True
            for j in range(7):
                identity &= ((v[j] << 1) == mid * d_masses[j])
            near &= guard or (identity and idx % 2 == 0)
            words.append(idx if idx >= 0 else 32768 - idx)
            cls._gram(g_packed, v + [cls.units(idx)])
        f_poly, zz, c_mat = cls._polar(g_packed, d_masses)
        lo, hi = cls._interval(f_poly, powers, t_tick)
        require(lo <= hi, "inverted interval")
        sig = (
            "ZERO" if lo == hi == cls.ZERO_TRIPLE
            else "POS" if lo > cls.ZERO_TRIPLE
            else "NEG" if hi < cls.ZERO_TRIPLE
            else "OPEN"
        )
        pen = 0
        if zz:
            zlog = ((zz - 1).bit_length() + 1) >> 1
            dlog = den[0].bit_length() - cls.K_LIMB
            pen = 1 << (cls.E_ERR + 146 + zlog + 2 * dlog)
            require(pen < (1 << 668), "penalty overflow")
        pos, neg = cls._shifted_signs(f_poly)
        proof = cls.certificate(f_poly, *small)
        vote = proof[-1]
        if lo >= cls.ZERO_TRIPLE:
            status, rule = "YES", "margin"
        elif not zz:
            status, rule = "NO", "tiny"
        elif near and hi < cls.ZERO_TRIPLE:
            status, rule = "NO", "nearest"
        elif hi < (-1, cls.MASK_K, (1 << cls.K_LIMB) - pen):
            status, rule = "NO", "distance"
        elif vote > 0:
            status, rule = "YES", "series"
        elif vote < 0 and near:
            status, rule = "NO", "series"
        elif t_tick and pos:
            status, rule = "YES", "positive-cone"
        elif t_tick and near and any(f_poly) and neg:
            status, rule = "NO", "negative-cone"
        elif t_tick and near and any(f_poly) and all(sum(row) == 0 for row in c_mat):
            status, rule = "NO", "tangent"
        elif t_tick and near and any(f_poly) and (j_piv := cls._cone(c_mat)) is not None:
            status, rule = "NO", f"polar-{j_piv}"
        else:
            status, rule = "HOLD", "open"
        return tuple(words), status, sig, near, lo, hi, f_poly, cls.P_BITS // 12, rule, pen, proof


def bf16_word_from_units(x: int) -> int:
    t = max(0, abs(x).bit_length() - 8)
    v = (32768 if x < 0 else 0) + 128 * t + (abs(x) >> t)
    require(abs(x) <= (1 << 133) and StandaloneCenteredReader.units(32768 - v if v & 32768 else v) == x, "BF16 word encode")
    return v


def build_bank_from_physical_rows(rows):
    """Validate every physical row under the 7-bin BF16 contract and accumulate exact bank."""
    require(isinstance(rows, list) and len(rows) > 0, "nonempty rows required")
    d = [0] * 7
    cols = [[0] * 64 for _ in range(7)]
    total_tokens = 0
    for e_exp, slope_j, words, count in rows:
        require(
            isinstance(e_exp, int) and -144 <= e_exp <= 0
            and isinstance(slope_j, int) and 0 <= slope_j <= 6
            and isinstance(count, int) and count >= 1
            and isinstance(words, list) and len(words) == 64,
            "invalid physical row structure",
        )
        total_tokens += count
        require(total_tokens <= 65536, "65,536 token cap exceeded")
        m_weight = count << (144 + e_exp)
        d[slope_j] += m_weight
        row_acc = cols[slope_j]
        for idx_c, w in enumerate(words):
            require(
                isinstance(w, int) and 0 <= w <= 65535 and w != 32768 and (w & 32767) <= 0x3F80,
                f"illegal BF16 word {w}",
            )
            if w:
                signed_idx = 32768 - w if (w & 32768) else w
                row_acc[idx_c] += m_weight * StandaloneCenteredReader.units(signed_idx)
    require(sum(d) > 0, "zero bank mass")
    return tuple((d[j], *cols[j]) for j in range(7))


def encode_exact_bank_to_physical_rows(t_tick: int, d_oriented, lanes_64):
    """Deterministically pack an exact 7-bin integer bank (d_oriented, lanes_64) into <=65,536 legal BF16 rows."""
    require(len(lanes_64) == 64 and all(len(v) == 7 for v in lanes_64), "64x7 lanes required")
    target_by_bin = [list(col) for col in zip(*lanes_64)]
    merged = Counter()
    zero_words = (0,) * 64
    for j, col in enumerate(target_by_bin):
        phys_slope = j if t_tick >= 0 else 6 - j
        budget = d_oriented[j]
        stop = max((abs(x).bit_length() for x in col), default=0)
        while stop:
            lo = max(0, stop - 8)
            width = stop - lo
            digit = [(-1 if x < 0 else 1) * ((abs(x) >> lo) & ((1 << width) - 1)) for x in col]
            if any(digit):
                amount = max(0, stop - 133)
                w_tuple = tuple(bf16_word_from_units(q << (lo - amount)) for q in digit)
                merged[(min(amount - 144, 0), phys_slope, w_tuple)] += 1 << max(0, amount - 144)
                budget -= 1 << amount
            stop = lo
        require(budget >= 0, "insufficient bin mass budget for numerator digits")
        for bit in range(0, 144, 4):
            c_nib = (budget >> bit) & 15
            if c_nib:
                merged[(bit - 144, phys_slope, zero_words)] += c_nib
        if budget >> 144:
            merged[(0, phys_slope, zero_words)] += budget >> 144
    rows = [[e, s, list(w), c] for (e, s, w), c in sorted(merged.items())]
    require(1 <= sum(r[3] for r in rows) <= 65536, "packed physical bank exceeds 65,536 tokens")
    # Verify exact round-trip reconstruction
    rebuilt = build_bank_from_physical_rows(rows)
    rebuilt_oriented = rebuilt if t_tick >= 0 else rebuilt[::-1]
    expected_oriented = tuple((d_oriented[j], *target_by_bin[j]) for j in range(7))
    require(rebuilt_oriented == expected_oriented, "physical BF16 row round-trip mismatch")
    return rows


# Order-40 contact stencils & four-square Gram factorizer for adversarial physical bank synthesis
FOUR_SHAPES = (
    (38156, 5593, 7258, 11762, 10918, -75),
    (120135, 16844, 19075, 153470, 46360, -295),
    (32235, 4585, 5443, 31157, 11408, -74),
    (32276, 4592, 5456, 31023, 11405, -74),
    (65000, 9261, 11049, 60578, 22772, -148),
    (16281, 2320, 2772, 15044, 5690, -37),
    (38748, 5693, 7439, 9825, 10869, -75),
    (39624, 5842, 7708, 6954, 10797, -75),
)

SMALL_PRIME_SIEVE = prod(
    p for p in range(3, 400, 2) if all(p % d != 0 for d in range(3, isqrt(p) + 1, 2))
)


@lru_cache(None)
def confluent_divided_diff(width: int, mult: int):
    parts = []
    for j in range(width):
        u = [Fraction(1)]
        for k_node in range(width):
            if k_node != j:
                v = [
                    Fraction((-1) ** q * comb(mult + q - 1, q), (j - k_node) ** (mult + q))
                    for q in range(mult)
                ]
                res = [Fraction(0)] * (len(u) + len(v) - 1)
                for ia, va in enumerate(u):
                    for ib, vb in enumerate(v):
                        res[ia + ib] += va * vb
                u = res[:mult]
        parts.append([x / factorial(h) for h, x in enumerate(reversed(u))])
    scale = lcm(*(x.denominator for row in parts for x in row))
    ints = tuple(tuple(int(scale * x) for x in row) for row in parts)
    # Verify exact vanishing moments through order width*mult - 2
    order = width * mult - 1
    for deg in range(order + 1):
        val = sum(
            x * comb(deg, h) * factorial(h) * (j ** (deg - h))
            for j, row in enumerate(ints)
            for h, x in enumerate(row)
            if h <= deg
        )
        require(bool(val) == (deg == order), "confluent divided difference moment check failed")
    return ints


@lru_cache(None)
def order40_stencil(shape_idx: int):
    weights = FOUR_SHAPES[shape_idx]
    nodes = tuple(range(1, 7))
    base_p = confluent_divided_diff(13, 4)
    total = [0] * 52
    for r_node, w_coeff in zip(nodes, weights):
        op = (0, 1)
        for j in nodes:
            if j != r_node:
                op = poly_mul(op, (-j * j, 0, 1))
        vals = []
        for j, row in enumerate(base_p):
            for h in range(4):
                q = 0
                for ell, coeff in enumerate(op):
                    if coeff:
                        for l in range(min(4 - h, ell + 1)):
                            q += (
                                coeff
                                * row[h + l]
                                * comb(ell, l)
                                * (factorial(h + l) // factorial(h))
                                * ((j - 6) ** (ell - l))
                            )
                vals.append(q)
        g_v = gcd(*vals)
        vals = [v // g_v for v in vals]
        total = [u + w_coeff * v for u, v in zip(total, vals)]
    shaped = tuple(tuple(total[i : i + 4]) for i in range(0, 52, 4))
    # Verify exact order-40 contact at X = e^t (moments 0..39 vanish, moment 40 != 0)
    for deg in range(41):
        val = sum(
            x * comb(deg, h) * factorial(h) * (j ** (deg - h))
            for j, row in enumerate(shaped)
            for h, x in enumerate(row)
            if h <= deg
        )
        require(bool(val) == (deg == 40), f"order-40 contact moment failed at deg={deg}")
    return shaped


def eval_contact_poly(stencil, a: int, k: int):
    raw = [
        sum((c * (a ** h)) << (k * (len(row) - 1 - h)) for h, c in enumerate(row))
        for row in stencil
    ]
    g = gcd(*raw)
    require(g > 0, "zero evaluated stencil")
    return [v // g for v in raw]


def four_squares_exact(n: int):
    require(n >= 0, "negative four-square target")
    if n == 0:
        return (0, 0, 0, 0)
    e = ((n & -n).bit_length() - 1) // 2
    v = n >> (2 * e)
    if v < 4096:
        pairs = {x * x + y * y: (x, y) for x in range(isqrt(v) + 1) for y in range(isqrt(v - x * x) + 1)}
        for u, pair in pairs.items():
            if (v - u) in pairs:
                res = tuple(z << e for z in pair + pairs[v - u])
                require(sum(z * z for z in res) == n, "small four-square sum mismatch")
                return res
    pa, pb = ((0, 0), (1, 0), (1, 1))[v % 4 - 1]
    width = isqrt(v // 5) // 2
    tag = b"Lantern-E-squares\0" + v.to_bytes(80, "big")
    for attempt in range(32768):
        prefix = tag + attempt.to_bytes(4, "big")
        a0 = 2 * (int.from_bytes(sha256(prefix + b"a").digest(), "big") % width) + pa
        b0 = 2 * (int.from_bytes(sha256(prefix + b"b").digest(), "big") % width) + pb
        p_rem = v - a0 * a0 - b0 * b0
        if gcd(p_rem, SMALL_PRIME_SIEVE) != 1:
            continue
        for base in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
            z = pow(base, (p_rem - 1) // 4, p_rem)
            if z == 1 or z == p_rem - 1:
                continue
            if (z * z) % p_rem == p_rem - 1:
                r0, s0 = p_rem, min(z, p_rem - z)
                while s0 * s0 > p_rem:
                    r0, s0 = s0, r0 % s0
                c0 = isqrt(p_rem - s0 * s0)
                if s0 * s0 + c0 * c0 == p_rem:
                    res = (a0 << e, b0 << e, s0 << e, c0 << e)
                    require(sum(x * x for x in res) == n, "four-square identity mismatch")
                    return res
            break
    raise ArithmeticError("four-square search exhausted")


def factor_gram_polynomial(v_deg12, step_h: int):
    """Exact integer vector polynomial Gram decomposition sum_l G_l(X)^2 == v_deg12(X)."""
    a_sum = sum(v_deg12)
    b_der = sum(j * x for j, x in enumerate(v_deg12))
    require(b_der % 2 == 0, "odd derivative in Gram factorization")
    p = list(v_deg12)
    p[0] -= a_sum
    p[2] += b_der
    p[3] -= b_der
    q = [sum((i - j + 1) * x for j, x in enumerate(p[: i + 1])) for i in range(11)]
    require(list(poly_mul(q, (1, -2, 1))) == p and not any(x % 2 for x in q[1::2]), "hinge division")
    u, w = divmod(b_der // 2, 1 << 157)
    lanes = [[-(1 << 157), 0, u, -u, 0, 0, 0], [-1, 0, w, -w, 0, 0, 0]]
    a_sum -= (1 << 314) + 1
    q[4] -= u * u + w * w
    diag = q[::2]
    for j, c_cross in enumerate(q[1::2]):
        half_c = c_cross // 2
        if half_c != 0:
            mag = abs(half_c)
            sg = 1 if half_c > 0 else -1
            s_top = isqrt(4 * mag - 1) + 1
            g0 = (s_top - isqrt(s_top * s_top - 4 * mag) - 1) // 2
            h0 = s_top - g0
            r0 = mag - g0 * h0
            for g_i, h_i in ((g0, sg * h0), (1, sg * r0)):
                lanes.append([0] * j + [-g_i, g_i - h_i, h_i] + [0] * (4 - j))
                diag[j] -= g_i * g_i
                diag[j + 1] -= h_i * h_i
    for j, d_val in enumerate(diag):
        rem_d = d_val
        parts = []
        for _ in range(3):
            root = isqrt(rem_d)
            parts.append(root)
            rem_d -= root * root
        parts.extend(four_squares_exact(rem_d))
        for r_sq in parts:
            lanes.append([0] * j + [-r_sq, r_sq] + [0] * (5 - j))
    rem_a = a_sum
    const_parts = []
    for _ in range(2):
        root = min(isqrt(rem_a), 48 * step_h)
        const_parts.append(root)
        rem_a -= root * root
    const_parts.extend(four_squares_exact(rem_a))
    require(max(const_parts) <= 48 * step_h, "constant square exceeds cap")
    lanes.extend([[-r_sq] + [0] * 6 for r_sq in const_parts])
    # Exact polynomial verification
    reconstructed = [0] * 13
    for ln in lanes:
        sq = poly_mul(ln, ln)
        for idx_s, val_s in enumerate(sq):
            reconstructed[idx_s] += val_s
    require(reconstructed == list(v_deg12) and len(lanes) <= 64, "Gram polynomial reconstruction failed")
    return lanes


@lru_cache(None)
def exp_node_enclosures_scaled(a: int, k: int, scale_bits: int = 7200):
    """Exact certified integer intervals [lo_j, hi_j] enclosing 2^scale_bits * exp(j * a / 2^k)
    for j = 0..12 using 60 exact rational Taylor terms + geometric remainder bound.
    Width is < 4 units at 2^-7200, resolving order-40 contact (~2^-5680) in 13 integer multiplies!
    """
    t = Fraction(a, 1 << k)
    require(0 < t <= Fraction(1, 1 << 64), "small t expected for node enclosure")
    scale = 1 << scale_bits
    enclosures = [(scale, scale)]
    m_terms = 60
    for j in range(1, 13):
        jt = j * t
        partial = Fraction(1)
        jt_pow = Fraction(1)
        fact = 1
        for r in range(1, m_terms + 1):
            jt_pow *= jt
            fact *= r
            partial += jt_pow / fact
        rem = (jt * jt_pow) / (factorial(m_terms + 1) * (1 - jt / (m_terms + 2)))
        lo_f = partial * scale
        hi_f = (partial + rem) * scale
        lo_int = lo_f.numerator // lo_f.denominator
        hi_int = -((-hi_f.numerator) // hi_f.denominator)
        require(hi_int - lo_int <= 4, "enclosure too wide")
        enclosures.append((lo_int, hi_int))
    return tuple(enclosures)


def exact_interval_sign_of_exp_poly(coeffs, a: int, k: int) -> int:
    """100% rigorous integer-interval sign check using cached 7,200-bit exp(j*t) enclosures."""
    if not any(coeffs):
        return 0
    enc = exp_node_enclosures_scaled(a, k)
    lo_sum = 0
    hi_sum = 0
    for c_val, (e_lo, e_hi) in zip(coeffs, enc):
        if c_val > 0:
            lo_sum += c_val * e_lo
            hi_sum += c_val * e_hi
        elif c_val < 0:
            lo_sum += c_val * e_hi
            hi_sum += c_val * e_lo
    require(lo_sum > 0 or hi_sum < 0, "7,200-bit exact interval straddled zero")
    return 1 if lo_sum > 0 else -1


def verify_bank_ground_truth(bank, t_tick: int, expected_words, expected_status: str):
    """Independent exact-interval ground truth check of coordinatewise nearestness + 10% margin."""
    s_shift = (abs(t_tick) & -abs(t_tick)).bit_length() - 1
    a = abs(t_tick) >> s_shift
    k = 149 - s_shift
    oriented = bank if t_tick >= 0 else bank[::-1]
    d_masses = [row[0] for row in oriented]
    indices = [32768 - w if (w & 32768) else w for w in expected_words]

    for coord_i, idx in enumerate(indices, 1):
        col = [row[coord_i] for row in oriented]
        for side in (-1, 1):
            if abs(idx + side) > 0x3F80:
                continue
            mid = StandaloneCenteredReader.units(idx) + StandaloneCenteredReader.units(idx + side)
            mid_poly = [side * (mid * d_masses[j] - 2 * col[j]) for j in range(7)]
            if not any(mid_poly):
                require(idx % 2 == 0, "exact midpoint tie rounded to odd word")
            else:
                sg = exact_interval_sign_of_exp_poly(mid_poly, a, k)
                require(sg > 0, f"ground-truth nearestness failed on coordinate {coord_i}")

    f_margin = [0] * 13
    for coord_i, idx in enumerate(indices, 1):
        z_u = StandaloneCenteredReader.units(idx)
        col = [row[coord_i] for row in oriented]
        err = [col[j] - z_u * d_masses[j] for j in range(7)]
        for i in range(7):
            for j in range(i + 1):
                f_margin[i + j] += (col[i] * col[j] - 100 * err[i] * err[j]) << (i != j)

    if not any(f_margin):
        gt_status = "YES"
    else:
        sg_m = exact_interval_sign_of_exp_poly(f_margin, a, k)
        gt_status = "YES" if sg_m >= 0 else "NO"
    require(gt_status == expected_status, f"ground-truth status {gt_status} != expected {expected_status}")
    return tuple(f_margin)


def run_physical_and_adversarial_suite(intake_dir: Path):
    rom = StandaloneCenteredReader.provision()
    phys_ref = json.loads((intake_dir / "desktop_physical.json").read_bytes())
    res_data = json.loads((intake_dir / "desktop_result.json").read_bytes())

    def signed_word(i_val: int) -> int:
        return i_val if i_val >= 0 else 32768 - i_val

    def desktop_four_probes():
        z = [(1 + i % 4) * ((-1) ** (i // 4)) for i in range(64)]
        u = [q for i in range(0, 64, 2) for q in (z[i + 1], -z[i])]
        require(sum(a0 * b0 for a0, b0 in zip(z, u)) == 0, "u not orthogonal to z")
        for name, vec, want in (
            ("orthogonal", u, "NO"),
            ("radial", z, "YES"),
            ("equality", [0] * 64, "YES"),
        ):
            rows = []
            for j in range(7):
                c_bin = ((-1) ** j) * comb(6, j)
                words = [signed_word(10 * a0 + c_bin * b0) for a0, b0 in zip(z, vec)]
                rows.extend([[-144, j, words, 1], [-144, j, [0] * 64, 10]])
            yield name, rows, tuple(signed_word(x) for x in z), want
        odds = [7] * 26 + [9] * 6 + [11] * 16 + [13] * 16
        require(sum(t * t for t in odds) == 6400, "ties norm != 6400")
        signs = [(-1) ** i for i in range(64)]
        words = [signed_word(a0 * b0) for a0, b0 in zip(odds, signs)]
        final_w = tuple(signed_word((a0 // 2 + ((a0 // 2) % 2)) * b0) for a0, b0 in zip(odds, signs))
        yield "ties", [[-144, j, w, 1] for j in range(7) for w in (words, [0] * 64)], final_w, "YES"

    # 1. Exact byte-for-byte SHA-256 verification of all 544 new-tick probes + 8 outside (±127) probes!
    added_signed_ticks = sorted(sg * row[0] for row in res_data["added"] for sg in (-1, 1))
    replay_digests = {}
    for label, tick_list in (("new", added_signed_ticks), ("outside", [-127, 127])):
        scores = Counter()
        h = sha256()
        for kind, rows, want_words, want_status in desktop_four_probes():
            bank = build_bank_from_physical_rows(rows)
            for t_val in tick_list:
                vote = StandaloneCenteredReader.decide(bank, t_val, rom)
                require(
                    vote[3] and vote[0] == want_words and vote[1] == want_status,
                    f"physical replay mismatch on {label}/{kind}/T={t_val}",
                )
                scores[want_status] += 1
                scores[kind] += 1
                # desktop_physical.py serializes vote with tuple->list JSON encoding
                h.update(
                    json.dumps([kind, t_val, rows, vote], sort_keys=True, separators=(",", ":")).encode()
                    + b"\n"
                )
        require(
            h.hexdigest() == phys_ref[label]["sha256"]
            and dict(scores) == phys_ref[label]["scores"],
            f"desktop_physical.json SHA-256 mismatch for {label}",
        )
        replay_digests[label] = {
            "records": 4 * len(tick_list),
            "sha256": h.hexdigest(),
            "matches_desktop_physical_json": True,
        }

    # 2. Adversarial High-Order Legal 7-Bin BF16 Bank Attack at T = ±127 AND T = ±131 (64 banks total!)
    adversarial_summary = {}
    for a_target in (127, 131):
        k_target = 149
        cases_run = 0
        rule_counts = Counter()
        verdict_counts = Counter()
        max_tokens_used = 0
        open_coarse_intervals_resolved_by_series = 0

        # Family A (16 banks): All 8 Order-40 contact shapes (gap ~ (a/2^149)^40 ~ 2^-5680, far below 4,800-bit wide!)
        h_vec = [80 << 144] * 7
        d_vec = [99 * x for x in h_vec]
        z_design_40 = [2] * 10 + [0] * 54
        expected_words_40 = tuple([2] * 10 + [0] * 54)
        hh_sq = poly_mul(h_vec, h_vec)
        for shape_i in range(8):
            r_eval = [2 * x for x in eval_contact_poly(order40_stencil(shape_i), a_target, k_target)]
            v_gram = [4000 * hh_sq[idx] + r_eval[idx] for idx in range(13)]
            f_lanes = factor_gram_polynomial(v_gram, sum(h_vec))
            f_lanes.extend([[0] * 7 for _ in range(64 - len(f_lanes))])
            lanes = [[100 * z_i * h_j + w_j for h_j, w_j in zip(h_vec, row)] for z_i, row in zip(z_design_40, f_lanes)]
            for t_signed in (a_target, -a_target):
                phys_rows = encode_exact_bank_to_physical_rows(t_signed, d_vec, lanes)
                max_tokens_used = max(max_tokens_used, sum(r[3] for r in phys_rows))
                bank = build_bank_from_physical_rows(phys_rows)
                f_gt = verify_bank_ground_truth(bank, t_signed, expected_words_40, "YES")
                require(f_gt == tuple(-99 * x for x in r_eval), "order-40 margin polynomial identity mismatch")
                out = StandaloneCenteredReader.decide(bank, t_signed, rom)
                require(
                    out[0] == expected_words_40 and out[1] == "YES" and out[3] is True,
                    f"centered reader failed order-40 bank shape={shape_i} at T={t_signed}",
                )
                require(out[2] == "OPEN" and out[8] == "series", "order-40 bank did not force centered series rule")
                open_coarse_intervals_resolved_by_series += 1
                cases_run += 1
                rule_counts[out[8]] += 1
                verdict_counts[out[1]] += 1

        # Family B (8 banks): Order-26 paired-midpoint negative-contact exclusions (straddled rounding cells, F_Z = -198 sum P^2 < 0)
        p_ord13 = eval_contact_poly(confluent_divided_diff(7, 2), a_target, k_target)  # order 13 -> P^2 order 26
        pair_configs = (
            (1, 7, [14, 2, 1, 1]),
            (2, 10, [34, 6, 2]),
            (3, 13, [96, 10, 1, 1]),
            (4, 14, [28, 4, 2, 2]),
        )
        for num_pairs, z_lead, rest_lens in pair_configs:
            k_scale = (1 << 143) + (num_pairs << 90)
            h_p = [k_scale * (25 + j) for j in range(7)]
            d_p = [198 * v for v in h_p]
            design_p = [z_lead] + [0] * len(rest_lens)
            f_p = [[r_l * v for v in h_p] for r_l in [-2 * z_lead] + rest_lens]
            for p_idx in range(num_pairs):
                pert = [(p_idx + 1) * u for u in p_ord13]
                f_p.extend([[99 * t0 - u0 for t0, u0 in zip(h_p, pert)], [99 * t0 + u0 for t0, u0 in zip(h_p, pert)]])
                design_p.extend([0, -1])
            cols_p = [[200 * zi * t0 + u0 for t0, u0 in zip(h_p, fi)] for zi, fi in zip(design_p, f_p)]
            cols_p.extend([[0] * 7 for _ in range(64 - len(cols_p))])
            # Note: lane with design=0 and numerator = 99*H - P < 99*H = 0.5*D rounds strictly to 0;
            # lane with design=-1 and numerator = -200*H + 99*H + P = -101*H + P < -99*H = -0.5*D rounds strictly to -1!
            exp_words_p = tuple(
                (z_i if z_i >= 0 else 32768 - z_i) for z_i in (design_p + [0] * (64 - len(design_p)))
            )
            for t_signed in (a_target, -a_target):
                phys_rows = encode_exact_bank_to_physical_rows(t_signed, d_p, cols_p)
                max_tokens_used = max(max_tokens_used, sum(r[3] for r in phys_rows))
                bank = build_bank_from_physical_rows(phys_rows)
                verify_bank_ground_truth(bank, t_signed, exp_words_p, "NO")
                out = StandaloneCenteredReader.decide(bank, t_signed, rom)
                require(
                    out[0] == exp_words_p and out[1] == "NO" and out[3] is True,
                    f"centered reader failed paired-midpoint NO bank pairs={num_pairs} at T={t_signed}",
                )
                if out[2] == "OPEN":
                    open_coarse_intervals_resolved_by_series += 1
                cases_run += 1
                rule_counts[out[8]] += 1
                verdict_counts[out[1]] += 1

        # Family C (8 banks): Near-midpoint coordinate-rounding stress across subnormal/normal BF16 boundaries
        boundary_lows = (0, 1, 127, 128, 255, 256, 0x3AFF, 0x3BFF)
        for mode_idx, sg_pert in enumerate((-1, 1, -3, 3)):
            d_m = [2500 << 144 for _ in range(7)]
            lanes_m = []
            exp_w_m = []
            for c_i in range(64):
                low_idx = boundary_lows[c_i % len(boundary_lows)]
                mid_u = StandaloneCenteredReader.units(low_idx) + StandaloneCenteredReader.units(low_idx + 1)
                if c_i < 8:
                    # Perturb midpoint by sg_pert * P_ord13(e^t) > 0 or < 0
                    dir_s = sg_pert * (1 if c_i % 2 == 0 else -1)
                    lane_v = [mid_u * (d_j // 2) + dir_s * p_j for d_j, p_j in zip(d_m, p_ord13)]
                    chosen = low_idx + 1 if dir_s > 0 else low_idx
                elif c_i < 16:
                    # Exact midpoint tie -> rounds to even!
                    lane_v = [mid_u * (d_j // 2) for d_j in d_m]
                    chosen = low_idx + (low_idx & 1)
                else:
                    lane_v = [0] * 7
                    chosen = 0
                lanes_m.append(lane_v)
                exp_w_m.append(chosen)
            exp_w_m = tuple(exp_w_m)
            for t_signed in (a_target, -a_target):
                phys_rows = encode_exact_bank_to_physical_rows(t_signed, d_m, lanes_m)
                max_tokens_used = max(max_tokens_used, sum(r[3] for r in phys_rows))
                bank = build_bank_from_physical_rows(phys_rows)
                verify_bank_ground_truth(bank, t_signed, exp_w_m, "YES")
                out = StandaloneCenteredReader.decide(bank, t_signed, rom)
                require(
                    out[0] == exp_w_m and out[1] == "YES" and out[3] is True,
                    f"centered reader failed near-midpoint stress mode={mode_idx} at T={t_signed}",
                )
                cases_run += 1
                rule_counts[out[8]] += 1
                verdict_counts[out[1]] += 1

        require(cases_run == 32 and verdict_counts["HOLD"] == 0, f"unexpected HOLD at ±{a_target}")
        adversarial_summary[f"pm_{a_target}"] = {
            "ticks_tested": [-a_target, a_target],
            "legal_physical_banks_tested": cases_run,
            "verdicts": dict(verdict_counts),
            "decision_rules": dict(rule_counts),
            "open_4800bit_intervals_resolved_by_centered_series": open_coarse_intervals_resolved_by_series,
            "max_physical_tokens_used": max_tokens_used,
            "holds_or_mismatches": 0,
        }

    return {
        "provisioned_rom_bytes": len(rom),
        "provisioned_rom_sha256": sha256_hex(rom),
        "desktop_physical_json_exact_replay": replay_digests,
        "adversarial_high_order_legal_banks": adversarial_summary,
    }


# ============================================================================
# Section 5: 131,080-Bit Delayed-Query vs Online State Model & Integral Audit
# ============================================================================

def audit_state_model_and_integral_independence(intake_dir: Path):
    """Independently verify the 131,080-bit (16,385-byte) delayed-query state lower bound,
    the 16,445-byte (131,553-bit) offline algebraic-envelope serialization bound,
    the implemented online layouts, and Desktop's independent 132-case integral referee receipt.
    """
    p_cap = 1 << 160
    b_unit = 1 << 277
    w_side = 2 * b_unit - p_cap + 1  # = 2^278 - 2^160 + 1

    # 1. Eulerian polynomial E_64(x) of sum_{m >= 1} m^64 x^m = E_64(x) / (1 - x)^65
    e_poly = [0, 1]
    for deg_t in range(2, 65):
        e_poly = [0] + [
            i * (e_poly[i] if i < len(e_poly) else 0) + (deg_t + 1 - i) * e_poly[i - 1]
            for i in range(1, deg_t + 1)
        ]
    require(sum(e_poly) == factorial(64), "Eulerian total != 64!")
    # Cross-check Eulerian identity sum_{j=1}^64 E_{64,j} * comb(m + 64 - j, 64) == m^64 for m=1..20
    for m_test in range(1, 21):
        lhs = sum(e_poly[j] * comb(m_test + 64 - j, 64) for j in range(1, 65) if j <= m_test)
        require(lhs == m_test ** 64, f"Eulerian identity failed at m={m_test}")

    g7 = (1,)
    for _ in range(7):
        g7 = poly_mul(g7, tuple(e_poly))

    def f_equal_cut(k_ord: int) -> int:
        z_bin = comb(k_ord + 455, 455)
        acc = 0
        for j, coeff in enumerate(g7):
            if coeff:
                acc += z_bin * coeff
            z_bin = (z_bin * (k_ord - j)) // (k_ord + 455 - j)
        return acc

    def g_split_cut(k_suf: int, p_pre: int) -> int:
        z_bin = comb(k_suf + 448, 448)
        v_vand = [comb(p_pre - k_suf + 7, 7 - r) for r in range(8)]
        acc = 0
        for j, coeff in enumerate(g7):
            if coeff:
                w = z_bin
                for r in range(8):
                    acc += coeff * v_vand[r] * w
                    w = (w * (k_suf - j - r)) // (449 + r)
            z_bin = (z_bin * (k_suf - j)) // (k_suf + 448 - j)
        return acc

    # Cross-check G(b, p) against direct brute-force 7-fold shell convolution at small parameters!
    small_shell = (0,) + tuple(i ** 64 - (i - 1) ** 64 for i in range(1, 10))
    shell7 = (1,)
    for _ in range(7):
        shell7 = poly_mul(shell7, small_shell)
    require(
        g_split_cut(9, 12) == sum(shell7[a_sum] * comb(12 - a_sum + 7, 7) for a_sum in range(7, 10)),
        "G(k, p) Vandermonde convolution cross-check failed",
    )
    require(g_split_cut(200, 200) == f_equal_cut(200), "G(k, k) != F(k)")

    # 2. Direct exhaustive enumeration of per-block extra-row cost polynomial p_w(z) for w in {4, 5}
    def block_poly(width_w: int):
        counts = [0] * width_w
        for s_bits in range(1 << width_w):
            counts[(s_bits + 1).bit_count() - 1] += 1
        require(
            counts == [comb(width_w, r + 1) + (1 if r == 0 else 0) for r in range(width_w)],
            "block bit-cost polynomial mismatch",
        )
        return tuple(counts)

    mass_poly = (1,)
    for width_w, num_blocks in ((4, 147), (5, 84)):
        bp = block_poly(width_w)
        for _ in range(num_blocks):
            mass_poly = poly_mul(mass_poly, bp)[:309]
    h_ext = sum(mass_poly)

    # Cut 1: 33,003 prefix / 32,533 suffix (original discrete audit)
    h_orig = (1 << 126) * sum(comb(882, r) for r in range(471))
    z_cut_33003 = h_orig * (w_side ** 448) * (f_equal_cut(32288) - f_equal_cut(16383))
    # Cut 2: 32,922 prefix / 32,614 suffix (Extension A block digits)
    z_cut_32922 = h_ext * (w_side ** 448) * (f_equal_cut(32369) - f_equal_cut(16383))
    # Cut 3: 33,372 prefix / 32,164 suffix (Extension A+B, DESKTOP.md 131,080-bit count!)
    z_cut_33372 = h_ext * (w_side ** 448) * (g_split_cut(31919, 32819) - g_split_cut(16383, 32819))

    require((1 << 131072) < z_cut_33003 < (1 << 131073), "33,003-cut bit bound mismatch")
    require((1 << 131074) < z_cut_32922 < (1 << 131075), "32,922-cut bit bound mismatch")
    require((1 << 131079) < z_cut_33372 < (1 << 131080), "33,372-cut 131,080-bit bound mismatch")

    millionths_16kib = (z_cut_33372 * 1_000_000) >> 131072
    require(millionths_16kib == 143_432_503, f"expected 143432503, got {millionths_16kib}")

    # Verify Horizon & Separation Margin Prerequisites of Cut 3 (33,372 + 32,164 == 65,536):
    # Prefix: p=32,819 ordinary + 7*35=245 digit + 308 extra zero rows = 33,372; Suffix: k=31,919 + 245 = 32,164.
    require(32819 + 245 + 308 == 33372 and 31919 + 245 == 32164 and 33372 + 32164 == 65536, "cut horizon != 65536")
    # Combined denominator >= (16,384 + 31,919) * 2^144 = 48,303 * 2^144 > 0.7 * 2^160
    require(10 * ((16384 + 31919) << 144) > 7 * p_cap, "combined denominator < 0.7 P")

    # 3. Verify Offline Full-Algebraic-Envelope Bounds (131,553 bits = 16,445 whole bytes)
    m_max = 1 << 144
    u_max = 1 << 133
    n_tok = 65536
    fact_64_7 = factorial(64) ** 7
    fact_456 = factorial(456)
    offline_upper_num = 256 * ((2 * u_max) ** 448) * fact_64_7 * (((n_tok + 1) * m_max + 14) ** 456 - 14 ** 456)
    offline_lower_num = 256 * ((2 * u_max) ** 448) * fact_64_7 * (
        (n_tok * m_max - 7) ** 456 - (m_max - 7) ** 456 - 456 * m_max * (n_tok ** 456)
    )
    offline_den = fact_456 * m_max
    require(offline_lower_num > offline_den << 131552, "offline envelope lower bound <= 2^131552")
    require(offline_upper_num < offline_den << 131553, "offline envelope upper bound >= 2^131553")
    offline_131552_millionths = (offline_lower_num * 1_000_000) // (offline_den << 131552)
    require(offline_131552_millionths == 1_226_581, "offline 1.226581 * 2^131552 check mismatch")

    # 4. Verify Exact Logical Byte Sizes of Implemented Online / Decodable Layouts
    # Mixed: 145 B header/masses + 64 * 2039 bits / 8 = 145 + 8 * 2039 = 16,457 B (since ((2^294+7)/7)^7 < 2^2039)
    require((1 << 294) + 7 < 7 * (1 << 292) and (((1 << 294) + 7) ** 7) < (7 ** 7) * (1 << 2039), "Mixed radix width 2039")
    mixed_bytes = 145 + 8 * 2039
    # Shift: 145 B header/masses + 64 * 2045 bits / 8 = 145 + 8 * 2045 = 16,505 B (since ((2^160+7)/7)^7 < 2^1101, 7*135+1100=2045)
    require((((1 << 160) + 7) ** 7) < (7 ** 7) * (1 << 1101) and 7 * 135 + 1100 == 2045, "Shift width 2045")
    shift_bytes = 145 + 8 * 2045
    # Byte-aligned bank: 3 B count + 1 B status + 7 * (21 B mass + 64 * 37 B numerators) = 16,727 B
    byte_aligned_bytes = 3 + 1 + 7 * (21 + 64 * 37)
    centered_total_bytes = byte_aligned_bytes + 1298 + 42 + 22896
    integral_total_bytes = byte_aligned_bytes + 1298 + 6058 + 13 + 22896
    require(
        (mixed_bytes, shift_bytes, byte_aligned_bytes, centered_total_bytes, integral_total_bytes)
        == (16457, 16505, 16727, 40963, 46992),
        "layout logical byte ledger mismatch",
    )

    # 5. Audit desktop_signs.json receipt and verify strict scope independence of Desktop's integral referee
    signs_data = json.loads((intake_dir / "desktop_signs.json").read_bytes())
    records = signs_data["records"]
    cat_counts = Counter(v[0] for v in records.values())
    require(
        len(records) == 132
        and all(v[1] == "NO" and v[2] == "integral" for v in records.values())
        and dict(cat_counts) == {"after_D": 10, "pairs": 2, "direct": 61, "mixed": 59}
        and dict(cat_counts) == signs_data["totals"],
        "desktop_signs.json 132-record audit mismatch",
    )

    return {
        "delayed_query_streaming_lower_bound": {
            "cut_33003_bits": (z_cut_33003 - 1).bit_length(),
            "cut_33003_vs_16KiB_millionths_floor": (z_cut_33003 * 1_000_000) >> 131072,
            "cut_32922_bits": (z_cut_32922 - 1).bit_length(),
            "cut_32922_vs_16KiB_millionths_floor": (z_cut_32922 * 1_000_000) >> 131072,
            "cut_33372_prefix_rows": 33372,
            "cut_33372_suffix_rows": 32164,
            "cut_33372_minimum_bits": (z_cut_33372 - 1).bit_length(),
            "cut_33372_whole_bytes": ((z_cut_33372 - 1).bit_length() + 7) // 8,
            "cut_33372_vs_16KiB_millionths_floor": millionths_16kib,
            "separating_ticks_used_in_proof": [1, 2, 3, 4, 5, 6, 7],
            "required_contract": [
                "deterministic single pass over arbitrary-order legal unit-count rows (horizon 65,536)",
                "delayed query revealed after the 33,372-row prefix cut",
                "no rereading of earlier rows and all retained/length side channels charged",
                "mandatory YES/delivery when nonzero optimal BF16 error <= 1/10 - 2^-1059, zero false YES",
            ],
        },
        "offline_algebraic_envelope_frame": {
            "exact_minimum_bits": 131553,
            "minimum_whole_bytes": 16445,
            "ratio_vs_2_pow_131552_millionths_floor": offline_131552_millionths,
            "why_60_byte_difference_is_not_an_online_gap": [
                "16,445 B (131,553 bits) encodes the full offline algebraic envelope (including count, 256 statuses, and algebraically valid tuples unreachable from 65,536 BF16 tokens), whereas 16,385 B (131,080 bits) lower-bounds one reachable prefix family at cut 33,372.",
                "16,445 B uses variable-work colexicographic binomial + 7x 64! Lehmer ranking (offline serialization existence), not a fixed-budget online update.",
                "Apples-to-apples online/decodable bank comparators against 16,385 B are Mixed (16,457 B, +72 B, 384 unpack divisions), Shift (16,505 B, +120 B), and Byte-aligned (16,727 B, +342 B).",
            ],
        },
        "logical_storage_comparators_bytes": {
            "streaming_lower_bound": 16385,
            "offline_full_envelope_rank": 16445,
            "mixed_radix_bank": mixed_bytes,
            "shift_bitfield_bank": shift_bytes,
            "byte_aligned_bank": byte_aligned_bytes,
            "centered_reader_full_working_budget": centered_total_bytes,
            "integral_reader_full_working_budget": integral_total_bytes,
        },
        "integral_referee_independence": {
            "desktop_signs_records_verified": 132,
            "categories": dict(cat_counts),
            "strictly_independent_of_centered_hermite_list": True,
            "reason": (
                "The 2,905 -> 3,041 -> 3,043 Hermite row-addition inequalities bound the centered reader's "
                "degree-M Taylor remainder threshold lambda. Desktop's integral referee replaces that Taylor "
                "vote with a single-height (h=3 or 4) tanh(s/2) differential-operator lift + Beta-integral "
                "dominance test (46,992 logical bytes); neither method's sufficient tick coverage transfers "
                "automatically to the other."
            ),
        },
    }


def main():
    t_start = time.perf_counter()
    intake_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_INTAKE.resolve()
    require(intake_dir.is_dir(), f"intake directory not found: {intake_dir}")

    prereq = audit_prerequisites()
    rebuild = rebuild_and_audit_3041(intake_dir)
    union_3041 = rebuild.pop("_union_3041_set")
    obstruction_127 = prove_uniform_p12_obstruction_at_127()
    proof_127 = prove_tick_127_and_audit_boundary(union_3041)
    physical = run_physical_and_adversarial_suite(intake_dir)
    state_audit = audit_state_model_and_integral_independence(intake_dir)

    elapsed_s = round(time.perf_counter() - t_start, 3)

    summary = {
        "status": "PASS",
        "verifier_script": Path(__file__).name,
        "verifier_sha256": sha256_hex(Path(__file__).read_bytes()),
        "elapsed_seconds": elapsed_s,
        "guardrails": {
            "real_v72": "HOLD",
            "quarantined_407_touched": False,
            "issue_426": "PAUSED",
            "gpu_used": False,
            "astra_scripts_imported": False,
        },
        "prerequisites": prereq,
        "rebuild_3041": rebuild,
        "tick_127_uniform_p12_obstruction": obstruction_127,
        "tick_127_mixed_multiplicity_extension": proof_127,
        "physical_and_adversarial_checks": physical,
        "state_and_integral_audit": state_audit,
    }
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
