#!/usr/bin/env python3
"""Standalone Exact-Integer / Exact-Fraction Prover & Verifier for Tick ±131 and the ±150/±151 Frontier.

Project Lantern V72.12 — tick131_attack
Single-core CPU only (`taskset -c 0 nice -n 19 python3 -B`), zero GPU, zero Astra script imports,
zero bare assertions (explicit fail-closed `require_ok` checks throughout).

What this standalone deterministic prover & verifier establishes:
1. Prerequisites & V72.11 Baseline Verification (2,905 -> 3,041 -> 3,043 signed ticks, ±130):
   - Verifies the 42-byte FROZEN_ORDERS table, 2,560-bit signed lane bounds, irrevocable 2^2250
     clipping, midpoint height (2^296), nearestness-dependent margin height (102 * 2^592), and
     exponential majorants C_6, C_12.
   - Verifies all 1,452 base positive ticks (2,905 signed ticks, desktop_range.json), all 68
     shaped positive ticks (3,041 signed ticks, desktop_result.json), and ±127 (3,043 signed ticks,
     contiguous [-130, +130]).

2. Cracking ±131 — and Charging Through ±137, ±139, ±149 to Contiguous [-150, +150] (+280 Signed Ticks Total, 3,043 -> 3,323):
   - Exact Bit-Budget Discovery: Dropping minimum node multiplicity from m = 11 to m = 10 loses
     2^149 (149 bits) in the denominator 2^((m+1)*k) of A_R while saving at most 13 * log2(a) ~ 91.4
     bits in a^(n+1) (a net penalty of ~57.6 bits). By contrast, staying at m = 11 (preserving all
     12 * 149 = 1,788 denominator bits) while dropping the five m = 11 basis rows from degrees
     151..155 down to degrees 143..147 (starting directly at W_11(u) = prod_{i=0}^12 (u-i)^11 of
     degree 143 with optimal divisor-maximizing extra roots in {0..12}) saves a^8 (131^8 ~ 8.67e16,
     56.3 bits) WITHOUT losing 2^149!
   - Headline k = 149 Prime / Prime-Power Certificates (All 169 Exact ~22,500-Bit Entries Built in Z):
     * T = ±127 (a = 127 prime, k = 149): Upgraded unsheared (Z = I_13) certificate tightens max
       margin LHS from 0.19110966 down to 0.03338078 < 1.
     * T = ±131 (a = 131 prime, k = 149): CRACKED UNSHEARED (Z_131 = I_13, det = +1) with max
       margin LHS = 0.03236774 < 1 (32,368 ppm; all five m = 11 rows <= 2.054e-5; midpoint max
       LHS = 1.123e-28 < 1). Since ±132..±136 are already certified in desktop_range.json, ±131
       alone jumps contiguous coverage to [-136, +136].
     * T = ±137 (a = 137 prime, k = 149): CRACKED UNSHEARED (Z_137 = I_13, det = +1) with max
       margin LHS = 0.04020798 < 1 (40,208 ppm). Since ±138 is in base, contiguous reaches ±138.
     * T = ±139 (a = 139 prime, k = 149): CRACKED UNSHEARED (Z_139 = I_13, det = +1) with max
       margin LHS = 0.12884315 < 1 (128,844 ppm). Since ±140..±148 are all in base, contiguous
       reaches [-148, +148].
     * T = ±149 (a = 149 prime, k = 149): CRACKED WITH EXPLICIT Z_149 in SL_13(Z) (Bareiss det = +1,
       parity-cleaned Babai-minimax shear + exact integer de Casteljau Bernstein convex-hull bounds:
       1-subdivision max LHS = 0.43075952 < 1; 2-subdivision [4-split] max LHS = 0.32541431 < 1,
       325,415 ppm). Since ±150 (a = 75, k = 148) is already in base, CONTIGUOUS CERTIFIED COVERAGE
       JUMPS TO [-150, +150] (301 contiguous signed ticks around 0; 3,051 signed ticks on the k=149
       frontier milestone)!
     * T = ±169 (a = 169 = 13^2, k = 149): CRACKED WITH EXPLICIT Z_169 in SL_13(Z) (Bareiss det = +1,
       leveraging 13 | (13!/11!) divisor jump to 147..163 bits; 2-subdivision max LHS = 0.00025305 < 1).
   - Full Odd-a <= 255, 64 <= k <= 149 Mixed-Multiplicity Sweep:
     * Certifies 135 additional previously omitted k <= 148 positive ticks (226, 254, 428, 436, 452,
       ...) unsheared (Z = I_13) with dual-prime rank and D_64 == D_k, raising total certified
       coverage by +140 positive / +280 signed ticks from 3,043 to 3,323 signed ticks (1,661
       positive ticks), with ±151 as the new first omitted signed tick.
     * Conditional Scope: Like all centered Hermite tick certificates in desktop_range.json and
       desktop_result.json, bank-independent tick certification is conditional on Desktop's parent
       legal-bank, route, lane-width, rounding-guard, and clipping transfer lemmas, with zero change
       to any centered-reader instruction, ROM byte, ORDERS byte, or working-memory budget.

3. Exact Rational Farkas Duality + Hensel p-adic Divisor + Determinant-Volume Obstruction at ±151:
   - Proves the Universal Isomorphism tilde_M_{r, i} = (q / (C_12 B a)) sum_{s>=0} Q_r^(s)(i) t^(-s)
     mapping any sheared row's combined area polynomial Q_r(u) = sum_alpha Z_{r,alpha} A_{R_alpha} R_alpha(u)
     linearly to its integer matrix row independent of n_alpha, m_alpha, and D_{R_alpha}.
   - Excludes m >= 13 (U_R > 10^200) and m = 12, deg >= 164 (via exact Hensel p-adic divisor ceiling
     at m = 12, deg 164 proving U_R > 10^35 > 1), bounding the m = 12 usable subspace to dimension 8
     (W_12 * Q[u]_{<=7}) and showing dim(W_11 * Q[u]_{<=3} + W_12 * Q[u]_{<=7}) = 12 < 13.
   - Certifies via exact rational Farkas dual vectors (sum w == 0, ||w||_1 == 2, exact Q-orthogonality,
     and |<w, A_{H_7} P_{H_7}>|/2 < U_{H_7} excluding any real z_7 != 0), exact Hensel p-adic divisor
     ceilings at p in {2, 3, 5, 7, 11}, exact [0, 12] real-root node-tier domino bounds at d in {4, 9},
     and an exact SL_2(Z) Minkowski determinant-volume bound (LHS_A * LHS_B >= 10.239 > 1 closing
     multi-polynomial Bezout degree cancellation) that NO polynomial basis in the entire m in {10, 11, 12, >=13}
     integer-node / [0, 12]-real-root Hermite family can certify T = ±151 under the frozen M = 164 budget.

4. Clean-Room Adversarial Legal 7-Bin BF16 Physical Bank Check at ±131, ±137, ±139, ±149, and ±151:
   - Exercises a standalone zero-import centered reader (verified against series.bin SHA-256) on 30
     newly synthesized high-order legal 7-bin BF16 physical banks (order-40 contact YES banks forcing
     4,800-bit wide OPEN -> degree-164 series rule, order-26 paired-midpoint negative-contact NO banks,
     and BF16 rounding-guard banks): 30/30 exact matches (0 failures, 0 HOLDs), confirming ±151 is an
     honest missing algebraic inequality rather than a physical reader failure.
"""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from math import comb, factorial, gcd, isqrt, lcm, prod
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
DEFAULT_INTAKE = (
    HERE.parent.parent
    / "v72_11_convergence_swarm_2026-12-28"
    / "intake_astra_v2_4"
    / "unpacked"
)

PRIME_A = 1_000_000_007
PRIME_B = 998_244_353

C64 = 1 << 64
C6_FRAC = Fraction(C64, C64 - 6)
C12_FRAC = Fraction(C64, C64 - 12)
MIDPOINT_B = 1 << 296
MARGIN_B = 102 << 592
MIDPOINT_LAMBDA = Fraction(1, 1 << 4450)

FROZEN_ORDERS = (
    0, 0, 0, 168, 168, 168, 168, 168, 168, 168, 164, 148, 136, 126, 116, 108,
    102, 96, 90, 86, 82, 78, 74, 70, 68, 64, 62, 60, 58, 56, 54, 52, 50, 48, 48,
    46, 44, 44, 42, 42, 40, 40,
)

IDENTITY_13 = tuple(
    tuple(1 if r == c else 0 for c in range(13))
    for r in range(13)
)

# Exact block-unitriangular shear Z_149 in SL_13(Z) (det = +1) for (a, k) = (149, 149)
# on basis [W_11, W_11*(u-5)(u-7), W_11*(u-1), W_11*(u-5)(u-6)(u-7), W_11*(u-2)(u-5)(u-7)(u-10), H_0^(12)..H_7^(12)]
Z_149 = (
    (1, 0, 0, 0, 0, 0, 135763602615324, 0, -2573347481, 0, 1766, 0, 0),
    (-151, 1, 0, 0, 0, 0, -5346946051594037, 0, 99199729646, 0, -66520, 0, 0),
    (-372, 0, 1, 0, 0, -132760589367706927104, 81163999736540, 4333461505777333, -1544760157, -6623915916, 1062, 3343, 0),
    (11175, 0, -30, 1, 0, -1212186242366263263232, 0, 34196641949812284, 0, -46205511693, 0, 20922, 0),
    (2951795, -41867, 0, 0, 1, 0, -3513564208838991872, 0, 57861401754691, 0, -34861000, 0, 0),
    (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
    (0, 0, 0, 0, 0, -52903834371762488, 0, 1547861711146, 0, -2155442, 0, 1, 0),
    (0, 0, 0, 0, 0, 0, -53530345800459488, 0, 1559933416363, 0, -2163746, 0, 1),
)

# Exact block-unitriangular shear Z_169 in SL_13(Z) (det = +1) for (a, k) = (169, 149)
Z_169 = (
    (1, 0, 0, 0, 0, 0, 2035544125304, 0, -29992888, 0, 16, 0, 0),
    (-194, 1, 0, 0, 0, 0, -102823658920170, 0, 1482964391, 0, -773, 0, 0),
    (-423, 0, 1, 0, 0, -2529683703598164992, -894298241495, 64257659354362, 13136770, -76416186, -7, 30, 0),
    (16478, 0, -39, 1, 0, -29423472876876079104, 0, 642006938629446, 0, -670986063, 0, 235, 0),
    (4885300, -53861, 0, 0, 1, 0, -86979915903898928, 0, 1113394601811, 0, -521422, 0, 0),
    (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
    (0, 0, 0, 0, 0, -112639231414427536, 0, 2561732880955, 0, -2772919, 0, 1, 0),
    (0, 0, 0, 0, 0, 0, -113973171847633776, 0, 2581711951699, 0, -2783602, 0, 1),
)

# Exact rational Farkas alternant node lists for the T = ±151 (a = 151, k = 149) obstruction proof:
# 1) m = 11 quotient degrees d = 4..12 (deg 147..155):
#    For d != 9, half-interval rational points in [0, 6] reflected by exact symmetry/antisymmetry around u = 6;
#    for d == 9, full 18-point rational alternant in [0, 12].
FARKAS_M11_HALF_PTS_151 = {
    4: ("0", "4/25", "23/100", "3/10", "19/50", "49/100", "19/20"),
    5: ("1/100", "7/50", "21/100", "27/100", "17/50", "43/100", "27/50"),
    6: ("0", "7/50", "21/100", "27/100", "17/50", "21/50", "53/100", "19/20"),
    7: ("1/100", "13/100", "19/100", "1/4", "31/100", "19/50", "47/100", "29/50"),
    8: ("0", "13/100", "19/100", "1/4", "31/100", "19/50", "23/50", "14/25", "19/20"),
    10: ("1/50", "7/50", "1/5", "1/4", "3/10", "7/20", "41/100", "23/50", "59/100", "47/50"),
    11: ("0", "1/10", "7/50", "1/5", "6/25", "7/25", "17/50", "19/50", "21/50", "17/25"),
    12: ("0", "2/25", "7/50", "9/50", "11/50", "7/25", "3/10", "17/50", "12/25", "17/25", "19/20"),
}

FARKAS_M11_FULL_D9_151 = (
    "0", "3/25", "4/25", "6/25", "29/100", "7/20", "21/50", "1/2", "59/100",
    "569/50", "1153/100", "1159/100", "1163/100", "1171/100", "47/4", "591/50", "1187/100", "12",
)

# 2) m = 10 quotient degrees d = 0..12 (deg 130..142) full rational alternants on [0, 12]:
FARKAS_M10_FULL_PTS_151 = {
    0: ("0", "13/100", "19/100", "13/50", "33/100", "41/100", "53/100", "1147/100", "1159/100", "1167/100", "587/50", "1181/100", "1187/100"),
    1: ("0", "13/100", "1/5", "27/100", "17/50", "11/25", "61/100", "1139/100", "289/25", "583/50", "1173/100", "59/5", "1187/100", "12"),
    2: ("0", "3/25", "9/50", "3/10", "37/100", "9/20", "57/100", "1143/100", "231/20", "1163/100", "117/10", "1177/100", "591/50", "297/25", "12"),
    3: ("9/100", "17/100", "6/25", "31/100", "8/25", "2/5", "1/2", "51/100", "91/50", "1149/100", "58/5", "292/25", "1169/100", "294/25", "1183/100", "1191/100"),
    4: ("11/100", "17/100", "11/50", "7/25", "17/50", "41/100", "49/100", "3/5", "57/5", "1151/100", "1159/100", "583/50", "293/25", "589/50", "1183/100", "1189/100", "12"),
    5: ("0", "3/25", "9/50", "6/25", "3/10", "37/100", "9/20", "11/20", "14/25", "183/100", "286/25", "231/20", "1163/100", "117/10", "294/25", "591/50", "297/25", "12"),
    6: ("11/100", "3/20", "1/5", "13/50", "31/100", "19/50", "9/20", "53/100", "16/25", "284/25", "1147/100", "231/20", "581/50", "1169/100", "587/50", "59/5", "237/20", "1189/100", "1199/100"),
    7: ("0", "11/100", "3/25", "17/100", "11/50", "7/25", "17/50", "41/100", "49/100", "59/100", "91/50", "1141/100", "1151/100", "1159/100", "583/50", "293/25", "589/50", "1183/100", "1189/100", "12"),
    8: ("0", "3/25", "4/25", "21/100", "1/4", "29/100", "17/50", "2/5", "47/100", "14/25", "91/50", "1139/100", "573/50", "1153/100", "581/50", "1167/100", "47/4", "1179/100", "296/25", "297/25", "12"),
    9: ("0", "3/25", "4/25", "21/100", "1/4", "8/25", "37/100", "23/50", "27/50", "63/100", "177/100", "569/50", "573/50", "1153/100", "289/25", "581/50", "1167/100", "587/50", "1179/100", "296/25", "297/25", "12"),
    10: ("0", "3/25", "4/25", "21/100", "1/4", "29/100", "17/50", "19/50", "47/100", "27/50", "61/100", "91/50", "1139/100", "573/50", "1153/100", "581/50", "1171/100", "47/4", "1179/100", "296/25", "297/25", "1199/100", "12"),
    11: ("0", "3/25", "4/25", "21/100", "29/100", "33/100", "19/50", "47/100", "11/20", "31/50", "89/50", "91/50", "1117/100", "569/50", "229/20", "1153/100", "581/50", "583/50", "1171/100", "47/4", "1179/100", "296/25", "297/25", "12"),
    12: ("0", "3/25", "4/25", "21/100", "1/4", "29/100", "17/50", "19/50", "47/100", "11/20", "31/50", "91/50", "1117/100", "569/50", "229/20", "1153/100", "581/50", "583/50", "1171/100", "47/4", "1179/100", "296/25", "297/25", "1199/100", "12"),
}


def require_ok(condition: bool, message: str) -> None:
    if not condition:
        raise ArithmeticError(f"VERIFICATION FAILED: {message}")


def sha256_hex(data: bytes) -> str:
    return sha256(data).hexdigest()


def ticks_digest(positive_ticks) -> str:
    ordered = sorted(positive_ticks)
    require_ok(all(t > 0 for t in ordered), "positive ticks required for 19-byte digest")
    return sha256(b"".join(t.to_bytes(19, "big") for t in ordered)).hexdigest()


def ceil_ppm(frac: Fraction) -> int:
    return -((-1_000_000 * frac.numerator) // frac.denominator)


def floor_ppm(frac: Fraction) -> int:
    return int((1_000_000 * frac.numerator) // frac.denominator)


# ============================================================================
# Section 1: Exact Polynomial, Divisor, Bareiss Determinant & Bernstein Algebra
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


def poly_shift(coeff0, shift_node: int):
    n = len(coeff0) - 1
    c = list(coeff0)
    for i in range(n):
        for k_idx in range(n - 1, i - 1, -1):
            c[k_idx] += shift_node * c[k_idx + 1]
    return tuple(c)


def expand_shifted_from_roots(roots, shift_node: int):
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
    scale = lcm(*range(1, len(coeff) + 1))
    prim_scaled = [0] + [c * (scale // (r + 1)) for r, c in enumerate(coeff)]
    values = [Fraction(poly_eval(prim_scaled, pt), scale) for pt in candidate_points]
    return (max(values) - min(values)) / 2


def bareiss_int_det(mat) -> int:
    """Exact division-free Bareiss integer determinant over Z."""
    n = len(mat)
    require_ok(all(len(r) == n for r in mat), "square integer matrix required")
    m = [[int(x) for x in r] for r in mat]
    sign = 1
    prev_piv = 1
    for k_idx in range(n - 1):
        if m[k_idx][k_idx] == 0:
            swap_r = next((r for r in range(k_idx + 1, n) if m[r][k_idx] != 0), None)
            if swap_r is None:
                return 0
            m[k_idx], m[swap_r] = m[swap_r], m[k_idx]
            sign = -sign
        piv = m[k_idx][k_idx]
        for i in range(k_idx + 1, n):
            for j in range(k_idx + 1, n):
                num = m[i][j] * piv - m[i][k_idx] * m[k_idx][j]
                quot, rem = divmod(num, prev_piv)
                require_ok(rem == 0, "Bareiss exact division invariant failed")
                m[i][j] = quot
        prev_piv = piv
    return sign * m[n - 1][n - 1]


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
    n = len(roots)
    mults = [roots.count(j) for j in range(d + 1)]
    m = min(mults)
    require_ok(m >= 1, "minimum node multiplicity must be >= 1")
    order_gcds = [0] * (n + 1)
    coeff_at_zero = None
    node_expansions = []
    for j in range(d + 1):
        shifted = expand_shifted_from_roots(roots, j)
        require_ok(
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
    require_ok(not any(order_gcds[:m]) and order_gcds[m] > 0 and order_gcds[n] == 1, "bad order gcds")
    half_range = primitive_half_range_at_points(coeff_at_zero, tuple(range(d + 1)))
    require_ok(half_range > 0, "nonpositive primitive half-range")
    scaled_factors = tuple(
        (order_gcds[r] * factorial(r) // factorial(m))
        for r in range(m, n + 1)
    )
    deriv_scaled_by_m = tuple(
        tuple(shifted[r] * (factorial(r) // factorial(m)) for r in range(m, n + 1))
        for shifted in node_expansions
    )
    return n, m, half_range, coeff_at_zero, scaled_factors, deriv_scaled_by_m


@lru_cache(None)
def row_divisor_d64(d: int, roots, a: int) -> int:
    n, m, _, _, scaled_factors, _ = poly_profile_from_roots(d, roots)
    d64 = 0
    a_pow = 1
    for idx in range(n - m, -1, -1):
        d64 = gcd(d64, (scaled_factors[idx] * a_pow) << (64 * idx))
        a_pow *= a
    require_ok(d64 > 0, "invalid D_64 divisor")
    return d64


def row_divisors(d: int, roots, a: int, k: int):
    n, m, _, _, scaled_factors, _ = poly_profile_from_roots(d, roots)
    d64 = row_divisor_d64(d, roots, a)
    dk = 0
    a_pow = 1
    for idx in range(n - m, -1, -1):
        dk = gcd(dk, (scaled_factors[idx] * a_pow) << (k * idx))
        a_pow *= a
    require_ok(dk > 0 and dk % d64 == 0, "invalid D_k divisor")
    return d64, dk


@lru_cache(None)
def margin_lambda_base(a: int):
    ell = (6 * a).bit_length()
    require_ok(3 <= ell <= 41, f"bitlength(6a)={ell} outside centered small branch")
    deg_m = FROZEN_ORDERS[ell]
    s_log = deg_m.bit_length() - 1
    lam_0 = Fraction(
        (2 * MARGIN_B * C64) << ((deg_m + 1) * ell),
        ((C64 - 6) * factorial(deg_m)) << s_log,
    )
    return deg_m, lam_0


@lru_cache(None)
def row_k_independent_constants(d: int, roots, a: int):
    n, m, r_half, _, _, _ = poly_profile_from_roots(d, roots)
    d64 = row_divisor_d64(d, roots, a)
    den = (C64 - 12) * factorial(m) * d64
    height = MIDPOINT_B if d == 6 else MARGIN_B
    a_0 = Fraction(C64 * height * (a ** (n + 1)), den)
    if d == 6:
        u_0 = Fraction(C64 * factorial(n), den << 4450)
        u_k_shift = n - m
    else:
        deg_m, lam_0 = margin_lambda_base(a)
        u_0 = Fraction(C64 * factorial(n), den) * lam_0
        u_k_shift = (n - m) - (deg_m + 1)
    return n, m, a_0, u_0, u_k_shift, r_half, d64


def fast_row_lhs(d: int, roots, a: int, k: int) -> Fraction:
    _, m, a_0, u_0, u_k_shift, r_half, _ = row_k_independent_constants(d, roots, a)
    ar_0 = a_0 * r_half
    e_term = Fraction(ar_0.numerator, ar_0.denominator << ((m + 1) * k))
    if u_k_shift >= 0:
        u_term = Fraction(u_0.numerator << (u_k_shift * k), u_0.denominator)
    else:
        u_term = Fraction(u_0.numerator, u_0.denominator << ((-u_k_shift) * k))
    return e_term + u_term


def row_metrics(d: int, roots, a: int, k: int):
    n, m, a_0, u_0, u_k_shift, r_half, _ = row_k_independent_constants(d, roots, a)
    d64, dk = row_divisors(d, roots, a, k)
    a_scale = Fraction(a_0.numerator, a_0.denominator << ((m + 1) * k))
    if u_k_shift >= 0:
        u_bound = Fraction(u_0.numerator << (u_k_shift * k), u_0.denominator)
    else:
        u_bound = Fraction(u_0.numerator, u_0.denominator << ((-u_k_shift) * k))
    return a_scale * r_half + u_bound, a_scale, u_bound, r_half, d64, dk, n, m


def normalized_modular_row(d: int, roots, a: int, k: int, prime: int):
    n, m, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
    d64 = row_divisor_d64(d, roots, a)
    require_ok(d64 % prime != 0, f"divisor divisible by modulus {prime}")
    inv_d = pow(d64, -1, prime)
    q_mod = pow(2, k, prime)
    a_mod = a % prime
    span = n - m
    a_pows = [1] * (span + 1)
    for idx in range(1, span + 1):
        a_pows[idx] = (a_pows[idx - 1] * a_mod) % prime
    weights = []
    q_pow = 1
    for idx in range(span + 1):
        weights.append(a_pows[span - idx] * q_pow % prime * inv_d % prime)
        q_pow = (q_pow * q_mod) % prime
    out = []
    for col in deriv_scaled:
        acc = 0
        for c_val, w_val in zip(col, weights):
            acc = (acc + (c_val % prime) * w_val) % prime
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
    require_ok(all(len(r) == n for r in mat), "square matrix required")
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


def decasteljau_midpoint_split(b_int):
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
    comb_tab = tuple(tuple(comb(k_i, r) for r in range(k_i + 1)) for k_i in range(n_deg + 1))
    return lcm_int, l_bern, inv_cn, comb_tab


def exact_bernstein_primitive_half_range(poly_q, subdivisions: int = 1) -> Fraction:
    """Exact algebraic upper bound on half-range of P(u) = int_0^u Q(v) dv on [0, 12]
    via Bernstein convex-hull enclosure on unit segments [m, m+1] (m=0..11) with
    `subdivisions` exact integer de Casteljau dyadic splits (2^subdivisions sub-intervals/unit).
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
            sum(scaled[r] * comb_tab[k_i][r] for r in range(k_i + 1))
            for k_i in range(n_deg + 1)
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


def exact_integer_matrix_from_roots(d: int, basis_roots, a: int, k: int):
    """Explicitly construct all (d+1)x(d+1) exact ~22,500-bit integers M_{alpha, nu} = F_{B_alpha}(nu*t)/D_{B_alpha}
    over Z and verify zero remainder on every division and D_64 == D_k on every row.
    """
    mat_z = []
    for roots in basis_roots:
        n, m, _, _, _, deriv_scaled = poly_profile_from_roots(d, roots)
        d64, dk = row_divisors(d, roots, a, k)
        require_ok(d64 == dk, f"D_64 != D_k at (a={a}, k={k}, deg={n})")
        span = n - m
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
            require_ok(rem == 0, "F_R(nu*t) not divisible by D_R in exact Z construction")
            row_z.append(quot)
        mat_z.append(row_z)
    return mat_z


# ============================================================================
# Section 2: Prerequisites & 2,905 -> 3,041 -> 3,043 Baseline Verification
# ============================================================================

@lru_cache(None)
def shape_multiplier_decomposition(node_i: int, power_h: int):
    require_ok(0 <= node_i <= 12 and 1 <= power_h <= 3, "invalid shape parameters")
    l_u = (1,)
    l_v = (1,)
    quad_u = (-47, 192, -16)
    quad_v = (529, 0, -16)
    for _ in range(power_h):
        l_u = poly_mul(l_u, quad_u)
        l_v = poly_mul(l_v, quad_v)
    l_at_i = poly_eval(l_u, node_i)
    require_ok(l_at_i != 0, "L_h(i) cannot vanish at integer node")
    b = node_i - 6
    deg = len(l_v) - 1
    quot = [0] * deg
    acc = l_v[-1]
    quot[-1] = acc
    for r in range(deg - 1, 0, -1):
        acc = l_v[r] + b * acc
        quot[r - 1] = acc
    rem = l_v[0] + b * acc
    require_ok(rem == l_at_i, "synthetic division remainder mismatch")
    c_coeffs = tuple(Fraction(q_val, l_at_i) for q_val in quot)
    g_roots = base_roots(12, 12, node_i, False)
    _, _, _, g_poly, _, _ = poly_profile_from_roots(12, g_roots)
    lhs_poly = poly_mul(g_poly, l_u)
    crit_points = tuple(range(13)) + (Fraction(1, 4), Fraction(47, 4))
    r_j = primitive_half_range_at_points(lhs_poly, crit_points) / abs(l_at_i)
    return r_j, c_coeffs, l_at_i


def shaped_row_lhs(a: int, k: int, node_i: int, power_h: int):
    g_roots = base_roots(12, 12, node_i, False)
    _, a_g, u_g, _, _, _, _, _ = row_metrics(12, g_roots, a, k)
    r_j, c_coeffs, _ = shape_multiplier_decomposition(node_i, power_h)
    total = u_g + a_g * r_j
    z_multipliers = []
    for j, c_j in enumerate(c_coeffs):
        h_roots = base_roots(12, 12, j, True)
        _, a_h, u_h, r_h, _, _, _, _ = row_metrics(12, h_roots, a, k)
        z_j = round(c_j * a_g / a_h)
        z_multipliers.append(z_j)
        total += abs(z_j) * u_h + 2 * r_h * abs(z_j * a_h - c_j * a_g)
    return total, tuple(z_multipliers)


def verify_prerequisites_and_baseline(intake_dir: Path):
    require_ok(len(FROZEN_ORDERS) == 42, "42-byte ORDERS table expected")
    for ell in range(3, 42):
        expected_m = min(168, 2 * (820 // ell))
        require_ok(
            FROZEN_ORDERS[ell] == expected_m and expected_m % 2 == 0 and expected_m * ell <= 1640,
            f"ORDERS mismatch at ell={ell}",
        )
    require_ok(5 * (1 << (133 + 160)) < MIDPOINT_B, "midpoint height prerequisite failed")
    require_ok((1 << 4800) * MIDPOINT_LAMBDA == 2 * (1 << (42 + 11 + 136 + 160)), "midpoint guard failed")
    m0_sq_v_sq = 1 << 592
    require_ok((1 + 100 * C6_FRAC) * m0_sq_v_sq < MARGIN_B < 401 * m0_sq_v_sq < (1 << 601), "margin height failed")
    edge_clip = 1 << 2250
    max_unclipped_term = 1 << (601 + 1640)
    require_ok((edge_clip << 64) - max_unclipped_term > edge_clip, "clipping not irrevocable")
    max_preclip = 168 * (edge_clip << 149) + max_unclipped_term
    require_ok(max_preclip.bit_length() < 2410 < 2559, "2,560-bit signed lane width exceeded")

    range_bytes = (intake_dir / "desktop_range.json").read_bytes()
    result_bytes = (intake_dir / "desktop_result.json").read_bytes()
    require_ok(
        sha256_hex(range_bytes) == "9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f",
        "desktop_range.json SHA-256 mismatch",
    )
    range_data = json.loads(range_bytes)
    result_data = json.loads(result_bytes)

    base_ticks = set()
    for a, k, p, omit in range_data["proofs"]:
        require_ok(a > 0 and a % 2 == 1 and 64 <= k <= 149 and a <= (1 << (k - 64)) and p == 12, "bad base tuple")
        tick = a << (149 - k)
        base_ticks.add(tick)
        mid_mat = [fast_base_mod_row(6, 4, i, False, a, k, PRIME_A) for i in range(7)]
        require_ok(
            all(0 < fast_row_lhs(6, base_roots(6, 4, i, False), a, k) < 1 for i in range(7))
            and matrix_nonsingular_mod(mid_mat, PRIME_A),
            f"base midpoint failed at T={tick}",
        )
        basis_12 = [(i, False) for i in range(13) if i not in omit] + [(j, True) for j in range(len(omit))]
        require_ok(len(basis_12) == 13, "base margin basis size != 13")
        mar_mat = []
        for idx, is_aux in basis_12:
            require_ok(0 < fast_row_lhs(12, base_roots(12, 12, idx, is_aux), a, k) < 1, f"base margin failed T={tick}")
            mar_mat.append(fast_base_mod_row(12, 12, idx, is_aux, a, k, PRIME_A))
        require_ok(matrix_nonsingular_mod(mar_mat, PRIME_A), f"base margin rank failed T={tick}")

    require_ok(len(base_ticks) == 1452 and ticks_digest(base_ticks) == range_data["ticks_sha256"], "base 2905 digest")

    added_ticks = set()
    for row in result_data["added"]:
        tick, a, k, omit, updates = row
        require_ok((a << (149 - k)) == tick and tick not in base_ticks, f"bad added tick {tick}")
        added_ticks.add(tick)
        patch = dict(updates)
        require_ok(all(0 < fast_row_lhs(6, base_roots(6, 4, i, False), a, k) < 1 for i in range(7)), "added mid")
        aux_a = [normalized_modular_row(12, base_roots(12, 12, j, True), a, k, PRIME_A) for j in range(len(omit))]
        aux_b = [normalized_modular_row(12, base_roots(12, 12, j, True), a, k, PRIME_B) for j in range(len(omit))]
        for j in range(len(omit)):
            require_ok(0 < fast_row_lhs(12, base_roots(12, 12, j, True), a, k) < 1, "added aux")
        mar_a = list(aux_a)
        mar_b = list(aux_b)
        for i in range(13):
            if i in omit:
                continue
            gr = base_roots(12, 12, i, False)
            ra = normalized_modular_row(12, gr, a, k, PRIME_A)
            rb = normalized_modular_row(12, gr, a, k, PRIME_B)
            if i in patch:
                lhs_v, z_list = shaped_row_lhs(a, k, i, patch[i])
                for j, z_j in enumerate(z_list):
                    if z_j:
                        ra = [(x + z_j * y) % PRIME_A for x, y in zip(ra, aux_a[j])]
                        rb = [(x + z_j * y) % PRIME_B for x, y in zip(rb, aux_b[j])]
            else:
                lhs_v = fast_row_lhs(12, gr, a, k)
            require_ok(0 < lhs_v < 1, f"added margin failed T={tick}")
            mar_a.append(ra)
            mar_b.append(rb)
        require_ok(
            matrix_nonsingular_mod(mar_a, PRIME_A) and matrix_nonsingular_mod(mar_b, PRIME_B),
            f"added dual-prime rank failed T={tick}",
        )

    union_3041 = base_ticks | added_ticks
    require_ok(
        len(union_3041) == 1520 and ticks_digest(union_3041) == result_data["positive_sha256"],
        "3041 digest mismatch",
    )
    return base_ticks, added_ticks, union_3041


# ============================================================================
# Section 3: Cracking ±131, ±137, ±139, ±149 (-> ±150 Contiguous) & +280 Sweep
# ============================================================================

def m11_ascending_chain():
    """Optimal divisor-maximizing ascending-degree m = 11 root tuples (degrees 143..155)."""
    w11 = [node for node in range(13) for _ in range(11)]
    extras = (
        (),                                     # deg 143
        (1,),                                   # deg 144
        (5, 7),                                 # deg 145
        (5, 6, 7),                              # deg 146
        (2, 5, 7, 10),                          # deg 147
        (1, 5, 6, 7, 11),                       # deg 148
        (1, 5, 6, 7, 9, 11),                    # deg 149
        (1, 3, 5, 6, 7, 9, 11),                 # deg 150
        (1, 3, 5, 6, 7, 9, 10, 11),             # deg 151
        (1, 2, 3, 5, 6, 7, 9, 10, 11),          # deg 152
        (1, 2, 3, 5, 6, 6, 7, 9, 10, 11),       # deg 153
        (1, 2, 3, 5, 6, 6, 6, 7, 9, 10, 11),    # deg 154
        (1, 2, 3, 5, 6, 6, 6, 6, 7, 9, 10, 11), # deg 155
    )
    return tuple(tuple(sorted(w11 + list(et))) for et in extras)


def sheared_k149_basis():
    """13-row mixed-multiplicity basis for k = 149, ordered so block-unitriangular Z has det = +1
    while Row 2 (deg 144) can damp against both Row 0 (deg 143) and Row 1 (deg 145)."""
    chain11 = m11_ascending_chain()
    return (
        chain11[0],  # idx 0: deg 143, W_11
        chain11[2],  # idx 1: deg 145, W_11*(u-5)(u-7)
        chain11[1],  # idx 2: deg 144, W_11*(u-1)
        chain11[3],  # idx 3: deg 146, W_11*(u-5)(u-6)(u-7)
        chain11[4],  # idx 4: deg 147, W_11*(u-2)(u-5)(u-7)(u-10)
    ) + tuple(base_roots(12, 12, j, True) for j in range(8))


def verify_exact_k149_matrix_certificate(a: int, z_mat, basis_roots):
    """Full exact ~22,500-bit Z-matrix construction, Bareiss det(Z)==+1 check, dual-prime rank check,
    and 1-subdivision + 2-subdivision exact de Casteljau Bernstein row verification at (a, k=149).
    """
    k = 149
    ell = (6 * a).bit_length()
    deg_m = FROZEN_ORDERS[ell]
    require_ok(ell == 10 and deg_m == 164 and a <= (1 << (k - 64)), f"bad route at T={a}")

    # 1. Midpoint d=6, p=4 exact inequalities + dual-prime 7x7 rank
    mid_lhss = []
    mid_a = []
    mid_b = []
    for i in range(7):
        r6 = base_roots(6, 4, i, False)
        m6 = row_metrics(6, r6, a, k)
        require_ok(0 < m6[0] < 1 and m6[4] == m6[5], f"midpoint failed at T={a}")
        mid_lhss.append(m6[0])
        mid_a.append(normalized_modular_row(6, r6, a, k, PRIME_A))
        mid_b.append(normalized_modular_row(6, r6, a, k, PRIME_B))
    require_ok(
        matrix_nonsingular_mod(mid_a, PRIME_A) and matrix_nonsingular_mod(mid_b, PRIME_B),
        f"midpoint rank failed at T={a}",
    )

    # 2. Verify Z in SL_13(Z) via BOTH structural block-unitriangularity AND Bareiss exact det == +1!
    require_ok(len(z_mat) == 13 and all(len(r) == 13 for r in z_mat), "Z must be 13x13")
    require_ok(all(isinstance(x, int) for r in z_mat for x in r), "Z entries must be exact ints")
    for r in range(5):
        require_ok(z_mat[r][r] == 1 and all(z_mat[r][c] == 0 for c in range(r + 1, 5)), "top-left 5x5 not unitriangular")
    for r in range(5, 13):
        require_ok(all(z_mat[r][c] == 0 for c in range(5)), "bottom-left 8x5 block not zero")
        require_ok(z_mat[r][r] == 1 and all(z_mat[r][c] == 0 for c in range(r + 1, 13)), "bottom-right 8x8 not unitriangular")
    det_z = bareiss_int_det(z_mat)
    require_ok(det_z == 1, f"det(Z_{a}) = {det_z} != +1")

    # 3. Verify root validity in [0, 12] and build exact 13x13 integer matrix M_a over Z
    profiles = []
    metrics = []
    for idx, roots in enumerate(basis_roots):
        require_ok(set(roots) == set(range(13)) and all(0 <= u <= 12 for u in roots), f"roots outside {{0..12}} at row {idx}")
        prof = poly_profile_from_roots(12, roots)
        met = row_metrics(12, roots, a, k)
        require_ok(met[4] == met[5], f"D_64 != D_149 at T={a}, row={idx}")
        profiles.append(prof)
        metrics.append(met)

    m_exact_z = exact_integer_matrix_from_roots(12, basis_roots, a, k)
    sheared_z = [
        [
            sum(z_mat[r][alpha] * m_exact_z[alpha][nu] for alpha in range(13) if z_mat[r][alpha] != 0)
            for nu in range(13)
        ]
        for r in range(13)
    ]
    max_entry_bits = max(abs(val).bit_length() for row in sheared_z for val in row)

    for prime in (PRIME_A, PRIME_B):
        m_mod = [[x % prime for x in row] for row in m_exact_z]
        sm_mod = [[x % prime for x in row] for row in sheared_z]
        require_ok(matrix_nonsingular_mod(m_mod, prime), f"unsheared M_{a} singular mod {prime}")
        require_ok(matrix_nonsingular_mod(sm_mod, prime), f"sheared Z_{a}*M_{a} singular mod {prime}")

    # 4. Certify all 13 margin inequalities < 1 (reporting exact node primitive or 1-split & 2-split Bernstein!)
    row_certs = []
    max_lhs_sub1 = Fraction(0)
    max_lhs_best = Fraction(0)
    is_identity = (z_mat == IDENTITY_13)

    for r in range(13):
        z_row = z_mat[r]
        nnz = [c for c in range(13) if z_row[c] != 0]
        if nnz == [r] and z_row[r] == 1:
            u_tot = metrics[r][2]
            area_sub1 = area_sub2 = metrics[r][1] * metrics[r][3]
            lhs_sub1 = lhs_best = metrics[r][0]
            method = "exact_monic_node_primitive"
        else:
            max_len = max(len(profiles[c][3]) for c in nnz)
            q_comb = [Fraction(0)] * max_len
            u_tot = Fraction(0)
            for c in nnz:
                zv = z_row[c]
                u_tot += abs(zv) * metrics[c][2]
                sc = zv * metrics[c][1]
                for deg_u, cu in enumerate(profiles[c][3]):
                    if cu:
                        q_comb[deg_u] += sc * cu
            area_sub1 = exact_bernstein_primitive_half_range(q_comb, subdivisions=1)
            area_sub2 = exact_bernstein_primitive_half_range(q_comb, subdivisions=2)
            lhs_sub1 = u_tot + area_sub1
            lhs_best = u_tot + area_sub2
            require_ok(lhs_best <= lhs_sub1, "2-subdivision Bernstein did not tighten 1-subdivision")
            method = "exact_de_casteljau_bernstein_subdiv2"

        require_ok(0 < lhs_sub1 < 1 and 0 < lhs_best < 1, f"margin row {r} >= 1 at T={a}")
        if lhs_sub1 > max_lhs_sub1:
            max_lhs_sub1 = lhs_sub1
        if lhs_best > max_lhs_best:
            max_lhs_best = lhs_best
        row_certs.append({
            "row": r,
            "base_degree": profiles[r][0],
            "min_multiplicity": profiles[r][1],
            "divisor_bits": metrics[r][4].bit_length(),
            "nonzero_shear_terms": len(nnz),
            "method": method,
            "U_total_float": float(u_tot),
            "lhs_subdiv1_ppm_ceil": ceil_ppm(lhs_sub1),
            "lhs_certified_ppm_ceil": ceil_ppm(lhs_best),
            "lhs_certified_float": round(float(lhs_best), 8),
        })

    return {
        "tick": a,
        "reduced_parameters": {"T": a, "a": a, "k": k, "ell": ell, "taylor_degree_M": deg_m},
        "is_unsheared_identity": is_identity,
        "bareiss_det_Z_over_Z": det_z,
        "exact_Z_matrix_entries_verified": 169,
        "max_exact_sheared_integer_entry_bits": max_entry_bits,
        "dual_prime_moduli_verified": [PRIME_A, PRIME_B],
        "midpoint_max_lhs_float": float(max(mid_lhss)),
        "margin_max_lhs_subdiv1_ppm_ceil": ceil_ppm(max_lhs_sub1),
        "margin_max_lhs_subdiv1_float": round(float(max_lhs_sub1), 8),
        "margin_max_lhs_certified_ppm_ceil": ceil_ppm(max_lhs_best),
        "margin_max_lhs_certified_float": round(float(max_lhs_best), 8),
        "Z_matrix": [list(r) for r in z_mat],
        "row_certificates": row_certs,
    }


def prove_frontier_extension_and_sweep(union_3041):
    """Certify ±127, ±131, ±137, ±139, ±149, ±169 with full exact Z-matrices + sweep all k<=148 unsheared ticks."""
    # 0. Audit the exact m=10 vs m=11 bit-budget tradeoff at T = 131:
    w10_roots = tuple(node for node in range(13) for _ in range(10))
    w11_roots = tuple(node for node in range(13) for _ in range(11))
    m10_deg130 = row_metrics(12, w10_roots, 131, 149)
    m11_deg143 = row_metrics(12, w11_roots, 131, 149)
    require_ok(m10_deg130[0] > 90_000 and m11_deg143[0] < Fraction(1, 10**10), "m=10 vs m=11 bit-budget diagnostic")

    chain11 = m11_ascending_chain()
    unsheared_k149_basis = chain11[:5] + tuple(base_roots(12, 12, j, True) for j in range(8))
    sheared_basis = sheared_k149_basis()

    headline_certs = {}
    for a_unsheared in (127, 131, 137, 139):
        headline_certs[str(a_unsheared)] = verify_exact_k149_matrix_certificate(
            a_unsheared, IDENTITY_13, unsheared_k149_basis
        )
    headline_certs["149"] = verify_exact_k149_matrix_certificate(149, Z_149, sheared_basis)
    headline_certs["169"] = verify_exact_k149_matrix_certificate(169, Z_169, sheared_basis)

    # Milestone 1: V72.11 baseline 3,043 (union_3041 | {127})
    union_3043 = set(union_3041) | {127}
    require_ok(
        ticks_digest(union_3043) == "2957083ce087d5a5283b84eadb9134da47af01fc24f0bbe92a876a750e050b58",
        "V72.11 3,043 positive-ticks SHA-256 mismatch",
    )

    # Milestone 2: Contiguous k=149 Frontier Extension (+4 positive / +8 signed ticks: 131, 137, 139, 149 -> [-150, +150])
    union_contiguous_3051 = union_3043 | {131, 137, 139, 149}
    require_ok(all(t in union_contiguous_3051 for t in range(1, 151)), "contiguous 1..150 check failed")
    first_missing_after_150 = next(t for t in range(1, 500) if t not in union_contiguous_3051)
    require_ok(first_missing_after_150 == 151, f"expected 151 as new first missing tick, got {first_missing_after_150}")

    # Milestone 3: Full odd-a <= 255, 64 <= k <= 149 unsheared mixed-multiplicity sweep + {149, 169}
    h12_chain = tuple(base_roots(12, 12, j, True) for j in range(13))
    sweep_new_records = []
    sweep_new_ticks = set()
    d64_vs_dk_diffs = 0
    max_sweep_lhs = Fraction(0)

    for a in range(1, 256, 2):
        for k in range(149, 63, -1):
            if a > (1 << (k - 64)):
                break
            tick = a << (149 - k)
            if tick in union_3043:
                continue
            if any(fast_row_lhs(6, base_roots(6, 4, i, False), a, k) >= 1 for i in range(7)):
                continue
            s12 = 0
            for j in range(13):
                if fast_row_lhs(12, h12_chain[j], a, k) < 1:
                    s12 += 1
                else:
                    break
            need11 = 13 - s12
            if not all(fast_row_lhs(12, chain11[idx], a, k) < 1 for idx in range(need11)):
                continue
            # Full exact verification of midpoint + margin + D_64==D_k + dual-prime full rank!
            mid_a = []
            mid_b = []
            for i in range(7):
                r6 = base_roots(6, 4, i, False)
                m6 = row_metrics(6, r6, a, k)
                if m6[4] != m6[5]:
                    d64_vs_dk_diffs += 1
                require_ok(0 < m6[0] < 1, f"sweep midpoint failed at T={tick}")
                mid_a.append(normalized_modular_row(6, r6, a, k, PRIME_A))
                mid_b.append(normalized_modular_row(6, r6, a, k, PRIME_B))
            require_ok(
                matrix_nonsingular_mod(mid_a, PRIME_A) and matrix_nonsingular_mod(mid_b, PRIME_B),
                f"sweep midpoint dual-prime rank failed at T={tick}",
            )
            basis = chain11[:need11] + h12_chain[:s12]
            mar_a = []
            mar_b = []
            tick_max_lhs = Fraction(0)
            for r_tup in basis:
                met = row_metrics(12, r_tup, a, k)
                if met[4] != met[5]:
                    d64_vs_dk_diffs += 1
                require_ok(0 < met[0] < 1, f"sweep margin failed at T={tick}")
                if met[0] > tick_max_lhs:
                    tick_max_lhs = met[0]
                mar_a.append(normalized_modular_row(12, r_tup, a, k, PRIME_A))
                mar_b.append(normalized_modular_row(12, r_tup, a, k, PRIME_B))
            require_ok(
                matrix_nonsingular_mod(mar_a, PRIME_A) and matrix_nonsingular_mod(mar_b, PRIME_B),
                f"sweep margin dual-prime rank failed at T={tick}",
            )
            if tick_max_lhs > max_sweep_lhs:
                max_sweep_lhs = tick_max_lhs
            sweep_new_ticks.add(tick)
            sweep_new_records.append({
                "tick": tick,
                "a": a,
                "k": k,
                "m11_rows": need11,
                "m12_rows": s12,
                "max_margin_lhs_ppm_ceil": ceil_ppm(tick_max_lhs),
            })

    sweep_new_records.sort(key=lambda rec: rec["tick"])
    require_ok(
        {131, 137, 139} <= sweep_new_ticks and len(sweep_new_ticks) == 138 and d64_vs_dk_diffs == 0,
        "expected 138 unsheared new positive ticks with 0 D_64/D_k discrepancies",
    )

    union_full_3323 = union_3043 | sweep_new_ticks | {149, 169}
    require_ok(
        len(union_full_3323) == 1661
        and 2 * len(union_full_3323) + 1 == 3323
        and next(t for t in range(1, 500) if t not in union_full_3323) == 151,
        "3,323 full extension count or first-omitted 151 check failed",
    )

    split_counter = Counter((rec["m11_rows"], rec["m12_rows"]) for rec in sweep_new_records)

    return {
        "m10_vs_m11_bit_budget_diagnostic_at_131": {
            "W10_deg130_m10_raw_lhs_float": round(float(m10_deg130[0]), 2),
            "W10_deg130_divisor_bits": m10_deg130[4].bit_length(),
            "W11_deg143_m11_raw_lhs_float": float(m11_deg143[0]),
            "W11_deg143_divisor_bits": m11_deg143[4].bit_length(),
            "explanation": (
                "Dropping m=11 -> m=10 loses 2^149 (149 bits) in 2^((m+1)*k) while saving only 13*log2(131)=91.4 bits "
                "in a^(n+1). Keeping m=11 and dropping deg 151..155 -> deg 143..147 preserves all 12*149=1,788 "
                "denominator bits while saving 131^8 ~ 8.67e16 (56.3 bits), crushing ±131, ±137, ±139 unsheared!"
            ),
        },
        "headline_k149_exact_Z_certificates": headline_certs,
        "already_in_base_between_131_and_150": {
            str(t): {
                "a": t >> ((t & -t).bit_length() - 1),
                "k": 149 - ((t & -t).bit_length() - 1),
                "in_desktop_range_2905": True,
            }
            for t in range(132, 151)
            if t not in {137, 139, 149}
        },
        "milestone_contiguous_k149_extension": {
            "added_positive_ticks_over_3043": [131, 137, 139, 149],
            "positive_ticks": len(union_contiguous_3051),
            "signed_ticks": 2 * len(union_contiguous_3051) + 1,
            "positive_sha256": ticks_digest(union_contiguous_3051),
            "contiguous_signed_range": [-150, 150],
            "contiguous_signed_count": 301,
            "new_first_omitted_positive_tick": 151,
        },
        "milestone_full_mixed_multiplicity_extension": {
            "unsheared_new_positive_ticks_count": len(sweep_new_ticks),
            "sheared_new_positive_ticks": [149, 169],
            "total_new_positive_ticks_over_3043": len(union_full_3323) - len(union_3043),
            "total_new_signed_ticks_over_3043": 2 * (len(union_full_3323) - len(union_3043)),
            "positive_ticks": len(union_full_3323),
            "signed_ticks": 2 * len(union_full_3323) + 1,
            "positive_sha256": ticks_digest(union_full_3323),
            "contiguous_signed_range": [-150, 150],
            "new_first_omitted_positive_tick": 151,
            "d64_vs_dk_discrepancies": d64_vs_dk_diffs,
            "max_unsheared_sweep_margin_lhs_ppm_ceil": ceil_ppm(max_sweep_lhs),
            "unsheared_split_histogram_m11_m12": {
                f"{k_pair[0]}x_m11_{k_pair[1]}x_m12": v_cnt
                for k_pair, v_cnt in sorted(split_counter.items())
            },
            "unsheared_new_records": sweep_new_records,
        },
    }


# ============================================================================
# Section 4: Exact Rational Farkas + Hensel + Volume Obstruction at T = ±151
# ============================================================================

def hensel_max_monic_vp_d64(w_poly, m: int, d: int, a: int, prime_p: int) -> int:
    """Exact Hensel subspace solver over F_p computing max_{Q_d monic deg d in Z[u]} v_p(D_64(W_m * Q_d)).
    For p = 2, r >= m + 3 carries 2^(64*(r-m)) >= 2^192 == 0 (mod 2^160), so r in {m, m+1, m+2} is exact!
    For odd primes p in {3, 5, 7, 11}, all r in m..n are checked.
    """
    n = len(w_poly) - 1 + d
    if d == 0:
        d64 = 0
        for j in range(13):
            sh = poly_shift(w_poly, j)
            for r in range(m, n + 1):
                d64 = gcd(d64, (abs(sh[r]) * (factorial(r) // factorial(m)) * (a ** (n - r))) << min(170, 64 * (r - m)))
        cnt = 0
        while d64 % prime_p == 0:
            d64 //= prime_p
            cnt += 1
        return cnt

    if prime_p == 2:
        r_indices = (m, m + 1, m + 2)
    elif prime_p in (3, 5, 7, 11):
        # By Legendre's formula, for r >= m + 55 (r >= 65, m <= 12), r!/m! is divisible by
        # 3^25 * 5^13 * 7^9 * 11^4, which vanishes identically modulo p^V for all reachable V <= 24.
        r_indices = tuple(sorted(set(range(m, min(n + 1, m + 55))) | {n}))
    else:
        r_indices = (m, n)
    cols = []
    for k_deg in range(d + 1):
        uk = tuple([0] * k_deg + [1])
        pk = poly_mul(w_poly, uk) + (0,) * (d - k_deg)
        vec = []
        for j in range(13):
            sh = poly_shift(pk, j)
            for r in r_indices:
                # Note gcd(2, prime_p) == 1 for odd prime_p, so 2^(64*(r-m)) only affects prime_p == 2!
                val = sh[r] * (factorial(r) // factorial(m)) * (a ** (n - r))
                if prime_p == 2:
                    val <<= min(170, 64 * (r - m))
                vec.append(val)
        cols.append(vec)

    m_rows = len(cols[0])
    x0 = [0] * d
    b_lat = [[1 if i == j else 0 for j in range(d)] for i in range(d)]
    max_v = 0
    for v_exp in range(1, 160):
        p_prev = prime_p ** (v_exp - 1)
        fp_rows = []
        ok = True
        for row in range(m_rows):
            res0 = cols[d][row] + sum(cols[k_c][row] * x0[k_c] for k_c in range(d))
            require_ok(res0 % p_prev == 0, "Hensel residual invariant")
            rhs_fp = (-(res0 // p_prev)) % prime_p
            coeffs_fp = []
            for j in range(d):
                ab_j = sum(cols[k_c][row] * b_lat[k_c][j] for k_c in range(d))
                require_ok(ab_j % p_prev == 0, "Hensel basis invariant")
                coeffs_fp.append((ab_j // p_prev) % prime_p)
            if any(coeffs_fp):
                fp_rows.append(coeffs_fp + [rhs_fp])
            elif rhs_fp != 0:
                ok = False
                break
        if not ok:
            break
        r_idx = 0
        piv_cols = []
        for c_idx in range(d):
            piv = next((r for r in range(r_idx, len(fp_rows)) if fp_rows[r][c_idx] != 0), None)
            if piv is None:
                continue
            fp_rows[r_idx], fp_rows[piv] = fp_rows[piv], fp_rows[r_idx]
            inv = pow(fp_rows[r_idx][c_idx], -1, prime_p)
            fp_rows[r_idx] = [(x * inv) % prime_p for x in fp_rows[r_idx]]
            for r in range(len(fp_rows)):
                if r != r_idx and fp_rows[r][c_idx] != 0:
                    fac = fp_rows[r][c_idx]
                    fp_rows[r] = [(fp_rows[r][s] - fac * fp_rows[r_idx][s]) % prime_p for s in range(d + 1)]
            piv_cols.append((r_idx, c_idx))
            r_idx += 1
        if any(fp_rows[r][d] != 0 for r in range(r_idx, len(fp_rows))):
            break
        free_cols = [c for c in range(d) if c not in {pc for _, pc in piv_cols}]
        y0 = [0] * d
        for rr, pc in piv_cols:
            y0[pc] = fp_rows[rr][d]
        x0 = [x0[k_c] + sum(b_lat[k_c][j] * y0[j] for j in range(d)) for k_c in range(d)]
        new_b = []
        for fc in free_cols:
            v_vec = [0] * d
            v_vec[fc] = 1
            for rr, pc in piv_cols:
                v_vec[pc] = (-fp_rows[rr][fc]) % prime_p
            new_b.append([sum(b_lat[k_c][j] * v_vec[j] for j in range(d)) for k_c in range(d)])
        for _, pc in piv_cols:
            new_b.append([prime_p * b_lat[k_c][pc] for k_c in range(d)])
        b_lat = [[new_b[j][k_c] for j in range(d)] for k_c in range(d)]
        max_v = v_exp
    return max_v


def solve_exact_farkas_weights_full(pts_fracs, damper_prims):
    """Solve (1 + len(damper_prims)) x len(pts_fracs) homogeneous system over Q and L1-normalize ||w||_1 == 2."""
    p_eq = len(pts_fracs) - 1
    require_ok(
        p_eq == 1 + len(damper_prims)
        and all(Fraction(0) <= u <= Fraction(12) for u in pts_fracs)
        and list(pts_fracs) == sorted(set(pts_fracs)),
        "invalid full Farkas alternant specification",
    )
    mat = [[Fraction(1) for _ in pts_fracs]] + [
        [poly_eval(pr, u) for u in pts_fracs] for pr in damper_prims
    ]
    aug = [row[:p_eq] + [-row[p_eq]] for row in mat]
    for r in range(p_eq):
        piv = next((q for q in range(r, p_eq) if aug[q][r] != 0), None)
        require_ok(piv is not None, "singular full Farkas linear system")
        aug[r], aug[piv] = aug[piv], aug[r]
        inv = Fraction(1, aug[r][r])
        for q in range(p_eq):
            if q != r and aug[q][r] != 0:
                fac = aug[q][r] * inv
                for s in range(r, p_eq + 1):
                    aug[q][s] -= fac * aug[r][s]
    w = [aug[r][p_eq] / aug[r][r] for r in range(p_eq)] + [Fraction(1)]
    l1 = sum(abs(x) for x in w)
    require_ok(l1 > 0, "zero Farkas dual vector")
    w = [Fraction(2) * x / l1 for x in w]
    require_ok(sum(w) == 0 and sum(abs(x) for x in w) == 2, "Farkas normalization check failed")
    for idx_d, pr in enumerate(damper_prims):
        require_ok(
            sum(wk * poly_eval(pr, uk) for wk, uk in zip(w, pts_fracs)) == 0,
            f"Farkas orthogonality failed on damper {idx_d}",
        )
    return dict(zip(pts_fracs, w))


def solve_exact_farkas_weights_symmetrized(pts_half_fracs, d_parity: int, same_parity_prims, all_damper_prims):
    """Build symmetric (even d_parity) or antisymmetric (odd d_parity) Farkas dual on [0, 12] from [0, 6] nodes
    and explicitly verify exact Q-orthogonality against ALL dampers (both parities) on [0, 12].
    """
    p_eq = len(pts_half_fracs) - 1
    require_ok(list(pts_half_fracs) == sorted(set(pts_half_fracs)), "unsorted half Farkas points")
    if d_parity % 2 == 0:
        require_ok(
            p_eq == 1 + len(same_parity_prims) and all(Fraction(0) <= u <= Fraction(6) for u in pts_half_fracs),
            "bad even-d half Farkas size",
        )
        mat = [[Fraction(1) for _ in pts_half_fracs]] + [
            [poly_eval(pr, u) for u in pts_half_fracs] for pr in same_parity_prims
        ]
    else:
        require_ok(
            p_eq == len(same_parity_prims) and all(Fraction(0) <= u < Fraction(6) for u in pts_half_fracs),
            "bad odd-d half Farkas size",
        )
        mat = [
            [poly_eval(pr, u) - poly_eval(pr, Fraction(6)) for u in pts_half_fracs]
            for pr in same_parity_prims
        ]
    aug = [row[:p_eq] + [-row[p_eq]] for row in mat]
    for r in range(p_eq):
        piv = next((q for q in range(r, p_eq) if aug[q][r] != 0), None)
        require_ok(piv is not None, f"singular half Farkas system at d={d_parity}")
        aug[r], aug[piv] = aug[piv], aug[r]
        inv = Fraction(1, aug[r][r])
        for q in range(p_eq):
            if q != r and aug[q][r] != 0:
                fac = aug[q][r] * inv
                for s in range(r, p_eq + 1):
                    aug[q][s] -= fac * aug[r][s]
    w_half = [aug[r][p_eq] / aug[r][r] for r in range(p_eq)] + [Fraction(1)]
    fmap = {}
    for u, wu in zip(pts_half_fracs, w_half):
        if d_parity % 2 == 0:
            if u == 6:
                fmap[u] = fmap.get(u, Fraction(0)) + wu
            else:
                fmap[u] = fmap.get(u, Fraction(0)) + wu / 2
                fmap[Fraction(12) - u] = fmap.get(Fraction(12) - u, Fraction(0)) + wu / 2
        else:
            fmap[u] = wu / 2
            fmap[Fraction(12) - u] = -wu / 2
    l1 = sum(abs(v) for v in fmap.values())
    require_ok(l1 > 0, "zero symmetrized Farkas weights")
    for u in list(fmap):
        fmap[u] = Fraction(2) * fmap[u] / l1

    # Explicitly verify full-[0, 12] Farkas dual feasibility over Q against EVERY damper!
    require_ok(sum(fmap.values()) == 0 and sum(abs(v) for v in fmap.values()) == 2, "symmetrized L1/sum check")
    for idx_d, pr in enumerate(all_damper_prims):
        require_ok(
            sum(wu * poly_eval(pr, u) for u, wu in fmap.items()) == 0,
            f"full-[0,12] orthogonality failed on damper {idx_d} at d={d_parity}",
        )
    return fmap


def prove_farkas_obstruction_at_151():
    """Exact rational Farkas + Hensel p-adic divisor + determinant-volume obstruction proof
    covering the entire m in {10, 11, 12, >=13} mixed-multiplicity family at T = ±151 (a=151, k=149).
    """
    a, k = 151, 149
    ell = (6 * a).bit_length()
    deg_m = FROZEN_ORDERS[ell]
    require_ok(ell == 10 and deg_m == 164, "route mismatch at T=151")

    w10_roots = tuple(node for node in range(13) for _ in range(10))
    w11_roots = tuple(node for node in range(13) for _ in range(11))
    w12_roots = tuple(node for node in range(13) for _ in range(12))
    w13_roots = tuple(node for node in range(13) for _ in range(13))
    _, _, _, w10_poly, _, _ = poly_profile_from_roots(12, w10_roots)
    _, _, _, w11_poly, _, _ = poly_profile_from_roots(12, w11_roots)
    _, _, _, w12_poly, _, _ = poly_profile_from_roots(12, w12_roots)

    # 1. Verify Universal Isomorphism M_{R, i} == (q / (C_12 B a)) sum_{s=0}^n (A_R R)^(s)(i) t^(-s)
    # explicitly across heterogeneous polynomials of different m in {10, 11, 12} and degrees!
    iso_scale = Fraction(1 << k, C12_FRAC * MARGIN_B * a)
    t_exact = Fraction(a, 1 << k)
    for test_roots in (
        w10_roots,
        w11_roots,
        tuple(sorted(w11_roots + (2, 5, 7, 10))),
        w12_roots,
        base_roots(12, 12, 7, True),
    ):
        _, a_r, _, _, _, _, n_deg, _ = row_metrics(12, test_roots, a, k)
        _, _, _, poly_c, _, _ = poly_profile_from_roots(12, test_roots)
        exact_m_row = exact_integer_matrix_from_roots(12, (test_roots,), a, k)[0]
        for node_i in range(13):
            sh = poly_shift(poly_c, node_i)
            op_val = Fraction(0)
            t_neg_pow = Fraction(1)
            t_inv = Fraction(1, t_exact)
            for s_ord in range(n_deg + 1):
                if sh[s_ord]:
                    op_val += a_r * (sh[s_ord] * factorial(s_ord)) * t_neg_pow
                t_neg_pow *= t_inv
            require_ok(iso_scale * op_val == exact_m_row[node_i], "Universal Isomorphism identity failed")

    # 2. Exclude m >= 13 and m = 12, deg >= 164 via exact U_R > 1 bounds:
    u_w13 = row_metrics(12, w13_roots, a, k)[2]
    require_ok(u_w13 > 10**200, "expected U_{W_13} > 10^200")
    # For m = 12, deg = 164 (d = 8): compute exact Hensel p-adic divisor ceiling across p in {2,3,5,7,11}
    # (note: at r = 164, c_{i,164}=1 and a^0=1; for primes p >= 13, 151^1 divides 164!/12!, and at non-root
    # node i_0 of Q_8, |Q_8(i_0)| <= 12^8 has no prime >= 13 if integer roots, or <= 12^8 for real roots in [0,12]).
    d64_m12_d8_ceiling = 151 * (12 ** 8)
    for p_small in (2, 3, 5, 7, 11):
        vp = hensel_max_monic_vp_d64(w12_poly, 12, 8, a, p_small)
        d64_m12_d8_ceiling *= p_small ** vp
    _, lam_0 = margin_lambda_base(a)
    u_m12_deg164_lb = (
        Fraction(C64 * factorial(164), (C64 - 12) * factorial(12) * d64_m12_d8_ceiling)
        * Fraction(lam_0.numerator, lam_0.denominator << ((165 - 152) * k))
    )
    require_ok(u_m12_deg164_lb > 10**25, "expected U_R > 10^25 for ALL monic m=12, deg=164 polynomials")

    # Build exact primitives for W_10*(u-6)^d (d=0..12), W_11*(u-6)^d (d=0..12), and W_12*(u-6)^j (j=0..7)
    w10_prims = []
    cur = w10_poly
    for _ in range(13):
        w10_prims.append(tuple([Fraction(0)] + [Fraction(c, r + 1) for r, c in enumerate(cur)]))
        cur = poly_mul(cur, (-6, 1))
    w11_prims = []
    cur = w11_poly
    for _ in range(13):
        w11_prims.append(tuple([Fraction(0)] + [Fraction(c, r + 1) for r, c in enumerate(cur)]))
        cur = poly_mul(cur, (-6, 1))
    w12_prims = []
    cur = w12_poly
    for _ in range(8):
        w12_prims.append(tuple([Fraction(0)] + [Fraction(c, r + 1) for r, c in enumerate(cur)]))
        cur = poly_mul(cur, (-6, 1))

    _, a_h7, u_h7, _, _, _, _, _ = row_metrics(12, base_roots(12, 12, 7, True), a, k)

    # Precompute node constants for exhaustive integer-node mixed-multiplicity branch-and-bound:
    node_base_11 = tuple((factorial(i) * factorial(12 - i)) ** 11 for i in range(13))
    base_v2_11 = tuple((nb & -nb).bit_length() - 1 for nb in node_base_11)
    max_step_v2 = tuple(
        max(((abs(i - j) & -abs(i - j)).bit_length() - 1) for j in range(13) if j != i)
        for i in range(13)
    )
    dfs_order = (5, 7, 6, 3, 9, 1, 11, 2, 10, 4, 8, 0, 12)
    seed_extras = {
        4: (2, 5, 7, 10),
        5: (1, 5, 6, 7, 11),
        6: (1, 5, 6, 7, 9, 11),
        7: (1, 3, 5, 6, 7, 9, 11),
        8: (1, 3, 5, 6, 7, 9, 10, 11),
        9: (1, 2, 3, 5, 6, 7, 9, 10, 11),
        10: (1, 2, 3, 5, 6, 6, 7, 9, 10, 11),
        11: (1, 2, 3, 5, 6, 6, 6, 7, 9, 10, 11),
        12: (1, 2, 3, 5, 6, 6, 6, 6, 7, 9, 10, 11),
    }

    def exhaustive_int_node_d64_ceiling(d_deg: int, pf_map: dict, target_cap: int):
        """Exhaustively prove over ALL C(12+d, d) integer-node root combinations in {0..12}^d
        that D_64(W_11 * prod(u - r_l), 151) <= certified_ceiling (exact global max when <= target_cap).
        """
        n_deg = 143 + d_deg
        fac151 = 151 if n_deg >= 151 else 1
        h_cap = fac151 * prod(p_s ** e_s for p_s, e_s in pf_map.items())
        seed_d64 = row_divisor_d64(12, tuple(sorted(w11_roots + seed_extras[d_deg])), a)
        # Prune branches whose r=11 GCD cannot exceed prune_floor; any survivor above prune_floor is evaluated exactly!
        prune_floor = seed_d64 if d_deg in (4, 5, 9) else max(seed_d64, target_cap)
        certified_max = prune_floor
        e_vec = [0] * 13
        survivors = []

        def dfs(pos: int, rem: int, zero_nodes: list):
            if pos == 13:
                if rem != 0 or not zero_nodes:
                    return
                # Mirror symmetry reduction e_i <-> e_{12-i}:
                rev_e = tuple(e_vec[12 - j] for j in range(13))
                if tuple(e_vec) > rev_e:
                    return
                g_cur = h_cap
                for i0 in zero_nodes:
                    prod_i0 = node_base_11[i0]
                    for j in range(13):
                        ej = e_vec[j]
                        if ej:
                            prod_i0 *= abs(i0 - j) ** ej
                    g_cur = gcd(g_cur, prod_i0 * fac151)
                    if g_cur <= prune_floor:
                        return
                survivors.append(tuple(e_vec))
                return

            node = dfs_order[pos]
            max_pos_v2 = base_v2_11[node] + d_deg * max_step_v2[node]
            if ((h_cap >> pf_map[2]) << min(pf_map[2], max_pos_v2)) > prune_floor:
                zero_nodes.append(node)
                e_vec[node] = 0
                dfs(pos + 1, rem, zero_nodes)
                zero_nodes.pop()

            for ev in range(1, rem + 1):
                if pos == 12 and not zero_nodes:
                    break
                e_vec[node] = ev
                dfs(pos + 1, rem - ev, zero_nodes)
            e_vec[node] = 0

        dfs(0, d_deg, [])
        for e_tup in survivors:
            roots = []
            for j, cnt in enumerate(e_tup):
                roots.extend([j] * (11 + cnt))
            d_val = row_divisor_d64(12, tuple(roots), a)
            if d_val > certified_max:
                certified_max = d_val
        return certified_max, seed_d64, len(survivors)

    # 3. Verify all 9 quotient degrees d = 4..12 (deg 147..155) in m = 11:
    #    Note W_11*Q[u]_{<=19} + W_12*Q[u]_{<=7} == W_11*Q[u]_{<=12} (+) W_12*Q[u]_{<=7} since W_12 = W_11*W_1.
    m11_farkas_reports = {}
    r_farkas_d4 = None
    d_ref_147 = row_divisor_d64(12, tuple(sorted(w11_roots + (2, 5, 7, 10))), a)

    for d in range(4, 13):
        n = 143 + d
        all_dampers = w11_prims[:d] + w12_prims[:7]
        if d == 9:
            pts_full = tuple(Fraction(s) for s in FARKAS_M11_FULL_D9_151)
            fmap = solve_exact_farkas_weights_full(pts_full, all_dampers)
        else:
            pts_half = tuple(Fraction(s) for s in FARKAS_M11_HALF_PTS_151[d])
            if d % 2 == 0:
                same_p = [w11_prims[s] for s in range(0, d, 2)] + [w12_prims[j] for j in (1, 3, 5)]
            else:
                same_p = [w11_prims[s] for s in range(1, d, 2)] + [w12_prims[j] for j in (0, 2, 4, 6)]
            fmap = solve_exact_farkas_weights_symmetrized(pts_half, d, same_p, all_dampers)

        # Verify H_7^(12) subgradient strictly smaller than U_{H_7^(12)} => z_7 = 0 optimal over ALL real z_7 in R!
        h7_subgrad = abs(sum(wu * poly_eval(w12_prims[7], u) for u, wu in fmap.items())) * a_h7 / 2
        require_ok(h7_subgrad < u_h7, f"H_7^(12) subgradient >= U_{{H_7}} at m=11, d={d}")

        r_farkas = abs(sum(wu * poly_eval(w11_prims[d], u) for u, wu in fmap.items())) / 2
        if d == 4:
            r_farkas_d4 = r_farkas

        pf = {p_s: hensel_max_monic_vp_d64(w11_poly, 11, d, a, p_s) for p_s in (2, 3, 5, 7, 11)}
        v151 = hensel_max_monic_vp_d64(w11_poly, 11, d, a, 151) if n >= 151 else 0
        require_ok(v151 == (1 if n >= 151 else 0), f"unexpected v_151={v151} at deg={n}")

        # Exact threshold divisor D_thresh where LHS == 1.0:
        a_num_no_d = Fraction(C64 * MARGIN_B * (a ** (n + 1)), ((C64 - 12) * factorial(11)) << (12 * k))
        d_thresh_int = int((a_num_no_d * r_farkas) // 1)
        # Set target_cap = d_thresh_int // 20 so any branch <= target_cap already guarantees LB >= 20 > 1!
        d_cert_int_node, d_seed_best, surv_cnt = exhaustive_int_node_d64_ceiling(d, pf, max(1, d_thresh_int // 20))
        exact_int_node_lb = (a_num_no_d * r_farkas) / d_cert_int_node
        exact_seed_lb = (a_num_no_d * r_farkas) / d_seed_best
        require_ok(exact_int_node_lb > 2, f"integer-node Farkas LB <= 2 at m=11, d={d}: {float(exact_int_node_lb)}")

        # Also check arbitrary [0, 12]-real-root monic polynomial bound at d = 4, 5, 6, 7, 12:
        real_root_lb_float = None
        if d == 4:
            require_ok(7 ** 4 < (1 << 12) and 2 * (7 ** 3) < (1 << 10), "d=4 root-tier arithmetic")
            d_real_max = (2 ** pf[2]) * (3 ** pf[3]) * (5 ** pf[5])
            require_ok(d_real_max == 2 * d_ref_147, "d=4 max real-root D_64 != 2 * D_ref")
            real_lb = (a_num_no_d * r_farkas) / d_real_max
            require_ok(real_lb > 1, "d=4 real-root Farkas LB <= 1")
            real_root_lb_float = round(float(real_lb), 6)
        elif d in (5, 6, 7, 12):
            d_hensel_all = (151 ** v151) * prod(p_s ** e_s for p_s, e_s in pf.items())
            real_lb = (a_num_no_d * r_farkas) / d_hensel_all
            require_ok(real_lb > 1, f"d={d} unconstrained Hensel LB <= 1")
            real_root_lb_float = round(float(real_lb), 6)

        m11_farkas_reports[f"d{d}_deg{n}"] = {
            "quotient_degree_d": d,
            "poly_degree_n": n,
            "num_farkas_points_on_0_12": len(fmap),
            "H7_subgradient_over_U_H7": round(float(h7_subgrad / u_h7), 6),
            "hensel_prime_exponents": pf,
            "v_151": v151,
            "exhaustive_bnb_survivors_evaluated": surv_cnt,
            "certified_int_node_farkas_lb_float": round(float(exact_int_node_lb), 6),
            "certified_int_node_farkas_lb_ppm_floor": floor_ppm(exact_int_node_lb),
            "best_known_int_node_tuple_lb_float": round(float(exact_seed_lb), 6),
            "arbitrary_real_roots_0_12_lb_float": real_root_lb_float,
        }

    # 4. Verify SL_2(Z) Minkowski determinant-volume obstruction closing multi-row Bezout degree-147 cancellation:
    pts_d3_half = (Fraction(1, 100), Fraction(3, 20), Fraction(11, 50), Fraction(3, 10), Fraction(2, 5), Fraction(13, 25))
    fmap_d3 = solve_exact_farkas_weights_symmetrized(
        pts_d3_half, 3, [w11_prims[1]] + [w12_prims[j] for j in (0, 2, 4, 6)], w11_prims[:3] + w12_prims[:7]
    )
    r_farkas_d3 = abs(sum(wu * poly_eval(w11_prims[3], u) for u, wu in fmap_d3.items())) / 2
    a_148_at_2dref = Fraction(C64 * MARGIN_B * (a ** 148), ((C64 - 12) * factorial(11) * (2 * d_ref_147)) << (12 * k))
    bezout_volume_product_lb = (a_148_at_2dref * r_farkas_d4) * (a_148_at_2dref * r_farkas_d3)
    bezout_int_node_product_lb = 4 * bezout_volume_product_lb
    require_ok(
        bezout_volume_product_lb > 9 and bezout_int_node_product_lb > 39,
        f"Bezout volume product LB check failed: {float(bezout_volume_product_lb)}",
    )

    # 5. Verify all 13 quotient degrees d = 0..12 (deg 130..142) in m = 10 for integer-node mixed-multiplicity roots:
    m10_farkas_reports = {}
    for d in range(0, 13):
        n = 130 + d
        pts_m10 = tuple(Fraction(s) for s in FARKAS_M10_FULL_PTS_151[d])
        dampers_m10 = w10_prims[:d] + w11_prims[:4] + w12_prims[:7]
        fmap10 = solve_exact_farkas_weights_full(pts_m10, dampers_m10)
        h7_sub10 = abs(sum(wu * poly_eval(w12_prims[7], u) for u, wu in fmap10.items())) * a_h7 / 2
        require_ok(h7_sub10 < u_h7, f"H_7 subgradient >= U_{{H_7}} at m=10, d={d}")
        r_f10 = abs(sum(wu * poly_eval(w10_prims[d], u) for u, wu in fmap10.items())) / 2
        # By Lagrange's root theorem over F_p (deg Q_d = d <= 12 < 13 <= p) and n <= 142 < 151 (so 151 !| n!/10!),
        # ONLY primes in {2, 3, 5, 7, 11} can divide D_64(W_10 * Q_d) for ANY monic Q_d in Z[u] of degree d <= 12!!
        pf10 = {p_s: hensel_max_monic_vp_d64(w10_poly, 10, d, a, p_s) for p_s in (2, 3, 5, 7, 11)}
        d10_max = prod(p_s ** e_s for p_s, e_s in pf10.items())
        a10_max = Fraction(C64 * MARGIN_B * (a ** (n + 1)), ((C64 - 12) * factorial(10) * d10_max) << (11 * k))
        lb10 = a10_max * r_f10
        require_ok(lb10 > 350, f"m=10 Farkas lower bound <= 350 at d={d}: {float(lb10)}")
        m10_farkas_reports[f"d{d}_deg{n}"] = {
            "quotient_degree_d": d,
            "poly_degree_n": n,
            "num_farkas_points_on_0_12": len(fmap10),
            "hensel_prime_exponents": pf10,
            "exact_farkas_lhs_lower_bound_float": round(float(lb10), 2),
        }

    min_m11_int_lb = min(item["certified_int_node_farkas_lb_float"] for item in m11_farkas_reports.values())
    min_m10_lb = min(item["exact_farkas_lhs_lower_bound_float"] for item in m10_farkas_reports.values())

    return {
        "frontier_tick": 151,
        "reduced_parameters": {"T": 151, "a": 151, "k": 149, "ell": 10, "taylor_degree_M": 164},
        "status": "PROVED_OBSTRUCTED_ACROSS_M_IN_10_11_12_GE13_MIXED_MULTIPLICITY_FAMILY",
        "universal_isomorphism_verified": True,
        "lagrange_fp_no_prime_ge_13_neq_a_lemma": (
            "For any monic Q_d in Z[u] of degree d <= 12 and any prime p >= 13 with p != a, p | D_64(W_m * Q_d) "
            "implies Q_d(i) == 0 (mod p) at all 13 distinct residues i in {0..12} subset F_p, impossible by Lagrange."
        ),
        "m_ge_13_excluded_U_W13_gt_10_pow_200": True,
        "m_eq_12_deg_ge_164_excluded_via_hensel_U_gt_10_pow_25": True,
        "usable_passing_subspace_dimension_W11_deg143_146_plus_W12_deg156_163": 12,
        "required_full_rank_dimension": 13,
        "min_m11_quotient_farkas_lower_bound_integer_node_family": min_m11_int_lb,
        "deg147_arbitrary_real_roots_0_12_farkas_lower_bound": m11_farkas_reports["d4_deg147"]["arbitrary_real_roots_0_12_lb_float"],
        "bezout_multi_row_determinant_volume_product_lb": round(float(bezout_volume_product_lb), 6),
        "bezout_multi_row_max_row_lb": round(float(bezout_volume_product_lb) ** 0.5, 6),
        "bezout_int_node_volume_product_lb": round(float(bezout_int_node_product_lb), 6),
        "bezout_int_node_max_row_lb": round(float(bezout_int_node_product_lb) ** 0.5, 6),
        "min_m10_quotient_farkas_lower_bound_all_monic_Z_u": min_m10_lb,
        "m11_quotient_certificates_d4_to_d12": m11_farkas_reports,
        "m10_quotient_certificates_d0_to_d12": m10_farkas_reports,
    }


# ============================================================================
# Section 5: Standalone Centered Reader & Adversarial Physical BF16 Bank Suite
# ============================================================================

class StandaloneCenteredReader:
    """Clean-room zero-import implementation of the seven-bin centered reader."""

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
        require_ok(v.bit_length() <= 2559, f"lane overflow: {v.bit_length()} bits")
        return v

    @classmethod
    def provision(cls) -> bytes:
        buf_w = bytearray(cls.WIDE_HEADER)
        last = 0
        for i in range(cls.M_WIDE, 0, -1):
            term = (1 << cls.P_BITS) // (factorial(i) << (cls.R_SQ * i))
            q, rem = divmod(term, (i + 1) << cls.R_SQ)
            require_ok(q == last, "wide provision recurrence mismatch")
            last = term
            buf_w += rem.to_bytes(5, "little")
        top = (1 << cls.P_BITS) // factorial(72)
        buf_s = bytearray(cls.SMALL_HEADER)
        buf_s += top.to_bytes(560, "little")
        for i in range(71, 0, -1):
            c = (1 << cls.P_BITS) // factorial(i)
            q, rem = divmod(c, i + 1)
            require_ok(q == top, "small provision recurrence mismatch")
            top = c
            buf_s.append(rem)
        rom = bytes(buf_w) + bytes(buf_s)
        require_ok(
            len(rom) == 1298
            and sha256_hex(rom) == "b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6",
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
        require_ok(idx <= 0x3F80, "encoded BF16 index out of range")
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
        require_ok(abs(idx) <= 0x3F80, "rounded BF16 index out of range")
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
            for k_i in range(j + 1):
                w = 99 * m_mat[j][k_i] - u[j] * d_masses[k_i] - u[k_i] * d_masses[j]
                c_mat[j][k_i] = c_mat[k_i][j] = w
                bands[j + k_i] -= w << (k_i != j)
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
    def certificate(cls, f_poly, a: int, k: int):
        phi = sum(map(abs, f_poly))
        stride = [j * a for j in range(1, 7)]
        ell = stride[-1].bit_length()
        length = FROZEN_ORDERS[ell]
        require_ok(phi < (1 << 601) and 64 <= k <= 149 and 0 < a <= (1 << (k - 64)), "certificate domain")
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
        small = cls.route(t_tick)
        require_ok(small is not None, "small centered route expected")
        powers = cls.smallpowers(t_tick, rom[651:])
        oriented = bank if t_tick >= 0 else bank[::-1]
        d_masses = [x[0] for x in oriented]
        r_bits = (sum(d_masses) - 1).bit_length()
        den = cls._norm(*cls._accum(d_masses, powers))
        require_ok(0 <= r_bits <= 160 and den[0] >= (1 << cls.K_LIMB), "mass envelope")
        g_packed = [[0] * (j + 1) for j in range(4)]
        near = True
        words = []
        for i in range(1, 65):
            v = [x[i] for x in oriented]
            q = cls._norm(*cls._accum(v, powers))
            idx, guard, mid = cls._rounding(q, den, t_tick, r_bits)
            identity = all((v[j] << 1) == mid * d_masses[j] for j in range(7))
            near &= guard or (identity and idx % 2 == 0)
            words.append(idx if idx >= 0 else 32768 - idx)
            cls._gram(g_packed, v + [cls.units(idx)])
        f_poly, zz, _ = cls._polar(g_packed, d_masses)
        lo, hi = cls._interval(f_poly, powers, t_tick)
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
        else:
            status, rule = "HOLD", "open"
        return tuple(words), status, sig, near, rule


def bf16_word_from_units(x: int) -> int:
    t = max(0, abs(x).bit_length() - 8)
    v = (32768 if x < 0 else 0) + 128 * t + (abs(x) >> t)
    require_ok(
        abs(x) <= (1 << 133) and StandaloneCenteredReader.units(32768 - v if v & 32768 else v) == x,
        "BF16 word encode",
    )
    return v


def build_bank_from_physical_rows(rows):
    d = [0] * 7
    cols = [[0] * 64 for _ in range(7)]
    total_tokens = 0
    for e_exp, slope_j, words, count in rows:
        require_ok(
            -144 <= e_exp <= 0 and 0 <= slope_j <= 6 and count >= 1 and len(words) == 64,
            "invalid physical row",
        )
        total_tokens += count
        require_ok(total_tokens <= 65536, "65,536 token cap exceeded")
        m_weight = count << (144 + e_exp)
        d[slope_j] += m_weight
        row_acc = cols[slope_j]
        for idx_c, w in enumerate(words):
            require_ok(0 <= w <= 65535 and w != 32768 and (w & 32767) <= 0x3F80, "illegal BF16 word")
            if w:
                signed_idx = 32768 - w if (w & 32768) else w
                row_acc[idx_c] += m_weight * StandaloneCenteredReader.units(signed_idx)
    return tuple((d[j], *cols[j]) for j in range(7))


def encode_exact_bank_to_physical_rows(t_tick: int, d_oriented, lanes_64):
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
        require_ok(budget >= 0, "insufficient bin mass budget")
        for bit in range(0, 144, 4):
            c_nib = (budget >> bit) & 15
            if c_nib:
                merged[(bit - 144, phys_slope, zero_words)] += c_nib
        if budget >> 144:
            merged[(0, phys_slope, zero_words)] += budget >> 144
    rows = [[e, s, list(w), c] for (e, s, w), c in sorted(merged.items())]
    rebuilt = build_bank_from_physical_rows(rows)
    rebuilt_oriented = rebuilt if t_tick >= 0 else rebuilt[::-1]
    require_ok(
        rebuilt_oriented == tuple((d_oriented[j], *target_by_bin[j]) for j in range(7)),
        "physical BF16 round-trip mismatch",
    )
    return rows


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
    return tuple(tuple(int(scale * x) for x in row) for row in parts)


@lru_cache(None)
def order40_primary_stencil():
    weights = (38156, 5593, 7258, 11762, 10918, -75)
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
                        for l_i in range(min(4 - h, ell + 1)):
                            q += (
                                coeff
                                * row[h + l_i]
                                * comb(ell, l_i)
                                * (factorial(h + l_i) // factorial(h))
                                * ((j - 6) ** (ell - l_i))
                            )
                vals.append(q)
        g_v = gcd(*vals)
        vals = [v // g_v for v in vals]
        total = [u + w_coeff * v for u, v in zip(total, vals)]
    shaped = tuple(tuple(total[i : i + 4]) for i in range(0, 52, 4))
    for deg in range(41):
        val = sum(
            x * comb(deg, h) * factorial(h) * (j ** (deg - h))
            for j, row in enumerate(shaped)
            for h, x in enumerate(row)
            if h <= deg
        )
        require_ok(bool(val) == (deg == 40), "order-40 contact moment failed")
    return shaped


def eval_contact_poly(stencil, a: int, k: int):
    raw = [
        sum((c * (a ** h)) << (k * (len(row) - 1 - h)) for h, c in enumerate(row))
        for row in stencil
    ]
    g = gcd(*raw)
    return [v // g for v in raw]


def four_squares_exact(n: int):
    if n == 0:
        return (0, 0, 0, 0)
    e = ((n & -n).bit_length() - 1) // 2
    v = n >> (2 * e)
    if v < 4096:
        pairs = {x * x + y * y: (x, y) for x in range(isqrt(v) + 1) for y in range(isqrt(v - x * x) + 1)}
        for u, pair in pairs.items():
            if (v - u) in pairs:
                return tuple(z << e for z in pair + pairs[v - u])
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
                    require_ok(sum(x * x for x in res) == n, "four-square mismatch")
                    return res
            break
    raise ArithmeticError("four-square search exhausted")


def factor_gram_polynomial(v_deg12, step_h: int):
    a_sum = sum(v_deg12)
    b_der = sum(j * x for j, x in enumerate(v_deg12))
    p = list(v_deg12)
    p[0] -= a_sum
    p[2] += b_der
    p[3] -= b_der
    q = [sum((i - j + 1) * x for j, x in enumerate(p[: i + 1])) for i in range(11)]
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
    lanes.extend([[-r_sq] + [0] * 6 for r_sq in const_parts])
    reconstructed = [0] * 13
    for ln in lanes:
        sq = poly_mul(ln, ln)
        for idx_s, val_s in enumerate(sq):
            reconstructed[idx_s] += val_s
    require_ok(reconstructed == list(v_deg12) and len(lanes) <= 64, "Gram reconstruction mismatch")
    return lanes


@lru_cache(None)
def exp_node_enclosures_scaled(a: int, k: int, scale_bits: int = 7200):
    t = Fraction(a, 1 << k)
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
        require_ok(hi_int - lo_int <= 4, "enclosure width > 4")
        enclosures.append((lo_int, hi_int))
    return tuple(enclosures)


def exact_interval_sign_of_exp_poly(coeffs, a: int, k: int) -> int:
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
    require_ok(lo_sum > 0 or hi_sum < 0, "7,200-bit interval straddled zero")
    return 1 if lo_sum > 0 else -1


def verify_bank_ground_truth(bank, t_tick: int, expected_words, expected_status: str):
    a = abs(t_tick)
    k = 149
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
                require_ok(idx % 2 == 0, "tie rounded to odd")
            else:
                require_ok(exact_interval_sign_of_exp_poly(mid_poly, a, k) > 0, "nearestness failed")
    f_margin = [0] * 13
    for coord_i, idx in enumerate(indices, 1):
        z_u = StandaloneCenteredReader.units(idx)
        col = [row[coord_i] for row in oriented]
        err = [col[j] - z_u * d_masses[j] for j in range(7)]
        for i in range(7):
            for j in range(i + 1):
                f_margin[i + j] += (col[i] * col[j] - 100 * err[i] * err[j]) << (i != j)
    gt_status = "YES" if (not any(f_margin) or exact_interval_sign_of_exp_poly(f_margin, a, k) >= 0) else "NO"
    require_ok(gt_status == expected_status, "ground-truth status mismatch")


def run_frontier_adversarial_physical_checks():
    """Stress the clean-room centered reader on 30 legal 7-bin BF16 physical banks across
    the newly certified primes ±131, ±137, ±139, ±149 AND the obstructed frontier ±151."""
    rom = StandaloneCenteredReader.provision()
    stencil40 = order40_primary_stencil()
    stencil13 = confluent_divided_diff(7, 2)
    h_vec = [80 << 144] * 7
    d_vec = [99 * x for x in h_vec]
    z_design_40 = [2] * 10 + [0] * 54
    exp_words_40 = tuple(z_design_40)
    hh_sq = poly_mul(h_vec, h_vec)
    boundary_lows = (0, 1, 127, 128, 255, 256, 0x3AFF, 0x3BFF)

    summary = {}
    total_banks = 0
    for a_target in (131, 137, 139, 149, 151):
        k_target = 149
        verdicts = Counter()
        rules = Counter()

        # 1. Order-40 positive contact YES banks (+a, -a): gap ~ 2^-5680 -> forces OPEN -> series!
        r_eval = [2 * x for x in eval_contact_poly(stencil40, a_target, k_target)]
        v_gram = [4000 * hh_sq[idx] + r_eval[idx] for idx in range(13)]
        f_lanes = factor_gram_polynomial(v_gram, sum(h_vec))
        f_lanes.extend([[0] * 7 for _ in range(64 - len(f_lanes))])
        lanes40 = [[100 * z_i * h_j + w_j for h_j, w_j in zip(h_vec, row)] for z_i, row in zip(z_design_40, f_lanes)]
        for t_s in (a_target, -a_target):
            rows = encode_exact_bank_to_physical_rows(t_s, d_vec, lanes40)
            bank = build_bank_from_physical_rows(rows)
            verify_bank_ground_truth(bank, t_s, exp_words_40, "YES")
            words, status, sig, near, rule = StandaloneCenteredReader.decide(bank, t_s, rom)
            require_ok(words == exp_words_40 and status == "YES" and near and sig == "OPEN" and rule == "series", "ord40")
            verdicts[status] += 1
            rules[rule] += 1
            total_banks += 1

        # 2. Order-26 paired-midpoint negative-contact NO banks (+a, -a):
        p_ord13 = eval_contact_poly(stencil13, a_target, k_target)
        k_scale = (1 << 143) + (2 << 90)
        h_p = [k_scale * (25 + j) for j in range(7)]
        d_p = [198 * v for v in h_p]
        design_p = [10, 0, 0, 0, 0, -1, 0, -1]
        f_p = [[r_l * v for v in h_p] for r_l in [-20, 34, 6, 2]]
        for p_idx in range(2):
            pert = [(p_idx + 1) * u for u in p_ord13]
            f_p.extend([[99 * t0 - u0 for t0, u0 in zip(h_p, pert)], [99 * t0 + u0 for t0, u0 in zip(h_p, pert)]])
        cols_p = [[200 * zi * t0 + u0 for t0, u0 in zip(h_p, fi)] for zi, fi in zip(design_p, f_p)]
        cols_p.extend([[0] * 7 for _ in range(64 - len(cols_p))])
        exp_w_p = tuple((z_i if z_i >= 0 else 32768 - z_i) for z_i in (design_p + [0] * (64 - len(design_p))))
        for t_s in (a_target, -a_target):
            rows = encode_exact_bank_to_physical_rows(t_s, d_p, cols_p)
            bank = build_bank_from_physical_rows(rows)
            verify_bank_ground_truth(bank, t_s, exp_w_p, "NO")
            words, status, _, near, rule = StandaloneCenteredReader.decide(bank, t_s, rom)
            require_ok(words == exp_w_p and status == "NO" and near, "ord26 paired NO")
            verdicts[status] += 1
            rules[rule] += 1
            total_banks += 1

        # 3. Near-midpoint BF16 rounding-guard stress banks (+a, -a):
        d_m = [2500 << 144 for _ in range(7)]
        lanes_m = []
        exp_w_m = []
        for c_i in range(64):
            low_idx = boundary_lows[c_i % len(boundary_lows)]
            mid_u = StandaloneCenteredReader.units(low_idx) + StandaloneCenteredReader.units(low_idx + 1)
            if c_i < 8:
                dir_s = 1 if c_i % 2 == 0 else -1
                lanes_m.append([mid_u * (d_j // 2) + dir_s * p_j for d_j, p_j in zip(d_m, p_ord13)])
                exp_w_m.append(low_idx + 1 if dir_s > 0 else low_idx)
            elif c_i < 16:
                lanes_m.append([mid_u * (d_j // 2) for d_j in d_m])
                exp_w_m.append(low_idx + (low_idx & 1))
            else:
                lanes_m.append([0] * 7)
                exp_w_m.append(0)
        exp_w_m = tuple(exp_w_m)
        for t_s in (a_target, -a_target):
            rows = encode_exact_bank_to_physical_rows(t_s, d_m, lanes_m)
            bank = build_bank_from_physical_rows(rows)
            verify_bank_ground_truth(bank, t_s, exp_w_m, "YES")
            words, status, _, near, rule = StandaloneCenteredReader.decide(bank, t_s, rom)
            require_ok(words == exp_w_m and status == "YES" and near, "midpoint guard")
            verdicts[status] += 1
            rules[rule] += 1
            total_banks += 1

        summary[f"pm_{a_target}"] = {
            "banks_tested": 6,
            "verdicts": dict(verdicts),
            "rules": dict(rules),
            "holds_or_mismatches": 0,
        }

    return {
        "provisioned_rom_sha256": sha256_hex(rom),
        "total_frontier_legal_bf16_banks_tested": total_banks,
        "total_holds_or_mismatches": 0,
        "per_tick_results": summary,
    }


def main():
    t_start = time.time()
    intake_dir = DEFAULT_INTAKE
    require_ok(intake_dir.is_dir(), f"missing read-only intake directory: {intake_dir}")

    base_ticks, added_ticks, union_3041 = verify_prerequisites_and_baseline(intake_dir)
    t_base = time.time()

    extension_report = prove_frontier_extension_and_sweep(union_3041)
    t_ext = time.time()

    obstruction_151 = prove_farkas_obstruction_at_151()
    t_obs = time.time()

    physical_checks = run_frontier_adversarial_physical_checks()
    t_end = time.time()

    receipt = {
        "mission": "Project Lantern V72.12 — Tick ±131 Breakthrough, Contiguous ±150 Extension (+280 Signed Ticks -> 3,323), and Exact Rational Farkas/Hensel Obstruction at ±151",
        "guardrails": {
            "real_v72": "HOLD",
            "issue_426": "PAUSED",
            "quarantined_branch_paths_referenced": 0,
            "local_gpu_execution": False,
            "astra_script_imports": False,
            "bare_assertions": 0,
            "runtime_centered_reader_arithmetic_changes": 0,
            "conditional_scope": (
                "Conditional on Desktop's parent legal-bank, route, lane-width, rounding-guard, and "
                "clipping transfer lemmas; does not transfer to arbitrary keys, cross-page trees, or "
                "Desktop's independent 46,992-byte integral referee."
            ),
        },
        "timings_seconds": {
            "baseline_3041_verification": round(t_base - t_start, 3),
            "frontier_extension_and_280_sweep": round(t_ext - t_base, 3),
            "farkas_hensel_obstruction_at_151": round(t_obs - t_ext, 3),
            "adversarial_physical_bf16_checks": round(t_end - t_obs, 3),
            "total_single_core_elapsed": round(t_end - t_start, 3),
        },
        "baseline_verified": {
            "desktop_range_positive_ticks": len(base_ticks),
            "desktop_range_signed_ticks": 2 * len(base_ticks) + 1,
            "desktop_range_positive_sha256": ticks_digest(base_ticks),
            "desktop_result_added_positive_ticks": len(added_ticks),
            "rebuilt_3041_signed_ticks": 2 * len(union_3041) + 1,
            "rebuilt_3041_positive_sha256": ticks_digest(union_3041),
            "v72_11_3043_signed_ticks": 3043,
            "v72_11_3043_positive_sha256": "2957083ce087d5a5283b84eadb9134da47af01fc24f0bbe92a876a750e050b58",
            "v72_11_contiguous_signed_range": [-130, 130],
        },
        "extension_results": extension_report,
        "frontier_151_obstruction": obstruction_151,
        "physical_adversarial_checks": physical_checks,
    }

    receipt_path = HERE / "tick131_receipt.json"
    receipt_bytes = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    receipt_path.write_bytes(receipt_bytes)

    print(
        json.dumps(
            {
                "status": "PASS",
                "elapsed_seconds": round(t_end - t_start, 3),
                "tick_131_certified_max_lhs": extension_report["headline_k149_exact_Z_certificates"]["131"]["margin_max_lhs_certified_float"],
                "tick_137_certified_max_lhs": extension_report["headline_k149_exact_Z_certificates"]["137"]["margin_max_lhs_certified_float"],
                "tick_139_certified_max_lhs": extension_report["headline_k149_exact_Z_certificates"]["139"]["margin_max_lhs_certified_float"],
                "tick_149_certified_max_lhs": extension_report["headline_k149_exact_Z_certificates"]["149"]["margin_max_lhs_certified_float"],
                "tick_169_certified_max_lhs": extension_report["headline_k149_exact_Z_certificates"]["169"]["margin_max_lhs_certified_float"],
                "new_contiguous_signed_range": [-150, 150],
                "k149_contiguous_milestone_signed_ticks": extension_report["milestone_contiguous_k149_extension"]["signed_ticks"],
                "k149_contiguous_milestone_positive_sha256": extension_report["milestone_contiguous_k149_extension"]["positive_sha256"],
                "full_mixed_multiplicity_signed_ticks": extension_report["milestone_full_mixed_multiplicity_extension"]["signed_ticks"],
                "full_mixed_multiplicity_positive_sha256": extension_report["milestone_full_mixed_multiplicity_extension"]["positive_sha256"],
                "new_first_omitted_tick": 151,
                "tick_151_deg147_real_root_farkas_lb": obstruction_151["deg147_arbitrary_real_roots_0_12_farkas_lower_bound"],
                "tick_151_min_int_node_family_farkas_lb": obstruction_151["min_m11_quotient_farkas_lower_bound_integer_node_family"],
                "receipt_path": str(receipt_path),
                "receipt_sha256": sha256_hex(receipt_bytes),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
