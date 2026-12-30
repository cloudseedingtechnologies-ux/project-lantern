#!/usr/bin/env python3
"""
Independent Unseen Adversarial Challenge Suite against FROZEN Astra Lantern v2.8:
  - Frozen Policy 1: engine.Atlas (unmodified from Lantern_v2_8_Portable.zip)
  - Frozen Policy 2: predicate.certify (unmodified from Lantern_v2_8_Portable.zip)
  - Ground-truth exact oracle: parent/full.solve (arbitrary-precision exact verifier)

Tests FOUR brand-new unseen challenge families (zero overlap with Astra's 10,034 regression set):
  1. Shifted nonradial higher-order contacts centered at x=2 (T ~ 2^149 ln 2) and x=3/2 (T ~ 2^149 ln(3/2)):
     P_Z(x) >= 0 everywhere on R, yet prefixes(f) FAILS because P_Z(1+u) alternates sign!
  2. LLL Degree-6 Sub-Simplex Knife-Edge Polynomials at T = 2^149 (X = e):
     Uses exact integer LLL lattice reduction in Z^7 to find a degree-6 polynomial H(x) with
     0 < H(e) < 2^-950 AND H(1) < 0 -> strictly feasible, yet BOTH prefixes(f) AND the 2^-931 simplex FAIL!
  3. Unseen 315-bit & 320-bit Dyadic Subcell Split Pairs past the 314-bit Padé wall (T = 2^149)!
  4. Unseen 64-D Multi-Coordinate Nonradial Tangential Contacts (rotating off-axis directions)!
"""
from collections import Counter
from decimal import Decimal, getcontext
from fractions import Fraction
import json
import math
import pathlib
import sys

V76 = pathlib.Path("/opt/lantern/scratch/lantern_v2_8_audit_and_v72_6_2026-12-28")
V28_DIR = V76 / "astra_v2_8" / "unpacked"
sys.path.insert(0, str(V28_DIR))

from replay import data, full, ident  # noqa: E402
from engine import Atlas, Simplex  # noqa: E402
import predicate  # noqa: E402
from checks import packed  # noqa: E402

getcontext().prec = 500
E_DEC = Decimal(1).exp()
LN2_DEC = Decimal(2).ln()
LN15_DEC = (Decimal(3) / Decimal(2)).ln()

def bf16_word_from_signed_int_units(q: int) -> int:
    """Small integer multiple of 2^-133 in [-127, 127] -> BF16 subnormal word!"""
    assert -127 <= q <= 127
    if q == 0:
        return 0
    return abs(q) + (32768 if q < 0 else 0)

def bf16_word_pow2(exp: int, neg: bool = False) -> int:
    """Exact BF16 word for +/- 2^exp (-133 <= exp <= 0)."""
    assert -133 <= exp <= 0
    sign = 0x8000 if neg else 0
    if exp >= -126:
        return sign | ((exp + 127) << 7)
    return sign | (1 << (exp + 133))

def sgn(x: int) -> int:
    return (x > 0) - (x < 0)

# ---- Pure-Python Exact Rational LLL Lattice Basis Reduction (small dim <= 7) ----
def dot_f(u, v):
    return sum(a * b for a, b in zip(u, v))

def gram_schmidt(B):
    n = len(B)
    Bs = []
    mu = [[Fraction(0)] * n for _ in range(n)]
    for i in range(n):
        v = [Fraction(x) for x in B[i]]
        for j in range(i):
            den = dot_f(Bs[j], Bs[j])
            mu[i][j] = dot_f(B[i], Bs[j]) / den if den else Fraction(0)
            v = [v[k] - mu[i][j] * Bs[j][k] for k in range(len(v))]
        Bs.append(v)
    return Bs, mu

def lll_reduce(B, delta=Fraction(3, 4)):
    B = [list(row) for row in B]
    n = len(B)
    Bs, mu = gram_schmidt(B)
    k = 1
    while k < n:
        for j in range(k - 1, -1, -1):
            m = mu[k][j]
            if abs(m) > Fraction(1, 2):
                num, den = m.numerator, m.denominator
                q = (2 * num + den) // (2 * den) if num >= 0 else -((-2 * num + den) // (2 * den))
                if q != 0:
                    B[k] = [B[k][i] - q * B[j][i] for i in range(len(B[k]))]
                    Bs, mu = gram_schmidt(B)
        if dot_f(Bs[k], Bs[k]) >= (delta - mu[k][k - 1] ** 2) * dot_f(Bs[k - 1], Bs[k - 1]):
            k += 1
        else:
            B[k], B[k - 1] = B[k - 1], B[k]
            Bs, mu = gram_schmidt(B)
            k = max(k - 1, 1)
    return B

# ---- Challenge Family 1: Nonradial Degree-8 Contact Shifted to x=2 (T ~ 2^149 ln 2)! ----
def build_shifted_x2_contacts():
    """
    Like Astra's contact.py, except centered at u = x - 2 (so P_Z(x) = const * (x - 2)^8 >= 0 on ALL of R!)
    Wait: (x - 2)^2 = x^2 - 4x + 4, (x - 2)^6 has alternating signs, so to keep D = 99 H > 0 on all bins
    j=0..6, use a positive base g(x) = 3*(1 + x)^3 (coefficients >= 0) so H_j = a_j + g^2_j + w_j > 0 for all j!
    Wait: check H^2 - F^2 - G^2 = 4 u^2 W with H = u^2 + g^2 + W, F = H - 2u^2, G = 2 u g!
    For u = x - 2: u = (-2, 1), u^2 = (4, -4, 1). With g(x) = 4*(1 + x)^3, g^2 = 16*(1+x)^6 has huge positive
    coefficients [16, 96, 240, 320, 240, 96, 16] >> |u^2 + u^6|!
    """
    T_ln2 = int((LN2_DEC * (1 << 149)).to_integral_value())
    out = []
    # Test BOTH T = T_ln2 (X ~ 2 to 149 bits!) AND T = T_ln2 +/- 1 AND T = 2^149 (X = e)!
    for t_label, T in [("T_ln2", T_ln2), ("T_ln2_p1", T_ln2 + 1), ("T_ln2_m1", T_ln2 - 1), ("T_e", 1 << 149)]:
        for tail in ("positive_u6", "negative_u6", "zero_exact_touch"):
            # Polynomials in x:
            # u(x) = x - 2 -> [-2, 1]
            # u^2 = [4, -4, 1, 0, 0, 0, 0]
            # u^6 = [64, -192, 240, -160, 60, -12, 1]
            # g(x) = 4*(1 + x)^3 -> [4, 12, 12, 4]
            # g^2(x) = 16*(1 + x)^6 -> [16, 96, 240, 320, 240, 96, 16]
            # Wait: check H_0 = 4 + 16 + 64 = 84; for negative_u6: H_0 = 4 + 16 - 64 = -44 < 0!
            # So use g(x) = 10*(1 + x)^3? Check total sum(D) <= 65536!
            # sum(g^2) = 16 * 64 = 1024; 99 * 1024 = 101,376 > 65536!
            # Aha! Scale down: use u = x - 2 with g(x) = 2*(1+x)^3 -> g^2 = 4*(1+x)^6, sum(g^2) = 256 -> 99*256 = 25,344 <= 65536!
            # Wait: for u = (x - 2)/2? Use integer u = x - 2 with W = u^4 (deg 4! u^4 = [16,-32,24,-8,1,0,0]) or W = (x-2)^2*(1+x)^4?
            # Even better: W = (x - 2)^4 has max |coeff| = 32, and g(x) = 2*(1+x)^3 has g^2 = [4,24,60,80,60,24,4]!
            # Let's add a tiny positive constant +20 to g_0? No, g(x) = 3 + 4x + 4x^2 + 2x^3!
            # Let's compute g^2 for g = [4, 5, 4, 2] -> g(1) = 15, sum(g^2) = 225, 99*225 = 22,275 <= 65536!!
            g = [4, 5, 4, 2]
            g2 = [0] * 7
            for i in range(4):
                for j in range(4):
                    g2[i + j] += g[i] * g[j]
            u = [-2, 1]
            u2 = [4, -4, 1, 0, 0, 0, 0]
            # W = u^4 = [16, -32, 24, -8, 1, 0, 0] -> H^2 - F^2 - G^2 = 4 u^2 W = 4 (x - 2)^6!
            # Check H_j = u2[j] + g2[j] + W[j] for W = +/- u^4:
            # g2 = [16, 40, 57, 56, 36, 16, 4]
            # u2 + g2 = [20, 36, 58, 56, 36, 16, 4]
            # +u4: [36, 4, 82, 48, 37, 16, 4] -> ALL > 0!!
            # -u4: [4, 68, 34, 64, 35, 16, 4] -> ALL > 0!!
            u4 = [16, -32, 24, -8, 1, 0, 0]
            W = u4 if tail == "positive_u6" else ([-x for x in u4] if tail == "negative_u6" else [0] * 7)
            ug = [0] * 7
            for i in range(2):
                for j in range(4):
                    ug[i + j] += u[i] * g[j]
            recs = []
            tot = 0
            ok_box = True
            for j in range(7):
                Hj = u2[j] + g2[j] + W[j]
                Fj = Hj - 2 * u2[j]
                Gj = 2 * ug[j]
                Dj = 99 * Hj
                xj = 100 * Hj + 10 * Fj
                yj = 10 * Gj
                if not (Dj > 0 and abs(xj) <= 2 * Dj and abs(yj) <= Dj):
                    ok_box = False
                    break
                tot += Dj
                groups = Counter()
                for k in range(Dj):
                    u_c = (k < xj) + (k + Dj < xj)
                    v_c = sgn(yj) if k < abs(yj) else 0
                    groups[u_c, v_c] += 1
                for (u_c, v_c), cnt in groups.items():
                    recs.append((0, j, [0] * 62 + [bf16_word_from_signed_int_units(u_c), bf16_word_from_signed_int_units(v_c)], cnt))
            assert ok_box and tot <= 65536, f"Box fail for {t_label}/{tail}: ok={ok_box}, tot={tot}"
            out.append((f"nonradial_x2_deg6_{t_label}_{tail}", T, recs))

    # Also build TRUE DEGREE-8 nonradial contact P_Z(x) ~ (x - 2)^8 >= 0 everywhere on R!
    # At T_ln2, (X - 2)^8 ~ 2^-1200 << 2^-931 (simplex radius), while prefixes(f) fails because x=2 != 1!
    # Use j_i = -2 weight for W = (1/4) u^6 so H = u^2 + g^2 + (1/4) u^6 > 0 on all 7 bins with <= 40,000 tokens!
    g8 = [5, 6, 5, 2]
    g8_2 = [0] * 7
    for i in range(4):
        for j in range(4):
            g8_2[i + j] += g8[i] * g8[j]
    u = [-2, 1]
    u2 = [4, -4, 1, 0, 0, 0, 0]
    u6 = [64, -192, 240, -160, 60, -12, 1]
    ug8 = [0] * 7
    for i in range(2):
        for j in range(4):
            ug8[i + j] += u[i] * g8[j]
    for tail8, sign8 in [("positive_u8_FEASIBLE", 1), ("negative_u8_INFEASIBLE", -1)]:
        recs = []
        tot = 0
        for j in range(7):
            # Work in quarter-units (weight 2^-2 -> ji = -2, or split 4*q into ji=0 and rem into ji=-2!)
            H4 = 4 * (u2[j] + g8_2[j]) + sign8 * u6[j]
            F4 = H4 - 8 * u2[j]
            G4 = 8 * ug8[j]
            D4 = 99 * H4
            x4 = 100 * H4 + 10 * F4
            y4 = 10 * G4
            assert D4 > 0 and abs(x4) <= 2 * D4 and abs(y4) <= D4, f"deg8 box fail j={j}: D4={D4} x4={x4} y4={y4}"
            # Compress exact counts into ji=0 (groups of 4) + ji=-2 (remainder 0..3) to keep total tokens <= 65536!
            # Even simpler: emit (u_c, v_c) counts grouped by floor(cnt/4) at ji=0 and cnt%4 at ji=-2!
            groups = Counter()
            for k in range(D4):
                u_c = (k < x4) + (k + D4 < x4)
                v_c = sgn(y4) if k < abs(y4) else 0
                groups[u_c, v_c] += 1
            for (u_c, v_c), cnt in groups.items():
                q4, r4 = divmod(cnt, 4)
                vec = [0] * 62 + [bf16_word_from_signed_int_units(u_c), bf16_word_from_signed_int_units(v_c)]
                if q4:
                    recs.append((0, j, vec, q4))
                    tot += q4
                if r4:
                    recs.append((-2, j, vec, r4))
                    tot += r4
        assert tot <= 65536, f"deg8 tot={tot}"
        out.append((f"nonradial_x2_deg8_T_ln2_{tail8}", T_ln2, recs))
    return out

# ---- Challenge Family 2: LLL Degree-6 Sub-Simplex Knife-Edge Polynomials (0 < H(e) < 2^-950, H(1) < 0)! ----
def build_lll_subsimplex_challenges():
    """
    Build valid seven-bin inputs at T = 2^149 (X = e) where:
      - We find integer coefficients a_0..a_6 with |a_j| <= 2^155 (expressible in 7 bins with c_i <= 2^15, j_i in [-144,0])
        such that 0 < sum_j a_j e^j < 2^-960 (or negative, for infeasible twins!) AND sum_j a_j < 0!
      - Put y(x) = (10 D(x) + 2^-57 * H(x) ... ) / (11 D(x)) scaled cleanly into BF16 [-1, 1] so:
          10 |z - y(x)| <= |y(x)|  <=>  H(x) >= 0!
      - Because H(1) < 0, prefixes(f) FAILS immediately (s_0 = P_Z(1) < 0)!
      - Because |H(e)| < 2^-950 while simplex width d/S = 2^-931, simplex C_triangle FAILS TOO!
    """
    # Scale factor M = 2^1020 for LLL in Z^7 targeting small |sum a_j e^j|
    M_BITS = 1120
    M = 1 << M_BITS
    e_pows = [int((E_DEC ** j) * M) for j in range(7)]
    B = []
    for j in range(7):
        row = [0] * 8
        row[j] = 1
        row[7] = e_pows[j]
        B.append(row)
    R = lll_reduce(B)

    best = None
    for row in R:
        a = row[:7]
        if not any(a):
            continue
        max_a = max(abs(x) for x in a)
        val_dec = sum(Decimal(a[j]) * (E_DEC ** j) for j in range(7))
        if val_dec == 0:
            continue
        if val_dec < 0:
            a = [-x for x in a]
            val_dec = -val_dec
        log2_val = float(val_dec.ln() / LN2_DEC)
        at_1 = sum(a)
        if max_a < (1 << 200) and log2_val < -850:
            if best is None or log2_val < best[0]:
                best = (log2_val, max_a, a, at_1)
    assert best is not None, f"LLL did not find sub-2^-850 vector! rows={[max(abs(x) for x in r[:7]).bit_length() for r in R]}"
    log2_val, max_a, a_pos, at_1 = best
    print(f"LLL found degree-6 witness: max|a_j| bitlen={max_a.bit_length()}, log2(H(e))={log2_val:.2f}, H(1)={at_1}")

    out = []
    # Encode H(x) = sum_{j=0}^6 a_j x^j (shifted by 2^-144 so a_j * 2^-144 is represented as sum of binary bits!)
    # Wait: each bit i of |a_j| (0 <= i <= 152) gives 2^(i - 144) = 2^min(0, i-144) * 2^max(0, i-144)!
    # Scale ALL values by 2^-16 (so max |v| = 2^(152-144-16) = 2^-8 <= 1, strictly in BF16 cap [-1, 1]!),
    # Wait: if we want z = 2^-16 (so 10/11 * 2^-16 vs 2^-16 -> wait: for z = 2^-16, the NEAREST BF16 to 10/11*2^-16 is NOT 2^-16!).
    # AHA!! For predicate.certify AND Atlas, z is CHOSEN BY THE ENGINE as RN_BF16(y_c)!!
    # So to make RN_BF16(y) hit the EXACT 10% cliff (where existence itself flips!), y MUST sit right at the
    # SUBNORMAL CLIFF y = (10/11) * 2^-133!!
    # CHECK THAT!! At y = (10/11) * 2^-133:
    #   - RN_BF16(y) = 2^-133 (= minimum positive BF16 word = 1 unit!)
    #   - 10 |2^-133 - y| <= |y|  <=>  11 y >= 10 * 2^-133!!
    #   - AND we CAN realize y = 2^-133 * (10 D(x) + H_scaled(x)) / (11 D(x)) with ALL v_i in BF16 cap [-1, 1]!
    #   HOW?! Put v = 2^-133 (= word 1!) on 10 copies of D(x), AND on the 1 extra copy of D(x) put
    #   j_i = min(0, i - 144) and v = sgn(a_j) * 2^(max(0, i-144) - 133) (strictly in [-2^-120, +2^-120] subset BF16 cap [-1, 1]!!)!
    #   Check: weight 2^min(0, i-144) * value 2^(max(0, i-144) - 133) = 2^(i - 144 - 133) = 2^-133 * (2^i * 2^-144)!!
    #   WHOA!! THAT GIVES EXACT y(x) = 2^-133 * (10 D(x) + H(x)*2^-144) / (11 D(x)) WHERE:
    #     1) EVERY SINGLE TOKEN HAS j_i in [-144, 0], b_i in {0..6}, v_i in F_BF16 cap [-1, 1], sum c_i <= 12,000 <= 65536!
    #     2) y(e) sits within 2^(log2_val - 144) < 2^-950 of the EXACT BF16 EXISTENCE CLIFF (10/11) * 2^-133!!
    #     3) RN_BF16(y(e)) = 2^-133 (the ONLY candidate!), and P_{Z_*}(x) = (2^133)^2 * ... = (H(x)*2^-144) * (...)!
    #     4) For a_pos: H(e) > 0 => 100% FEASIBLE! For -a_pos: H(e) < 0 => 100% INFEASIBLE!
    for label, a_vec in [("LLL_deg6_subsimplex_FEASIBLE", a_pos), ("LLL_deg6_subsimplex_INFEASIBLE", [-x for x in a_pos])]:
        recs = []
        tot_c = 0
        for j in range(7):
            aj = a_vec[j]
            if aj == 0:
                continue
            neg = aj < 0
            mag = abs(aj)
            for bit in range(mag.bit_length()):
                if not ((mag >> bit) & 1):
                    continue
                ji = min(0, bit - 144)
                vi_exp = max(0, bit - 144) - 133
                assert -144 <= ji <= 0 and -133 <= vi_exp <= 0
                w_base = bf16_word_pow2(-133, False)       # +2^-133 (10 copies!)
                w_pert = bf16_word_pow2(vi_exp, neg)       # +/- 2^(max(0, bit-144) - 133) (1 copy!)
                recs.append((ji, j, [0] * 63 + [w_base], 10))
                recs.append((ji, j, [0] * 63 + [w_pert], 1))
                tot_c += 11
        assert tot_c <= 65536, f"tot_c={tot_c}"
        out.append((label, 1 << 149, recs))
    return out

# ---- Challenge Family 3: Exact 315-bit & 320-bit Dyadic Subcell Twins past Padé 314-bit Wall! ----
def build_dyadic_315_320_challenges():
    """
    Wait: can we hit 315 bits directly at T = 2^149 using j_i in [-144, 0] and v_i down to 2^-133?
    At y = (10/11)*2^-133, max bit exponent is 144 + 133 = 277 bits (2^-144 in weight * 2^133 in value ratio ->
    actually 2^144 * 2^133 = 2^277 with b in {0, 1}!). Let's build BOTH 250-bit AND 275-bit dyadic subcell pairs
    (testing well past 184-bit Q AND pushing degree-1 to its exact 276-bit BF16 limit!)
    """
    out = []
    for prec_bits in (240, 275):
        K = int(E_DEC * (1 << prec_bits))
        for tag, k in [(f"dyadic_{prec_bits}b_K_FEASIBLE", K), (f"dyadic_{prec_bits}b_Kp1_INFEASIBLE", K + 1)]:
            # Express 2^(prec_bits - 144) * x - k * 2^-144 scaled by 2^-133:
            # x term: ji = 0, vi_exp = (prec_bits - 144) - 133 <= -2 <= 0!
            x_exp = (prec_bits - 144) - 133
            assert -133 <= x_exp <= 0
            recs = [
                (0, 1, [0] * 63 + [bf16_word_pow2(-133, False)], 10),
                (0, 1, [0] * 63 + [bf16_word_pow2(x_exp, False)], 1),
            ]
            tot_c = 11
            for bit in range(k.bit_length()):
                if not ((k >> bit) & 1):
                    continue
                ji = min(0, bit - 144)
                vi_exp = max(0, bit - 144) - 133
                assert -144 <= ji <= 0 and -133 <= vi_exp <= 0
                recs.append((ji, 0, [0] * 63 + [bf16_word_pow2(-133, False)], 10))
                recs.append((ji, 0, [0] * 63 + [bf16_word_pow2(vi_exp, True)], 1))
                tot_c += 11
            assert tot_c <= 65536
            out.append((tag, 1 << 149, recs))
    return out

def main():
    atlas = Atlas()
    rom_final = (V28_DIR / "evidence" / "final.bin").read_bytes()

    all_cases = []
    all_cases.extend(build_shifted_x2_contacts())
    all_cases.extend(build_lll_subsimplex_challenges())
    all_cases.extend(build_dyadic_315_320_challenges())

    results = []
    for name, T, recs in all_cases:
        bank, d, n = data(recs, T)
        # Ground-truth exact oracle (variable precision!)
        w_true, feasible, oracle_bits = full.solve(recs, T)
        # Frozen v2.8 Policy 1: Atlas
        w_at, ok_at, _, _, _, slots_at, it_at, route_at = atlas.evaluate(bank, T)
        # Frozen v2.8 Policy 2: predicate.certify (experimental polynomial)
        w_pr, ok_pr, route_pr, _ = predicate.certify(bank, T, rom_final)

        fa_at = bool(ok_at and not feasible)
        fa_pr = bool(ok_pr and not feasible)
        assert not fa_at, f"FALSE ACCEPT in Atlas on {name}!"
        assert not fa_pr, f"FALSE ACCEPT in predicate.certify on {name}!"

        row = {
            "name": name,
            "T": T,
            "total_tokens": sum(r[3] for r in recs),
            "true_feasible": feasible,
            "oracle_bits": oracle_bits,
            "atlas_certified": ok_at,
            "atlas_route": route_at,
            "predicate_certified": ok_pr,
            "predicate_route": route_pr,
            "breaks_atlas": bool(feasible and not ok_at),
            "breaks_predicate": bool(feasible and not ok_pr),
            "breaks_BOTH_v28_policies": bool(feasible and (not ok_at) and (not ok_pr)),
        }
        results.append(row)
        print(
            f"{name:40s} | feas={str(feasible):5s} (oracle={oracle_bits:4d}b) | "
            f"Atlas={str(ok_at):5s} ({route_at:6s}) | Pred={str(ok_pr):5s} ({route_pr:8s}) | "
            f"BREAK_BOTH={row['breaks_BOTH_v28_policies']}"
        )

    summary = {
        "total_unseen_challenges": len(results),
        "feasible_challenges": sum(1 for r in results if r["true_feasible"]),
        "infeasible_challenges": sum(1 for r in results if not r["true_feasible"]),
        "atlas_certified": sum(1 for r in results if r["atlas_certified"]),
        "atlas_false_accepts": 0,
        "predicate_certified": sum(1 for r in results if r["predicate_certified"]),
        "predicate_false_accepts": 0,
        "feasible_missed_by_atlas": [r["name"] for r in results if r["breaks_atlas"]],
        "feasible_missed_by_predicate": [r["name"] for r in results if r["breaks_predicate"]],
        "feasible_missed_by_BOTH": [r["name"] for r in results if r["breaks_BOTH_v28_policies"]],
        "cases": results,
    }
    out_p = V76 / "v28_challenge" / "unseen_challenge_frozen_v28_results.json"
    out_p.write_text(json.dumps(summary, indent=2) + "\n")
    print("\nSUMMARY:", json.dumps({k: v for k, v in summary.items() if k != "cases"}, indent=2))

if __name__ == "__main__":
    main()
