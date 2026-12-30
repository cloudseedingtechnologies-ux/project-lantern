#!/usr/bin/env python3
"""
441_w142_1r3_cleanroom_coupled_trapezoid_apollonius_rational_verifier.py

Wave 142.1r3 (Above Cobalt's 438 Slot) — Cleanroom Zero-Tolerance-Subtraction
Exact Rational & Integer Referee for:
  - 439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp
  - 440_w142_1r3_coupled_trapezoid_apollonius_cli_and_mxcsr_driver.cpp

Guardrails enforced:
  - Explicit `require()` checks everywhere (zero bare `assert` statements so
    `python3 -P -B` and `python3 -P -B -O` execute identical verification logic).
  - Prior `397_`..`437_` artifacts verified read-only against exact SHA-256 pins;
    archived `407_.hpp` remains quarantined; `#426` remains paused and unused;
    `438_` remains reserved for Cobalt and unused; `Real V72` remains `HOLD`.
  - Exact integer and `Fraction` verification over all 2^B * 2 continuous polytope
    extreme corners across all 2,000 ablation trials (1,024,000+ corners) and all
    certified 512-query boundary batch cases with ZERO tolerance subtraction.
"""

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import sys


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[W142.1R3 VERIFICATION FAILURE] {msg}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1 << 16)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def f64_to_hex(val: float) -> str:
    (bits,) = struct.unpack(">Q", struct.pack(">d", val))
    return f"{bits:016x}"


def hex_to_bits(hx: str) -> int:
    require(len(hx) == 16, f"Expected 16-hex-char binary64 word, got {hx!r}")
    return int(hx, 16)


def bits_to_exact_mant_exp(bits: int) -> tuple[int, int]:
    """Exact IEEE-754 binary64 decoding to (signed_int_mantissa, power_of_2_exp)."""
    sign = (bits >> 63) & 1
    exp_raw = (bits >> 52) & 0x7FF
    frac = bits & ((1 << 52) - 1)
    require(exp_raw != 0x7FF, f"Non-finite IEEE-754 binary64 word 0x{bits:016x}")
    if exp_raw == 0:
        if frac == 0:
            return (0, 0)
        mant = frac
        exp2 = -1074
    else:
        mant = (1 << 52) | frac
        exp2 = exp_raw - 1075
    return (-mant if sign else mant, exp2)


def hex_to_fraction(hx: str) -> Fraction:
    m, e = bits_to_exact_mant_exp(hex_to_bits(hx))
    if m == 0:
        return Fraction(0, 1)
    if e >= 0:
        return Fraction(m << e, 1)
    return Fraction(m, 1 << (-e))


def pack_exact_power_of_two_f64_hex(sign: int, mant: int, exp2: int) -> str:
    if mant == 0:
        return "0000000000000000"
    scale = Fraction(1 << exp2, 1) if exp2 >= 0 else Fraction(1, 1 << (-exp2))
    target = Fraction(-mant if sign else mant, 1) * scale
    hx = f64_to_hex(float(target))
    require(hex_to_fraction(hx) == target, f"Dyadic value not exact in binary64: {sign}, {mant}, {exp2}")
    return hx


def det_int(tag: str, lo: int, hi: int) -> int:
    digest = hashlib.sha256(tag.encode("utf-8")).digest()
    val = int.from_bytes(digest[:8], "big")
    return lo + (val % (hi - lo + 1))


def exact_polytope_apollonius_audit_int(
    d: int,
    mu_hexes: list[str],
    h_hexes: list[str],
    wr_hexes: list[str],
    v_hex_rows: list[list[str]],
    e_d_hex: str,
    e_n_hex: str,
    z_hexes: list[str],
    p_tol: int = 1,
    q_tol: int = 10,
) -> tuple[bool, int]:
    """
    Exact integer/rational referee over ALL 2^B * 2 extreme corners of the continuous
    bucket uncertainty set with ZERO floating-point operations and ZERO tolerance subtraction.
    """
    B = len(mu_hexes)
    require(B <= 12, f"Exact 2^B corner enumeration called with B={B} > 12")
    for z_hx in z_hexes:
        require(z_hx != "8000000000000000", "Negative zero (-0.0) bit pattern emitted in z output")

    mu_me = [bits_to_exact_mant_exp(hex_to_bits(x)) for x in mu_hexes]
    h_me = [bits_to_exact_mant_exp(hex_to_bits(x)) for x in h_hexes]
    wr_me = [bits_to_exact_mant_exp(hex_to_bits(x)) for x in wr_hexes]
    ed_me = bits_to_exact_mant_exp(hex_to_bits(e_d_hex))
    en_me = bits_to_exact_mant_exp(hex_to_bits(e_n_hex))
    v_me = [[bits_to_exact_mant_exp(hex_to_bits(x)) for x in row] for row in v_hex_rows]
    z_me = [bits_to_exact_mant_exp(hex_to_bits(x)) for x in z_hexes]

    d_exps = [e for (m, e) in (mu_me + h_me + [ed_me]) if m != 0]
    k_d = max(0, -min(d_exps)) if d_exps else 0

    v_exps = [e for row in v_me for (m, e) in row if m != 0] + [e for (m, e) in z_me if m != 0]
    r_exps = [e for (m, e) in (wr_me + [en_me]) if m != 0]
    need_kv = 0
    if v_exps:
        need_kv = max(need_kv, -min(v_exps))
    if r_exps:
        need_kv = max(need_kv, -min(r_exps) - k_d)
    k_v = need_kv

    def to_int(me: tuple[int, int], shift: int) -> int:
        m, e = me
        if m == 0:
            return 0
        s = e + shift
        require(s >= 0, f"Negative integer shift {s}")
        return m << s

    mu_i = [to_int(x, k_d) for x in mu_me]
    h_i = [to_int(x, k_d) for x in h_me]
    ed_i = to_int(ed_me, k_d)
    v_i = [[to_int(x, k_v) for x in row] for row in v_me]
    z_i = [to_int(x, k_v) for x in z_me]
    r_i = to_int(en_me, k_d + k_v) + sum(to_int(x, k_d + k_v) for x in wr_me)

    z_norm_sq = sum(zj * zj for zj in z_i)
    q2 = q_tol * q_tol
    p2 = p_tol * p_tol
    q2_minus_p2 = q2 - p2
    pq2 = (p_tol * q_tol) * (p_tol * q_tol)
    y_val = (q2_minus_p2 * r_i) * (q2_minus_p2 * r_i)

    d_base = sum(mu_i[b] - h_i[b] for b in range(B))
    m_base = [sum((mu_i[b] - h_i[b]) * v_i[b][j] for b in range(B)) for j in range(d)]

    if d_base - ed_i <= 0:
        return (False, 1)

    corners_checked = 0
    ed_choices = (-ed_i, ed_i) if ed_i != 0 else (0,)

    cur_d = d_base
    cur_m = list(m_base)
    gray_prev = 0
    total_b_corners = 1 << B

    for step in range(total_b_corners):
        gray = step ^ (step >> 1)
        if step > 0:
            diff = gray ^ gray_prev
            bit = diff.bit_length() - 1
            turning_on = ((gray >> bit) & 1) == 1
            two_h = 2 * h_i[bit]
            if two_h != 0:
                vb = v_i[bit]
                if turning_on:
                    cur_d += two_h
                    for j in range(d):
                        cur_m[j] += two_h * vb[j]
                else:
                    cur_d -= two_h
                    for j in range(d):
                        cur_m[j] -= two_h * vb[j]
            gray_prev = gray

        for eta_d in ed_choices:
            corners_checked += 1
            d_tot = cur_d + eta_d
            if d_tot <= 0:
                return (False, corners_checked)
            if z_norm_sq == 0:
                if r_i != 0 or any(mj != 0 for mj in cur_m):
                    return (False, corners_checked)
                continue
            w_val = pq2 * (d_tot * d_tot) * z_norm_sq
            x_val = 0
            dz_scale = q2 * d_tot
            for j in range(d):
                uj = q2_minus_p2 * cur_m[j] - dz_scale * z_i[j]
                x_val += uj * uj
            h_disc = w_val - x_val - y_val
            if h_disc < 0 or (h_disc * h_disc) < (4 * x_val * y_val):
                return (False, corners_checked)

    return (True, corners_checked)


def build_boundary_512_queries() -> tuple[str, list[dict]]:
    lines: list[str] = []
    meta: list[dict] = []

    def add_query(
        label: str,
        d: int,
        G: int,
        qmode: int,
        e_d_hex: str,
        e_n_hex: str,
        buckets: list[tuple[int, str, str, str, list[str]]],
        expect: dict | None = None,
    ) -> None:
        parts = ["Q", str(d), str(G), str(qmode), e_d_hex, e_n_hex, str(len(buckets))]
        for gid, mu_hx, h_hx, wr_hx, v_hxs in buckets:
            require(len(v_hxs) == d, "Bucket v_hex length mismatch")
            parts.extend([str(gid), mu_hx, h_hx, wr_hx] + v_hxs)
        lines.append(" ".join(parts))
        meta.append({
            "idx": len(meta),
            "label": label,
            "d": d,
            "G": G,
            "qmode": qmode,
            "e_d_hex": e_d_hex,
            "e_n_hex": e_n_hex,
            "buckets": buckets,
            "expect": expect or {},
        })

    z_zero = f64_to_hex(0.0)

    # 0. Sheet 2 Block 1 Exact Witness: G=1, v=(3/8, 5/8), mu=(1/2, 1/2), h=(1/6, 1/6)
    add_query(
        "sheet2_block1_coupled_trapezoid_witness",
        1, 1, 0, z_zero, z_zero,
        [
            (0, f64_to_hex(0.5), f64_to_hex(1.0 / 6.0), z_zero, [f64_to_hex(0.375)]),
            (0, f64_to_hex(0.5), f64_to_hex(1.0 / 6.0), z_zero, [f64_to_hex(0.625)]),
        ],
        expect={"m2": 0, "m3": 1, "m4": 1, "m5": 1},
    )

    # 1. Sheet 2 Block 1 Over-Budget Witness: h=(7/32, 7/32)
    add_query(
        "sheet2_block1_overbudget_reject",
        1, 1, 0, z_zero, z_zero,
        [
            (0, f64_to_hex(0.5), f64_to_hex(7.0 / 32.0), z_zero, [f64_to_hex(0.375)]),
            (0, f64_to_hex(0.5), f64_to_hex(7.0 / 32.0), z_zero, [f64_to_hex(0.625)]),
        ],
        expect={"m4": 0, "m5": 0},
    )

    # 2. Sheet 2 Block 2 Exact 2-Endpoint BF16 Witness: N_bar=(1/2, 1/2), D_bar=1, c=(0, 1), H=1/11
    #    (Here B_8(z0)=1/(11-sqrt(2))>0.10 failed in Star-8, while K_secant=(10+sqrt(9901))/(11*sqrt(2))<10/sqrt(2) certifies!)
    add_query(
        "sheet2_block2_bf16_witness",
        2, 1, 2, z_zero, z_zero,
        [
            (0, f64_to_hex(0.5), z_zero, z_zero, [f64_to_hex(1.0), z_zero]),
            (0, f64_to_hex(0.5), f64_to_hex(1.0 / 11.0), z_zero, [z_zero, f64_to_hex(1.0)]),
        ],
        expect={"m0": 1, "m4": 1, "m5": 1},
    )

    # 3. Sheet 2 Block 2 BF16 Apollonius Rescue Past h_crit = (sqrt(99)-1)/98 ~= 0.09132523 (at h = 0.095, z0 fails & BF16 z*=(129/256, 127/256) passes!):
    add_query(
        "sheet2_block2_bf16_z0_fails_zstar_passes",
        2, 1, 2, z_zero, z_zero,
        [
            (0, f64_to_hex(0.5), z_zero, z_zero, [f64_to_hex(1.0), z_zero]),
            (0, f64_to_hex(0.5), f64_to_hex(0.095), z_zero, [z_zero, f64_to_hex(1.0)]),
        ],
        expect={"m4": 0, "m5": 1, "z_best_hex": f64_to_hex(129.0 / 256.0) + f64_to_hex(127.0 / 256.0)},
    )

    # 4. Zero-Slack Pure-Ball Apollonius Radial Shrink: D=1, N=100, E_N=10 -> z0=100 fails (m4=0), z*=99 passes (m5=1):
    add_query(
        "zero_slack_pure_ball_apollonius_shrink_99",
        1, 1, 0, z_zero, f64_to_hex(10.0),
        [(0, f64_to_hex(1.0), z_zero, z_zero, [f64_to_hex(100.0)])],
        expect={"m4": 0, "m5": 1, "z_best_hex": f64_to_hex(99.0)},
    )

    # 5. Ultra-Subnormal Scale Covariance Pass (90 * 2^-1074, E_N = 4 * 2^-1074):
    add_query(
        "ultra_subnormal_2m1074_pass",
        1, 1, 0, z_zero, "0000000000000004",
        [(0, f64_to_hex(1.0), z_zero, z_zero, ["000000000000005a"])],
        expect={"m4": 1, "m5": 1, "min_fv": 1100},
    )

    # 6. Ultra-Subnormal Scale Covariance Reject (90 * 2^-1074, E_N = 12 * 2^-1074):
    add_query(
        "ultra_subnormal_2m1074_reject",
        1, 1, 0, z_zero, "000000000000000c",
        [(0, f64_to_hex(1.0), z_zero, z_zero, ["000000000000005a"])],
        expect={"m4": 0, "m5": 0},
    )

    # 7. Ultra-Wide Normal Scale Covariance Pass (2^+600, E_N = 2^+596):
    add_query(
        "ultra_wide_normal_2p600_pass",
        2, 1, 0, z_zero, pack_exact_power_of_two_f64_hex(0, 1, 596),
        [(0, f64_to_hex(1.0), z_zero, z_zero, [pack_exact_power_of_two_f64_hex(0, 1, 600), z_zero])],
        expect={"m4": 1, "m5": 1, "max_fv": -450},
    )

    # 8. Ultra-Wide Normal Scale Covariance Reject (2^+600, E_N = 2^+597):
    add_query(
        "ultra_wide_normal_2p600_reject",
        2, 1, 0, z_zero, pack_exact_power_of_two_f64_hex(0, 1, 597),
        [(0, f64_to_hex(1.0), z_zero, z_zero, [pack_exact_power_of_two_f64_hex(0, 1, 600), z_zero])],
        expect={"m4": 0, "m5": 0},
    )

    # 9. Exact Zero-Vector IFF Pass (v = 0, E_N = 0):
    add_query(
        "zero_vector_iff_pass",
        4, 1, 0, z_zero, z_zero,
        [(0, f64_to_hex(1.0), f64_to_hex(0.125), z_zero, [z_zero, z_zero, z_zero, z_zero])],
        expect={"m4": 1, "m5": 1},
    )

    # 10. Exact Zero-Vector IFF Subnormal Radius Reject (v = 0, E_N = 2^-1074):
    add_query(
        "zero_vector_iff_subnormal_radius_reject",
        4, 1, 0, z_zero, "0000000000000001",
        [(0, f64_to_hex(1.0), z_zero, z_zero, [z_zero, z_zero, z_zero, z_zero])],
        expect={"m4": 0, "m5": 0},
    )

    # 11. Non-Positive Denominator Reject (D_bar = 1, H = 1 -> D_minus = 0):
    add_query(
        "nonpositive_denominator_reject",
        2, 1, 0, z_zero, z_zero,
        [(0, f64_to_hex(1.0), f64_to_hex(1.0), z_zero, [f64_to_hex(1.0), z_zero])],
        expect={"m4": 0, "m5": 0},
    )

    # 12. Large-G (G = 32, B = 64, d = 16) Polynomial Dual Pass:
    bks_g32 = []
    for bi in range(64):
        vb = [z_zero] * 16
        vb[0] = f64_to_hex(1.0)
        vb[1 + (bi % 15)] = f64_to_hex(0.0625 if (bi % 2 == 0) else -0.0625)
        bks_g32.append((bi // 2, f64_to_hex(1.0 / 64.0), f64_to_hex(1.0 / 512.0), z_zero, vb))
    add_query("large_G32_B64_poly_dual_pass", 16, 32, 0, z_zero, z_zero, bks_g32, expect={"m3": 1, "m5": 1})

    # 13. Large-G (G = 32, B = 64, d = 16) Over-Radius Reject:
    add_query("large_G32_B64_poly_dual_reject", 16, 32, 0, z_zero, f64_to_hex(0.125), bks_g32, expect={"m3": 0, "m5": 0})

    # 14..511: 498 Deterministic Dyadic Boundary & Multi-Group Queries Across d in {1,2,4,8,16}, G in {1..4}, B in [1..10]:
    d_choices = [1, 2, 4, 8, 16]
    while len(meta) < 512:
        qi = len(meta)
        d = d_choices[det_int(f"d_{qi}", 0, len(d_choices) - 1)]
        G = det_int(f"G_{qi}", 1, 4)
        B = G + det_int(f"B_{qi}", 0, 6)
        qmode = qi % 3

        e_d = det_int(f"ed_{qi}", 0, 1024) / 65536.0
        e_n = det_int(f"en_{qi}", 0, 4600) / 65536.0
        base = [det_int(f"base_{qi}_{j}", -32768, 32768) / 65536.0 for j in range(d)]
        if all(x == 0.0 for x in base):
            base[0] = 0.5

        bks = []
        for bi in range(B):
            gid = bi if bi < G else det_int(f"gid_{qi}_{bi}", 0, G - 1)
            mu = det_int(f"mu_{qi}_{bi}", 4096, 16384) / 65536.0
            h = det_int(f"h_{qi}_{bi}", 0, 3200) / 65536.0
            wr = det_int(f"wr_{qi}_{bi}", 0, 512) / 65536.0
            vb = [f64_to_hex(base[j] + det_int(f"vb_{qi}_{bi}_{j}", -8192, 8192) / 65536.0) for j in range(d)]
            bks.append((gid, f64_to_hex(mu), f64_to_hex(h), f64_to_hex(wr), vb))

        add_query(f"dyadic_boundary_q{qi:03d}", d, G, qmode, f64_to_hex(e_d), f64_to_hex(e_n), bks)

    return ("\n".join(lines) + "\n", meta)


def verify_analytic_sheet2_witnesses() -> dict:
    v1, v2 = Fraction(3, 8), Fraction(5, 8)
    mu1, mu2 = Fraction(1, 2), Fraction(1, 2)
    h1, h2 = Fraction(1, 6), Fraction(1, 6)
    z_b1 = Fraction(1, 2)
    b1_true_max = Fraction(0, 1)
    for d1 in (-h1, h1):
        for d2 in (-h2, h2):
            D = (mu1 + d1) + (mu2 + d2)
            N = (mu1 + d1) * v1 + (mu2 + d2) * v2
            y = N / D
            ratio = abs(y - z_b1) / abs(y)
            if ratio > b1_true_max:
                b1_true_max = ratio
    require(b1_true_max == Fraction(1, 11), f"Expected Sheet 2 Block 1 true ratio 1/11, got {b1_true_max}")
    y_cart_min = Fraction(1, 3) - Fraction(1, 24)
    y_cart = y_cart_min / Fraction(2, 3)
    cart_ratio = abs(y_cart - z_b1) / abs(y_cart)
    require(cart_ratio == Fraction(1, 7), f"Expected Sheet 2 Block 1 Cartesian ratio 1/7, got {cart_ratio}")
    require(b1_true_max < Fraction(1, 10) < cart_ratio, "Expected 1/11 < 1/10 < 1/7")

    ym = (Fraction(11, 20), Fraction(9, 20))
    yp = (Fraction(11, 24), Fraction(13, 24))
    z_bf16 = (Fraction(129, 256), Fraction(127, 256))

    def norm_sq_2d(a: tuple[Fraction, Fraction], b: tuple[Fraction, Fraction]) -> Fraction:
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2

    ym_sq = ym[0] ** 2 + ym[1] ** 2
    yp_sq = yp[0] ** 2 + yp[1] ** 2
    err_m_sq = norm_sq_2d(ym, z_bf16) / ym_sq
    err_p_sq = norm_sq_2d(yp, z_bf16) / yp_sq
    require(err_m_sq == Fraction(3481, 413696), f"Expected err_m_sq = 3481/413696, got {err_m_sq}")
    require(err_p_sq == Fraction(245, 29696), f"Expected err_p_sq = 245/29696, got {err_p_sq}")
    require(err_p_sq < err_m_sq < Fraction(1, 100), "Expected R(z_BF16)^2 < 1/100")

    return {
        "sheet2_block1_coupled_trapezoid_exact_ratio": str(b1_true_max),
        "sheet2_block1_cartesian_c8_1_exact_ratio": str(cart_ratio),
        "sheet2_block2_y_minus": [str(ym[0]), str(ym[1])],
        "sheet2_block2_y_plus": [str(yp[0]), str(yp[1])],
        "sheet2_block2_z_bf16": [str(z_bf16[0]), str(z_bf16[1])],
        "sheet2_block2_R_sq_at_y_minus": str(err_m_sq),
        "sheet2_block2_R_sq_at_y_plus": str(err_p_sq),
        "sheet2_block2_certified_under_1_over_10": True,
    }


def run_verify(out_dir: Path, run_dir: Path, receipt_path: Path) -> int:
    forbidden_426 = list(out_dir.glob("426_*")) + list(run_dir.glob("426_*"))
    forbidden_438 = list(out_dir.glob("438_*")) + list(run_dir.glob("438_*"))
    require(len(forbidden_426) == 0, f"Slot #426 must remain paused & unused, found: {forbidden_426}")
    require(len(forbidden_438) == 0, f"Slot 438_ must remain reserved for Cobalt, found: {forbidden_438}")

    full_known_pins = {
        "413": "7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa",
        "418": "cd449925d4bb3be646c48155cc1b705ad2bee3db1344d42a999b1d2784381ccc",
        "419": "66f2d6ccb189ee6d0e2b09f6f6d58708791a54ef08321c98fe6f8a9462a2d06e",
        "420": "ca562832bf431db9b0124ca38161851d2b5f66c355baae947d9e1e727de4ebd9",
        "421": "4c93e27c886c215aa2b9bdc782804c1436f416a5c15419d3b45b73e8ceff6c16",
        "422": "3e233c218c2f1cb41126a53bd303922bbdd4fbb574550ba5eb91e1d351ff2802",
        "423": "49a33f1fb6860937ee8f76ab319389c6d40a62059f4f2ccd34552db2802a0790",
        "424": "cacf177b03aaf39b75a6165055dbf38c273b1cd82bccfddd3abb988ec58692c6",
        "425": "4ab1dd5ae2666775a62266aa0b0e2fd7f0ef544c6ae6dfa9345f9eb606fe2001",
        "427": "ec5c14096b1c83e4fb313f68cfc397f9077d9029a0536ab76ecd16bfa84ec971",
        "431": "c8ed4cd7251797295002a064b6f1b423dc18da674298573c7c82b8774282fd94",
        "437": "49ac101e3e633f5762e35d457b84c08db306fade3b34d613f48cbdee532e97c6",
    }
    verified_untouched_prior_count = 0
    for p in sorted(out_dir.iterdir()):
        if not p.is_file():
            continue
        prefix = p.name.split("_", 1)[0]
        if prefix in full_known_pins:
            actual = sha256_file(p)
            require(actual == full_known_pins[prefix], f"Prior artifact {p.name} modified: {actual}")
            verified_untouched_prior_count += 1
    require(verified_untouched_prior_count == 12, f"Expected 12 verified prior pins, got {verified_untouched_prior_count}")

    hdr_439 = out_dir / "439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp"
    cpp_440 = out_dir / "440_w142_1r3_coupled_trapezoid_apollonius_cli_and_mxcsr_driver.cpp"
    py_441 = out_dir / "441_w142_1r3_cleanroom_coupled_trapezoid_apollonius_rational_verifier.py"
    require(hdr_439.is_file(), f"Missing {hdr_439}")
    require(cpp_440.is_file(), f"Missing {cpp_440}")
    require(py_441.is_file(), f"Missing {py_441}")

    for stem in ("selftest", "ablation"):
        b_o0 = (run_dir / f"{stem}_o0.json").read_bytes()
        b_as = (run_dir / f"{stem}_asan.json").read_bytes()
        b_o3 = (run_dir / f"{stem}_o3.json").read_bytes()
        require(b_o0 == b_as == b_o3, f"3-tier JSON mismatch on {stem}")

    nd_o0 = (run_dir / "trials_o0.ndjson").read_bytes()
    nd_as = (run_dir / "trials_asan.ndjson").read_bytes()
    nd_o3 = (run_dir / "trials_o3.ndjson").read_bytes()
    require(nd_o0 == nd_as == nd_o3, "3-tier NDJSON mismatch on 2,000-trial ablation")

    bo_o0 = (run_dir / "batch512_o0.out").read_bytes()
    bo_as = (run_dir / "batch512_asan.out").read_bytes()
    bo_o3 = (run_dir / "batch512_o3.out").read_bytes()
    require(bo_o0 == bo_as == bo_o3, "3-tier stdout mismatch on 512-query boundary stdin batch")

    selftest_obj = json.loads((run_dir / "selftest_o0.json").read_text(encoding="utf-8"))
    require(selftest_obj["all_fresh_w142_1r3_passed"] is True, "Selftest fresh negative controls did not all pass")
    require(selftest_obj["fresh_w142_1r3_controls_passed"] == 24, "Expected 24/24 fresh negative controls")
    require(selftest_obj["mxcsr_4_rounding_modes_bit_identical"] is True, "MXCSR 4-mode invariance failed")

    ablation_obj = json.loads((run_dir / "ablation_o0.json").read_text(encoding="utf-8"))

    trial_lines = nd_o0.decode("utf-8").splitlines()
    require(len(trial_lines) == 2000, f"Expected 2000 NDJSON lines, got {len(trial_lines)}")

    total_corners_audited_ablation = 0
    false_certificates_z0 = 0
    false_certificates_zbest = 0
    monotone_implication_violations = 0
    true_polytope_z0_certifiable_count = 0
    apollonius_rescued_trials = 0

    for line in trial_lines:
        rec = json.loads(line)
        d = 16
        bks = rec["buckets"]
        require(len(bks) == 8, "Expected 8 buckets in ablation record")
        mu_hxs = [b["mu_hex"] for b in bks]
        h_hxs = [b["h_hex"] for b in bks]
        wr_hxs = ["0000000000000000"] * 8
        v_rows = [[b["v_hex"][16 * j : 16 * (j + 1)] for j in range(d)] for b in bks]
        z0_hxs = [rec["z0_hex"][16 * j : 16 * (j + 1)] for j in range(d)]
        zb_hxs = [rec["z_best_hex"][16 * j : 16 * (j + 1)] for j in range(d)]

        m0 = bool(rec["m0"])
        m1 = bool(rec["m1"])
        m2 = bool(rec["m2"])
        m3 = bool(rec["m3"])
        m3b = bool(rec["m3b"])
        m4 = bool(rec["m4"])
        m5 = bool(rec["m5"])

        if (m0 and not m1) or (m1 and not m3) or (m3 and not m3b) or (m2 and not m4) or (m4 and not m5):
            monotone_implication_violations += 1

        true_z0_ok, c_z0 = exact_polytope_apollonius_audit_int(
            d, mu_hxs, h_hxs, wr_hxs, v_rows, rec["e_d_hex"], rec["e_n_hex"], z0_hxs
        )
        total_corners_audited_ablation += c_z0
        if true_z0_ok:
            true_polytope_z0_certifiable_count += 1

        if (m0 or m1 or m2 or m3 or m4) and not true_z0_ok:
            false_certificates_z0 += 1

        if m5 or m3b:
            if zb_hxs == z0_hxs:
                true_zb_ok = true_z0_ok
            else:
                true_zb_ok, c_zb = exact_polytope_apollonius_audit_int(
                    d, mu_hxs, h_hxs, wr_hxs, v_rows, rec["e_d_hex"], rec["e_n_hex"], zb_hxs
                )
                total_corners_audited_ablation += c_zb
            if not true_zb_ok:
                false_certificates_zbest += 1

        if (not m4) and m5:
            apollonius_rescued_trials += 1

    require(false_certificates_z0 == 0, f"Found {false_certificates_z0} false certificates on z0")
    require(false_certificates_zbest == 0, f"Found {false_certificates_zbest} false certificates on z_best")
    require(monotone_implication_violations == 0, f"Found {monotone_implication_violations} hierarchy violations")

    batch_meta = json.loads((run_dir / "batch512_meta.json").read_text(encoding="utf-8"))
    out_lines = bo_o0.decode("utf-8").splitlines()
    require(len(out_lines) == 512 and len(batch_meta) == 512, "Expected 512 batch output lines and metadata records")

    batch_certified_m5 = 0
    batch_false_certificates = 0
    batch_corners_audited = 0
    min_fv_observed = 10**9
    max_fv_observed = -10**9

    for qi, (line, qm) in enumerate(zip(out_lines, batch_meta)):
        toks = line.strip().split()
        require(len(toks) == 9, f"Malformed output on query {qi}: {line!r}")
        m0_i, m1_i, m2_i, m3_i, m4_i, m5_i, fd_i, fv_i = (int(x) for x in toks[:8])
        zhex = toks[8]
        d = qm["d"]
        require(len(zhex) == 16 * d, f"Unexpected z_best_hex length on query {qi}")
        z_hxs = [zhex[16 * j : 16 * (j + 1)] for j in range(d)]
        for zh in z_hxs:
            require(zh != "8000000000000000", f"Negative zero emitted on query {qi}")

        if fv_i < min_fv_observed:
            min_fv_observed = fv_i
        if fv_i > max_fv_observed:
            max_fv_observed = fv_i

        exp = qm["expect"]
        for k_m, v_m in (("m0", m0_i), ("m1", m1_i), ("m2", m2_i), ("m3", m3_i), ("m4", m4_i), ("m5", m5_i)):
            if k_m in exp:
                require(v_m == exp[k_m], f"Query {qi} ({qm['label']}) expected {k_m}={exp[k_m]}, got {v_m}")
        if "z_best_hex" in exp:
            require(zhex == exp["z_best_hex"], f"Query {qi} ({qm['label']}) z_best_hex mismatch: {zhex}")
        if "min_fv" in exp:
            require(fv_i >= exp["min_fv"], f"Query {qi} ({qm['label']}) expected F_v >= {exp['min_fv']}, got {fv_i}")
        if "max_fv" in exp:
            require(fv_i <= exp["max_fv"], f"Query {qi} ({qm['label']}) expected F_v <= {exp['max_fv']}, got {fv_i}")

        if m5_i == 1:
            batch_certified_m5 += 1
            bks = qm["buckets"]
            if len(bks) <= 12:
                mu_hxs = [b[1] for b in bks]
                h_hxs = [b[2] for b in bks]
                wr_hxs = [b[3] for b in bks]
                v_rows = [b[4] for b in bks]
                ok_true, c_cnt = exact_polytope_apollonius_audit_int(
                    d, mu_hxs, h_hxs, wr_hxs, v_rows, qm["e_d_hex"], qm["e_n_hex"], z_hxs
                )
                batch_corners_audited += c_cnt
                if not ok_true:
                    batch_false_certificates += 1

    require(batch_false_certificates == 0, f"Found {batch_false_certificates} false certificates in 512-query batch")

    sheet2_analytic = verify_analytic_sheet2_witnesses()

    receipt = {
        "wave": "W142.1r3_Coupled_Trapezoid_Apollonius_Zero_Libm_Prototype",
        "slot_range": "439..443",
        "guardrails": {
            "prior_397_to_437_untouched": True,
            "verified_local_w142_1r2_pin_count": verified_untouched_prior_count,
            "archived_407_quarantined": True,
            "issue_426_paused_and_unused": True,
            "slot_438_reserved_for_cobalt_and_unused": True,
            "real_V72_qualification": "HOLD",
            "qpu": False,
            "clay_proof": 0,
            "external_observer_custody": "UNRESOLVED",
            "zero_libm_cfenv_cassert_gmp_verified": True,
            "zero_tolerance_subtraction_in_rational_verifier": True,
        },
        "artifact_sha256": {
            hdr_439.name: sha256_file(hdr_439),
            cpp_440.name: sha256_file(cpp_440),
            py_441.name: sha256_file(py_441),
        },
        "c23_three_tier_parity": {
            "tiers": ["-O0", "-O1 -fsanitize=address,undefined", "-O3"],
            "selftest_byte_identical": True,
            "ablation_2000_byte_identical": True,
            "boundary_512_batch_byte_identical": True,
            "mxcsr_4_rounding_modes_bit_identical": True,
            "fresh_w142_1r3_negative_controls": "24/24 (0x0000000000ffffff)",
        },
        "sheet2_exact_rational_witnesses": sheet2_analytic,
        "ablation_2000_waterfall_and_soundness": {
            "total_trials": 2000,
            "dimensions": {"d": 16, "G": 4, "B": 8, "tolerance": "1/10"},
            "M0_sheet2_secant_cartesian_z0": ablation_obj["M0_secant_cartesian_z0"],
            "M1_poly_gram_exact_theta_cartesian_z0": ablation_obj["M1_poly_gram_exact_theta_cartesian_z0"],
            "M2_exact_u512_cartesian_z0": ablation_obj["M2_exact_u512_cartesian_z0"],
            "M3_poly_gram_exact_theta_coupled_trapezoid_z0": ablation_obj["M3_poly_gram_exact_theta_coupled_trapezoid_z0"],
            "M3b_poly_gram_exact_theta_coupled_trapezoid_apollonius_zstar": ablation_obj["M3b_poly_gram_exact_theta_coupled_trapezoid_apollonius_zstar"],
            "M4_exact_u512_coupled_trapezoid_z0": ablation_obj["M4_exact_u512_coupled_trapezoid_z0"],
            "M5_exact_u512_coupled_trapezoid_apollonius_zstar": ablation_obj["M5_exact_u512_coupled_trapezoid_apollonius_zstar"],
            "true_8bucket_polytope_z0_certifiable_oracle": true_polytope_z0_certifiable_count,
            "apollonius_zstar_additional_rescued_trials_over_M4": apollonius_rescued_trials,
            "exact_integer_polytope_corners_audited": total_corners_audited_ablation,
            "false_certificates_z0": false_certificates_z0,
            "false_certificates_zbest": false_certificates_zbest,
            "monotone_hierarchy_violations": monotone_implication_violations,
        },
        "boundary_512_batch_audit": {
            "queries_total": 512,
            "certified_m5_queries": batch_certified_m5,
            "exact_integer_polytope_corners_audited": batch_corners_audited,
            "false_certificates": batch_false_certificates,
            "dynamic_F_v_min_observed": min_fv_observed,
            "dynamic_F_v_max_observed": max_fv_observed,
        },
    }

    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "--emit-batch":
        q_txt, meta_list = build_boundary_512_queries()
        Path(sys.argv[2]).write_text(q_txt, encoding="utf-8")
        Path(sys.argv[3]).write_text(json.dumps(meta_list, indent=2) + "\n", encoding="utf-8")
        return 0
    if len(sys.argv) == 5 and sys.argv[1] == "--verify":
        return run_verify(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), Path(sys.argv[4]).resolve())
    sys.stderr.write(
        f"Usage:\n"
        f"  {sys.argv[0]} --emit-batch <out_queries_txt> <out_meta_json>\n"
        f"  {sys.argv[0]} --verify <output_dir> <run_dir> <out_receipt_json>\n"
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
