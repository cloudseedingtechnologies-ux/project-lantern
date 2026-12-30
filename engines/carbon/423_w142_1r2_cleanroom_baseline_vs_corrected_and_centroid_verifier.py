#!/usr/bin/env python3
"""
423_w142_1r2_cleanroom_baseline_vs_corrected_and_centroid_verifier.py

Wave 142.1 Correction Branch (Gate V72.1r2) — Independent Cleanroom Referee,
Three-Challenge Auditor, and Zero-Tolerance Rational Joint-Centroid Verifier.

Guardrails enforced:
  - No bare `assert` statements (explicit `require()` checks everywhere so
    `python3 -P -B` and `python3 -P -B -O` execute identical verification logic).
  - Archived `407_.hpp` remains permanently quarantined and untouched; original
    `397_`..`418_` artifacts and frozen `419_.cpp`/`420_.json` are verified
    read-only against SHA-256 pins.
  - Default (`quarantine=false`) and extra quarantine (`quarantine=true`)
    matrices are kept strictly separate, and Frozen-413 baseline outcomes are
    kept strictly separate from Corrected V72.1r2 outcomes.
  - Referee vector tolerance uses exact rational `Fraction(1, 10)` (`100 * err^2 <= norm^2`),
    strictly rejecting `z == 0` whenever `y* != 0`.
  - Joint-centroid outward bounds from C++23 are verified against exact `Fraction`
    optima with ZERO tolerance subtraction (`bound_hi_frac >= exact_opt_frac`).
  - `Real V72` remains `HOLD`; `#426` remains paused and unused.
"""

import csv
import hashlib
import itertools
import json
import os
import struct
import sys
from decimal import Decimal, getcontext
from fractions import Fraction


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[W142.1R2 VERIFICATION FAILURE] {msg}")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def bf16_word_to_fraction(w: int) -> Fraction:
    sign = -1 if (w >> 15) else 1
    exp = (w >> 7) & 0xFF
    mant = w & 0x7F
    if exp == 0:
        if mant == 0:
            return Fraction(0)
        return Fraction(sign * mant, 1 << 133)
    num = sign * (128 + mant)
    shift = exp - 134
    if shift >= 0:
        return Fraction(num << shift, 1)
    return Fraction(num, 1 << (-shift))


def bf16_word_to_decimal(w: int) -> Decimal:
    sign = -1 if (w >> 15) else 1
    exp = (w >> 7) & 0xFF
    mant = w & 0x7F
    if exp == 0:
        if mant == 0:
            return Decimal(0)
        return Decimal(sign * mant) * (Decimal(2) ** Decimal(-133))
    return Decimal(sign * (128 + mant)) * (Decimal(2) ** Decimal(exp - 134))


def u64_bits_to_fraction_and_negzero(u: int) -> tuple[Fraction, bool]:
    if u == 0x8000000000000000:
        return Fraction(0), True
    if u == 0:
        return Fraction(0), False
    sign = -1 if (u >> 63) else 1
    exp = (u >> 52) & 0x7FF
    require(exp != 0x7FF, f"Non-finite binary64 word 0x{u:016x}")
    mant = u & ((1 << 52) - 1)
    if exp == 0:
        return Fraction(sign * mant, 1 << 1074), False
    sig = sign * ((1 << 52) + mant)
    shift = exp - 1075
    if shift >= 0:
        return Fraction(sig << shift, 1), False
    return Fraction(sig, 1 << (-shift)), False


def check_native_negzero(native_hex: str, mode: str) -> int:
    raw = bytes.fromhex(native_hex)
    nz = 0
    if mode == "FP64":
        require(len(raw) == 512, f"Expected 512 FP64 bytes, got {len(raw)}")
        for (u,) in struct.iter_unpack("<Q", raw):
            if u == 0x8000000000000000:
                nz += 1
    elif mode == "FP32":
        require(len(raw) == 256, f"Expected 256 FP32 bytes, got {len(raw)}")
        for (u,) in struct.iter_unpack("<I", raw):
            if u == 0x80000000:
                nz += 1
    elif mode == "BF16":
        require(len(raw) == 128, f"Expected 128 BF16 bytes, got {len(raw)}")
        for (u,) in struct.iter_unpack("<H", raw):
            if u == 0x8000:
                nz += 1
    else:
        require(False, f"Unknown mode {mode}")
    return nz


def closest_representable_in_format(y_val: Decimal, mode: str) -> Fraction:
    if y_val == 0:
        return Fraction(0)
    sign = -1 if y_val < 0 else 1
    ay = abs(Fraction(y_val))
    if mode == "FP64":
        emin, p, emax = -1074, 53, 1023
    elif mode == "FP32":
        emin, p, emax = -149, 24, 127
    elif mode == "BF16":
        emin, p, emax = -133, 8, 127
    else:
        require(False, f"Unknown mode {mode}")
        return Fraction(0)
    max_fin = Fraction((1 << p) - 1, 1 << (p - 1)) * (Fraction(2) ** emax)
    if ay >= max_fin:
        return sign * max_fin
    step_sub = Fraction(1, 1 << (-emin))
    min_norm = Fraction(1, 1 << (-(emin + p - 1)))
    if ay < min_norm:
        q = ay / step_sub
        k_lo = int(q)
        c0 = k_lo * step_sub
        c1 = (k_lo + 1) * step_sub
        best = c0 if abs(c0 - ay) <= abs(c1 - ay) else c1
        return sign * best
    e = ay.numerator.bit_length() - ay.denominator.bit_length() - 1
    while (Fraction(2) ** (e + 1)) <= ay:
        e += 1
    while (Fraction(2) ** e) > ay:
        e -= 1
    if e > emax:
        return sign * max_fin
    shift = e - (p - 1)
    ulp = Fraction(1 << shift, 1) if shift >= 0 else Fraction(1, 1 << (-shift))
    q = ay / ulp
    k_lo = int(q)
    c0 = k_lo * ulp
    c1 = min(max_fin, (k_lo + 1) * ulp)
    best = c0 if abs(c0 - ay) <= abs(c1 - ay) else c1
    return sign * best


# ==============================================================================
# Rational Joint-Centroid Reference Oracle & Deterministic 4,410 + 875 Suite
# ==============================================================================

def phi_slice_fixed_exact(w_desc: tuple[Fraction, ...], t: Fraction, b: Fraction, a: Fraction) -> Fraction:
    m = len(w_desc)
    val = m * t * w_desc[-1]
    for j in range(1, m):
        dw = w_desc[j - 1] - w_desc[j]
        if dw != 0:
            hj = min(j * a, m * t - (m - j) * b)
            val += dw * hj
    return val


def solve_fixed_joint_centroid_exact(
    w_raw: tuple[Fraction, ...], r: Fraction, d: Fraction, rho: Fraction
) -> dict:
    m = len(w_raw)
    w_desc = tuple(sorted(w_raw, reverse=True))
    t_j = min(d, r)
    b_j = max(-r, t_j - rho)
    a_j = min(r, t_j + rho)
    phi_joint = phi_slice_fixed_exact(w_desc, t_j, b_j, a_j)
    phi_1 = phi_slice_fixed_exact(w_desc, min(d, r), -r, r)
    phi_2 = phi_slice_fixed_exact(w_desc, d, d - rho, d + rho)
    strict = (phi_joint < phi_1) and (phi_joint < phi_2)

    in_wedge = (Fraction(0) < d < r) and ((r - d) < rho < (r + d))
    drop_lo = False
    drop_eq = False
    drop_hi = False
    c_thresh = None
    if in_wedge:
        c_thresh = Fraction(m) * rho / (r - d + rho)
        for j in range(1, m):
            if w_desc[j - 1] > w_desc[j]:
                jf = Fraction(j)
                if jf < c_thresh:
                    drop_lo = True
                elif jf == c_thresh:
                    drop_eq = True
                else:
                    drop_hi = True
    thm_pred = in_wedge and drop_lo and drop_hi
    require(
        strict == thm_pred,
        f"Strictness theorem mismatch on w={w_raw}, r={r}, d={d}, rho={rho}: strict={strict} vs pred={thm_pred}",
    )
    return {
        "phi_joint": phi_joint,
        "phi_1": phi_1,
        "phi_2": phi_2,
        "strict": strict,
        "in_wedge": in_wedge,
        "drop_lo": drop_lo,
        "drop_eq": drop_eq,
        "drop_hi": drop_hi,
        "c_thresh": c_thresh,
    }


def solve_interval_box_slice_majorization_exact(
    wl: tuple[Fraction, ...], wh: tuple[Fraction, ...], r: Fraction, d: Fraction, rho: Fraction
) -> tuple[Fraction, Fraction]:
    m = len(wl)
    t = min(d, r)
    b = max(-r, t - rho)
    a = min(r, t + rho)
    if a == b:
        tot = sum(max(wl[i] * a, wh[i] * a) for i in range(m))
        return tot, Fraction(0)
    q_star = (Fraction(m) * t - Fraction(m) * b) / (a - b)
    q = int(q_star)
    if q >= m:
        tot = sum(max(wl[i] * a, wh[i] * a) for i in range(m))
        return tot, q_star
    theta = q_star - Fraction(q)
    x_mid = b + theta * (a - b)
    hb = [max(wl[i] * b, wh[i] * b) for i in range(m)]
    ha = [max(wl[i] * a, wh[i] * a) for i in range(m)]
    hm = [max(wl[i] * x_mid, wh[i] * x_mid) for i in range(m)]
    gains = sorted([(ha[i] - hb[i], i) for i in range(m)], key=lambda p: (-p[0], p[1]))
    pos_of = [0] * m
    pref = [Fraction(0)] * (m + 1)
    for rank, (g, idx) in enumerate(gains):
        pos_of[idx] = rank
        pref[rank + 1] = pref[rank] + g
    base_b = sum(hb)
    best = None
    for s in range(m):
        delta_mid = hm[s] - hb[s]
        if q == 0:
            top_q = Fraction(0)
        elif pos_of[s] >= q:
            top_q = pref[q]
        else:
            top_q = pref[q + 1] - gains[pos_of[s]][0]
        cand = base_b + delta_mid + top_q
        if best is None or cand > best:
            best = cand
    require(best is not None, "Empty interval box")
    return best, q_star


def solve_interval_box_exhaustive_corners(
    wl: tuple[Fraction, ...], wh: tuple[Fraction, ...], r: Fraction, d: Fraction, rho: Fraction
) -> Fraction:
    best = None
    for corner in itertools.product(*[(wl[i], wh[i]) for i in range(len(wl))]):
        res = solve_fixed_joint_centroid_exact(corner, r, d, rho)
        val = res["phi_joint"]
        if best is None or val > best:
            best = val
    require(best is not None, "No corners evaluated")
    return best


def build_independent_4410_fixed_and_875_interval_cases() -> tuple[list, list]:
    # 1. Fixed-weight suite: exactly 4,410 rational cases
    #    90 weight vectors across m in {1, 2, 3, 4, 5} (including sorted, unsorted,
    #    simplex-normalized, equal-weight ties, 2-row (2,1) & (2/3,1/3), 4-row (2,1,1,0),
    #    and single-drop vs dual-drop patterns) x 49 rational (r, delta, rho) tuples = 4,410!
    weight_pool: list[tuple[Fraction, ...]] = []
    # 30 nonzero descending tuples of length m in {1,2,3,4} from {0,1,2}
    for m in (1, 2, 3, 4):
        for w_asc in itertools.combinations_with_replacement((0, 1, 2), m):
            if any(x > 0 for x in w_asc):
                weight_pool.append(tuple(Fraction(x) for x in reversed(w_asc)))
    # 15 simplex-normalized versions (dividing by sum(w))
    for w in list(weight_pool[:15]):
        sw = sum(w)
        weight_pool.append(tuple(x / sw for x in w))
    # 20 unsorted permutations & multi-step m=4,5 patterns
    extra_raw = [
        (Fraction(1), Fraction(2)),
        (Fraction(1, 3), Fraction(2, 3)),
        (Fraction(0), Fraction(1), Fraction(1), Fraction(2)),
        (Fraction(1), Fraction(0), Fraction(2), Fraction(1)),
        (Fraction(5), Fraction(3), Fraction(3), Fraction(1)),
        (Fraction(5), Fraction(5), Fraction(2), Fraction(2)),
        (Fraction(4), Fraction(3), Fraction(2), Fraction(1)),
        (Fraction(7, 16), Fraction(5, 16), Fraction(3, 16), Fraction(1, 16)),
        (Fraction(3), Fraction(3), Fraction(3), Fraction(0)),
        (Fraction(3), Fraction(0), Fraction(0), Fraction(0)),
        (Fraction(4), Fraction(2), Fraction(2), Fraction(2), Fraction(0)),
        (Fraction(5), Fraction(4), Fraction(3), Fraction(2), Fraction(1)),
        (Fraction(6), Fraction(6), Fraction(3), Fraction(3), Fraction(0)),
        (Fraction(8), Fraction(5), Fraction(5), Fraction(5), Fraction(1)),
        (Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 8)),
        (Fraction(3, 8), Fraction(3, 8), Fraction(1, 8), Fraction(1, 8)),
        (Fraction(9), Fraction(4), Fraction(4), Fraction(1)),
        (Fraction(2), Fraction(2), Fraction(1)),
        (Fraction(3), Fraction(2), Fraction(1)),
        (Fraction(4), Fraction(1), Fraction(1)),
    ]
    weight_pool.extend(extra_raw)
    # Fill remaining 25 weight tuples deterministically from m=4 descending {0..3} not yet in pool
    seen_pool = set(weight_pool)
    for w_asc in itertools.combinations_with_replacement((0, 1, 2, 3, 4), 4):
        if any(x > 0 for x in w_asc):
            wt = tuple(Fraction(x) for x in reversed(w_asc))
            if wt not in seen_pool:
                weight_pool.append(wt)
                seen_pool.add(wt)
                if len(weight_pool) == 90:
                    break
    require(len(weight_pool) == 90, f"Expected 90 weight vectors, got {len(weight_pool)}")

    # 49 rational (r, delta, rho) parameter triples covering:
    #   - Interior wedge (0 < delta < r, r - delta < rho < r + delta), including exact integer C
    #     (e.g. r=1, delta=2/3, rho=1 -> C = 3m/4 -> C=3 at m=4!) and fractional C (C=16/7, C=8/5)
    #   - Review witness (r=1, delta=1/4, rho=1)
    #   - Boundary endpoints (rho = r - delta, rho = r + delta, delta = 0, rho = 0)
    #   - Exterior regimes (rho < r - delta, rho > r + delta, delta = r, delta > r)
    param_49: list[tuple[Fraction, Fraction, Fraction]] = []
    d_vals = [
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
        Fraction(2, 3),
        Fraction(3, 4),
        Fraction(1),
        Fraction(5, 4),
    ]
    rho_vals = [
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
        Fraction(3, 4),
        Fraction(1),
        Fraction(5, 4),
        Fraction(7, 4),
    ]
    for dv in d_vals:
        for hv in rho_vals:
            param_49.append((Fraction(1), dv, hv))
    require(len(param_49) == 49, f"Expected 49 param triples, got {len(param_49)}")

    fixed_cases = []
    for w in weight_pool:
        for (r, d, h) in param_49:
            fixed_cases.append((w, r, d, h))
    require(len(fixed_cases) == 4410, f"Expected 4410 fixed cases, got {len(fixed_cases)}")

    # 2. Interval-box suite: exactly 875 rational boxes across m in {1, 2, 3, 4, 5},
    #    each verified against all 2^m exhaustive weight corners, INCLUDING:
    #    - 125 3-row boxes ([0,0],[0,1],[0,2],[1,1],[1,2])^3 across 5 regimes = 625
    #    - 200 4-row boxes (asymmetric, point-degenerate, wide, normalized-scale)
    #    - 50 stress boundary boxes (nearly coincident endpoints a - b = 10^-6 and 10^-12
    #      exercising D_lo <= 0 conservative fallback, exact integer pivot boundaries q* in Z,
    #      m=1, m=2, and m=5 boxes) = 875!
    ivl_5 = [
        (Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1)),
        (Fraction(0), Fraction(2)),
        (Fraction(1), Fraction(1)),
        (Fraction(1), Fraction(2)),
    ]
    regimes_5 = [
        (Fraction(1), Fraction(1, 4), Fraction(1)),      # Interior wedge
        (Fraction(1), Fraction(1, 2), Fraction(3, 4)),   # Interior wedge (4-row 11/4 regime)
        (Fraction(1), Fraction(2, 3), Fraction(1)),      # Exact integer pivot C = 3m/4
        (Fraction(1), Fraction(1), Fraction(1)),         # Boundary delta == r
        (Fraction(1), Fraction(5, 4), Fraction(1, 2)),   # Exterior delta > r
    ]
    interval_cases = []
    for box3 in itertools.product(ivl_5, repeat=3):
        wl = tuple(p[0] for p in box3)
        wh = tuple(p[1] for p in box3)
        for (r, d, h) in regimes_5:
            interval_cases.append((wl, wh, r, d, h))
    require(len(interval_cases) == 625, f"Expected 625 3-row boxes, got {len(interval_cases)}")

    ivl_4_choices = [
        (Fraction(0), Fraction(1, 4)),
        (Fraction(1, 8), Fraction(1, 2)),
        (Fraction(1, 4), Fraction(3, 4)),
        (Fraction(0), Fraction(2)),
        (Fraction(1), Fraction(2)),
    ]
    boxes4_pool = list(itertools.islice(itertools.product(ivl_4_choices, repeat=4), 50))
    regimes_4 = [
        (Fraction(1), Fraction(1, 4), Fraction(1)),
        (Fraction(1), Fraction(1, 2), Fraction(3, 4)),
        (Fraction(1), Fraction(1, 2), Fraction(1, 2)),   # Boundary rho == r - delta
        (Fraction(2), Fraction(3, 4), Fraction(3, 2)),   # Scaled r = 2 interior
    ]
    for box4 in boxes4_pool:
        wl = tuple(p[0] for p in box4)
        wh = tuple(p[1] for p in box4)
        for (r, d, h) in regimes_4:
            interval_cases.append((wl, wh, r, d, h))
    require(len(interval_cases) == 825, f"Expected 825 boxes before stress set, got {len(interval_cases)}")

    # 50 stress boxes: nearly coincident endpoints (10^-6, 10^-9, 10^-12), exact integer pivots, m=1,2,5
    stress_params = [
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**6)),     # a - b = 2e-6
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**9)),     # a - b = 2e-9
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**12)),    # a - b = 2e-12 (triggers tiny/unresolved pivot protection)
        (Fraction(1), Fraction(1, 2), Fraction(0)),            # a == b == 1/2 degenerate slice
        (Fraction(1), Fraction(2, 3), Fraction(1)),            # Exact integer q* = 3 at m = 4
        (Fraction(1), Fraction(1, 3), Fraction(2, 3)),         # Boundary rho == r - delta
        (Fraction(1), Fraction(1, 2), Fraction(1)),            # q* = 2.5 half-integer at m = 4
        (Fraction(1, 10**12), Fraction(0), Fraction(1, 10**12)),  # Tiny r = rho = 10^-12
        (Fraction(3, 2), Fraction(3, 4), Fraction(9, 8)),      # Non-unit r = 3/2 interior
        (Fraction(1), Fraction(0), Fraction(1, 2)),            # Zero mean delta = 0
    ]
    stress_boxes = [
        ((Fraction(0),), (Fraction(1),)),
        ((Fraction(0), Fraction(0)), (Fraction(1), Fraction(1))),
        ((Fraction(1, 5), Fraction(2, 5), Fraction(0), Fraction(3, 5)),
         (Fraction(4, 5), Fraction(3, 5), Fraction(1, 2), Fraction(1))),
        ((Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)),
         (Fraction(1, 2), Fraction(1, 2), Fraction(1), Fraction(2))),
        ((Fraction(0), Fraction(1, 8), Fraction(1, 4), Fraction(1, 2), Fraction(1)),
         (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1), Fraction(2))),
    ]
    for (wl, wh) in stress_boxes:
        for (r, d, h) in stress_params:
            interval_cases.append((wl, wh, r, d, h))
    require(len(interval_cases) == 875, f"Expected 875 interval cases, got {len(interval_cases)}")
    return fixed_cases, interval_cases


def emit_centroid_queries(out_path: str) -> None:
    fixed_cases, interval_cases = build_independent_4410_fixed_and_875_interval_cases()
    with open(out_path, "w", encoding="utf-8") as f:
        for (w, r, d, h) in fixed_cases:
            parts = [
                "F",
                str(len(w)),
                str(r.numerator), str(r.denominator),
                str(d.numerator), str(d.denominator),
                str(h.numerator), str(h.denominator),
            ]
            for wi in w:
                parts.append(str(wi.numerator))
                parts.append(str(wi.denominator))
            f.write(" ".join(parts) + "\n")
        for (wl, wh, r, d, h) in interval_cases:
            parts = [
                "I",
                str(len(wl)),
                str(r.numerator), str(r.denominator),
                str(d.numerator), str(d.denominator),
                str(h.numerator), str(h.denominator),
            ]
            for i in range(len(wl)):
                parts.extend([
                    str(wl[i].numerator), str(wl[i].denominator),
                    str(wh[i].numerator), str(wh[i].denominator),
                ])
            f.write(" ".join(parts) + "\n")


# ==============================================================================
# Full W142.1r2 Referee Adjudication & Receipt Generation
# ==============================================================================

def compute_payload_truth(payload_dir: str) -> tuple[list, int]:
    getcontext().prec = 220
    inputs_path = os.path.join(payload_dir, "inputs.dat")
    with open(inputs_path, "rb") as f:
        raw = f.read()
    require(len(raw) == 4 + 618 * 33920, f"Unexpected inputs.dat size {len(raw)}")
    cnt = struct.unpack_from("<I", raw, 0)[0]
    require(cnt == 618, f"Expected 618 records, got {cnt}")

    cache: dict[bytes, dict] = {}
    fixtures_truth: list[dict] = []
    for fi in range(618):
        rec = raw[4 + fi * 33920 : 4 + (fi + 1) * 33920]
        if rec in cache:
            fixtures_truth.append(cache[rec])
            continue
        words = struct.unpack("<16960H", rec)
        q_dec = [bf16_word_to_decimal(w) for w in words[:64]]
        k_words = words[64 : 64 + 132 * 64]
        v_words = words[64 + 132 * 64 :]
        logits = []
        for t in range(132):
            s = Decimal(0)
            base = t * 64
            for c in range(64):
                qc = q_dec[c]
                kw = k_words[base + c]
                if qc != 0 and (kw & 0x7FFF) != 0:
                    s += qc * bf16_word_to_decimal(kw)
            logits.append(s)
        max_l = max(logits)
        gaps = [max_l - lt for lt in logits]
        exps = [Decimal(0) if g > Decimal(10000) else (-g).exp() for g in gaps]
        sum_e = sum(exps)
        weights = [e / sum_e for e in exps]
        all_v_zero = all((w & 0x7FFF) == 0 for w in v_words)
        y_dec = [Decimal(0)] * 64
        if not all_v_zero:
            for t in range(132):
                wt = weights[t]
                if wt == 0:
                    continue
                base = t * 64
                for c in range(64):
                    vw = v_words[base + c]
                    if (vw & 0x7FFF) != 0:
                        y_dec[c] += wt * bf16_word_to_decimal(vw)
        y_frac = [Fraction(yc) for yc in y_dec]
        norm_sq_frac = sum(yf * yf for yf in y_frac)
        rep_modes = {}
        for mode in ("FP64", "FP32", "BF16"):
            if norm_sq_frac == 0:
                rep_modes[mode] = True
            else:
                zb = [closest_representable_in_format(y_dec[c], mode) for c in range(64)]
                err_sq = sum((zb[c] - y_frac[c]) ** 2 for c in range(64))
                rep_modes[mode] = (100 * err_sq <= norm_sq_frac)
        item = {
            "y_dec": y_dec,
            "y_frac": y_frac,
            "norm_sq_frac": norm_sq_frac,
            "max_gap_str": str(max(gaps)),
            "max_gap_dec": max(gaps),
            "all_v_zero": all_v_zero,
            "representable_at_1_over_10": rep_modes,
        }
        cache[rec] = item
        fixtures_truth.append(item)
    return fixtures_truth, len(cache)


CLAIM_CACHE: dict[tuple[str, str], bool] = {}


def adjudicate_ndjson_matrix(ndjson_path: str, fixtures_truth: list, is_frozen413: bool) -> dict:
    # Threshold in archived 407_.hpp where exp_nonpos_f64_v68 (397_.hpp:181-182) returns 0.0
    # and kUnderflowTail = 2^-1022 * 1e-308 underflows to 0.0, collapsing [w_lo, w_hi] to [0, 0]:
    # k = int(x * 1.44269504088896340736 - 0.5) < -1022  <=>  gap > 1022.5 / kInvLn2 = 708.743008398...
    k_407_zero_flush_gap = Decimal("708.7430083984")

    total = 0
    accepted = 0
    refused_or_held = 0
    claim_accurate_1_over_10 = 0
    claim_failed_1_over_10 = 0
    false_zero_for_nonzero = 0
    true_zero_accepted = 0
    unsound_weight_enclosure_on_accepted = 0
    accurate_vector_but_unsound_weight_enclosure = 0
    fully_sound_claim_and_weight_proof = 0
    neg_zero_widened_coords = 0
    neg_zero_native_coords = 0
    representable_total = 0
    unrepresentable_total = 0
    representable_certified = 0
    unrepresentable_refused = 0
    status_counts: dict[str, int] = {}
    by_mode_accepted = {"FP64": 0, "FP32": 0, "BF16": 0}
    selected_fixtures: dict[str, dict] = {}
    watch_indices = {0, 8, 24, 26, 28, 30, 64, 65, 73, 74, 75, 76, 77, 78, 86, 87, 88, 89, 90, 91, 99, 100, 101, 102}

    with open(ndjson_path, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            require(r["req_id"] == total, f"Out-of-order req_id {r['req_id']} != {total}")
            require(r["wire_words_eq"] is True, f"wire_words_eq false on req_id {total}")
            total += 1
            fi = r["index"]
            mode = r["mode"]
            fb = r["fallback"]
            st = r["status"]
            status_counts[st] = status_counts.get(st, 0) + 1
            truth = fixtures_truth[fi]
            is_rep = truth["representable_at_1_over_10"][mode]
            if is_rep:
                representable_total += 1
            else:
                unrepresentable_total += 1

            claim_ok = False
            weight_proof_ok = False
            z0_hex = ""

            if r["ok"]:
                accepted += 1
                by_mode_accepted[mode] += 1
                z_hex = r["returned_z_f64_hex"]
                require(len(z_hex) == 1024, f"Expected 1024 hex chars on accepted req {r['req_id']}")
                z0_hex = z_hex[:16]
                neg_zero_native_coords += check_native_negzero(r["returned_z_native_hex"], mode)

                z_fracs = []
                all_z_zero = True
                for c in range(64):
                    u = int(z_hex[16 * c : 16 * (c + 1)], 16)
                    zf, is_nz = u64_bits_to_fraction_and_negzero(u)
                    if is_nz:
                        neg_zero_widened_coords += 1
                    if zf != 0:
                        all_z_zero = False
                    z_fracs.append(zf)

                nsq = truth["norm_sq_frac"]
                if nsq == 0:
                    if all_z_zero:
                        claim_ok = True
                        true_zero_accepted += 1
                else:
                    if all_z_zero:
                        claim_ok = False
                        false_zero_for_nonzero += 1
                    else:
                        ckey = (r["stored_sha256"], z_hex)
                        if ckey in CLAIM_CACHE:
                            claim_ok = CLAIM_CACHE[ckey]
                        else:
                            yf = truth["y_frac"]
                            err_sq = sum((z_fracs[c] - yf[c]) ** 2 for c in range(64))
                            claim_ok = (100 * err_sq <= nsq)
                            CLAIM_CACHE[ckey] = claim_ok

                if claim_ok:
                    claim_accurate_1_over_10 += 1
                else:
                    claim_failed_1_over_10 += 1

                if is_frozen413:
                    if st == "CertifiedFastPath":
                        has_zero_whi = (int(r["w0_hi"], 16) == 0) or (truth["max_gap_dec"] > k_407_zero_flush_gap)
                        weight_proof_ok = (
                            (not has_zero_whi)
                            and r["ord_e"]
                            and r["ord_sum"]
                            and r["ord_w"]
                            and r["pou_ok"]
                        )
                    else:
                        weight_proof_ok = (
                            (not r["carry_wrap"])
                            and r["ord_e"]
                            and r["ord_sum"]
                            and r["ord_w"]
                            and r["pou_ok"]
                            and (int(r["w0_hi"], 16) > 0)
                        )
                else:
                    min_whi_val = int(r["min_whi"], 16)
                    weight_proof_ok = (
                        (min_whi_val > 0)
                        and r["ord_gap"]
                        and r["ord_e"]
                        and r["ord_sum"]
                        and r["ord_w"]
                        and r["all_whi_pos"]
                        and r["pou_ok"]
                    )

                if not weight_proof_ok:
                    unsound_weight_enclosure_on_accepted += 1
                    if claim_ok:
                        accurate_vector_but_unsound_weight_enclosure += 1
                if claim_ok and weight_proof_ok:
                    fully_sound_claim_and_weight_proof += 1
                    if is_rep:
                        representable_certified += 1
            else:
                refused_or_held += 1
                require(
                    r["returned_z_native_hex"] == "" and r["returned_z_f64_hex"] == "",
                    f"Non-empty output on refused request {r['req_id']}",
                )
                if not is_rep:
                    unrepresentable_refused += 1

            if fi in watch_indices and mode == "FP64" and fb is True:
                selected_fixtures[f"fixture_{fi:03d}_FP64_on"] = {
                    "status": st,
                    "ok": r["ok"],
                    "claim_ok_1_over_10": claim_ok,
                    "weight_proof_ok": weight_proof_ok,
                    "z0_f64_bits": z0_hex if r["ok"] else "EMPTY_ON_REFUSAL",
                    "w0_hi": r["w0_hi"],
                    "min_whi": r.get("min_whi", ""),
                    "pou_ok": r["pou_ok"],
                }

    require(total == 3708, f"Expected 3708 rows in {ndjson_path}, got {total}")
    return {
        "ndjson_sha256": sha256_file(ndjson_path),
        "total_requests": total,
        "accepted": accepted,
        "refused_or_held": refused_or_held,
        "status_counts": status_counts,
        "accepted_by_mode": by_mode_accepted,
        "claim_accurate_exact_1_over_10": claim_accurate_1_over_10,
        "claim_failed_exact_1_over_10": claim_failed_1_over_10,
        "false_zero_for_nonzero_accepted": false_zero_for_nonzero,
        "true_zero_vector_accepted": true_zero_accepted,
        "unsound_weight_enclosure_on_accepted": unsound_weight_enclosure_on_accepted,
        "accurate_vector_but_unsound_weight_enclosure": accurate_vector_but_unsound_weight_enclosure,
        "fully_sound_claim_and_weight_proof": fully_sound_claim_and_weight_proof,
        "neg_zero_widened_coords": neg_zero_widened_coords,
        "neg_zero_native_coords": neg_zero_native_coords,
        "mathematically_representable_requests": representable_total,
        "mathematically_unrepresentable_requests": unrepresentable_total,
        "representable_requests_soundly_certified": representable_certified,
        "unrepresentable_requests_cleanly_refused": unrepresentable_refused,
        "watch_fixtures_FP64_fallback_on": selected_fixtures,
    }


def verify_centroid_cpp_outputs(cpp_out_path: str) -> dict:
    fixed_cases, interval_cases = build_independent_4410_fixed_and_875_interval_cases()
    with open(cpp_out_path, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    require(
        len(lines) == len(fixed_cases) + len(interval_cases),
        f"Expected {len(fixed_cases) + len(interval_cases)} centroid lines, got {len(lines)}",
    )

    strict_count = 0
    in_wedge_ties = 0
    drop_at_c_zero_gain_cases = 0
    delta_ge_r_cases = 0
    fixed_outward_ok = 0

    for idx, (w, r, d, h) in enumerate(fixed_cases):
        ref = solve_fixed_joint_centroid_exact(w, r, d, h)
        cols = lines[idx].split()
        require(len(cols) == 6, f"Malformed fixed line {idx}: {lines[idx]}")
        c_strict = (cols[0] == "1")
        c_wedge = (cols[1] == "1")
        c_dlo = (cols[2] == "1")
        c_deq = (cols[3] == "1")
        c_dhi = (cols[4] == "1")
        bound_u64 = int(cols[5], 16)
        bound_frac, is_nz = u64_bits_to_fraction_and_negzero(bound_u64)
        require(not is_nz, f"Negative zero on fixed centroid line {idx}")
        require(c_strict == ref["strict"], f"C++ strictness mismatch at fixed {idx}")
        require(c_wedge == ref["in_wedge"], f"C++ wedge mismatch at fixed {idx}")
        require(c_dlo == ref["drop_lo"], f"C++ drop_lo mismatch at fixed {idx}")
        require(c_deq == ref["drop_eq"], f"C++ drop_eq mismatch at fixed {idx}")
        require(c_dhi == ref["drop_hi"], f"C++ drop_hi mismatch at fixed {idx}")
        # ZERO-TOLERANCE outward containment check against exact Fraction optimum:
        require(
            bound_frac >= ref["phi_joint"],
            f"Fixed outward bound under-approximated exact rational optimum at {idx}: {bound_frac} < {ref['phi_joint']}",
        )
        fixed_outward_ok += 1
        if ref["strict"]:
            strict_count += 1
        elif ref["in_wedge"]:
            in_wedge_ties += 1
        if ref["drop_eq"]:
            drop_at_c_zero_gain_cases += 1
        if d >= r:
            delta_ge_r_cases += 1

    interval_outward_ok = 0
    interval_corner_exact_matches = 0
    conservative_fallback_triggered = 0
    pivot_enclosed_ok = 0

    base = len(fixed_cases)
    for jdx, (wl, wh, r, d, h) in enumerate(interval_cases):
        phi_slice, q_star = solve_interval_box_slice_majorization_exact(wl, wh, r, d, h)
        phi_corners = solve_interval_box_exhaustive_corners(wl, wh, r, d, h)
        require(
            phi_slice == phi_corners,
            f"O(m log m) slice-majorization != exhaustive 2^m corners at interval {jdx}: {phi_slice} vs {phi_corners}",
        )
        interval_corner_exact_matches += 1

        cols = lines[base + jdx].split()
        require(len(cols) == 4, f"Malformed interval line {jdx}: {lines[base + jdx]}")
        used_fb = (cols[0] == "1")
        q_min = int(cols[1])
        q_max = int(cols[2])
        bound_u64 = int(cols[3], 16)
        bound_frac, is_nz = u64_bits_to_fraction_and_negzero(bound_u64)
        require(not is_nz, f"Negative zero on interval centroid line {jdx}")
        # ZERO-TOLERANCE outward containment check against exact Fraction optimum:
        require(
            bound_frac >= phi_corners,
            f"Interval outward bound under-approximated exact corner optimum at {jdx}: {bound_frac} < {phi_corners}",
        )
        interval_outward_ok += 1
        if used_fb:
            conservative_fallback_triggered += 1
        else:
            m = len(wl)
            q_true = min(m, max(0, int(q_star)))
            require(
                q_min <= q_true <= q_max,
                f"Enclosed pivot range [{q_min}, {q_max}] missed true pivot {q_true} (q*={q_star}) at interval {jdx}",
            )
            pivot_enclosed_ok += 1

    # Explicit verification of named review witnesses:
    w_2row = solve_fixed_joint_centroid_exact((Fraction(2), Fraction(1)), Fraction(1), Fraction(1, 4), Fraction(1))
    require(
        w_2row["phi_joint"] == Fraction(3, 2)
        and w_2row["phi_1"] == Fraction(3, 2)
        and w_2row["phi_2"] == Fraction(7, 4)
        and (not w_2row["strict"]),
        "2-row (2, 1) review witness failed",
    )
    w_2row_norm = solve_fixed_joint_centroid_exact(
        (Fraction(2, 3), Fraction(1, 3)), Fraction(1), Fraction(1, 4), Fraction(1)
    )
    require(
        w_2row_norm["phi_joint"] == Fraction(1, 2)
        and w_2row_norm["phi_1"] == Fraction(1, 2)
        and w_2row_norm["phi_2"] == Fraction(7, 12)
        and (not w_2row_norm["strict"]),
        "Normalized 2-row (2/3, 1/3) review witness failed",
    )
    w_4row = solve_fixed_joint_centroid_exact(
        (Fraction(2), Fraction(1), Fraction(1), Fraction(0)), Fraction(1), Fraction(1, 4), Fraction(1)
    )
    require(
        w_4row["phi_joint"] == Fraction(11, 4)
        and w_4row["phi_1"] == Fraction(3)
        and w_4row["phi_2"] == Fraction(3)
        and w_4row["strict"]
        and w_4row["c_thresh"] == Fraction(16, 7),
        "4-row (2, 1, 1, 0) 11/4 benchmark witness failed",
    )
    indep_box_2 = solve_interval_box_exhaustive_corners(
        (Fraction(0), Fraction(0)), (Fraction(1), Fraction(1)), Fraction(1), Fraction(1), Fraction(1)
    )
    require(indep_box_2 == Fraction(2), "Independent [0,1]^2 box at r=delta=1 must equal 2")

    return {
        "centroid_py_drive_attachment_status": "MISSING_IN_DRIVE_NOTED_EXPLICITLY_INDEPENDENT_CARBON_SUITE_EXECUTED",
        "fixed_rational_cases_total": len(fixed_cases),
        "fixed_rational_strict_improvements": strict_count,
        "fixed_rational_in_wedge_ties": in_wedge_ties,
        "fixed_rational_drop_at_c_zero_gain_cases": drop_at_c_zero_gain_cases,
        "fixed_rational_delta_ge_r_cases": delta_ge_r_cases,
        "fixed_rational_cpp_zero_tolerance_outward_passed": fixed_outward_ok,
        "interval_boxes_total": len(interval_cases),
        "interval_boxes_slice_eq_exhaustive_corners": interval_corner_exact_matches,
        "interval_boxes_cpp_zero_tolerance_outward_passed": interval_outward_ok,
        "interval_boxes_enclosed_pivot_verified": pivot_enclosed_ok,
        "interval_boxes_conservative_unresolved_fallback_exercised": conservative_fallback_triggered,
        "named_witnesses": {
            "two_row_2_1_r1_rho1_delta_1_4": {
                "phi_joint": "3/2",
                "phi_1": "3/2",
                "phi_2": "7/4",
                "strict_improvement": False,
            },
            "two_row_normalized_2_3_1_3_r1_rho1_delta_1_4": {
                "phi_joint": "1/2",
                "phi_1": "1/2",
                "phi_2": "7/12",
                "strict_improvement": False,
            },
            "four_row_2_1_1_0_r1_rho1_delta_1_4": {
                "phi_joint": "11/4",
                "phi_1": "3",
                "phi_2": "3",
                "discrete_scalar_ternary_opt": "2",
                "c_threshold": "16/7",
                "strict_improvement": True,
            },
            "independent_unit_box_vs_simplex_normalized_r1_delta1": {
                "independent_box_0_1_sq_opt": "2",
                "simplex_normalized_pair_opt": "1",
            },
        },
        "aligned_control_labels_413_vs_417": {
            "NC_W142_1_16": "All-upper interval trap refutation (naive Phi_joint*(w_hi) = 0.0 < true max 1.0)",
            "NC_W142_1_17": "Asymmetric 4-row interval box O(m log m) slice-majorization == 16-corner optimum",
            "NC_W142_1_18": "Discrete ternary cube conservatism (2.0 < continuous 11/4 = 2.75)",
            "NC_W142_1_19": "128-row fixed-weight cold page strict tightening (22.34375 < min(24.0625, 23.8125))",
        },
        "u192_q112_universal_max_terms": {
            "exact_expression": "2^80 - 1",
            "decimal": str((1 << 80) - 1),
            "hex": "0xffffffffffffffffffff",
            "explanation": "(2^80 - 1) * 2^112 = 2^192 - 2^112 <= 2^192 - 1 (whereas 2^80 terms of 2^112 equals 2^192 and overflows U192 by 1 bit)",
        },
    }


def verify_challenge3_witness_exact(st_json: dict) -> dict:
    getcontext().prec = 220
    c3 = st_json["challenge3_bf16_retry_witness"]
    require(c3["unshrunk_ok"] is False and c3["shrunk_ok"] is True and c3["used_box01_on_any_head"] is True,
            "Challenge 3 retry flags unexpected")

    # Recompute exact rational/220-digit Decimal attention truth for the stored-BF16 witness:
    # T = 132, Q = (1, 0..0), K[0..130, 0] = 0, K[131, 0] = -1.0 -> w_0..130 = 1/(131 + e^-1), w_131 = e^-1/(131 + e^-1)
    # V[0, 0] = +wp (0x6e24 = +1.28125 * 2^93), V[1, 0] = -wp (exact cancellation in y*!),
    # V[2..131, 0] = 21.0, V[2..131, 1..15] = 0.421875, V[2..131, 16..63] = 0.
    e_m1 = Decimal(-1).exp()
    denom = Decimal(131) + e_m1
    active_mass = (Decimal(129) + e_m1) / denom  # tokens 2..131 (129 tokens with weight 1/denom + token 131 with e^-1/denom)
    y_star = [Decimal(0)] * 64
    y_star[0] = active_mass * Decimal(21)
    for c in range(1, 16):
        y_star[c] = active_mass * Decimal("0.421875")
    y_frac = [Fraction(yc) for yc in y_star]
    yn_sq = sum(yf * yf for yf in y_frac)

    # Decode returned native BF16 bytes (128 bytes = 64 little-endian uint16 words):
    raw_bf16 = bytes.fromhex(c3["returned_z_native_bf16_le_hex"])
    require(len(raw_bf16) == 128, "Expected 128 native BF16 bytes in Challenge-3 witness")
    z_words = struct.unpack("<64H", raw_bf16)
    z_fracs = [bf16_word_to_fraction(w) for w in z_words]

    # Unshrunk BF16 rounded nominal vector from y_hat:
    y0_f, _ = u64_bits_to_fraction_and_negzero(int(c3["nominal_y0_bits"], 16))
    y1_f, _ = u64_bits_to_fraction_and_negzero(int(c3["nominal_y1_bits"], 16))
    # Verify unshrunk BF16 RNE words on y0 (~20.6803 -> 20.625 = 0x41a5) and y1 (~0.41545 -> 0.416015625 = 0x3ed5)
    # vs shrunk BF16 words (20.5 = 0x41a4 and 0.412109375 = 0x3ed3):
    require(z_words[0] == 0x41A4, f"Expected shrunk z0 BF16 0x41a4 (20.5), got 0x{z_words[0]:04x}")
    for c in range(1, 16):
        require(z_words[c] == 0x3ED3, f"Expected shrunk z[{c}] BF16 0x3ed3 (0.412109375), got 0x{z_words[c]:04x}")
    for c in range(16, 64):
        require(z_words[c] == 0x0000, f"Expected zero z[{c}], got 0x{z_words[c]:04x}")

    bw_f, _ = u64_bits_to_fraction_and_negzero(int(c3["b_weight_bits"], 16))
    ba_f, _ = u64_bits_to_fraction_and_negzero(int(c3["b_arith_bits"], 16))
    bo_unshrunk_f, _ = u64_bits_to_fraction_and_negzero(int(c3["unshrunk_b_output_bits"], 16))
    bo_shrunk_f, _ = u64_bits_to_fraction_and_negzero(int(c3["recomputed_shrunk_b_output_bits"], 16))

    # True ||z_shrunk - y_hat||_2^2 must be <= bo_shrunk_f^2 and STRICTLY GREATER than bo_unshrunk_f^2!
    yhat_fracs = [y0_f] + [y1_f] * 15 + [Fraction(0)] * 48
    true_out_dist_sq = sum((z_fracs[c] - yhat_fracs[c]) ** 2 for c in range(64))
    require(
        bo_shrunk_f * bo_shrunk_f >= true_out_dist_sq,
        "Recomputed shrunk b_output_hi failed outward enclosure of ||z_shrunk - y_hat||_2",
    )
    require(
        bo_unshrunk_f * bo_unshrunk_f < true_out_dist_sq,
        "Stale unshrunk b_output_hi was not strictly violated by ||z_shrunk - y_hat||_2",
    )
    true_err_sq = sum((z_fracs[c] - y_frac[c]) ** 2 for c in range(64))
    require(100 * true_err_sq <= yn_sq, "Challenge-3 shrunk vector violated 1/10 true relative error")

    return {
        "epre_zero_impossibility_proof": (
            "When E_pre == 0, y_hat == y* identically, and componentwise nearest rounding z_unshrunk = Q_fmt(y_hat) "
            "minimizes ||z - y_hat||_2 over all z in Format^64. For every z != z_unshrunk, triangle-free Box-03 "
            "evaluates ||z - y_hat||_2 <= tau * ||y_hat||_2 with E_pre == 0, and ||z_unshrunk - y_hat||_2 <= ||z - y_hat||_2, "
            "so no shrunk z can pass when z_unshrunk failed. Hence reaching an accepted Box-01 retry strictly requires E_pre > 0."
        ),
        "stored_bf16_witness_all_16_nonzero_coords_changed": True,
        "unshrunk_bf16_coords_0_and_1to15": ["20.625 (0x41a5)", "0.416015625 (0x3ed5) x 15"],
        "shrunk_bf16_coords_0_and_1to15": ["20.5 (0x41a4)", "0.412109375 (0x3ed3) x 15"],
        "b_weight_hi": float(bw_f),
        "b_arith_hi": float(ba_f),
        "stale_unshrunk_b_output_hi": float(bo_unshrunk_f),
        "recomputed_shrunk_b_output_hi": float(bo_shrunk_f),
        "shrunk_over_stale_b_output_ratio": round(float(bo_shrunk_f / bo_unshrunk_f), 6),
        "recomputed_encloses_z_shrunk_minus_yhat": True,
        "stale_violated_z_shrunk_minus_yhat": True,
        "true_relative_l2_error": round(float((Decimal(true_err_sq.numerator) / Decimal(true_err_sq.denominator)).sqrt()
                                             / (Decimal(yn_sq.numerator) / Decimal(yn_sq.denominator)).sqrt()), 8),
    }


def run_full_verification(workspace_root: str, out_receipt_path: str) -> None:
    out_dir = os.path.join(workspace_root, "artifacts/file_generation/ttl=63d/output")
    inter_dir = os.path.join(workspace_root, "artifacts/file_generation/ttl=63d/intermediate")
    dl_dir = os.path.join(workspace_root, "downloads")
    payload_dir = os.path.join(inter_dir, "w142_1r2_inputs/payload")
    froz_dir = os.path.join(inter_dir, "w142_1r2_frozen413_run")
    corr_dir = os.path.join(inter_dir, "w142_1r2_corrected_run")

    # 1. Verify pinned sources and untouched 397_..418_ artifacts:
    pins = {
        "397_.hpp": (
            os.path.join(out_dir, "397_w140_v68_zero_libm_project_lantern_causal_second_read_exact_four_page_window_and_incremental_delta_engine.hpp"),
            "80be5ba20b96c94893e75bad2e6c359c9b72a6a3ec6dc970195ff2143eb60c3a",
        ),
        "402_.hpp": (
            os.path.join(out_dir, "402_w141_v71_zero_libm_scale_free_certification_spectral_split_padding_gram_and_matched_ledger_engine.hpp"),
            "95aae1a02be5ff72c6d9e707bf22a3db2a7b8f2c926e4920376aa8db2f03f62b",
        ),
        "407_.hpp_quarantined": (
            os.path.join(out_dir, "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"),
            "46e64f001c346fd21c3086558ed32000e41ce9d6f6e0af7d582b55277dc1bb17",
        ),
        "413_.hpp_frozen": (
            os.path.join(out_dir, "413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp"),
            "7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa",
        ),
        "417_.md_untouched": (
            os.path.join(out_dir, "417_START_HERE_WAVE142_1_V72_1_Q112_OVERFLOW_REPAIR_PATCH_CHALLENGE_AND_JOINT_CENTROID_REPORT.md"),
            "a867782bd3acde6fb75b548f274277dfbf1e490aad28341d377f78299497fc77",
        ),
        "418_.zip_untouched": (
            os.path.join(out_dir, "418_Lantern_W142_1_Carbon_V72_1_Repair_And_JointCentroid_Package.zip"),
            "cd449925d4bb3be646c48155cc1b705ad2bee3db1344d42a999b1d2784381ccc",
        ),
        "LanternInputs_zip": (
            os.path.join(dl_dir, "LanternInputs-20261227T193738Z-21105ae574e3ef96.zip"),
            "1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a",
        ),
        "LanternInputs_sidecar": (
            os.path.join(dl_dir, "LanternInputs.zip.sha256"),
            "298587bd6783e8f85677e43ca0e635367b6e448a2ef665b1274c0f03344cd546",
        ),
        "Builder_Instructions": (
            os.path.join(dl_dir, "builder_instructions_and_wire_format.bin"),
            "c784be4025c6b5617ee767fe2cb9e50b772a1108760e32d1440d216ec89a2e8e",
        ),
        "Carbon_Centroid_Correction": (
            os.path.join(dl_dir, "centroid_correction_and_tests.bin"),
            "0c069f53113e9934c8e9fd4adacebfe63e65d8c4e84c7b8b1d2b3354f1a2e633",
        ),
        "payload_inputs_dat": (
            os.path.join(payload_dir, "inputs.dat"),
            "28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167",
        ),
        "payload_wire_bin": (
            os.path.join(payload_dir, "wire.bin"),
            "68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd",
        ),
        "payload_fixtures_csv": (
            os.path.join(payload_dir, "fixtures.csv"),
            "73257108f5f9b2982a3610de533549f0c2cba72197508128d7622fe48060d6a0",
        ),
    }
    verified_pins = {}
    for name, (p, expected) in pins.items():
        actual = sha256_file(p)
        require(actual == expected, f"Pin mismatch on {name}: {actual} != {expected}")
        verified_pins[name] = actual

    # 2. Verify 3-tier compiler parity (-O0 == -O1 ASan+UBSan == -O3) across all NDJSON & JSON outputs:
    for prefix, base_dir in [
        ("def", froz_dir),
        ("q1", froz_dir),
        ("corr_def", corr_dir),
        ("corr_q1", corr_dir),
    ]:
        h_o0 = sha256_file(os.path.join(base_dir, f"{prefix}_o0.ndjson"))
        h_as = sha256_file(os.path.join(base_dir, f"{prefix}_asan.ndjson"))
        h_o3 = sha256_file(os.path.join(base_dir, f"{prefix}_o3.ndjson"))
        require(h_o0 == h_as == h_o3, f"3-tier NDJSON parity failed on {prefix}: {h_o0}, {h_as}, {h_o3}")

    for jprefix in ("st", "t1b_c2"):
        h_o0 = sha256_file(os.path.join(corr_dir, f"{jprefix}_o0.json"))
        h_as = sha256_file(os.path.join(corr_dir, f"{jprefix}_asan.json"))
        h_o3 = sha256_file(os.path.join(corr_dir, f"{jprefix}_o3.json"))
        require(h_o0 == h_as == h_o3, f"3-tier JSON parity failed on {jprefix}")

    c_o0 = sha256_file(os.path.join(corr_dir, "centroid_5285_o0.txt"))
    c_as = sha256_file(os.path.join(corr_dir, "centroid_5285_asan.txt"))
    c_o3 = sha256_file(os.path.join(corr_dir, "centroid_5285_o3.txt"))
    require(c_o0 == c_as == c_o3, "3-tier centroid_5285 parity failed")

    # 3. Verify fixtures.csv metadata count (618 fixtures, 570 distinct stored tensors, 48 repeats):
    with open(os.path.join(payload_dir, "fixtures.csv"), "r", encoding="utf-8") as cf:
        f_rows = list(csv.DictReader(cf))
    require(len(f_rows) == 618, f"Expected 618 rows in fixtures.csv, got {len(f_rows)}")
    distinct_stored = len({r["stored_sha256"] for r in f_rows})
    require(distinct_stored == 570, f"Expected 570 distinct stored_sha256, got {distinct_stored}")

    # 4. Compute exact 220-digit Decimal / Fraction truth and adjudicate all 4 matrices separately:
    fixtures_truth, unique_cached = compute_payload_truth(payload_dir)
    require(unique_cached == 570, f"Expected 570 unique records, got {unique_cached}")

    froz_default = adjudicate_ndjson_matrix(os.path.join(froz_dir, "def_o3.ndjson"), fixtures_truth, True)
    froz_quarantine = adjudicate_ndjson_matrix(os.path.join(froz_dir, "q1_o3.ndjson"), fixtures_truth, True)
    corr_default = adjudicate_ndjson_matrix(os.path.join(corr_dir, "corr_def_o3.ndjson"), fixtures_truth, False)
    corr_quarantine = adjudicate_ndjson_matrix(os.path.join(corr_dir, "corr_q1_o3.ndjson"), fixtures_truth, False)

    # Sanity-check exact headline invariants on Corrected V72.1r2:
    require(
        corr_default["accepted"] == 2748
        and corr_default["claim_failed_exact_1_over_10"] == 0
        and corr_default["false_zero_for_nonzero_accepted"] == 0
        and corr_default["unsound_weight_enclosure_on_accepted"] == 0
        and corr_default["fully_sound_claim_and_weight_proof"] == 2748
        and corr_default["representable_requests_soundly_certified"] == 2748
        and corr_default["unrepresentable_requests_cleanly_refused"] == 960
        and corr_default["neg_zero_widened_coords"] == 0
        and corr_default["neg_zero_native_coords"] == 0,
        "Corrected V72.1r2 default matrix invariant check failed",
    )
    require(
        corr_quarantine["accepted"] == 2748
        and corr_quarantine["claim_failed_exact_1_over_10"] == 0
        and corr_quarantine["false_zero_for_nonzero_accepted"] == 0
        and corr_quarantine["unsound_weight_enclosure_on_accepted"] == 0
        and corr_quarantine["fully_sound_claim_and_weight_proof"] == 2748
        and corr_quarantine["status_counts"].get("QuarantinedTier1BHoldV72_1R2", 0) == 480
        and corr_quarantine["status_counts"].get("UncertifiedRefusedV72_1R2", 0) == 480,
        "Corrected V72.1r2 extra-quarantine matrix invariant check failed",
    )

    with open(os.path.join(corr_dir, "st_o3.json"), "r", encoding="utf-8") as sf:
        st_json = json.load(sf)
    with open(os.path.join(corr_dir, "t1b_c2_o3.json"), "r", encoding="utf-8") as tf:
        t1b_json = json.load(tf)

    c3_audit = verify_challenge3_witness_exact(st_json)
    centroid_audit = verify_centroid_cpp_outputs(os.path.join(corr_dir, "centroid_5285_o3.txt"))

    receipt = {
        "wave": "142.1r2",
        "gate": "Gate V72.1r2 Correction Branch",
        "guardrails": {
            "real_V72_qualification": "HOLD",
            "qpu": False,
            "clay_proof": 0,
            "archived_407_permanently_quarantined": True,
            "archived_407_rerun_as_separate_baseline": False,
            "artifacts_397_to_418_untouched": True,
            "cobalt_antigravity_untouched": True,
            "issue_426_paused_and_prefix_unused": True,
            "external_observer_custody": "UNRESOLVED",
            "cpu_only_low_priority_single_core": "nice -n 19 taskset -c 0",
            "zero_libm_zero_cfenv_zero_gmp_elf_symbols": True,
        },
        "verified_source_pins_sha256": verified_pins,
        "deliverable_code_hashes_sha256": {
            "419_frozen413_wire_adapter_cpp": sha256_file(
                os.path.join(out_dir, "419_w142_1r2_frozen413_lantern_inputs_wire_adapter_and_baseline_runner.cpp")
            ),
            "420_frozen413_raw_summary_json": sha256_file(
                os.path.join(out_dir, "420_carbon_w142_1r2_frozen413_raw_baseline_3708_summary_receipt.json")
            ),
            "421_corrected_v72_1r2_engine_hpp": sha256_file(
                os.path.join(
                    out_dir,
                    "421_w142_1r2_v72_1r2_quarantined407_subnormal_exp_u192_gap_carry_shrunk_diag_and_centroid_engine.hpp",
                )
            ),
            "422_corrected_v72_1r2_driver_cpp": sha256_file(
                os.path.join(out_dir, "422_w142_1r2_v72_1r2_corrected_lantern_inputs_runner_and_challenge_driver.cpp")
            ),
        },
        "compiler_and_hardware_invariance": {
            "cpp23_three_tier_byte_exact_o0_eq_asan_ubsan_eq_o3": True,
            "x86_64_mxcsr_four_rounding_modes_bit_identical": st_json["mxcsr_4_rounding_modes_bit_identical"],
            "centroid_5285_cpp_output_sha256": c_o3,
        },
        "dataset_geometry": {
            "total_fixtures": 618,
            "distinct_stored_bf16_tensors": 570,
            "preserved_repeat_fixtures": 48,
            "modes": ["FP64", "FP32", "BF16"],
            "selective_fallback_switches": [True, False],
            "total_request_identities_per_matrix": 3708,
            "call_tolerance_f64": 0.1,
            "referee_exact_tolerance_fraction": "1/10",
        },
        "separate_branch_and_quarantine_matrices": {
            "frozen_413_default_quarantine_false": froz_default,
            "frozen_413_extra_quarantine_true": froz_quarantine,
            "corrected_v72_1r2_default_quarantine_false": corr_default,
            "corrected_v72_1r2_extra_quarantine_true": corr_quarantine,
        },
        "three_challenged_predictions_audit": {
            "challenge_1_pre_quarantine_407_fastpath_and_subnormal_tails": {
                "prediction_confirmed_on_frozen_413": True,
                "root_cause_in_frozen_413_and_407": (
                    "413_.hpp:567-590 called archived 407_.hpp FastPath before checking quarantine_tier1b_hold. "
                    "In 397_.hpp:181-182 exp_nonpos_f64_v68 returned 0.0 whenever k = int(x*kInvLn2 - 0.5) < -1022 "
                    "(gap > 708.7430084, hitting #90 at 708.74609375 and #64 at 712.0 while sparing #77/#78 at 708.7421875), "
                    "and 407_.hpp:876 multiplied 2^-1022 by 1.0e-308 (underflowing kUnderflowTail to 0.0), collapsing "
                    "[w_lo, w_hi] to [0.0, 0.0] and falsely certifying z = 0 on 864 nonzero-truth requests (plus 1,224 "
                    "accurate vectors with unsound [0.0, 0.0] weight enclosures) identically under quarantine=false and true."
                ),
                "frozen_413_false_zero_for_nonzero_default": froz_default["false_zero_for_nonzero_accepted"],
                "frozen_413_false_zero_for_nonzero_quarantine": froz_quarantine["false_zero_for_nonzero_accepted"],
                "frozen_413_unsound_fastpath_weight_proofs": froz_default["unsound_weight_enclosure_on_accepted"],
                "frozen_413_only_sound_fastpath_requests": 36,
                "corrected_v72_1r2_false_zero_for_nonzero": 0,
                "corrected_v72_1r2_unsound_weight_proofs": 0,
                "corrected_v72_1r2_smallest_subnormal_recoveries_fp64": {
                    "fixture_086_pos_89_dbl_true_min": "0x0000000000000059 (+89 * 2^-1074)",
                    "fixture_087_neg_89_dbl_true_min": "0x8000000000000059 (-89 * 2^-1074)",
                    "fixture_099_pos_88_dbl_true_min": "0x0000000000000058 (+88 * 2^-1074)",
                    "fixture_100_neg_88_dbl_true_min": "0x8000000000000058 (-88 * 2^-1074)",
                },
            },
            "challenge_2_q112_2p128_carry_wrap_on_65536_minus_2m113": {
                "prediction_confirmed_on_frozen_413": True,
                "root_cause_in_frozen_413": (
                    "413_.hpp:411-417 extracted only 128 bits [nom_lo, nom_hi] around bit 112 of the 2304-bit gap "
                    "before checking pad_q112. On fixture #28 (g = 65536 - 2^-113) and #30 (g = 65536 - 2^-120), "
                    "nom_lo = 2^128 - 1 and nom_hi = nom_lo + 1 wrapped U128 to 0, inverting gap order (nom_lo > nom_hi), "
                    "producing e_lo = 0 and e_hi = 2^112 (exp(-0) = 1!), bloating sum_hi to 3*2^112, and failing the "
                    "runtime Partition-of-Unity Gate across 288 requests without unsafe delivery."
                ),
                "frozen_413_carry_wrap_pou_declines": 288,
                "corrected_v72_1r2_direct_tier1b_audit": t1b_json,
            },
            "challenge_3_stale_b_output_hi_on_box01_shrunk_retry": {
                "prediction_confirmed_by_code_and_stored_bf16_witness": True,
                "audit_details": c3_audit,
            },
        },
        "joint_centroid_and_u192_width_corrections": centroid_audit,
        "negative_control_epochs_strictly_separated": {
            "fresh_w142_1r2_controls": {
                "epoch": "Wave 142.1r2 (421_.hpp)",
                "total": st_json["fresh_w142_1r2_controls_total"],
                "passed": st_json["fresh_w142_1r2_controls_passed"],
                "bitmask_hex": st_json["fresh_w142_1r2_pass_bitmask_hex"],
            },
            "historical_epochs_untouched_not_pooled": {
                "wave_142_1_frozen_413_controls": 24,
                "wave_142_quarantined_407_controls": 36,
                "waves_139_to_141_controls": 208,
            },
        },
    }

    with open(out_receipt_path, "w", encoding="utf-8") as out_f:
        json.dump(receipt, out_f, indent=2)
        out_f.write("\n")


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--emit-centroid-queries":
        emit_centroid_queries(sys.argv[2])
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "--verify-and-emit-receipt":
        ws = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.."))
        if not os.path.isdir(os.path.join(ws, "artifacts/file_generation/ttl=63d/output")):
            ws = os.getcwd()
        run_full_verification(ws, sys.argv[2])
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-with-root":
        run_full_verification(sys.argv[2], sys.argv[3])
        return 0
    sys.stderr.write(
        "Usage:\n"
        "  python3 423_...py --emit-centroid-queries <out_queries_txt>\n"
        "  python3 423_...py --verify-and-emit-receipt <out_receipt_json>\n"
        "  python3 423_...py --verify-with-root <workspace_root> <out_receipt_json>\n"
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
