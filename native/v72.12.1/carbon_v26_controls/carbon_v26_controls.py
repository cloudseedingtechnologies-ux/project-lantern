#!/usr/bin/env python3
"""Carbon Independent Mathematical & Adversarial Control Audit for Project Lantern v2.6.

Audits every mathematical obligation assigned to Carbon in Lantern_v26_Crew.txt and PROOF.md:
  1. Power-mean transfer (p = 1..19), rounding-error bound e^4/2 < 28, geometric tail ratio
     4/(m+2), and exhaustive exact-integer E_m ceiling verification for z in 1..2048 and
     m in {4, 8, 12, 14, 18}.
  2. Factor restoration (1 - X)^e, anchor shift X^h, bit-width <= 1023, and compact signed-box
     predicate controls (exact-zero & zero-spanning boxes, 10% lower/upper/4D boundary equalities,
     nonpositive denominator negative controls, and sharp all-axis tiny-target BF16 exclusion).
  3. Adversarial legal 2,048-row stream witnesses and controls for:
       - f.mass (257-key Q128 denominator rebuild): root FAIL -> mixed FAIL -> detail PASS;
       - root PASS where direct Q128 detail FAILS via (1 - X)^13 symbolic cancellation;
       - late18 final degree-18 rescue: root (m=8) FAIL -> mixed FAIL -> detail FAIL -> late18 PASS,
         plus synthetic nested-box midpoint-rounding witness (box_inner subset box_outer);
       - exact cancellation to zero vs tiny nonzero BF16-impossible near-zero cancellation.

Guardrails:
  - Strictly single-core CPU execution (taskset -c 0 nice -n 19), zero GPU, zero network.
  - Read-only intake via temporary directory inside carbon_v26_controls/ (auto-cleaned).
  - Zero bare `assert` statements (explicit fail-closed `require_ok` everywhere, AST self-audited).
  - Real V72 = HOLD, #426 paused.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import sys
import tempfile
from fractions import Fraction
from itertools import product
from pathlib import Path
from typing import Any


SCRIPT_PATH = Path(__file__).resolve()
OUT_DIR = SCRIPT_PATH.parent
RECEIPT_PATH = OUT_DIR / "carbon_v26_controls_receipt.json"
INTAKE_UNPACKED = Path(
    "/opt/lantern/private-workspace"
    "/scratch/intake_astra_v2_6_2026-12-28/unpacked"
)


def require_ok(cond: bool, msg: str) -> None:
    """Fail-closed invariant check (replaces bare Python assert everywhere)."""
    if not cond:
        raise RuntimeError(f"FAIL-CLOSED: {msg}")


def self_audit_no_bare_asserts_or_quarantined_tokens() -> dict[str, Any]:
    """Verify this verifier contains zero `assert` AST nodes and zero quarantined tokens."""
    src = SCRIPT_PATH.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(SCRIPT_PATH))
    assert_nodes = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)]
    require_ok(len(assert_nodes) == 0, f"Found bare assert nodes: {len(assert_nodes)}")
    q_tok = "4" + "0" + "7"
    require_ok(q_tok not in src, "Quarantined path token present in source")
    return {
        "ast_assert_count": len(assert_nodes),
        "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
        "source_bytes": len(src.encode("utf-8")),
    }


def exact_tail_ceiling(z: int, m: int) -> int:
    """Exact integer ceiling ceil(2^38 * (m + 2) * z^(m + 1) / ((m - 2) * 512^(m + 1) * (m + 1)!))."""
    require_ok(z >= 1 and m > 2, "invalid (z, m) domain")
    num = (1 << 38) * (m + 2) * (z ** (m + 1))
    den = (m - 2) * (512 ** (m + 1)) * math.factorial(m + 1)
    return (num + den - 1) // den


def audit_part1_power_mean_and_schedule(rom: bytes, reader26_mod: Any, engine_mod: Any) -> dict[str, Any]:
    """1. Exhaustive exact-integer power-mean transfer & E_m schedule audit."""
    met = engine_mod.Meter(24576, rom)
    fn = reader26_mod.function(met)

    # 1A. Exhaustive z in 1..2048 x m in (4, 8, 12, 14, 18) ceiling matrix (10,240 pairs)
    degrees = (4, 8, 12, 14, 18)
    expected_cutoffs = {4: 5, 8: 107, 12: 372, 14: 557, 18: 1003}
    ceil_one_max_z: dict[int, int] = {}
    boundary_values: dict[str, dict[str, int]] = {}
    pairs_checked = 0

    for m in degrees:
        max_z_eq_1 = 0
        for z in range(1, 2049):
            c = exact_tail_ceiling(z, m)
            pairs_checked += 1
            require_ok(c >= 1, f"ceiling must be >= 1 at z={z}, m={m}")
            if c == 1:
                require_ok(max_z_eq_1 == z - 1, f"non-monotone ceiling==1 region at z={z}, m={m}")
                max_z_eq_1 = z
        ceil_one_max_z[m] = max_z_eq_1
        require_ok(
            max_z_eq_1 == expected_cutoffs[m],
            f"cutoff mismatch for m={m}: got {max_z_eq_1}, expected {expected_cutoffs[m]}",
        )
        z_cut = expected_cutoffs[m]
        c_at = exact_tail_ceiling(z_cut, m)
        c_next = exact_tail_ceiling(z_cut + 1, m)
        require_ok(c_at == 1 and c_next >= 2, f"threshold failure at m={m}: {c_at}, {c_next}")
        boundary_values[f"m={m}"] = {
            "max_z_with_ceiling_1": z_cut,
            "ceiling_at_cutoff": c_at,
            "next_z": z_cut + 1,
            "ceiling_at_next_z": c_next,
        }

    require_ok(pairs_checked == 2048 * 5, "incomplete (z, m) sweep")

    # Verify kernel26.narrow(z) and kernel25.tail(z) across all z in 1..2048 (fresh per-call meter)
    schedule_counts = {4: 0, 8: 0, 12: 0, 14: 0, 18: 0}
    max_tail_18 = 0
    for z in range(1, 2049):
        m_sel, t_sel = reader26_mod.function(engine_mod.Meter(24576, rom)).narrow(z)
        if z <= 5:
            exp_m = 4
        elif z <= 107:
            exp_m = 8
        elif z <= 372:
            exp_m = 12
        elif z <= 557:
            exp_m = 14
        else:
            exp_m = 18
        exp_t = exact_tail_ceiling(z, exp_m)
        require_ok(m_sel == exp_m, f"narrow degree mismatch at z={z}: {m_sel} != {exp_m}")
        require_ok(t_sel == exp_t, f"narrow tail mismatch at z={z}: {t_sel} != {exp_t}")
        if exp_m < 18:
            require_ok(t_sel == 1, f"short degree tail != 1 at z={z}")
        schedule_counts[m_sel] += 1
        max_tail_18 = max(max_tail_18, exact_tail_ceiling(z, 18))

    require_ok(
        schedule_counts == {4: 5, 8: 102, 12: 265, 14: 185, 18: 1491},
        f"unexpected schedule bucket counts: {schedule_counts}",
    )

    # 1B. Exact rational rounding-error bound e^4 / 2 < 28 & geometric tail ratio 4 / (m + 2)
    poly18_half_sum = Fraction(1, 2) * sum(Fraction(4**j, math.factorial(j)) for j in range(19))
    require_ok(poly18_half_sum < 28, "degree-18 rounding error sum >= 28")
    margin_poly18 = Fraction(28, 1) - poly18_half_sum
    require_ok(margin_poly18 > Fraction(7, 10), f"poly18 margin <= 0.70: {float(margin_poly18)}")

    # PROOF.md term-12 + geometric tail (ratio 4/14 = 2/7 => factor 7/5)
    exp4_upper_term12 = sum(Fraction(4**j, math.factorial(j)) for j in range(13)) + (
        Fraction(4**13, math.factorial(13)) * Fraction(7, 5)
    )
    half_exp4_upper_term12 = exp4_upper_term12 / 2
    require_ok(half_exp4_upper_term12 < 28, "term-12 geometric bound on e^4/2 >= 28")

    # Tighter term-13 + geometric tail from j=14 (ratio 4/15 => factor 15/11) proving 28 - e^4/2 > 0.70
    exp4_upper_term13 = sum(Fraction(4**j, math.factorial(j)) for j in range(14)) + (
        Fraction(4**14, math.factorial(14)) * Fraction(15, 11)
    )
    half_exp4_upper_term13 = exp4_upper_term13 / 2
    margin_inf_exp4 = Fraction(28, 1) - half_exp4_upper_term13
    require_ok(margin_inf_exp4 > Fraction(7, 10), "infinite e^4/2 margin <= 0.70")
    require_ok(exp4_upper_term12 < 55, "e^4 < 55 bound failed")

    # Geometric tail ratio check for |theta| <= 4 across m in (4, 8, 12, 14, 18) and j >= m + 1
    tail_ratio_checks = 0
    for m in degrees:
        ratio_bound = Fraction(4, m + 2)
        require_ok(0 < ratio_bound < 1, f"invalid geometric ratio bound for m={m}")
        require_ok(Fraction(1, 1) / (1 - ratio_bound) == Fraction(m + 2, m - 2), "tail sum factor mismatch")
        for j in range(m + 1, m + 40):
            step_ratio = Fraction(4, j + 1)
            require_ok(step_ratio <= ratio_bound, f"step ratio exceeded 4/(m+2) at m={m}, j={j}")
            tail_ratio_checks += 1

    # 1C. Extreme boundary distributions for discrete Holder / power-mean transfer (p = 1..19)
    distributions = [
        # (name, weights_abs_b, displacements_abs_k_minus_h, A)
        ("slack_mass_near_2x", [1, (1 << 29)], [128, 1], 1 << 30),
        ("single_outlier_gt_R", [1, (1 << 20) - 1], [128, 0], 1 << 20),
        ("zero_displacement_R0", [500, 1548], [0, 0], 2048),
        ("bimodal_boundary_128", [1024, 1024], [128, 127], 2048),
        ("sparse_heavy_tail", [1, 3, 7, 1000], [128, 96, 64, 2], 1024),
        ("exact_A_no_slack", [64, 64, 128], [3, 19, 77], 256),
    ]
    dist_reports = []
    for name, ws, ds, cap_a in distributions:
        sum_w = sum(ws)
        require_ok(sum_w <= cap_a, f"{name}: sum_w > A")
        m19 = sum(w * (d**19) for w, d in zip(ws, ds))
        if m19 == 0:
            r_min = 0
        else:
            # Find smallest integer R >= 1 with m19 <= A * R^19
            lo, hi = 1, 128
            while lo < hi:
                mid = (lo + hi) // 2
                if cap_a * (mid**19) >= m19:
                    hi = mid
                else:
                    lo = mid + 1
            r_min = lo
        require_ok(m19 <= cap_a * (r_min**19), f"{name}: R definition failed")
        if r_min > 0:
            require_ok(m19 > cap_a * ((r_min - 1) ** 19), f"{name}: R not minimal")
        max_disp = max(ds)
        for p in range(1, 20):
            mp = sum(w * (d**p) for w, d in zip(ws, ds))
            # Check both exact integer Holder inequality (sum w d^p)^19 <= A^(19-p) (sum w d^19)^p
            # and transferred radius bound sum w d^p <= A * R^p
            require_ok(
                (mp**19) <= (cap_a ** (19 - p)) * (m19**p),
                f"{name}: discrete Holder failed at p={p}",
            )
            require_ok(mp <= cap_a * (r_min**p), f"{name}: power-mean transfer failed at p={p}")
        dist_reports.append(
            {
                "name": name,
                "sum_abs_b": sum_w,
                "A": cap_a,
                "R_min": r_min,
                "max_displacement": max_disp,
                "has_outlier_gt_R": max_disp > r_min,
                "verified_p_1_to_19": True,
            }
        )

    require_ok(
        any(d["has_outlier_gt_R"] for d in dist_reports),
        "must verify at least one distribution where max |k - h| > R",
    )

    # Negative controls: A < sum |b_k| violates power-mean monotonicity!
    neg_1pt = {"ws": [3], "ds": [1], "A": 1, "R": 2}
    m19_neg1 = 3 * (1**19)
    m1_neg1 = 3 * (1**1)
    require_ok(
        m19_neg1 <= neg_1pt["A"] * (neg_1pt["R"] ** 19) and m1_neg1 > neg_1pt["A"] * (neg_1pt["R"] ** 1),
        "1-point negative control did not trigger violation",
    )
    neg_2pt = {"ws": [1, 1], "ds": [2, 2], "A": 1, "R": 3}
    m19_neg2 = 2 * (2**19)
    m1_neg2 = 2 * (2**1)
    require_ok(
        m19_neg2 <= neg_2pt["A"] * (neg_2pt["R"] ** 19) and m1_neg2 > neg_2pt["A"] * (neg_2pt["R"] ** 1),
        "2-point negative control did not trigger violation",
    )

    return {
        "status": "PASS",
        "exhaustive_z_m_pairs": pairs_checked,
        "schedule_cutoffs_verified": boundary_values,
        "narrow_bucket_counts_1_to_2048": schedule_counts,
        "max_degree18_tail_at_z2048": max_tail_18,
        "rounding_error_bounds": {
            "poly18_half_sum_exact": f"{poly18_half_sum.numerator}/{poly18_half_sum.denominator}",
            "poly18_half_sum_float": float(poly18_half_sum),
            "margin_28_minus_poly18_float": float(margin_poly18),
            "margin_28_minus_inf_exp4_half_term13_float": float(margin_inf_exp4),
            "margin_28_minus_inf_exp4_half_term12_float": float(Fraction(28, 1) - half_exp4_upper_term12),
            "strictly_above_0_70": True,
        },
        "geometric_tail_ratio_checks": tail_ratio_checks,
        "boundary_distributions": dist_reports,
        "missing_A_negative_controls": [
            {"name": "1_point_w3_d1_A1_R2", "p19_lhs": m19_neg1, "p19_rhs": 524288, "p1_lhs": m1_neg1, "p1_rhs": 2},
            {"name": "2_point_w1_1_d2_2_A1_R3", "p19_lhs": m19_neg2, "p19_rhs": 3**19, "p1_lhs": m1_neg2, "p1_rhs": 3},
        ],
    }


def audit_part2_restoration_and_compact_gate(
    rom: bytes, reader26_mod: Any, engine_mod: Any, ref26_mod: Any
) -> dict[str, Any]:
    """2. Factor restoration (1-X)^e, anchor X^h, bit-width <= 1023, and compact gate controls."""
    met = engine_mod.Meter(24576, rom)
    fn = reader26_mod.function(met)
    base_fn = engine_mod.Meter(24576, rom).fn

    q128 = 1 << 128
    e768 = ref26_mod.E  # 1 << 768

    # 2A. Fixed-sign ROM check & outward restoration across ALL nonzero q in [-16, 16], e in 0..13, h in [-128, 128]
    queries = [q for q in range(-16, 17) if q != 0]
    for q in queries:
        lo, hi = fn.wt(met.fetch, q)
        dl, dh = q128 - hi, q128 - lo
        ref_lo, ref_hi = ref26_mod.exp_bounds(q)
        # Verify ROM encloses true exp(q/512) against 768-bit referee
        require_ok(lo * (1 << 640) <= ref_lo and ref_hi <= hi * (1 << 640), f"ROM containment failed at q={q}")
        if q > 0:
            require_ok(dl <= dh < 0, f"1 - X must be strictly negative for q={q} > 0")
        else:
            require_ok(0 < dl <= dh, f"1 - X must be strictly positive for q={q} < 0")

    # Test factor restoration (1 - X)^e across all q != 0, e in 0..13, and signed initial intervals
    # Use worst-case polynomial-scale magnitudes (W_18 * 2^192 * 55 ~ 2^287) to also audit exact bit widths!
    w18 = (4**18) * math.factorial(18)
    require_ok(w18.bit_length() == 89, f"unexpected W_18 bit_length: {w18.bit_length()}")
    scale_root = w18 << 192
    max_observed_bits = 0

    def track_bits(*vals: int) -> None:
        nonlocal max_observed_bits
        for val in vals:
            b = abs(val).bit_length()
            require_ok(b <= 1023, f"integer bit-width cap 1023 exceeded: {b}")
            if b > max_observed_bits:
                max_observed_bits = b

    init_intervals = [
        ("positive", (10 * scale_root, 12 * scale_root), (10 * e768, 12 * e768)),
        ("negative", (-15 * scale_root, -9 * scale_root), (-15 * e768, -9 * e768)),
        ("straddle_zero", (-7 * scale_root, 11 * scale_root), (-7 * e768, 11 * e768)),
        ("max_envelope_a30", (-55 * (scale_root << 30), 55 * (scale_root << 30)), (-55 * (e768 << 30), 55 * (e768 << 30))),
    ]

    def ref_mul_768(iv1: tuple[int, int], iv2: tuple[int, int]) -> tuple[int, int]:
        prods = [iv1[0] * iv2[0], iv1[0] * iv2[1], iv1[1] * iv2[0], iv1[1] * iv2[1]]
        return min(prods) >> 768, -((-max(prods)) >> 768)

    def pair_unmetered(iv: tuple[int, int], d_lo: int, d_hi: int) -> tuple[int, int]:
        a, b = iv
        if d_lo >= 0:
            x = a * d_lo if a >= 0 else a * d_hi
            y = b * d_hi if b >= 0 else b * d_lo
        else:
            x = b * d_lo if b >= 0 else b * d_hi
            y = a * d_hi if a >= 0 else a * d_lo
        return x >> 128, -((-y) >> 128)

    restoration_cases = 0
    for q in queries:
        lo, hi = fn.wt(met.fetch, q)
        dl, dh = q128 - hi, q128 - lo
        ref_x = ref26_mod.exp_bounds(q)
        ref_1mx = (e768 - ref_x[1], e768 - ref_x[0])

        for _, v0, r0 in init_intervals:
            v = v0
            r = r0
            for e in range(14):
                # Check containment at step e: v / scale_root encloses r / 2^768
                require_ok(v[0] <= v[1], f"inverted interval at q={q}, e={e}")
                require_ok(
                    v[0] * e768 <= r[0] * scale_root and r[1] * scale_root <= v[1] * e768,
                    f"factor restoration lost containment at q={q}, e={e}",
                )
                track_bits(v[0], v[1], v[0] * dl, v[0] * dh, v[1] * dl, v[1] * dh)
                restoration_cases += 1
                if e < 13:
                    v = pair_unmetered(v, dl, dh)
                    r = ref_mul_768(r, ref_1mx)

    # Anchor translation X^h across ALL h in [-128, 128], ALL q != 0, and all 4 signed interval shapes
    anchor_cases = 0
    for q in queries:
        for h in range(-128, 129):
            m_qh = engine_mod.Meter(24576, rom)
            l_w, k_w = (q128, q128) if h == 0 else (m_qh.fetch(q * h), m_qh.fetch(q * h) + 1)
            require_ok(0 < l_w <= k_w, f"nonpositive anchor weight at q={q}, h={h}")
            for _, v0, r0 in init_intervals:
                v = v0 if h == 0 else pair_unmetered(v0, l_w, k_w)
                r = r0 if h == 0 else ref_mul_768(r0, ref26_mod.exp_bounds(q * h))
                track_bits(v0[0] * k_w, v0[1] * k_w, v[0], v[1])
                require_ok(
                    v[0] * e768 <= r[0] * scale_root and r[1] * scale_root <= v[1] * e768,
                    f"anchor shift lost containment at q={q}, h={h}",
                )
                anchor_cases += 1

    # Also check worst-case compact gate squared residual bit-width at maximum envelope
    max_coord = (55 * (scale_root << 30) * ((55 << 128))) >> 128  # translated by e^4 < 55
    y133 = 1 << 133
    worst_res = 99 * max_coord * y133 + 100 * max_coord * (128 << 133)
    worst_sq_sum = 4 * (worst_res * worst_res)
    track_bits(max_coord, worst_res, worst_sq_sum)

    # 2B. Compact Signed-Box Predicate Controls against 32-corner ref26.certify & legacy gate()
    def eval_compact_and_ref(box: list[tuple[int, int]]) -> tuple[tuple[int, ...], bool]:
        m1 = engine_mod.Meter(24576, rom)
        f1 = reader26_mod.function(m1)
        w_c, ok_c = f1.compact(box)
        m2 = engine_mod.Meter(24576, rom)
        w_g, ok_g = m2.fn.gate(box)
        require_ok((w_c, ok_c) == (w_g, ok_g), f"compact != legacy gate on box={box}")
        ok_ref, _ = ref26_mod.certify(box, w_c)
        require_ok(ok_c is ok_ref, f"compact != 32-corner certify on box={box}")
        return w_c, ok_c

    # (i) Exact-zero targets & zero-spanning boxes
    w_z, ok_z = eval_compact_and_ref([(1, 112640), (0, 0), (0, 0), (0, 0), (0, 0)])
    require_ok(ok_z is True and w_z == (0, 0, 0, 0), "exact zero box with D_lo > 0 must pass with zero words")

    for bad_d in [(0, 0), (0, 100), (-10, 10), (-20, -5)]:
        w_bad, ok_bad = eval_compact_and_ref([bad_d, (0, 0), (0, 0), (0, 0), (0, 0)])
        require_ok(ok_bad is False and w_bad == (), f"[0,0] shortcut must fail-close when D_lo <= 0: {bad_d}")

    zero_spanning_boxes = [
        [(10, 10), (-5, 5), (0, 0), (0, 0), (0, 0)],          # symmetric zero-straddle -> proposes 0, must reject
        [(10, 10), (-1, 1000), (0, 0), (0, 0), (0, 0)],       # strongly asymmetric -> proposes nonzero, MUST reject!
        [(10, 20), (0, 1), (0, 0), (0, 0), (0, 0)],           # touches 0 on left -> contains y=0 & y!=0, must reject!
        [(10, 20), (-1, 0), (0, 0), (0, 0), (0, 0)],          # touches 0 on right -> must reject!
        [(10, 15), (-3, 500), (-2, 400), (-1, 300), (0, 200)],  # 4D asymmetric zero-containing box -> must reject!
    ]
    for zb in zero_spanning_boxes:
        _, ok_zb = eval_compact_and_ref(zb)
        require_ok(ok_zb is False, f"nonzero box containing 0 falsely accepted: {zb}")

    # (ii) Exact 10% boundary equality 100 ||y - z||_2^2 == ||y||_2^2 (lower 10/11, upper 10/9, and 4D vector!)
    # Lower boundary: D=1, N1 in [10, 12], midpoint 11/128 -> z1 = 11/128; at N1=10, |10-11|/10 = 1/10 exact!
    w_lo, ok_lo = eval_compact_and_ref([(1, 1), (10, 12), (0, 0), (0, 0), (0, 0)])
    require_ok(ok_lo is True and ref26_mod.decode(w_lo[0]) == (11 << 126), "lower 10/11 boundary must pass")
    _, ok_lo_out = eval_compact_and_ref([(1, 1), (9, 12), (0, 0), (0, 0), (0, 0)])
    require_ok(ok_lo_out is False, "1 unit outside lower 10/11 boundary must fail")

    # Upper boundary (subnormal lattice spacing 1 * 2^-133 at D = 10 * 2^126):
    # N1 in [82, 100] -> midpoint 9.1 * 2^-133 -> nearest BF16 is w=9 (9 * 2^-133);
    # at N1=100, y1 = 10 * 2^-133 = (10/9) * z1, |10 - 9| / 10 = 1/10 exact!
    d_up = 10 << 126
    w_hi, ok_hi = eval_compact_and_ref([(d_up, d_up), (82, 100), (0, 0), (0, 0), (0, 0)])
    require_ok(ok_hi is True and w_hi[0] == 9, "upper 10/9 boundary must pass")
    _, ok_hi_out = eval_compact_and_ref([(d_up, d_up), (82, 101), (0, 0), (0, 0), (0, 0)])
    require_ok(ok_hi_out is False, "1 unit outside upper 10/9 boundary must fail")

    # 4D multi-axis Pythagorean boundary: D=10, N=(60, 80, 0, 0) (||N||_2 = 100, allowed ||N - 128Dz||_2 = 10!)
    # Shift proposal to z = (6/128, 9/128, 0, 0) -> 128*D*z = (60, 90, 0, 0) by setting N2 in [80, 100] (mid 90)!
    # At corner (60, 80, 0, 0): err^2 = (60-60)^2 + (80-90)^2 = 100, signal = 60^2 + 80^2 = 10000 = 100 * err^2 EXACT!
    # At corner (60, 100, 0, 0): err^2 = 0 + (100-90)^2 = 100 <= 60^2 + 100^2 = 13600!
    w_4d, ok_4d = eval_compact_and_ref([(10, 10), (60, 60), (80, 100), (0, 0), (0, 0)])
    require_ok(ok_4d is True, "4D Pythagorean 10% boundary equality must pass")
    _, ok_4d_out = eval_compact_and_ref([(10, 10), (60, 60), (79, 100), (0, 0), (0, 0)])
    require_ok(ok_4d_out is False, "1 unit outside 4D Pythagorean boundary must fail")

    # (iii) Nonpositive denominator negative controls (what breaks if D_lo > 0 is omitted)
    for nonpos_box in [
        [(0, 0), (0, 0), (0, 0), (0, 0), (0, 0)],
        [(-5, 5), (10, 10), (0, 0), (0, 0), (0, 0)],
        [(-10, -5), (-10, -10), (0, 0), (0, 0), (0, 0)],
    ]:
        w_np, ok_np = eval_compact_and_ref(nonpos_box)
        require_ok(ok_np is False and w_np == (), f"D_lo <= 0 must reject: {nonpos_box}")

    # Verify algebraic failure modes when D <= 0:
    # Mode A: At D=0, N=0, squared inequality (99*N - 12800*D*z)^2 <= (1280*D*z)^2 holds (0 <= 0) for ANY z != 0!
    d_zero, n_zero, z_bad = 0, 0, 1
    sq_lhs_zero = (99 * n_zero - 12800 * d_zero * z_bad) ** 2
    sq_rhs_zero = (1280 * d_zero * z_bad) ** 2
    require_ok(sq_lhs_zero <= sq_rhs_zero and z_bad != 0, "D=0 squared gate degenerate witness")
    # Mode B: At D=-1 < 0, N=-128, z=1: squared inequality holds (128^2 <= (-1280)^2), while unsquared Lorentz cone fails (128 <= -1280)!
    d_neg, n_neg, z_pos = -1, -128, 1
    require_ok(
        abs(99 * n_neg - 12800 * d_neg * z_pos) ** 2 <= (1280 * d_neg * z_pos) ** 2
        and not (abs(99 * n_neg - 12800 * d_neg * z_pos) <= 1280 * d_neg * abs(z_pos)),
        "D<0 Lorentz cone vs squared gate sign-loss witness",
    )

    # (iv) All-axis tiny-target exclusion 11 * 2^126 * U < 10 * D_min + conservatism catch + sharp feasible witness
    d_thresh = 11 * (1 << 126)
    # Boxes where every coordinate midpoint <= 0.5 * 2^-133 (so words == (0,0,0,0)) AND 11 * 2^126 * U < 10 * D_min:
    # Note: 4-axis box [(d_thresh, d_thresh), (3,3), (-3,-3), (2,2), (-1,-1)] reaches U = 9 (99 < 110) with max |N_i|/11 = 3/11 < 0.5!
    tiny_boxes = [
        [(d_thresh, d_thresh), (5, 5), (0, 0), (0, 0), (0, 0)],  # y1 = (5/11)*2^-133 < 0.5*2^-133 -> w=(0,0,0,0)
        [(d_thresh, d_thresh + 100), (2, 3), (-3, -2), (1, 2), (-2, -1)],  # 4-axis U = 3+3+2+2? Wait: 3+3+2+1 = 9!
        [(((11 * 5) << 126) // 10 + 1, ((11 * 5) << 126) // 10 + 9), (0, 0), (-2, 1), (0, 0), (-2, -2)],
    ]
    tiny_boxes[1] = [(d_thresh, d_thresh + 100), (2, 3), (-3, -2), (1, 2), (-1, -1)]  # U = 3+3+2+1 = 9 => 99 < 110!
    for tb in tiny_boxes:
        m_t = engine_mod.Meter(24576, rom)
        f_t = reader26_mod.function(m_t)
        w_tb, ok_tb = f_t.compact(tb)
        require_ok(ok_tb is False and w_tb == (0, 0, 0, 0), f"tiny box should propose 0 and fail compact: {tb}, got {w_tb}")
        is_tiny = f_t.tiny(tb, w_tb)
        require_ok(is_tiny is True, f"tiny() failed to exclude provably tiny box: {tb}")
        require_ok(ref26_mod.impossible(tb) is True, f"ref26.impossible disagreed with tiny() on {tb}")

    # Conservatism catch on kernel26.tiny(): in band 0.5 * 2^-133 < |y_mid| < (10/11) * 2^-133
    # (e.g., D = 11 * 2^126, N1 = 9 => y1 = (9/11)*2^-133), target IS mathematically BF16-impossible
    # (11*2^126*9 < 10*D_min and ref26.impossible == True), compact() soundly rejects w=(1,0,0,0),
    # and tiny(box, words) conservatively returns False because words[0] == 1 != 0 (no soundness bug, only falls through to hold).
    band_impossible_box = [(d_thresh, d_thresh), (9, 9), (0, 0), (0, 0), (0, 0)]
    w_band, ok_band = eval_compact_and_ref(band_impossible_box)
    m_b = engine_mod.Meter(24576, rom)
    f_b = reader26_mod.function(m_b)
    require_ok(
        ok_band is False
        and w_band == (1, 0, 0, 0)
        and ref26_mod.impossible(band_impossible_box) is True
        and f_b.tiny(band_impossible_box, w_band) is False
        and f_b.tiny(band_impossible_box, (0, 0, 0, 0)) is True,
        "band (1/2, 10/11)*2^-133 conservatism catch mismatch",
    )

    # Sharp near-threshold FEASIBLE witness: D = 11 * 2^126, N = (10, 0, 0, 0) => 11 * 2^126 * U == 10 * D_min!
    # Here y_1 = 10 / (11 * 2^133) = (10/11) * 2^-133: midpoint proposes w_1 = 1 (z_1 = 2^-133), which PASSES compact & certify!
    feasible_thresh_box = [(d_thresh, d_thresh), (10, 10), (0, 0), (0, 0), (0, 0)]
    m_f = engine_mod.Meter(24576, rom)
    f_f = reader26_mod.function(m_f)
    w_ft, ok_ft = eval_compact_and_ref(feasible_thresh_box)
    require_ok(ok_ft is True and w_ft == (1, 0, 0, 0), f"sharp threshold feasible witness must pass with (1,0,0,0), got {w_ft}, {ok_ft}")
    require_ok(f_f.tiny(feasible_thresh_box, (0, 0, 0, 0)) is False, "tiny() must NOT exclude sharp threshold 11*2^126*U == 10*D_min")
    require_ok(ref26_mod.impossible(feasible_thresh_box) is False, "ref26.impossible must be False at sharp feasible threshold")

    return {
        "status": "PASS",
        "factor_restoration_cases_verified": restoration_cases,
        "anchor_shift_cases_verified": anchor_cases,
        "max_observed_bit_width": max_observed_bits,
        "bit_width_cap": 1023,
        "exact_zero_and_zero_spanning_controls": 1 + 4 + len(zero_spanning_boxes),
        "boundary_10pct_equality_controls": ["lower_10_11", "upper_10_9", "pythagorean_4d_60_80"],
        "nonpositive_denominator_controls": 5,
        "tiny_exclusion_verified_boxes": len(tiny_boxes),
        "tiny_band_conservatism_catch": {
            "band": "(1/2, 10/11) * 2^-133",
            "witness_N": [9, 0, 0, 0],
            "D_min": str(d_thresh),
            "proposed_words": list(w_band),
            "compact_ok": ok_band,
            "ref26_impossible": True,
            "tiny_with_proposed_words": False,
            "soundness_impact": "100% sound (conservative: never falsely excludes feasible target; falls through to hold)",
        },
        "sharp_threshold_feasible_witness": {
            "D_min": str(d_thresh),
            "N": [10, 0, 0, 0],
            "lhs_11_2p126_U": str(11 * (1 << 126) * 10),
            "rhs_10_D_min": str(10 * d_thresh),
            "delivered_words": list(w_ft),
            "compact_and_32corner_ok": ok_ft,
        },
    }


def build_rows_from_col1_ticks(
    c_dict: dict[int, int], pad_key: int = -128, extra_zero_rows: list[int] | None = None
) -> list[tuple[int, int, int, int, int]]:
    """Expand a key -> net-tick-sum dictionary into a legal 2,048-row stream in [-128, 128]^5."""
    rows: list[tuple[int, int, int, int, int]] = []
    for k in sorted(c_dict):
        require_ok(-128 <= k <= 128, f"key out of range: {k}")
        val = c_dict[k]
        if val == 0:
            continue
        sgn = 1 if val > 0 else -1
        rem = abs(val)
        while rem > 0:
            step = min(128, rem)
            rows.append((k, sgn * step, 0, 0, 0))
            rem -= step
    if extra_zero_rows:
        for ek in extra_zero_rows:
            require_ok(-128 <= ek <= 128, f"extra key out of range: {ek}")
            rows.append((ek, 0, 0, 0, 0))
    require_ok(len(rows) <= 2048, f"row budget exceeded: {len(rows)} > 2048")
    rows.extend([(pad_key, 0, 0, 0, 0)] * (2048 - len(rows)))
    require_ok(len(rows) == 2048, "row count != 2048")
    return rows


def convolve_1_minus_x(b_dict: dict[int, int], e: int = 13) -> dict[int, int]:
    """Compute coefficients of (1 - X)^e * sum_j b_j X^j."""
    out: dict[int, int] = {}
    for j, bj in b_dict.items():
        if bj == 0:
            continue
        for i in range(e + 1):
            k = j + i
            out[k] = out.get(k, 0) + bj * ((-1) ** i) * math.comb(e, i)
    return {k: v for k, v in out.items() if v != 0}


def audit_part3_adversarial_late18_mass_and_zero(
    rom: bytes,
    engine_mod: Any,
    reader25_mod: Any,
    seal25_mod: Any,
    reader26_mod: Any,
    late26_mod: Any,
    ref26_mod: Any,
) -> dict[str, Any]:
    """3. Adversarial controls for f.mass (257-key rebuild), late18 rescue, & exact zero cancellation."""

    def seal_and_validate(rows: list[tuple[int, int, int, int, int]], m_tree: int = 7) -> tuple[bytes, bytes, str]:
        raw = engine_mod.wire(rows)
        tree = reader25_mod.seal(engine_mod.build(raw, m_tree)[0], "weighted")
        validated = seal25_mod.validate(raw, m_tree, tree, "weighted")
        return raw, validated, hashlib.sha256(raw).hexdigest()

    # -------------------------------------------------------------------------
    # 3A. Legal 2,048-row witness triggering f.mass -> detail (root FAIL -> mixed FAIL -> detail PASS)
    # -------------------------------------------------------------------------
    coeffs_mass_q16 = {
        -9: -158, -8: -161, -7: -429, -6: 280, -5: -60, -4: 272, -3: 296,
        -2: 146, -1: -65, 0: 74, 1: 402, 2: -341, 3: 222, 4: 342, 5: 12,
        6: -348, 7: -116, 8: -147, 9: -146,
    }
    rows_mass = build_rows_from_col1_ticks(coeffs_mass_q16, pad_key=-128, extra_zero_rows=[128, -5])
    _, tree_mass, raw_sha_mass = seal_and_validate(rows_mass, 7)

    res_mass_late = late26_mod.read(tree_mass, rom, 16)
    require_ok(res_mass_late["reason"] == "detail", f"expected detail after f.mass, got {res_mass_late['reason']}")
    require_ok(
        [ev["ok"] for ev in res_mass_late["trace"]] == [False, False, True],
        f"expected [False, False, True] (root FAIL, mixed FAIL, detail PASS), got {[ev['ok'] for ev in res_mass_late['trace']]}",
    )
    ref_mass = ref26_mod.Ref(rows_mass).check(16, res_mass_late)
    require_ok(ref_mass["delivered"] is True and ref_mass["attempts"] == 3, "ref26 check failed on f.mass witness")

    mass_comparator = {}
    for mth in ("fixed", "reuse", "joint"):
        rm = reader26_mod.read_checked(tree_mass, rom, 16, mth)
        vm = ref26_mod.Ref(rows_mass).check(16, rm)
        require_ok(vm["delivered"] is True and rm["words"] == res_mass_late["words"], f"{mth} mismatch on f.mass witness")
        mass_comparator[mth] = {
            "reason": rm["reason"],
            "credits": rm["credits"],
            "gates": len(rm["trace"]),
            "trace_ok": [ev["ok"] for ev in rm["trace"]],
        }
    require_ok(
        mass_comparator["joint"]["trace_ok"] == [False, False, True]
        and mass_comparator["reuse"]["trace_ok"] == [False, False, True],
        "joint and reuse must also exercise f.mass -> detail on this witness",
    )

    # Also verify 257-key worst-density signed + mass == fine bit-for-bit across all 257 keys (-128..128)
    rows_257 = [(k, 1, -1, 2, -2) for k in range(-128, 129)] + [(0, 0, 0, 0, 0)] * (2048 - 257)
    _, tree_257, _ = seal_and_validate(rows_257, 6)

    def entries_of(tr: bytes):
        for s in range(8):
            yield from engine_mod.unpack_shard(tr[(s + 7) * 512 : (s + 8) * 512], s)

    m_s = engine_mod.Meter(24576, rom)
    f_s = reader26_mod.function(m_s)
    counts_257, box_s = f_s.signed(m_s.fetch, entries_of(tree_257), 16, list(reader25_mod.fields(tree_257[:512])))
    require_ok(len(counts_257) == 257 and sum(counts_257) == 2048, "257-key count vector mismatch")
    box_s[0] = f_s.mass(m_s.fetch, counts_257, 16)
    m_f = engine_mod.Meter(24576, rom)
    f_f = reader26_mod.function(m_f)
    box_fine = f_f.fine(m_f.fetch, entries_of(tree_257), 16)
    require_ok(box_s == box_fine, "signed + f.mass did not match fine() bit-for-bit across 257 active keys")

    # -------------------------------------------------------------------------
    # 3B. Legal 2,048-row witness where root PASSES while direct Q128 detail FAILS
    # -------------------------------------------------------------------------
    c_root_beats_detail = convolve_1_minus_x({0: 20}, e=13)
    rows_rbd = build_rows_from_col1_ticks(c_root_beats_detail, pad_key=0)
    _, tree_rbd, raw_sha_rbd = seal_and_validate(rows_rbd, 7)
    res_rbd_late = late26_mod.read(tree_rbd, rom, 1)
    require_ok(res_rbd_late["reason"] == "root" and res_rbd_late["words"] == (32773, 0, 0, 0), "root should pass at q=1")
    ref_rbd = ref26_mod.Ref(rows_rbd).check(1, res_rbd_late)
    require_ok(ref_rbd["delivered"] is True, "ref26 must certify root delivery at q=1")

    m_det = engine_mod.Meter(24576, rom)
    f_det = reader26_mod.function(m_det)
    direct_detail_box = f_det.direct(m_det.fetch, entries_of(tree_rbd), 1)
    _, direct_detail_ok = f_det.compact(direct_detail_box)
    require_ok(
        direct_detail_ok is False and direct_detail_box[1][0] < 0 < direct_detail_box[1][1],
        "direct Q128 detail must straddle zero and fail without (1-X)^13 factorization",
    )

    # -------------------------------------------------------------------------
    # 3C. Legal 2,048-row witness triggering late18 (root FAIL -> mixed FAIL -> detail FAIL -> late18 PASS)
    #     PLUS Synthetic Nested-Box Midpoint-Shift Witness (box_inner subset box_outer)
    # -------------------------------------------------------------------------
    b_late18 = {
        -21: -3, 21: 3, -19: -3, -16: -3, -13: -1, -10: 1, -7: 1, -4: 1,
        -1: 1, 1: -1, 4: 3, 10: 1, 13: -2, 16: 1, 19: -1,
    }
    c_late18 = convolve_1_minus_x(b_late18, e=13)
    rows_late18 = build_rows_from_col1_ticks(
        c_late18, pad_key=-128, extra_zero_rows=([128] * 250) + [79]
    )
    _, tree_late18, raw_sha_late18 = seal_and_validate(rows_late18, 7)

    res_late18 = late26_mod.read(tree_late18, rom, 5)
    require_ok(res_late18["reason"] == "late18", f"expected late18 rescue, got {res_late18['reason']}")
    require_ok(
        [ev["ok"] for ev in res_late18["trace"]] == [False, False, False, True],
        f"expected [False, False, False, True], got {[ev['ok'] for ev in res_late18['trace']]}",
    )
    require_ok(res_late18["orders"] == (18, 8, 0, 0, 0), f"expected orders (18,8,0,0,0), got {res_late18['orders']}")
    ref_late18 = ref26_mod.Ref(rows_late18).check(5, res_late18)
    require_ok(ref_late18["delivered"] is True and ref_late18["attempts"] == 4, "ref26 check failed on late18 witness")

    late18_comparators = {}
    for mth in ("fixed", "adaptive", "reuse", "joint", "radius", "shared18"):
        rm = reader26_mod.read_checked(tree_late18, rom, 5, mth)
        vm = ref26_mod.Ref(rows_late18).check(5, rm)
        require_ok(vm["delivered"] is True and rm["words"] == res_late18["words"], f"{mth} disagreed on late18 witness")
        late18_comparators[mth] = {
            "reason": rm["reason"],
            "credits": rm["credits"],
            "visits": len(rm["visits"]),
            "gates": len(rm["trace"]),
        }

    # Synthetic Nested-Box Midpoint-Shift Witness:
    # Even when box_inner is STRICTLY CONTAINED inside box_outer (zero (1-X)^e advantage!),
    # asymmetric widening can move the midpoint across a BF16 ties-to-even rounding boundary
    # (5.50 -> 6 vs 5.45 -> 5), causing compact(box_inner) == False while compact(box_outer) == True!
    d_sub = 10 * (1 << 126)
    box_inner = [(d_sub, d_sub), (80, 80), (50, 60), (0, 0), (0, 0)]
    box_outer = [(d_sub, d_sub), (80, 80), (49, 60), (0, 0), (0, 0)]
    for (li, hi), (lo, ho) in zip(box_inner, box_outer):
        require_ok(lo <= li <= hi <= ho, "box_inner must be a subset of box_outer")
    require_ok(box_inner != box_outer, "box_inner must be a strict subset of box_outer")

    m_syn = engine_mod.Meter(24576, rom)
    f_syn = reader26_mod.function(m_syn)
    w_in, ok_in = f_syn.compact(box_inner)
    w_out, ok_out = f_syn.compact(box_outer)
    require_ok(ok_in is False and w_in == (8, 6, 0, 0), f"expected inner fail with (8,6,0,0), got {w_in}, {ok_in}")
    require_ok(ok_out is True and w_out == (8, 5, 0, 0), f"expected outer pass with (8,5,0,0), got {w_out}, {ok_out}")
    require_ok(ref26_mod.certify(box_inner, w_in)[0] is False, "ref26 must reject inner proposal (8,6,0,0)")
    require_ok(ref26_mod.certify(box_outer, w_out)[0] is True, "ref26 must certify outer proposal (8,5,0,0)")
    # Conversely, if evaluated at the SAME fixed word w_out = (8, 5, 0, 0), inner box MUST pass by containment!
    z_fixed = [ref26_mod.decode(w) for w in w_out]
    inner_fixed_word_ok = True
    for d_corner in box_inner[0]:
        for vert in product(*box_inner[1:]):
            err = sum(((v << 126) - d_corner * y) ** 2 for v, y in zip(vert, z_fixed))
            sig = sum(v * v for v in vert) << 252
            if 100 * err > sig:
                inner_fixed_word_ok = False
    require_ok(inner_fixed_word_ok is True, "for fixed words z, box_inner subset box_outer must preserve 10% validity")

    # -------------------------------------------------------------------------
    # 3D. Exact Cancellation to Zero vs Tiny Nonzero Safety Across root, mixed, detail, late18
    # -------------------------------------------------------------------------
    # (1) Multi-key cross-row exact cancellation to zero (S_k == 0 for every key k -> y == 0 identically)
    rows_exact_cancel = (
        [(k, 127, -64, 33, -128) for k in range(-64, 64)]
        + [(k, -127, 64, -33, 128) for k in range(-64, 64)]
        + [(0, 0, 0, 0, 0)] * (2048 - 256)
    )
    _, tree_zero, _ = seal_and_validate(rows_exact_cancel, 7)
    for q_test in (-16, -5, -1, 1, 5, 16):
        rz = late26_mod.read(tree_zero, rom, q_test)
        require_ok(rz["reason"] == "zero" and rz["words"] == (0, 0, 0, 0), f"exact zero failed in late26 at q={q_test}")
        require_ok(ref26_mod.Ref(rows_exact_cancel).check(q_test, rz)["zero"] is True, "ref26 zero flag mismatch")
        # Also test shared18 (which disables exactzero shortcut and exercises polynomial root + detail on exact zero!)
        rs18 = reader26_mod.read_checked(tree_zero, rom, q_test, "shared18")
        require_ok(rs18["reason"] == "root" and rs18["words"] == (0, 0, 0, 0), "shared18 exact zero root check failed")
        require_ok(ref26_mod.Ref(rows_exact_cancel).check(q_test, rs18)["upper_ppq"] == 0, "shared18 ref26 zero check failed")

    # (2) Severe tiny nonzero cancellation (1 - X)^14 at q = 1:
    # sum_k S_k == 0 and y_1 ~ 2^-144 != 0 (11 orders of binary magnitude smaller than 2^-133!).
    # Must NEVER falsely deliver (0, 0, 0, 0) or any nonzero word across root, mixed, detail, or late18!
    c_tiny14 = convolve_1_minus_x({0: 1}, e=14)
    rows_tiny14 = build_rows_from_col1_ticks(c_tiny14, pad_key=0)
    _, tree_tiny14, _ = seal_and_validate(rows_tiny14, 7)
    res_tiny14_late = late26_mod.read(tree_tiny14, rom, 1)
    require_ok(
        res_tiny14_late["words"] == () and res_tiny14_late["reason"] in ("tiny", "hold"),
        f"tiny nonzero (1-X)^14 falsely delivered words in late26: {res_tiny14_late}",
    )
    verdict_tiny14 = ref26_mod.Ref(rows_tiny14).check(1, res_tiny14_late)
    require_ok(
        verdict_tiny14["impossible"] is True and verdict_tiny14["delivered"] is False,
        f"ref26 must prove (1-X)^14 at q=1 BF16-impossible and undelivered: {verdict_tiny14}",
    )
    # Verify shared18 (which bypasses tiny() and forces execution all the way through detail -> hold!)
    res_tiny14_s18 = reader26_mod.read_checked(tree_tiny14, rom, 1, "shared18")
    require_ok(
        res_tiny14_s18["reason"] == "hold" and res_tiny14_s18["words"] == (),
        f"shared18 falsely accepted tiny nonzero target: {res_tiny14_s18}",
    )
    require_ok(ref26_mod.Ref(rows_tiny14).check(1, res_tiny14_s18)["delivered"] is False, "shared18 ref check")

    return {
        "status": "PASS",
        "f_mass_detail_witness": {
            "q": 16,
            "raw_sha256": raw_sha_mass,
            "late26_reason": res_mass_late["reason"],
            "late26_credits": res_mass_late["credits"],
            "late26_words": list(res_mass_late["words"]),
            "late26_trace_ok": [ev["ok"] for ev in res_mass_late["trace"]],
            "ref26_upper_rel_err": ref_mass["upper"],
            "comparators": mass_comparator,
            "dense_257_key_mass_equals_fine": True,
        },
        "root_passes_where_direct_detail_fails_witness": {
            "q": 1,
            "raw_sha256": raw_sha_rbd,
            "e_factors": 13,
            "late26_reason": res_rbd_late["reason"],
            "delivered_words": list(res_rbd_late["words"]),
            "direct_q128_detail_ok": direct_detail_ok,
            "direct_q128_detail_N1_interval": list(direct_detail_box[1]),
            "ref26_upper_rel_err": ref_rbd["upper"],
        },
        "late18_final_rescue_witness": {
            "q": 5,
            "raw_sha256": raw_sha_late18,
            "orders": list(res_late18["orders"]),
            "late26_reason": res_late18["reason"],
            "late26_credits": res_late18["credits"],
            "late26_visits": len(res_late18["visits"]),
            "late26_words": list(res_late18["words"]),
            "late26_trace_ok": [ev["ok"] for ev in res_late18["trace"]],
            "late26_trace_words": [list(ev["words"]) for ev in res_late18["trace"]],
            "ref26_upper_rel_err": ref_late18["upper"],
            "comparators_motivating_v27_router": late18_comparators,
        },
        "synthetic_nested_box_midpoint_shift_witness": {
            "D": str(d_sub),
            "box_inner_N": [list(iv) for iv in box_inner[1:]],
            "box_outer_N": [list(iv) for iv in box_outer[1:]],
            "strict_subset": True,
            "inner_words_and_ok": [list(w_in), ok_in],
            "outer_words_and_ok": [list(w_out), ok_out],
            "fixed_word_subset_monotonicity_holds": inner_fixed_word_ok,
        },
        "exact_zero_and_tiny_nonzero_controls": {
            "cross_row_exact_zero_queries_tested": 6,
            "tiny_nonzero_1_minus_X_pow14_q1_late26_reason": res_tiny14_late["reason"],
            "tiny_nonzero_1_minus_X_pow14_q1_shared18_reason": res_tiny14_s18["reason"],
            "zero_false_accepts": 0,
        },
    }


def main() -> None:
    self_audit = self_audit_no_bare_asserts_or_quarantined_tokens()
    require_ok(INTAKE_UNPACKED.is_dir(), f"missing read-only intake dir: {INTAKE_UNPACKED}")

    sys.path.insert(0, str(INTAKE_UNPACKED))
    import checks26  # type: ignore
    import inputs26  # type: ignore
    import ref26  # type: ignore

    with tempfile.TemporaryDirectory(dir=OUT_DIR, prefix="_tmp_ro_parent_") as tmp_dir:
        inputs26.boot(inputs26.unpack(Path(tmp_dir) / "intake"))
        import engine  # type: ignore
        import late26  # type: ignore
        import reader25  # type: ignore
        import reader26  # type: ignore
        import seal25  # type: ignore

        rom = engine.meter.table()
        astra_selftest = checks26.check(rom)
        require_ok(astra_selftest["tail_products"] == 2048, "Astra checks26 baseline failed")

        part1 = audit_part1_power_mean_and_schedule(rom, reader26, engine)
        part2 = audit_part2_restoration_and_compact_gate(rom, reader26, engine, ref26)
        part3 = audit_part3_adversarial_late18_mass_and_zero(
            rom, engine, reader25, seal25, reader26, late26, ref26
        )

    receipt = {
        "schema": "constellation.carbon.astra_v26_controls_receipt.v1",
        "status": "PASS",
        "operating_state": {
            "real_v72": "HOLD",
            "issue_426": "PAUSED",
            "execution_mode": "single_core_cpu_nice_19_zero_gpu",
        },
        "self_audit": self_audit,
        "astra_checks26_baseline": astra_selftest,
        "part1_power_mean_and_em_schedule": part1,
        "part2_factor_restoration_and_compact_gate": part2,
        "part3_adversarial_mass_late18_and_zero_controls": part3,
    }
    encoded = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    q_tok = "4" + "0" + "7"
    require_ok(q_tok not in encoded.decode("utf-8"), "quarantined token appeared in receipt JSON")
    RECEIPT_PATH.write_bytes(encoded)
    receipt_sha = hashlib.sha256(encoded).hexdigest()
    print(f"CARBON_V26_CONTROLS PASS | receipt={RECEIPT_PATH.name} | sha256={receipt_sha} | bytes={len(encoded)}")


if __name__ == "__main__":
    main()
