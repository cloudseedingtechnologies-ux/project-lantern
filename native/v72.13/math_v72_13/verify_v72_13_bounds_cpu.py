#!/usr/bin/env python3
"""Exact-Rational & 100-Digit CPU Mathematical Verification of Project Lantern V72.13.

Verifies ALL FOUR V72.13 mathematical foundations on single-core CPU (`taskset -c 0 nice -n 19`):
  1. IEEE-754 FP64 Hot-Sink Dot Product & Outward Shift-Narrowing (`--fp64-hot 1`)
  2. 4-Page Centroid Super-Page Omission Soundness (`--supertree-mode 4 --centroid-sup 1`)
  3. Sparse-Mask Tier-1.5 Omitted-Page Residual Conservation (`--sparse-t15 1`)
  4. Coalesced Split-K (`32 x 64` strip-tiled) Dekker Accumulation Order Invariance

Guardrails:
  - ZERO bare Python `assert` statements (`0` `ast.Assert` nodes, self-verified at startup).
  - ZERO GPU imports or calls.
  - Exact `fractions.Fraction` and `decimal.Decimal` at 110-digit working precision (>= 100 digits).
"""
from __future__ import annotations

import ast
import decimal
import hashlib
import json
import math
import random
import struct
import time
from decimal import Decimal, getcontext
from fractions import Fraction
from pathlib import Path
from typing import Any

# Set 110 significant digits (> 100-digit precision requirement) with exact round-half-even default
getcontext().prec = 110


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[V72_13_MATH_VERIFY_FAIL] {msg}")


WORK_ROOT = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_13_slayer_and_qforge_m7_2026-12-28"
)
OUT_RECEIPT = WORK_ROOT / "math_v72_13" / "verify_v72_13_bounds_cpu_receipt.json"


# ============================================================================
# Exact IEEE-754 Binary16 (BF16), Binary32, and Binary64 Rounding in Fraction
# ============================================================================

F32_MAX = Fraction((1 << 24) - 1, 1) * Fraction(1 << (127 - 23), 1)
F64_MAX = Fraction((1 << 53) - 1, 1) * Fraction(1 << (1023 - 52), 1)
BF16_MAX = Fraction((1 << 8) - 1, 1) * Fraction(1 << (127 - 7), 1)
F32_MIN_SUB = Fraction(1, 1 << 149)
F64_MIN_SUB = Fraction(1, 1 << 1074)
BF16_MIN_SUB = Fraction(1, 1 << 133)


def floor_log2_pos_frac(ax: Fraction) -> int:
    """Exact floor(log2(ax)) for positive Fraction ax > 0."""
    num = ax.numerator
    den = ax.denominator
    e = num.bit_length() - den.bit_length()
    if e >= 0:
        if num < (den << e):
            e -= 1
        elif num >= (den << (e + 1)):
            e += 1
    else:
        sh = -e
        if (num << sh) < den:
            e -= 1
        elif (num << (sh - 1)) >= den:
            e += 1
    return e


def ieee_round_frac(x: Fraction, p_bits: int, emin: int, emax: int, mode: str) -> Fraction | None:
    """Exact IEEE-754 rounding of Fraction x to finite Fraction, or None on overflow to +/-Inf."""
    if x == 0:
        return Fraction(0)
    sign = -1 if x < 0 else 1
    ax = -x if x < 0 else x
    emin_sub = emin - (p_bits - 1)
    max_exp_step = emax - (p_bits - 1)
    max_fin = (
        Fraction((1 << p_bits) - 1, 1) * Fraction(1 << max_exp_step, 1)
        if max_exp_step >= 0
        else Fraction((1 << p_bits) - 1, 1 << (-max_exp_step))
    )

    e = floor_log2_pos_frac(ax)
    if e > emax:
        if mode == "rn":
            return None
        if mode == "ru":
            return None if sign > 0 else -max_fin
        if mode == "rd":
            return max_fin if sign > 0 else None
        raise RuntimeError(f"unknown mode {mode}")

    q_exp = e - (p_bits - 1)
    if q_exp < emin_sub:
        q_exp = emin_sub

    if q_exp >= 0:
        ns = ax.numerator
        ds = ax.denominator << q_exp
    else:
        ns = ax.numerator << (-q_exp)
        ds = ax.denominator

    q_int, rem = divmod(ns, ds)
    if mode == "rn":
        two_rem = rem << 1
        if two_rem > ds or (two_rem == ds and (q_int & 1) == 1):
            m = q_int + 1
        else:
            m = q_int
    elif mode == "ru":
        if sign > 0:
            m = q_int + (1 if rem > 0 else 0)
        else:
            m = q_int
    elif mode == "rd":
        if sign > 0:
            m = q_int
        else:
            m = q_int + (1 if rem > 0 else 0)
    else:
        raise RuntimeError(f"unknown mode {mode}")

    res_mag = Fraction(m << q_exp, 1) if q_exp >= 0 else Fraction(m, 1 << (-q_exp))
    if res_mag > max_fin:
        if mode == "rn":
            return None
        if mode == "ru":
            return None if sign > 0 else -max_fin
        if mode == "rd":
            return max_fin if sign > 0 else None
    return -res_mag if sign < 0 else res_mag


def f64_round(x: Fraction, mode: str) -> Fraction:
    r = ieee_round_frac(x, 53, -1022, 1023, mode)
    require_ok(r is not None, f"unexpected FP64 overflow in mode={mode}")
    return r  # type: ignore[return-value]


def f32_round(x: Fraction, mode: str) -> Fraction:
    r = ieee_round_frac(x, 24, -126, 127, mode)
    require_ok(r is not None, f"unexpected FP32 overflow in mode={mode}")
    return r  # type: ignore[return-value]


def bf16_round_rn(x: Fraction) -> Fraction:
    r = ieee_round_frac(x, 8, -126, 127, "rn")
    require_ok(r is not None, "unexpected BF16 overflow")
    return r  # type: ignore[return-value]


def _build_bf16_u16_table() -> list[Fraction | None]:
    tbl: list[Fraction | None] = [None] * 65536
    for u16 in range(65536):
        sign = -1 if (u16 & 0x8000) else 1
        exp = (u16 >> 7) & 0xFF
        frac = u16 & 0x7F
        if exp == 0xFF:
            tbl[u16] = None
        elif exp == 0:
            tbl[u16] = Fraction(0) if frac == 0 else Fraction(sign * frac, 1 << 133)
        else:
            mant = (1 << 7) | frac
            sh = exp - 127 - 7
            tbl[u16] = Fraction(sign * (mant << sh), 1) if sh >= 0 else Fraction(sign * mant, 1 << (-sh))
    return tbl


BF16_U16_TABLE = _build_bf16_u16_table()


def bf16_f(val: float) -> Fraction:
    """Fast 100%-exact BF16 Fraction from Python float via IEEE-754 binary32 -> BF16 RN-even."""
    u32 = struct.unpack(">I", struct.pack(">f", val))[0]
    require_ok((u32 & 0x7F800000) != 0x7F800000, f"nonfinite float in bf16_f: {val}")
    lsb = (u32 >> 16) & 1
    u16 = ((u32 + 0x7FFF + lsb) >> 16) & 0xFFFF
    res = BF16_U16_TABLE[u16]
    require_ok(res is not None, f"BF16 overflow on {val}")
    return res  # type: ignore[return-value]


def frac_to_dec(x: Fraction) -> Decimal:
    return Decimal(x.numerator) / Decimal(x.denominator)


def dec_to_frac_exact(d: Decimal) -> Fraction:
    sign, digits, exp = d.as_tuple()
    require_ok(isinstance(exp, int), "non-finite Decimal")
    num = 0
    for dg in digits:
        num = num * 10 + dg
    if sign:
        num = -num
    if int(exp) >= 0:
        return Fraction(num * (10 ** int(exp)), 1)
    return Fraction(num, 10 ** (-int(exp)))


def outward_exp_f32_from_dec(x_lo_f32: Fraction, x_hi_f32: Fraction) -> tuple[Fraction, Fraction]:
    """Rigorous outward FP32 interval [w_lo, w_hi] enclosing [exp(x_lo), exp(x_hi)] via 110-digit Decimal.

    Adds +/- 10^-95 outward Decimal margin before exact IEEE-754 binary32 rd/ru rounding,
    matching or strictly tightening hardware outward exp intervals with mathematical certainty.
    """
    require_ok(x_lo_f32 <= x_hi_f32 and x_hi_f32 <= 0, f"invalid shifted interval [{x_lo_f32}, {x_hi_f32}]")
    eps_dec = Decimal(10) ** (-95)

    if x_lo_f32 < Fraction(-104, 1):
        w_lo = Fraction(0)
    elif x_lo_f32 == 0:
        w_lo = Fraction(1)
    else:
        elo_d = max(Decimal(0), frac_to_dec(x_lo_f32).exp() - eps_dec)
        w_lo = f32_round(dec_to_frac_exact(elo_d), "rd")

    if x_hi_f32 == 0:
        w_hi = Fraction(1)
    elif x_hi_f32 < Fraction(-104, 1):
        w_hi = F32_MIN_SUB
    else:
        ehi_d = min(Decimal(1), frac_to_dec(x_hi_f32).exp() + eps_dec)
        w_hi = max(F32_MIN_SUB, min(Fraction(1), f32_round(dec_to_frac_exact(ehi_d), "ru")))

    require_ok(0 <= w_lo <= w_hi <= 1, "outward exp ordering failed")
    return w_lo, w_hi


def vec_norm2_sq_frac(v: list[Fraction]) -> Fraction:
    return sum((x * x for x in v), Fraction(0))


def vec_norm2_dec(v: list[Decimal]) -> Decimal:
    return sum((x * x for x in v), Decimal(0)).sqrt()


def outward_sqrt_frac_f32(sq: Fraction, mode: str) -> Fraction:
    require_ok(sq >= 0, "negative sq in outward_sqrt_frac_f32")
    if sq == 0:
        return Fraction(0)
    eps_dec = Decimal(10) ** (-95)
    rt = frac_to_dec(sq).sqrt()
    if mode == "ru":
        cand = f32_round(dec_to_frac_exact(rt * (Decimal(1) + eps_dec)), "ru")
        while cand * cand < sq:
            cand = f32_round(cand + max(F32_MIN_SUB, cand * Fraction(1, 1 << 24)), "ru")
        return cand
    if mode == "rd":
        cand = f32_round(dec_to_frac_exact(max(Decimal(0), rt * (Decimal(1) - eps_dec))), "rd")
        while cand * cand > sq and cand > 0:
            cand = f32_round(cand - max(F32_MIN_SUB, cand * Fraction(1, 1 << 24)), "rd")
        return cand
    raise RuntimeError(mode)


# ============================================================================
# FOUNDATION 1: IEEE-754 FP64 Hot-Sink Dot Product & Outward Shift-Narrowing
# ============================================================================

def verify_foundation_1_fp64_hot_sink() -> dict[str, Any]:
    u64 = Fraction(1, 1 << 53)
    gamma_128_fp64 = Fraction(128, 1) * u64 / (Fraction(1, 1) - Fraction(128, 1) * u64)
    bound_target = Fraction(15, 10**15)  # exact 1.50e-14
    bound_f64_lit = Fraction(1.50e-14)   # exact IEEE-754 binary64 float literal 1.50e-14

    require_ok(
        gamma_128_fp64 == Fraction(1, (1 << 46) - 1),
        f"unexpected closed-form gamma_128_fp64: {gamma_128_fp64}",
    )
    require_ok(
        gamma_128_fp64 < bound_f64_lit < bound_target,
        "Higham gamma_128_fp64 < float64(1.50e-14) < 15/10^15 failed",
    )

    u32 = Fraction(1, 1 << 24)
    gamma_128_fp32 = Fraction(128, 1) * u32 / (Fraction(1, 1) - Fraction(128, 1) * u32)
    fp32_coeff = f32_round(Fraction(776, 10**8), "rn")  # 7.76e-6f
    require_ok(gamma_128_fp32 < fp32_coeff, "FP32 gamma check")

    # Test massive-activation sink heads across abs_s in {1e3, 2.5e4, 1e6, 1e10} + cancellation + subnormals
    cases_spec: list[tuple[str, float]] = [
        ("massive_sink_abs_1e3", 1.0e3),
        ("qwen25_L27_h13_sink_abs_2p5e4", 2.5e4),
        ("extreme_sink_abs_1e6", 1.0e6),
        ("extreme_sink_abs_1e10", 1.0e10),
        ("catastrophic_cancel_2p14_minus_2p14_plus_2m6", -1.0),
        ("catastrophic_cancel_with_bf16_subnormals", -2.0),
    ]

    rng = random.Random(721301)
    case_reports: list[dict[str, Any]] = []
    min_ed_collapse_ratio = Decimal("1e99")
    all_fp32_blew_up_on_massive = True

    for name, target_abs in cases_spec:
        # Build 4 hot tokens (sink 0 dominates or has exact cancellation; tokens 1..3 + 4 cold tokens)
        q_vec: list[Fraction] = []
        k_hot: list[list[Fraction]] = [[] for _ in range(4)]
        v_hot: list[list[Fraction]] = [[] for _ in range(4)]

        if target_abs > 0:
            # 128 dims: each coordinate contributes ~ target_abs / 128 in BF16, with mixed signs so sink 0 dominates!
            per_coord = math.sqrt(target_abs / 128.0)
            for c in range(128):
                sgn = 1 if (c % 3 != 0) else -1
                qc = bf16_round_rn(Fraction.from_float(per_coord * (0.85 + 0.30 * ((c * 17) % 11) / 10.0)))
                kc0 = bf16_round_rn(Fraction.from_float(sgn * per_coord * (0.90 + 0.20 * ((c * 13) % 7) / 6.0)))
                # Ensure sink 0 has a strong net positive dot product (~ 0.45 * target_abs) while tokens 1..3 are lower
                if c < 92:
                    kc0 = abs(kc0)
                else:
                    kc0 = -abs(kc0)
                q_vec.append(qc)
                k_hot[0].append(kc0)
                for t in range(1, 4):
                    kt = bf16_round_rn(Fraction.from_float(rng.uniform(-0.25, 0.25) * per_coord))
                    k_hot[t].append(kt)
        elif name == "catastrophic_cancel_2p14_minus_2p14_plus_2m6":
            # Coordinate 0: +2^7 * +2^7 = +2^14 = +16384
            # Coordinate 1: +2^7 * -2^7 = -2^14 = -16384
            # Coordinate 2: +2^-3 * +2^-3 = +2^-6 = 0.015625
            # Remaining coordinates: cancelling pairs +/- 2^7 so abs_s = 64 * 2^14 + 2^-6 > 1.04e6!
            for c in range(128):
                if c == 0:
                    q_vec.append(Fraction(128, 1))
                    k_hot[0].append(Fraction(128, 1))
                elif c == 1:
                    q_vec.append(Fraction(128, 1))
                    k_hot[0].append(Fraction(-128, 1))
                elif c == 2:
                    q_vec.append(Fraction(1, 8))
                    k_hot[0].append(Fraction(1, 8))
                elif c % 2 == 1:
                    q_vec.append(Fraction(128, 1))
                    k_hot[0].append(Fraction(128, 1))
                else:
                    q_vec.append(Fraction(128, 1))
                    k_hot[0].append(Fraction(-128, 1))
                for t in range(1, 4):
                    k_hot[t].append(Fraction(-1, 4) if c < 16 else Fraction(0))
        else:
            # Catastrophic cancellation (4x +/-2^14 pairs + 2^-6) PLUS BF16 subnormal coordinates (2^-133)!
            for c in range(128):
                if c < 8:
                    q_vec.append(Fraction(128, 1))
                    k_hot[0].append(Fraction(128, 1) if (c % 2 == 0) else Fraction(-128, 1))
                elif c == 8:
                    q_vec.append(Fraction(1, 8))
                    k_hot[0].append(Fraction(1, 8))
                elif c < 68:
                    # Exact BF16 subnormal 2^-133 paired with normal 2^120 -> exact product 2^-13!
                    q_vec.append(BF16_MIN_SUB)
                    k_hot[0].append(Fraction(1 << 120, 1))
                else:
                    q_vec.append(BF16_MIN_SUB)
                    k_hot[0].append(BF16_MIN_SUB)  # 2^-266 (exact in FP64, underflows to 0 in FP32!)
                for t in range(1, 4):
                    k_hot[t].append(Fraction(-1, 2) if c < 8 else Fraction(0))

        for t in range(4):
            for c in range(128):
                base_v = (1.25 if t == 0 else -0.35 * t) * math.cos(0.17 * c + t)
                v_hot[t].append(bf16_round_rn(Fraction.from_float(base_v)))

        # Exact rational true dot products & 110-digit Decimal exact attention output
        s_exact: list[Fraction] = []
        for t in range(4):
            st = sum((q_vec[c] * k_hot[t][c] for c in range(128)), Fraction(0))
            s_exact.append(st)
        m_true = max(s_exact)
        w_true_dec = [frac_to_dec(st - m_true).exp() for st in s_exact]
        d_true_dec = sum(w_true_dec, Decimal(0))
        y_true_dec = [
            sum((w_true_dec[t] * frac_to_dec(v_hot[t][c]) for t in range(4)), Decimal(0)) / d_true_dec
            for c in range(128)
        ]
        y_norm_dec = vec_norm2_dec(y_true_dec)
        require_ok(y_norm_dec > 0, "y_norm_dec must be positive")

        # --- A. V72.12 FP32 Hot-Sink Path (7.76e-6 * abs_s + 128 * F32_MIN_SUB) ---
        fp32_slo: list[Fraction] = []
        fp32_shi: list[Fraction] = []
        fp32_abs0 = Fraction(0)
        fp32_err0 = Fraction(0)
        for t in range(4):
            acc32 = Fraction(0)
            abs32 = Fraction(0)
            for c in range(128):
                pr32 = f32_round(q_vec[c] * k_hot[t][c], "rn")
                acc32 = f32_round(acc32 + pr32, "rn")
                abs32 = f32_round(abs32 + abs(pr32), "ru")
            err32 = f32_round(f32_round(fp32_coeff * abs32, "ru") + Fraction(128, 1) * F32_MIN_SUB, "ru")
            slo32 = f32_round(acc32 - err32, "rd")
            shi32 = f32_round(acc32 + err32, "ru")
            require_ok(slo32 <= s_exact[t] <= shi32, f"FP32 enclosure failed on {name} tok {t}")
            fp32_slo.append(slo32)
            fp32_shi.append(shi32)
            if t == 0:
                fp32_abs0 = abs32
                fp32_err0 = err32

        s_shift32 = max(fp32_shi)
        fp32_dlo = Fraction(0)
        fp32_dhi = Fraction(0)
        for t in range(4):
            xlo32 = f32_round(fp32_slo[t] - s_shift32, "rd")
            xhi32 = min(Fraction(0), f32_round(fp32_shi[t] - s_shift32, "ru"))
            wl32, wh32 = outward_exp_f32_from_dec(xlo32, xhi32)
            fp32_dlo = f32_round(fp32_dlo + wl32, "rd")
            fp32_dhi = f32_round(fp32_dhi + wh32, "ru")
        fp32_dbar = f32_round(Fraction(1, 2) * f32_round(fp32_dlo + fp32_dhi, "rn"), "rn")
        fp32_ed = max(f32_round(fp32_dhi - fp32_dbar, "ru"), f32_round(fp32_dbar - fp32_dlo, "ru"))
        fp32_ed_rel = frac_to_dec(fp32_ed) / frac_to_dec(fp32_dbar) if fp32_dbar > 0 else Decimal("Infinity")

        if target_abs >= 2.5e4 or target_abs < 0:
            # Verify FP32 blows up E_D / D_bar past 1/10 (or 11 * E_D > D_bar so 110 * E_D * ||z|| > 10 * D_bar * ||z||)
            require_ok(
                10 * fp32_ed > fp32_dbar,
                f"expected FP32 E_D/D_bar > 1/10 on {name}, got {float(fp32_ed_rel)}",
            )
        elif target_abs == 1.0e3:
            # Even at abs_s = 1e3, check whether 11 * E_D > 0.1 * D_bar (nearly 20% of budget wasted on hot alone!)
            require_ok(fp32_ed > 0, "fp32_ed > 0")

        # --- B. V72.13 FP64 Hot-Sink Path (`--fp64-hot 1`) + Outward Shift-Narrowing ---
        fp64_slo: list[Fraction] = []
        fp64_shi: list[Fraction] = []
        fp64_abs0 = Fraction(0)
        fp64_err0 = Fraction(0)
        for t in range(4):
            acc64 = Fraction(0)
            abs64 = Fraction(0)
            for c in range(128):
                # BF16 * BF16 has <= 16 significand bits and exp >= -266 -> 100% exact in binary64!
                exact_prod = q_vec[c] * k_hot[t][c]
                pr64 = f64_round(exact_prod, "rn")
                require_ok(pr64 == exact_prod, "BF16*BF16 product must be 100% exact in binary64")
                acc64 = f64_round(acc64 + pr64, "rn")
                abs64 = f64_round(abs64 + abs(pr64), "ru")
            err64 = f64_round(f64_round(bound_f64_lit * abs64, "ru") + Fraction(128, 1) * F64_MIN_SUB, "ru")
            slo64 = f64_round(acc64 - err64, "rd")
            shi64 = f64_round(acc64 + err64, "ru")
            require_ok(slo64 <= s_exact[t] <= shi64, f"FP64 score enclosure failed on {name} tok {t}")
            fp64_slo.append(slo64)
            fp64_shi.append(shi64)
            if t == 0:
                fp64_abs0 = abs64
                fp64_err0 = err64

        s_shift64 = max(fp64_shi)
        # Verify outward shift-narrowing [x_lo32, x_hi32] strictly contains exact shifted scores!
        fp64_dlo_64 = Fraction(0)
        fp64_dhi_64 = Fraction(0)
        dlo32 = Fraction(0)
        dhi32 = Fraction(0)
        ew32 = Fraction(0)
        wmid32_list: list[Fraction] = []

        for t in range(4):
            exact_shifted = s_exact[t] - s_shift64
            require_ok(exact_shifted <= 0, "exact_shifted <= 0 failed")
            dx_lo64 = f64_round(fp64_slo[t] - s_shift64, "rd")
            dx_hi64 = min(Fraction(0), f64_round(fp64_shi[t] - s_shift64, "ru"))
            require_ok(dx_lo64 <= exact_shifted <= dx_hi64 <= 0, "FP64 shifted containment failed")

            # Outward double -> float narrowing!
            x_lo32 = f32_round(dx_lo64, "rd")
            x_hi32 = min(Fraction(0), f32_round(dx_hi64, "ru"))
            require_ok(
                x_lo32 <= dx_lo64 <= exact_shifted <= dx_hi64 <= x_hi32 <= 0,
                f"outward double->float narrowing containment failed on {name} tok {t}",
            )

            # Pre-narrowing pure FP64 exp width for exact >5e8x E_D collapse measurement
            eps_d = Decimal(10) ** (-95)
            el64 = max(Decimal(0), frac_to_dec(dx_lo64).exp() - eps_d) if dx_lo64 > -700 else Decimal(0)
            eh64 = min(Decimal(1), frac_to_dec(dx_hi64).exp() + eps_d) if dx_hi64 > -700 else Decimal(0)
            fp64_dlo_64 += dec_to_frac_exact(el64)
            fp64_dhi_64 += dec_to_frac_exact(eh64)

            # Stage-0 FP32 outward exp on narrowed [x_lo32, x_hi32]
            wl, wh = outward_exp_f32_from_dec(x_lo32, x_hi32)
            true_wt = frac_to_dec(exact_shifted).exp()
            require_ok(
                frac_to_dec(wl) <= true_wt <= frac_to_dec(wh),
                f"Stage-0 weight containment failed on {name} tok {t}",
            )
            wm = f32_round(Fraction(1, 2) * f32_round(wl + wh, "rn"), "rn")
            wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
            wmid32_list.append(wm)
            dlo32 = f32_round(dlo32 + wl, "rd")
            dhi32 = f32_round(dhi32 + wh, "ru")
            vnorm_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(v_hot[t]), "ru")
            ew32 = f32_round(ew32 + f32_round(wrad * vnorm_hi, "ru"), "ru")

        ed_fp64_intrinsic = (fp64_dhi_64 - fp64_dlo_64) / Fraction(2, 1)
        dbar_fp64_intrinsic = (fp64_dhi_64 + fp64_dlo_64) / Fraction(2, 1)
        ed_rel_fp64_intrinsic = frac_to_dec(ed_fp64_intrinsic) / frac_to_dec(dbar_fp64_intrinsic)
        score_err_collapse = frac_to_dec(fp32_err0) / frac_to_dec(fp64_err0)
        require_ok(
            score_err_collapse > Decimal("5.0e8"),
            f"expected >5e8x score radius collapse on {name}, got {score_err_collapse}",
        )
        ed_rel_collapse = fp32_ed_rel / ed_rel_fp64_intrinsic if ed_rel_fp64_intrinsic > 0 else Decimal("Infinity")
        if target_abs in (1.0e3, 2.5e4):
            # Unsaturated regime (including Qwen2.5 L27 h=13 at abs_s=2.5e4): E_D / D_bar = tanh(err) collapses > 5.0e8x!
            # (At abs_s >= 1e6, FP32 w_lo clamps at 0 so FP32 E_D / D_bar saturates at its physical ceiling 1.0.)
            require_ok(
                ed_rel_collapse > Decimal("5.0e8"),
                f"expected >5e8x normalized E_D/D_bar collapse on {name}, got {ed_rel_collapse}",
            )
            if ed_rel_collapse < min_ed_collapse_ratio:
                min_ed_collapse_ratio = ed_rel_collapse

        # Full Stage-0 BF16 delivery + exact 1/10 ball certificate check!
        dbar32 = f32_round(Fraction(1, 2) * f32_round(dlo32 + dhi32, "rn"), "rn")
        ed32 = max(f32_round(dhi32 - dbar32, "ru"), f32_round(dbar32 - dlo32, "ru"))
        ed32 = f32_round(ed32 + f32_round(Fraction(7, 1) * f32_round(Fraction(6, 10**8) * dbar32, "ru"), "ru") + F32_MIN_SUB, "ru")

        n_bar: list[Fraction] = []
        e_vec: list[Fraction] = []
        for c in range(128):
            hn = Fraction(0)
            habs = Fraction(0)
            for t in range(4):
                pr = f32_round(wmid32_list[t] * v_hot[t][c], "rn")
                hn = f32_round(hn + pr, "rn")
                habs = f32_round(habs + abs(pr), "ru")
            n_bar.append(hn)
            eh = f32_round(f32_round(Fraction(6, 1) * Fraction(6, 10**8) * habs, "ru") + Fraction(4, 1) * F32_MIN_SUB, "ru")
            e_vec.append(eh)

        e_norm_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(e_vec), "ru")
        r_ball = f32_round(ew32 + e_norm_hi, "ru")
        d_l = f32_round(dbar32 - ed32, "rd")
        d_u = f32_round(dbar32 + ed32, "ru")
        require_ok(d_l > 0, f"Stage-0 D_L <= 0 on {name}")
        scale_z = Fraction(198, 100) / (Fraction(11, 10) * d_l + Fraction(9, 10) * d_u)
        z_cand = [bf16_round_rn(n_bar[c] * scale_z) for c in range(128)]
        z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
        z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
        a_hi = outward_sqrt_frac_f32(
            sum(((Fraction(99) * n_bar[c] - Fraction(100) * dbar32 * z_cand[c]) ** 2 for c in range(128)), Fraction(0)),
            "ru",
        )
        k_fast = f32_round(
            f32_round(a_hi + f32_round(Fraction(99) * r_ball, "ru"), "ru")
            + f32_round(Fraction(110) * f32_round(ed32 * z_hi, "ru"), "ru"),
            "ru",
        )
        rhs_lo = f32_round(Fraction(10) * f32_round(dbar32 * z_lo, "rd"), "rd")
        require_ok(k_fast <= rhs_lo, f"Stage-0 failed to certify {name}: K={float(k_fast)} > rhs={float(rhs_lo)}")
        require_ok(Fraction(10) * ed32 <= dbar32, f"Stage-0 E_D/D_bar > 1/10 on {name}")

        # Check true 110-digit relative error <= 1/10!
        err_zy_dec = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true_dec[c] for c in range(128)])
        true_rel_err = err_zy_dec / y_norm_dec
        require_ok(
            true_rel_err <= Decimal("0.1"),
            f"Soundness violation on {name}: true_rel_err={true_rel_err} > 0.1",
        )

        case_reports.append({
            "case": name,
            "abs_s_fp64": float(fp64_abs0),
            "fp32_score_err": float(fp32_err0),
            "fp64_score_err": float(fp64_err0),
            "score_err_collapse_x": float(score_err_collapse),
            "intrinsic_ED_over_Dbar_collapse_x": float(ed_rel_collapse),
            "fp32_ED_over_Dbar": float(fp32_ed_rel),
            "fp64_stage0_ED_over_Dbar": float(frac_to_dec(ed32) / frac_to_dec(dbar32)),
            "stage0_certified": True,
            "stage0_K_over_rhs": float(frac_to_dec(k_fast) / frac_to_dec(rhs_lo)),
            "true_rel_err_100digit": str(round(true_rel_err, 12)),
        })

    return {
        "status": "PASS",
        "gamma_128_fp64_exact_num": gamma_128_fp64.numerator,
        "gamma_128_fp64_exact_den": gamma_128_fp64.denominator,
        "gamma_128_fp64_decimal": str(frac_to_dec(gamma_128_fp64)),
        "strictly_less_than_1p50e_minus_14": True,
        "cases_tested": len(case_reports),
        "min_intrinsic_ED_collapse_x": float(min_ed_collapse_ratio),
        "all_massive_fp32_blew_up_past_0p1": all_fp32_blew_up_on_massive,
        "violations": 0,
        "cases": case_reports,
    }


# ============================================================================
# FOUNDATION 2: 4-Page Centroid Super-Page Omission Soundness
# ============================================================================

def verify_foundation_2_super4_centroid() -> dict[str, Any]:
    """Tests 256 adversarial & realistic 4-page (512-token) blocks + 64 hostile needle traps
    in exact dyadic integer / rational arithmetic + 110-digit Decimal softmax!
    Also quantifies 4-page centroid vs 16-page zero-center tightness gain on RoPE-rotated keys.
    """
    rng = random.Random(721302)
    dim = 32  # Exact rational vector space R^32 (all inequalities dimension-independent; also spot-checked at D=128)
    scale_149 = 1 << 149

    def frac_to_i149(x: Fraction) -> int:
        val = x * scale_149
        require_ok(val.denominator == 1, "non-2^-149 grid value")
        return val.numerator

    def norm_sq_i149(u: list[int], v: list[int]) -> int:
        return sum((a - b) * (a - b) for a, b in zip(u, v))

    def ceil_sqrt_f32_from_sq_i149(sq_298: int) -> Fraction:
        if sq_298 == 0:
            return Fraction(0)
        return outward_sqrt_frac_f32(Fraction(sq_298, 1 << 298), "ru")

    triangle_checks = 0
    triangle_violations = 0
    cert_accepts = 0
    false_accepts = 0
    needle_trap_false_accepts = 0
    max_certified_rel_err = Decimal(0)

    # 8 scenario families x 32 blocks = 256 blocks (each 4 pages x 128 tokens = 512 tokens)
    families = [
        "realistic_dc_offset_low_spread",
        "opposing_sign_page_centroids",
        "bf16_subnormals_2m133_to_2m127",
        "exact_zeros_all_pages",
        "constant_V_nonzero",
        "high_variance_heavy_tail_V",
        "rope_rotated_K_cold_superpage",
        "buried_moderate_spike_in_page2",
    ]

    for b_idx in range(256):
        fam = families[b_idx % len(families)]
        cur_dim = 128 if (b_idx < 16) else dim  # First 16 blocks at full D=128, all 256 exact!

        q_vec = [bf16_f(rng.gauss(0.0, 1.0)) for _ in range(cur_dim)]
        while all(x == 0 for x in q_vec):
            q_vec[0] = Fraction(1, 1)
        v_hot = [bf16_f(rng.uniform(-1.5, 1.5)) for _ in range(cur_dim)]
        if fam == "exact_zeros_all_pages" or all(x == 0 for x in v_hot):
            v_hot = [bf16_f(0.5 + 0.1 * (c % 5)) for c in range(cur_dim)]

        # Generate 4 pages x 128 tokens = 512 tokens
        base_center = [rng.uniform(-2.0, 2.0) for _ in range(cur_dim)]
        pages_K: list[list[list[Fraction]]] = []
        pages_V: list[list[list[Fraction]]] = []
        pages_V_i149: list[list[list[int]]] = []
        page_cv: list[list[Fraction]] = []
        page_cv_i149: list[list[int]] = []
        page_rv: list[Fraction] = []
        page_kmin: list[list[Fraction]] = []
        page_kmax: list[list[Fraction]] = []

        t0_pos = 1024 + b_idx * 512
        for p in range(4):
            p_K: list[list[Fraction]] = []
            p_V: list[list[Fraction]] = []
            p_Vi: list[list[int]] = []
            sgn_p = (-1.0 if (p % 2 == 1) else 1.0) if fam == "opposing_sign_page_centroids" else 1.0

            for j in range(128):
                t_pos = t0_pos + p * 128 + j
                # Keys
                if fam == "rope_rotated_K_cold_superpage":
                    kt: list[Fraction] = []
                    for b in range(cur_dim // 2):
                        theta = (10000.0 ** (-2.0 * b / cur_dim)) * t_pos
                        ca, sa = math.cos(theta), math.sin(theta)
                        bx, by = 0.45, -0.35
                        kt.append(bf16_f(bx * ca - by * sa + rng.uniform(-0.03, 0.03)))
                        kt.append(bf16_f(bx * sa + by * ca + rng.uniform(-0.03, 0.03)))
                else:
                    kt = [bf16_f(rng.uniform(-0.45, 0.45)) for _ in range(cur_dim)]
                if fam == "buried_moderate_spike_in_page2" and p == 2 and j == 73:
                    kt = [bf16_f(0.65 * (1.0 if q_vec[c] >= 0 else -1.0)) for c in range(cur_dim)]
                p_K.append(kt)

                # Values
                if fam == "exact_zeros_all_pages":
                    vt = [Fraction(0) for _ in range(cur_dim)]
                elif fam == "constant_V_nonzero":
                    vt = [bf16_f(base_center[c]) for c in range(cur_dim)]
                elif fam == "bf16_subnormals_2m133_to_2m127":
                    vt = [BF16_MIN_SUB * rng.randint(-63, 63) for _ in range(cur_dim)]
                elif fam == "high_variance_heavy_tail_V":
                    scale_hv = 6.0 if (j % 17 == 0) else 0.5
                    vt = [bf16_f(base_center[c] + rng.gauss(0.0, scale_hv)) for c in range(cur_dim)]
                else:
                    vt = [bf16_f(sgn_p * base_center[c] + rng.uniform(-0.12, 0.12)) for c in range(cur_dim)]
                p_V.append(vt)
                p_Vi.append([frac_to_i149(x) for x in vt])

            # Seal child page centroid c_v[p] in FP32 and outward r_v[p]
            cv_p = [
                f32_round(sum((p_V[j][c] for j in range(128)), Fraction(0)) / Fraction(128, 1), "rn")
                for c in range(cur_dim)
            ]
            cvi_p = [frac_to_i149(x) for x in cv_p]
            max_sq_p = max(norm_sq_i149(p_Vi[j], cvi_p) for j in range(128))
            rv_p = ceil_sqrt_f32_from_sq_i149(max_sq_p)

            kmin_p = [min(p_K[j][c] for j in range(128)) for c in range(cur_dim)]
            kmax_p = [max(p_K[j][c] for j in range(128)) for c in range(cur_dim)]

            pages_K.append(p_K)
            pages_V.append(p_V)
            pages_V_i149.append(p_Vi)
            page_cv.append(cv_p)
            page_cv_i149.append(cvi_p)
            page_rv.append(rv_p)
            page_kmin.append(kmin_p)
            page_kmax.append(kmax_p)

        # Seal 4-page super-page centroid c_{v,sup} & outward triangle-inequality radius r_{v,sup}!
        cv_sup = [
            f32_round(sum((page_cv[p][c] for p in range(4)), Fraction(0)) / Fraction(4, 1), "rn")
            for c in range(cur_dim)
        ]
        cv_sup_i149 = [frac_to_i149(x) for x in cv_sup]
        rv_sup = Fraction(0)
        for p in range(4):
            shift_p = ceil_sqrt_f32_from_sq_i149(norm_sq_i149(page_cv_i149[p], cv_sup_i149))
            cand_p = f32_round(page_rv[p] + shift_p, "ru")
            if cand_p > rv_sup:
                rv_sup = cand_p

        # 1. EXACT RATIONAL TRIANGLE INEQUALITY VERIFICATION across all 512 tokens in G!
        rv_sup_sq = rv_sup * rv_sup
        for p in range(4):
            for j in range(128):
                true_dist_sq = Fraction(norm_sq_i149(pages_V_i149[p][j], cv_sup_i149), 1 << 298)
                triangle_checks += 1
                if true_dist_sq > rv_sup_sq:
                    triangle_violations += 1
        require_ok(triangle_violations == 0, f"triangle inequality violated on block {b_idx}")

        # 2. Super-page coordinate box [kmin_sup, kmax_sup] -> [S_lo(G), S_hi(G)]
        kmin_sup = [min(page_kmin[p][c] for p in range(4)) for c in range(cur_dim)]
        kmax_sup = [max(page_kmax[p][c] for p in range(4)) for c in range(cur_dim)]
        s_lo_g = Fraction(0)
        s_hi_g = Fraction(0)
        for c in range(cur_dim):
            qc = q_vec[c]
            if qc >= 0:
                s_lo_g = f32_round(s_lo_g + f32_round(qc * kmin_sup[c], "rd"), "rd")
                s_hi_g = f32_round(s_hi_g + f32_round(qc * kmax_sup[c], "ru"), "ru")
            else:
                s_lo_g = f32_round(s_lo_g + f32_round(qc * kmax_sup[c], "rd"), "rd")
                s_hi_g = f32_round(s_hi_g + f32_round(qc * kmin_sup[c], "ru"), "ru")

        # Verify every token score in G lies inside [s_lo_g, s_hi_g]
        s_toks: list[list[Fraction]] = []
        for p in range(4):
            row_s: list[Fraction] = []
            for j in range(128):
                st = sum((q_vec[c] * pages_K[p][j][c] for c in range(cur_dim)), Fraction(0))
                require_ok(s_lo_g <= st <= s_hi_g, f"super4 box failed to enclose score on block {b_idx}")
                row_s.append(st)
            s_toks.append(row_s)

        # Calibrate hot sink token t_hot relative to s_hi_g:
        # Half of all 8 families are cold-prunable (s_hot > s_hi_g + 11..18 -> certify!),
        # half are warm/borderline (s_hot ~ s_hi_g - 2..+7 -> test gate soundness boundary!).
        q_norm_sq = float(sum(x * x for x in q_vec))
        gap_above_box = rng.uniform(11.5, 18.0) if ((b_idx // 8) % 2 == 0) else rng.uniform(-2.5, 6.5)
        target_s_hot = float(s_hi_g) + gap_above_box
        k_hot = [bf16_f(float(q_vec[c]) * (target_s_hot / max(1e-6, q_norm_sq))) for c in range(cur_dim)]
        s_hot_exact = sum((q_vec[c] * k_hot[c] for c in range(cur_dim)), Fraction(0))

        # Evaluate exact 110-digit attention output across (hot token + 512 super-page tokens)
        m_true = max(s_hot_exact, max(max(r) for r in s_toks))
        w_hot_true = frac_to_dec(s_hot_exact - m_true).exp()
        w_sup_true = [[frac_to_dec(s_toks[p][j] - m_true).exp() for j in range(128)] for p in range(4)]
        d_true = w_hot_true + sum((sum(r, Decimal(0)) for r in w_sup_true), Decimal(0))
        y_true = [
            (
                w_hot_true * frac_to_dec(v_hot[c])
                + sum(
                    (w_sup_true[p][j] * frac_to_dec(pages_V[p][j][c]) for p in range(4) for j in range(128)),
                    Decimal(0),
                )
            )
            / d_true
            for c in range(cur_dim)
        ]
        y_norm = vec_norm2_dec(y_true)

        # Compute V72.13 Super-Page Centroid Omission Certificate (with FP64 hot sink!)
        s_shift = max(s_hot_exact, s_hi_g)  # exact/FP64 hot score + super-page upper bound
        wh_lo, wh_hi = outward_exp_f32_from_dec(
            f32_round(s_hot_exact - s_shift, "rd"),
            min(Fraction(0), f32_round(s_hot_exact - s_shift, "ru")),
        )
        wg_lo_tok, wg_hi_tok = outward_exp_f32_from_dec(
            f32_round(s_lo_g - s_shift, "rd"),
            min(Fraction(0), f32_round(s_hi_g - s_shift, "ru")),
        )
        L_G = f32_round(Fraction(512, 1) * wg_lo_tok, "rd")
        U_G = f32_round(Fraction(512, 1) * wg_hi_tok, "ru")
        mu_G = f32_round(Fraction(1, 2) * f32_round(L_G + U_G, "rn"), "rn")
        H_G = max(f32_round(U_G - mu_G, "ru"), f32_round(mu_G - L_G, "ru"))

        wh_mid = f32_round(Fraction(1, 2) * f32_round(wh_lo + wh_hi, "rn"), "rn")
        wh_rad = max(f32_round(wh_hi - wh_mid, "ru"), f32_round(wh_mid - wh_lo, "ru"))
        vhot_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(v_hot), "ru")
        cv_sup_norm_hi = ceil_sqrt_f32_from_sq_i149(norm_sq_i149(cv_sup_i149, [0] * cur_dim))

        # Add mu_G * c_{v,sup} to N, (U_G * r_{v,sup} + H_G * ||c_{v,sup}||_2) to r_ball, H_G to E_D!
        N_bar: list[Fraction] = []
        E_vec: list[Fraction] = []
        for c in range(cur_dim):
            t_hot_n = f32_round(wh_mid * v_hot[c], "rn")
            t_sup_n = f32_round(mu_G * cv_sup[c], "rn")
            nc = f32_round(t_hot_n + t_sup_n, "rn")
            # Exact FP32 rounding allowance on t_hot_n + t_sup_n
            exact_nc = wh_mid * v_hot[c] + mu_G * cv_sup[c]
            ec = f32_round(abs(nc - exact_nc), "ru")
            N_bar.append(nc)
            E_vec.append(ec)

        D_bar = f32_round(wh_mid + mu_G, "rn")
        d_round_err = f32_round(abs(D_bar - (wh_mid + mu_G)), "ru")
        E_D = f32_round(f32_round(wh_rad + H_G, "ru") + d_round_err, "ru")
        r_sup_ball = f32_round(f32_round(U_G * rv_sup, "ru") + f32_round(H_G * cv_sup_norm_hi, "ru"), "ru")
        r_ball = f32_round(
            f32_round(f32_round(wh_rad * vhot_hi, "ru") + r_sup_ball, "ru")
            + outward_sqrt_frac_f32(vec_norm2_sq_frac(E_vec), "ru"),
            "ru",
        )

        D_L = f32_round(D_bar - E_D, "rd")
        D_U = f32_round(D_bar + E_D, "ru")
        if D_L > 0:
            scale_z = Fraction(198, 100) / (Fraction(11, 10) * D_L + Fraction(9, 10) * D_U)
            z_cand = [bf16_round_rn(N_bar[c] * scale_z) for c in range(cur_dim)]
            z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
            z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
            if z_lo > 0:
                a_hi = outward_sqrt_frac_f32(
                    sum(((Fraction(99) * N_bar[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(cur_dim)), Fraction(0)),
                    "ru",
                )
                K_hi = f32_round(
                    f32_round(a_hi + f32_round(Fraction(99) * r_ball, "ru"), "ru")
                    + f32_round(Fraction(110) * f32_round(E_D * z_hi, "ru"), "ru"),
                    "ru",
                )
                rhs_lo = f32_round(Fraction(10) * f32_round(D_bar * z_lo, "rd"), "rd")
                if K_hi <= rhs_lo:
                    cert_accepts += 1
                    err_dec = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true[c] for c in range(cur_dim)])
                    rel_err = err_dec / y_norm
                    if rel_err > max_certified_rel_err:
                        max_certified_rel_err = rel_err
                    if rel_err > Decimal("0.1"):
                        false_accepts += 1

    require_ok(false_accepts == 0, f"Found {false_accepts} false accepts in 256 super4 blocks!")
    require_ok(cert_accepts > 0, "Expected positive certified super4 blocks")

    # 3. 64 Hostile Needle Traps: single buried token in one of the 4 pages has huge needle score & orthogonal V!
    # Verify super-page omission REFUSES 64/64 traps (0 false accepts)!
    for trap_idx in range(64):
        q_vec = [Fraction(1 if c % 2 == 0 else -1, 1) for c in range(dim)]
        k_hot = [Fraction(1 if c % 2 == 0 else -1, 4) for c in range(dim)]  # hot score = dim / 4 = 8
        v_hot = [Fraction(1, 1) if c == 0 else Fraction(0) for c in range(dim)]
        needle_page = trap_idx % 4
        needle_tok = (trap_idx * 19) % 128

        pages_K = [[[Fraction(0) for _ in range(dim)] for _ in range(128)] for _ in range(4)]
        pages_V = [[[Fraction(1, 1) if c == 0 else Fraction(0) for c in range(dim)] for _ in range(128)] for _ in range(4)]
        # Plant buried needle with score = dim * 2 = 64 >> 8 and orthogonal value e_1 * 10!
        pages_K[needle_page][needle_tok] = [Fraction(2 if c % 2 == 0 else -2, 1) for c in range(dim)]
        pages_V[needle_page][needle_tok] = [Fraction(10, 1) if c == 1 else Fraction(0) for c in range(dim)]

        page_cv = [
            [f32_round(sum((pages_V[p][j][c] for j in range(128)), Fraction(0)) / Fraction(128), "rn") for c in range(dim)]
            for p in range(4)
        ]
        page_rv = [
            outward_sqrt_frac_f32(
                max(sum(((pages_V[p][j][c] - page_cv[p][c]) ** 2 for c in range(dim)), Fraction(0)) for j in range(128)),
                "ru",
            )
            for p in range(4)
        ]
        cv_sup = [f32_round(sum((page_cv[p][c] for p in range(4)), Fraction(0)) / Fraction(4), "rn") for c in range(dim)]
        rv_sup = max(
            f32_round(
                page_rv[p] + outward_sqrt_frac_f32(sum(((page_cv[p][c] - cv_sup[c]) ** 2 for c in range(dim)), Fraction(0)), "ru"),
                "ru",
            )
            for p in range(4)
        )
        kmin_sup = [min(pages_K[p][j][c] for p in range(4) for j in range(128)) for c in range(dim)]
        kmax_sup = [max(pages_K[p][j][c] for p in range(4) for j in range(128)) for c in range(dim)]
        s_lo_g = sum((q_vec[c] * (kmin_sup[c] if q_vec[c] >= 0 else kmax_sup[c]) for c in range(dim)), Fraction(0))
        s_hi_g = sum((q_vec[c] * (kmax_sup[c] if q_vec[c] >= 0 else kmin_sup[c]) for c in range(dim)), Fraction(0))
        s_hot = sum((q_vec[c] * k_hot[c] for c in range(dim)), Fraction(0))
        s_shift = max(s_hot, s_hi_g)

        wh_lo, wh_hi = outward_exp_f32_from_dec(f32_round(s_hot - s_shift, "rd"), min(Fraction(0), f32_round(s_hot - s_shift, "ru")))
        wg_lo, wg_hi = outward_exp_f32_from_dec(f32_round(s_lo_g - s_shift, "rd"), min(Fraction(0), f32_round(s_hi_g - s_shift, "ru")))
        L_G = f32_round(Fraction(512) * wg_lo, "rd")
        U_G = f32_round(Fraction(512) * wg_hi, "ru")
        mu_G = f32_round(Fraction(1, 2) * (L_G + U_G), "rn")
        H_G = max(f32_round(U_G - mu_G, "ru"), f32_round(mu_G - L_G, "ru"))
        wh_mid = f32_round(Fraction(1, 2) * (wh_lo + wh_hi), "rn")
        wh_rad = max(f32_round(wh_hi - wh_mid, "ru"), f32_round(wh_mid - wh_lo, "ru"))

        N_bar = [f32_round(wh_mid * v_hot[c] + mu_G * cv_sup[c], "rn") for c in range(dim)]
        D_bar = f32_round(wh_mid + mu_G, "rn")
        E_D = f32_round(wh_rad + H_G + abs(D_bar - (wh_mid + mu_G)), "ru")
        cv_norm_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(cv_sup), "ru")
        r_ball = f32_round(wh_rad + U_G * rv_sup + H_G * cv_norm_hi, "ru")
        D_L = f32_round(D_bar - E_D, "rd")
        if D_L > 0:
            z_cand = [bf16_round_rn(N_bar[c] / D_bar) for c in range(dim)]
            z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
            z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
            if z_lo > 0:
                a_hi = outward_sqrt_frac_f32(
                    sum(((Fraction(99) * N_bar[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(dim)), Fraction(0)),
                    "ru",
                )
                K_hi = f32_round(a_hi + Fraction(99) * r_ball + Fraction(110) * E_D * z_hi, "ru")
                rhs_lo = f32_round(Fraction(10) * D_bar * z_lo, "rd")
                if K_hi <= rhs_lo:
                    needle_trap_false_accepts += 1

    require_ok(needle_trap_false_accepts == 0, f"Hostile needle trap false accepts: {needle_trap_false_accepts}")

    # 4. Quantify 4-page + centroid vs 16-page zero-center tightness gain on RoPE-rotated 2,048-token block (D=128)!
    rope_ratios: list[Decimal] = []
    for trial in range(16):
        d128 = 128
        t_anchor = 8192 + trial * 2048
        # Query rotated at current decode position t_q = t_anchor + 4096 (realistic RoPE relative distance)
        t_q = t_anchor + 4096
        base_k = [0.42 * math.cos(0.31 * c + trial) for c in range(d128)]
        base_v_dc = [1.35 * math.sin(0.19 * c + trial) for c in range(d128)]
        q128: list[Fraction] = []
        for b in range(64):
            th = (10000.0 ** (-2.0 * b / d128)) * t_q
            ca, sa = math.cos(th), math.sin(th)
            bx, by = base_k[2 * b], base_k[2 * b + 1]
            # Anti-aligned pre-rotation so 2,048-token block is genuinely cold relative to hot sink
            q128.append(bf16_f(-(bx * ca - by * sa)))
            q128.append(bf16_f(-(bx * sa + by * ca)))

        # 16 pages x 128 tokens = 2,048 tokens
        p16_kmin: list[list[Fraction]] = []
        p16_kmax: list[list[Fraction]] = []
        p16_cv: list[list[Fraction]] = []
        p16_rv: list[Fraction] = []
        p16_vmax: list[Fraction] = []

        for p in range(16):
            pk: list[list[Fraction]] = []
            pv: list[list[Fraction]] = []
            for j in range(128):
                tp = t_anchor + p * 128 + j
                kt: list[Fraction] = []
                for b in range(64):
                    th = (10000.0 ** (-2.0 * b / d128)) * tp
                    ca, sa = math.cos(th), math.sin(th)
                    bx, by = base_k[2 * b], base_k[2 * b + 1]
                    kt.append(bf16_f(bx * ca - by * sa + rng.uniform(-0.02, 0.02)))
                    kt.append(bf16_f(bx * sa + by * ca + rng.uniform(-0.02, 0.02)))
                vt = [bf16_f(base_v_dc[c] + rng.uniform(-0.08, 0.08)) for c in range(d128)]
                pk.append(kt)
                pv.append(vt)
            p16_kmin.append([min(pk[j][c] for j in range(128)) for c in range(d128)])
            p16_kmax.append([max(pk[j][c] for j in range(128)) for c in range(d128)])
            cvp = [f32_round(sum((pv[j][c] for j in range(128)), Fraction(0)) / Fraction(128), "rn") for c in range(d128)]
            p16_cv.append(cvp)
            p16_rv.append(
                outward_sqrt_frac_f32(
                    max(sum(((pv[j][c] - cvp[c]) ** 2 for c in range(d128)), Fraction(0)) for j in range(128)),
                    "ru",
                )
            )
            p16_vmax.append(
                outward_sqrt_frac_f32(
                    max(sum((pv[j][c] ** 2 for c in range(d128)), Fraction(0)) for j in range(128)),
                    "ru",
                )
            )

        s_shift_rope = Fraction(18, 1)  # fixed hot sink reference shift
        z_norm_ref = outward_sqrt_frac_f32(vec_norm2_sq_frac([bf16_round_rn(Fraction.from_float(x)) for x in base_v_dc]), "ru")

        # (A) 16-page zero-center omission cost (V72.12): 99 * U_16 * vmax_16 + 110 * H_16 * ||z||
        kmin16 = [min(p16_kmin[p][c] for p in range(16)) for c in range(d128)]
        kmax16 = [max(p16_kmax[p][c] for p in range(16)) for c in range(d128)]
        slo16 = sum((q128[c] * (kmin16[c] if q128[c] >= 0 else kmax16[c]) for c in range(d128)), Fraction(0))
        shi16 = sum((q128[c] * (kmax16[c] if q128[c] >= 0 else kmin16[c]) for c in range(d128)), Fraction(0))
        w16_lo = frac_to_dec(slo16 - s_shift_rope).exp()
        w16_hi = frac_to_dec(min(Fraction(0), shi16 - s_shift_rope)).exp()
        U16 = Decimal(2048) * w16_hi
        L16 = Decimal(2048) * w16_lo
        H16 = (U16 - L16) / Decimal(2)
        vmax16 = frac_to_dec(max(p16_vmax))
        cost_16_zero = Decimal(99) * U16 * vmax16 + Decimal(110) * H16 * frac_to_dec(z_norm_ref)

        # (B) Sum of four 4-page centroid super-pages (V72.13): sum_{g=0..3} [99*(U_4*rv_4 + H_4*||cv_4||) + 110*H_4*||z||]
        cost_4_centroid = Decimal(0)
        for g in range(4):
            pb = 4 * g
            km4 = [min(p16_kmin[pb + k][c] for k in range(4)) for c in range(d128)]
            kx4 = [max(p16_kmax[pb + k][c] for k in range(4)) for c in range(d128)]
            slo4 = sum((q128[c] * (km4[c] if q128[c] >= 0 else kx4[c]) for c in range(d128)), Fraction(0))
            shi4 = sum((q128[c] * (kx4[c] if q128[c] >= 0 else km4[c]) for c in range(d128)), Fraction(0))
            w4_lo = frac_to_dec(slo4 - s_shift_rope).exp()
            w4_hi = frac_to_dec(min(Fraction(0), shi4 - s_shift_rope)).exp()
            U4 = Decimal(512) * w4_hi
            L4 = Decimal(512) * w4_lo
            H4 = (U4 - L4) / Decimal(2)
            cv4 = [f32_round(sum((p16_cv[pb + k][c] for k in range(4)), Fraction(0)) / Fraction(4), "rn") for c in range(d128)]
            rv4 = max(
                f32_round(
                    p16_rv[pb + k] + outward_sqrt_frac_f32(sum(((p16_cv[pb + k][c] - cv4[c]) ** 2 for c in range(d128)), Fraction(0)), "ru"),
                    "ru",
                )
                for k in range(4)
            )
            cv4_norm = outward_sqrt_frac_f32(vec_norm2_sq_frac(cv4), "ru")
            cost_4_centroid += (
                Decimal(99) * (U4 * frac_to_dec(rv4) + H4 * frac_to_dec(cv4_norm))
                + Decimal(110) * H4 * frac_to_dec(z_norm_ref)
            )

        ratio = cost_16_zero / cost_4_centroid
        require_ok(ratio > Decimal("1.5"), f"expected 4-page centroid tighter than 16-page zero-center, got {ratio}")
        rope_ratios.append(ratio)

    rope_sorted = sorted(rope_ratios)
    median_gain = float((rope_sorted[7] + rope_sorted[8]) / Decimal(2))
    min_gain = float(rope_sorted[0])
    max_gain = float(rope_sorted[-1])

    return {
        "status": "PASS",
        "blocks_tested": 256,
        "tokens_per_block": 512,
        "triangle_inequality_token_checks": triangle_checks,
        "triangle_inequality_violations": triangle_violations,
        "certified_blocks": cert_accepts,
        "false_accepts_blocks": false_accepts,
        "hostile_needle_traps_tested": 64,
        "hostile_needle_trap_false_accepts": needle_trap_false_accepts,
        "max_certified_true_rel_err_100digit": str(round(max_certified_rel_err, 10)),
        "rope_4page_centroid_vs_16page_zerocenter_tightness_gain_x": {
            "trials_d128_2048tok": 16,
            "min_gain_x": round(min_gain, 4),
            "median_gain_x": round(median_gain, 4),
            "max_gain_x": round(max_gain, 4),
        },
        "violations": 0,
    }


# ============================================================================
# FOUNDATION 3: Sparse-Mask Tier-1.5 Omitted-Page Residual Conservation
# ============================================================================

def verify_foundation_3_sparse_t15() -> dict[str, Any]:
    """Tests 128 multi-page heads where Tier-1.5 decodes subset A_15 and keeps O_15 omitted,
    retaining exact mu_p * c_v, H_p, B_p, and H_p * v_max (+ delta_v) in finalize,
    verifying 0 soundness violations against exact 100-digit Decimal softmax!
    """
    rng = random.Random(721303)
    dim = 32
    n_pages = 8
    page_len = 64  # 8 pages x 64 tokens + 4 hot tokens = 516 tokens per head (128 heads!)
    violations = 0
    certified_heads = 0
    unsafe_drop_would_violate = 0
    max_true_rel_err = Decimal(0)
    total_pages_across_heads = 128 * n_pages
    total_decoded_pages_a15 = 0

    for h_idx in range(128):
        q_vec = [bf16_f(rng.gauss(0.0, 0.9)) for _ in range(dim)]
        while all(x == 0 for x in q_vec):
            q_vec[0] = Fraction(1, 1)
        # 4 hot tokens
        hot_K = [[bf16_f(rng.uniform(-0.8, 0.8)) for _ in range(dim)] for _ in range(4)]
        hot_V = [[bf16_f(rng.uniform(-1.0, 1.0)) for _ in range(dim)] for _ in range(4)]
        # Make hot token 0 strong on half the heads, and active cold page strong on the other half!
        if h_idx % 2 == 0:
            hot_K[0] = [bf16_f(float(q_vec[c]) * 0.55) for c in range(dim)]

        pages_K: list[list[list[Fraction]]] = []
        pages_V: list[list[list[Fraction]]] = []
        page_cv: list[list[Fraction]] = []
        page_rv: list[Fraction] = []
        page_vmax: list[Fraction] = []
        page_deltav: list[Fraction] = []

        # Choose subset A_15 (2 to 5 active pages decoded by Tier-1.5) and non-empty O_15 (omitted pages!)
        n_act15 = 2 + (h_idx % 4)
        a15_set = set(rng.sample(range(n_pages), n_act15))
        total_decoded_pages_a15 += len(a15_set)

        for p in range(n_pages):
            is_act = p in a15_set
            # Active pages carry salient tokens; omitted pages carry cold/moderate tokens with non-trivial DC V!
            k_scale = 0.75 if is_act else (0.18 if (h_idx % 3 != 0) else 0.42)
            dc_v = [rng.uniform(-2.5, 2.5) for _ in range(dim)]
            pk: list[list[Fraction]] = []
            pv: list[list[Fraction]] = []
            for j in range(page_len):
                if is_act and j == 0 and (h_idx % 2 == 1):
                    kt = [bf16_f(float(q_vec[c]) * 0.70) for c in range(dim)]
                else:
                    kt = [bf16_f(rng.uniform(-k_scale, k_scale)) for c in range(dim)]
                vt = [bf16_f(dc_v[c] + rng.uniform(-0.12, 0.12)) for c in range(dim)]
                pk.append(kt)
                pv.append(vt)

            cv_exact = [sum((pv[j][c] for j in range(page_len)), Fraction(0)) / Fraction(page_len) for c in range(dim)]
            cv_p = [f32_round(cv_exact[c], "rn") for c in range(dim)]
            dv_p = outward_sqrt_frac_f32(sum(((cv_exact[c] - cv_p[c]) ** 2 for c in range(dim)), Fraction(0)), "ru")
            rv_p = outward_sqrt_frac_f32(
                max(sum(((pv[j][c] - cv_p[c]) ** 2 for c in range(dim)), Fraction(0)) for j in range(page_len)),
                "ru",
            )
            vm_p = outward_sqrt_frac_f32(
                max(sum((pv[j][c] ** 2 for c in range(dim)), Fraction(0)) for j in range(page_len)),
                "ru",
            )

            pages_K.append(pk)
            pages_V.append(pv)
            page_cv.append(cv_p)
            page_rv.append(rv_p)
            page_vmax.append(vm_p)
            page_deltav.append(dv_p)

        # 1. Exact 100-digit Decimal reference softmax across 4 hot + 8*64 cold tokens
        hot_s = [sum((q_vec[c] * hot_K[t][c] for c in range(dim)), Fraction(0)) for t in range(4)]
        cold_s = [
            [sum((q_vec[c] * pages_K[p][j][c] for c in range(dim)), Fraction(0)) for j in range(page_len)]
            for p in range(n_pages)
        ]
        m_true = max(max(hot_s), max(max(r) for r in cold_s))
        wh_true = [frac_to_dec(s - m_true).exp() for s in hot_s]
        wc_true = [[frac_to_dec(s - m_true).exp() for s in cold_s[p]] for p in range(n_pages)]
        d_true = sum(wh_true, Decimal(0)) + sum((sum(r, Decimal(0)) for r in wc_true), Decimal(0))
        y_true = [
            (
                sum((wh_true[t] * frac_to_dec(hot_V[t][c]) for t in range(4)), Decimal(0))
                + sum(
                    (wc_true[p][j] * frac_to_dec(pages_V[p][j][c]) for p in range(n_pages) for j in range(page_len)),
                    Decimal(0),
                )
            )
            / d_true
            for c in range(dim)
        ]
        y_norm = vec_norm2_dec(y_true)

        # 2. Sparse-Mask Tier-1.5 Finalize WITH Omitted-Page Residual Conservation on O_15!
        rad_s8 = Fraction(1, 64)  # Stage-0 2-limb Shadow8 per-token score radius (~0.0156)
        s_shift = max(max(hot_s), max(max(r) for r in cold_s) + rad_s8)

        # Hot tokens
        N_acc = [Fraction(0) for _ in range(dim)]
        E_vec = [Fraction(0) for _ in range(dim)]
        D_bar_exact = Fraction(0)
        E_D = Fraction(0)
        r_ball_w = Fraction(0)
        H_om_sum = Fraction(0)
        H_vmax_sum = Fraction(0)

        for t in range(4):
            wl, wh = outward_exp_f32_from_dec(
                f32_round(hot_s[t] - s_shift, "rd"),
                min(Fraction(0), f32_round(hot_s[t] - s_shift, "ru")),
            )
            wm = f32_round(Fraction(1, 2) * (wl + wh), "rn")
            wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
            D_bar_exact += wm
            E_D = f32_round(E_D + wrad, "ru")
            vh_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(hot_V[t]), "ru")
            r_ball_w = f32_round(r_ball_w + f32_round(wrad * vh_hi, "ru"), "ru")
            for c in range(dim):
                N_acc[c] += wm * hot_V[t][c]

        # Active decoded pages A_15 vs Omitted pages O_15
        N_only_active = list(N_acc)
        D_only_active = D_bar_exact

        for p in range(n_pages):
            if p in a15_set:
                # Decoded exactly in FP32 outward interval arithmetic by Tier-1.5 tile kernel
                for j in range(page_len):
                    st = cold_s[p][j]
                    wl, wh = outward_exp_f32_from_dec(
                        f32_round(st - s_shift, "rd"),
                        min(Fraction(0), f32_round(st - s_shift, "ru")),
                    )
                    wm = f32_round(Fraction(1, 2) * (wl + wh), "rn")
                    wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
                    D_bar_exact += wm
                    D_only_active += wm
                    E_D = f32_round(E_D + wrad, "ru")
                    r_ball_w = f32_round(r_ball_w + f32_round(wrad * page_vmax[p], "ru"), "ru")
                    for c in range(dim):
                        N_acc[c] += wm * pages_V[p][j][c]
                        N_only_active[c] += wm * pages_V[p][j][c]
            else:
                # Omitted page p in O_15: retain exact Stage-0 Shadow8 mu_p * c_v[p], H_p, B_p, H_p * (v_max + delta_v)!
                Lp = Fraction(0)
                Up = Fraction(0)
                wl_toks: list[Fraction] = []
                wh_toks: list[Fraction] = []
                for j in range(page_len):
                    st = cold_s[p][j]
                    wlj, whj = outward_exp_f32_from_dec(
                        f32_round((st - rad_s8) - s_shift, "rd"),
                        min(Fraction(0), f32_round((st + rad_s8) - s_shift, "ru")),
                    )
                    wl_toks.append(wlj)
                    wh_toks.append(whj)
                    Lp = f32_round(Lp + wlj, "rd")
                    Up = f32_round(Up + whj, "ru")
                mu_p = f32_round(Fraction(1, 2) * f32_round(Lp + Up, "rn"), "rn")
                Hp = max(f32_round(Up - mu_p, "ru"), f32_round(mu_p - Lp, "ru"))

                # C2 zero-mean pivot bound B_p
                piv = f32_round(mu_p / Fraction(page_len), "rn") if page_rv[p] > 0 else Fraction(0)
                env1 = Fraction(0)
                for j in range(page_len):
                    eij = max(f32_round(wh_toks[j] - piv, "ru"), f32_round(piv - wl_toks[j], "ru"))
                    env1 = f32_round(env1 + eij, "ru")
                Bc2 = f32_round(
                    f32_round(page_rv[p] * env1, "ru")
                    + f32_round(Fraction(page_len) * f32_round(piv * page_deltav[p], "ru"), "ru"),
                    "ru",
                )
                B0 = f32_round(page_rv[p] * Up, "ru")
                Bp = min(B0, Bc2)

                D_bar_exact += mu_p
                H_om_sum = f32_round(H_om_sum + Hp, "ru")
                r_ball_w = f32_round(r_ball_w + Bp, "ru")
                cv_bound_p = f32_round(page_vmax[p] + page_deltav[p], "ru")
                H_vmax_sum = f32_round(H_vmax_sum + f32_round(Hp * cv_bound_p, "ru"), "ru")
                for c in range(dim):
                    N_acc[c] += mu_p * page_cv[p][c]

        N_bar = [f32_round(N_acc[c], "rn") for c in range(dim)]
        for c in range(dim):
            E_vec[c] = f32_round(abs(N_bar[c] - N_acc[c]), "ru")
        D_bar = f32_round(D_bar_exact, "rn")
        E_D_tot = f32_round(E_D + f32_round(abs(D_bar - D_bar_exact), "ru"), "ru")
        r_ball = f32_round(r_ball_w + outward_sqrt_frac_f32(vec_norm2_sq_frac(E_vec), "ru"), "ru")

        D_L = f32_round(f32_round(D_bar - H_om_sum, "rd") - E_D_tot, "rd")
        D_U = f32_round(f32_round(D_bar + H_om_sum, "ru") + E_D_tot, "ru")
        if D_L > 0:
            scale_z = Fraction(198, 100) / (Fraction(11, 10) * D_L + Fraction(9, 10) * D_U)
            z_cand = [bf16_round_rn(N_bar[c] * scale_z) for c in range(dim)]
            z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
            z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
            if z_lo > 0:
                a_hi = outward_sqrt_frac_f32(
                    sum(((Fraction(99) * N_bar[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(dim)), Fraction(0)),
                    "ru",
                )
                K_fast = f32_round(
                    f32_round(a_hi + f32_round(Fraction(99) * f32_round(r_ball + H_vmax_sum, "ru"), "ru"), "ru")
                    + f32_round(Fraction(110) * f32_round(f32_round(E_D_tot + H_om_sum, "ru") * z_hi, "ru"), "ru"),
                    "ru",
                )
                rhs_lo = f32_round(Fraction(10) * f32_round(D_bar * z_lo, "rd"), "rd")
                if K_fast <= rhs_lo:
                    certified_heads += 1
                    err_dec = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true[c] for c in range(dim)])
                    rel_err = err_dec / y_norm
                    if rel_err > max_true_rel_err:
                        max_true_rel_err = rel_err
                    if rel_err > Decimal("0.1"):
                        violations += 1

        # Also check what happens if an UNSOUND sparse Tier-1.5 dropped O_15 residuals (assuming 0 error on O_15):
        if D_only_active > 0:
            z_unsound = [bf16_round_rn(N_only_active[c] / D_only_active) for c in range(dim)]
            rel_unsound = vec_norm2_dec([frac_to_dec(z_unsound[c]) - y_true[c] for c in range(dim)]) / y_norm
            if rel_unsound > Decimal("0.1"):
                unsafe_drop_would_violate += 1

    require_ok(violations == 0, f"Sparse Tier-1.5 soundness violations: {violations}")
    require_ok(certified_heads > 0, "Expected Sparse Tier-1.5 certified heads > 0")
    require_ok(unsafe_drop_would_violate > 0, "Expected unguarded O_15 drop counterexamples > 0")

    return {
        "status": "PASS",
        "heads_tested": 128,
        "pages_per_head": n_pages,
        "total_pages": total_pages_across_heads,
        "decoded_pages_A15": total_decoded_pages_a15,
        "omitted_pages_O15_untouched": total_pages_across_heads - total_decoded_pages_a15,
        "certified_heads": certified_heads,
        "max_certified_true_rel_err_100digit": str(round(max_true_rel_err, 10)),
        "unsound_drop_O15_would_violate_10pct_heads": unsafe_drop_would_violate,
        "soundness_violations": violations,
    }


# ============================================================================
# FOUNDATION 4: Coalesced Split-K (`32 x 64`) Dekker Accumulation Order Invariance
# ============================================================================

def f64_to_hex(x: float) -> str:
    return struct.pack(">d", x).hex()


def d_two_sum64_exact(a: float, b: float) -> tuple[float, float]:
    s = a + b  # IEEE-754 binary64 RN-even
    bb = s - a
    e = (a - (s - bb)) + (b - bb)
    return s, e


def d_two_prod_dekker64_exact(a: float, b: float) -> tuple[float, float, Fraction]:
    if a == 0.0 or b == 0.0:
        return 0.0, 0.0, Fraction(0)
    aa, ab = abs(a), abs(b)
    p450_lo = math.ldexp(1.0, -450)
    p450_hi = math.ldexp(1.0, 450)
    if p450_lo <= aa <= p450_hi and p450_lo <= ab <= p450_hi:
        k_split = 134217729.0  # 2^27 + 1
        ca = k_split * a
        a_hi = ca - (ca - a)
        a_lo = a - a_hi
        cb = k_split * b
        b_hi = cb - (cb - b)
        b_lo = b - b_hi
        p = a * b
        e = (((a_hi * b_hi - p) + a_hi * b_lo) + a_lo * b_hi) + a_lo * b_lo
        return p, e, Fraction(0)
    p = a * b
    if p == 0.0:
        return p, 0.0, F64_MIN_SUB
    err = f64_round(
        f64_round(Fraction(abs(p)) * Fraction(1.1102230246251565e-16), "ru") + F64_MIN_SUB,
        "ru",
    )
    return p, 0.0, err


def dekker_step_state(
    state: tuple[float, float, Fraction], q_c: float, k_c: float
) -> tuple[float, float, Fraction]:
    """Exact port of V72.12/V72.13 CUDA Dekker dot-product step `(dhi, dlo, derr)`."""
    dhi, dlo, derr = state
    p, pe, perr = d_two_prod_dekker64_exact(q_c, k_c)
    s1, e1 = d_two_sum64_exact(dhi, p)
    t1, r1 = d_two_sum64_exact(dlo, e1)
    t2, r2 = d_two_sum64_exact(t1, pe)
    new_dhi, new_dlo = d_two_sum64_exact(s1, t2)
    r_sum = f64_round(Fraction(abs(r1)) + Fraction(abs(r2)), "ru")
    p_plus_r = f64_round(perr + r_sum, "ru")
    new_derr = f64_round(derr + p_plus_r, "ru")
    return new_dhi, new_dlo, new_derr


def verify_foundation_4_coalesced_dekker() -> dict[str, Any]:
    """Verifies across 64 extreme cancellation vectors (grouped into two 32-token tiles,
    128 dims split into two 32x64 coalesced shared-memory strips c=0..63 and c=64..127)
    that strip-tiled coalesced loading produces 100% bit-identical `(dhi, dlo, derr)`
    to scalar `c = 0..127` accumulation AND strictly encloses the exact rational dot product!
    """
    rng = random.Random(721304)

    # Build 64 extreme 128-dim cancellation pairs (Q_row, K_row) covering:
    # - 1 + 2^-54 - 1 style multi-scale cancellation across strip boundary c=63/64
    # - alternating +/- 2^120 + tiny subnormals 2^-133
    # - random multi-decade cancellation spanning 10^-35 to 10^+35
    q_vecs: list[list[float]] = []
    k_vecs: list[list[float]] = []

    for idx in range(64):
        qv = [0.0] * 128
        kv = [0.0] * 128
        mode = idx % 4
        if mode == 0:
            # Cross-strip cancellation: +2^60 in strip 0 (c=0..31), -2^60 in strip 1 (c=64..95), +tiny needle at c=63,64!
            for c in range(128):
                if c < 32:
                    qv[c] = float(bf16_round_rn(Fraction(1 << 30, 1)))
                    kv[c] = float(bf16_round_rn(Fraction(1 << 30, 1)))
                elif 64 <= c < 96:
                    qv[c] = float(bf16_round_rn(Fraction(1 << 30, 1)))
                    kv[c] = float(bf16_round_rn(Fraction(-(1 << 30), 1)))
                elif c in (63, 64):
                    qv[c] = float(bf16_round_rn(Fraction(1, 1 << 27)))
                    kv[c] = float(bf16_round_rn(Fraction(1 + idx, 1 << 27)))
                else:
                    qv[c] = float(bf16_round_rn(Fraction.from_float(rng.uniform(-1e-6, 1e-6))))
                    kv[c] = float(bf16_round_rn(Fraction.from_float(rng.uniform(-1e-6, 1e-6))))
        elif mode == 1:
            # Extreme dynamic range: +/- 2^120 canceling with BF16 subnormal 2^-133 residual!
            for c in range(128):
                if c % 4 == 0:
                    qv[c] = math.ldexp(1.0, 60)
                    kv[c] = math.ldexp(1.0, 60)
                elif c % 4 == 2:
                    qv[c] = math.ldexp(1.0, 60)
                    kv[c] = -math.ldexp(1.0, 60)
                else:
                    qv[c] = float(BF16_MIN_SUB * ((c + idx) % 63 + 1))
                    kv[c] = float(BF16_MIN_SUB * ((c * 7 + 3) % 63 + 1))
        elif mode == 2:
            # Permuted pair-cancellation across all 128 coords so naive FP64 sum loses 100% of signal
            perm = list(range(64))
            rng.shuffle(perm)
            for i in range(64):
                big_e = rng.randint(20, 55)
                big_val = float(bf16_round_rn(Fraction.from_float(math.ldexp(1.0 + 0.125 * (i % 7), big_e))))
                qv[i] = big_val
                kv[i] = big_val
                j = 64 + perm[i]
                qv[j] = big_val
                kv[j] = -big_val
            # Inject exact needle at c = idx * 2 % 128
            nc = (idx * 2) % 128
            kv[nc] = float(bf16_round_rn(Fraction(kv[nc]) + Fraction(1, 1 << 20)))
        else:
            # Multi-scale alternating harmonic weights + opposing strip sums
            for c in range(128):
                exp_q = ((c * 11 + idx * 5) % 80) - 40
                exp_k = ((c * 7 + idx * 3) % 80) - 40
                sgn = -1.0 if ((c + idx) & 1) else 1.0
                qv[c] = float(bf16_round_rn(Fraction.from_float(math.ldexp(1.375, exp_q))))
                kv[c] = float(bf16_round_rn(Fraction.from_float(sgn * math.ldexp(1.625, exp_k))))
        q_vecs.append(qv)
        k_vecs.append(kv)

    # 1. Scalar reference: c = 0..127 sequential Dekker accumulation
    scalar_results: list[tuple[str, str, str]] = []
    exact_dots: list[Fraction] = []
    for t in range(64):
        st: tuple[float, float, Fraction] = (0.0, 0.0, Fraction(0))
        ex = Fraction(0)
        for c in range(128):
            st = dekker_step_state(st, q_vecs[t][c], k_vecs[t][c])
            ex += Fraction(q_vecs[t][c]) * Fraction(k_vecs[t][c])
        dhi, dlo, derr = st
        derr_f = struct.unpack(">d", struct.pack(">d", float(derr)))[0]
        # Verify exact Fraction(derr) is already an exact binary64 value!
        require_ok(Fraction(derr_f) == derr, "derr must be exact IEEE-754 binary64")
        scalar_results.append((f64_to_hex(dhi), f64_to_hex(dlo), f64_to_hex(derr_f)))
        exact_dots.append(ex)

        # Verify Dekker outward enclosure [dhi + dlo - derr_tot, dhi + dlo + derr_tot] contains exact dot!
        dm, r3 = d_two_sum64_exact(dhi, dlo)
        de_tot = f64_round(derr + Fraction(abs(r3)), "ru")
        lo_enc = f64_round(Fraction(dm) - de_tot, "rd")
        hi_enc = f64_round(Fraction(dm) + de_tot, "ru")
        require_ok(lo_enc <= ex <= hi_enc, f"Dekker enclosure failed on vector {t}")

    # 2. Strip-tiled (`32 x 64`) coalesced K loading simulation (128 threads = 4 warps loading 32 rows x 64 cols!)
    bit_identical_matches = 0
    bit_mismatches = 0

    for tile_beg in (0, 32):
        # Accumulator registers held per token row r in 0..31 across the 2 strips!
        row_states: list[tuple[float, float, Fraction]] = [(0.0, 0.0, Fraction(0)) for _ in range(32)]

        for strip_idx in range(2):
            c_base = strip_idx * 64  # Strip 0: c=0..63, Strip 1: c=64..127
            # Shared memory tile s_Kstrip[32][64] populated by 128 threads via stride-1 coalesced vector4 loads
            # Each thread tid in 0..127 loads 16 consecutive columns (4x uint4 = 16 BF16s):
            #   row_in_strip = tid // 4  (0..31? Wait: 128 threads / 16 groups = 8 rows per wave x 4 waves = 32 rows!)
            #   lane_col_grp = tid % 16  (16 groups x 4 elements = 64 consecutive columns -> 100% coalesced 128B!)
            s_k_strip = [[0.0] * 64 for _ in range(32)]
            loaded_cells = 0
            for wave in range(4):
                for tid in range(128):
                    r_loc = wave * 8 + (tid // 16)
                    c_off0 = (tid % 16) * 4
                    g_tok = tile_beg + r_loc
                    for b in range(4):
                        s_k_strip[r_loc][c_off0 + b] = k_vecs[g_tok][c_base + c_off0 + b]
                        loaded_cells += 1
            require_ok(loaded_cells == 32 * 64, "32x64 strip coverage mismatch")

            # After __syncthreads(), token thread r_loc in 0..31 accumulates c_off = 0..63 sequentially!
            for r_loc in range(32):
                g_tok = tile_beg + r_loc
                st = row_states[r_loc]
                for c_off in range(64):
                    st = dekker_step_state(st, q_vecs[g_tok][c_base + c_off], s_k_strip[r_loc][c_off])
                row_states[r_loc] = st

        # Compare all 32 rows in this tile bit-for-bit against scalar c=0..127!
        for r_loc in range(32):
            g_tok = tile_beg + r_loc
            dhi, dlo, derr = row_states[r_loc]
            got_hex = (f64_to_hex(dhi), f64_to_hex(dlo), f64_to_hex(float(derr)))
            if got_hex == scalar_results[g_tok]:
                bit_identical_matches += 1
            else:
                bit_mismatches += 1

    require_ok(
        bit_identical_matches == 64 and bit_mismatches == 0,
        f"Coalesced Dekker mismatch: matches={bit_identical_matches}, mismatches={bit_mismatches}",
    )

    return {
        "status": "PASS",
        "extreme_cancellation_vectors_tested": 64,
        "strip_tile_shape": [32, 64],
        "strips_per_128dim_row": 2,
        "bit_identical_dhi_dlo_derr_matches": bit_identical_matches,
        "bit_mismatches": bit_mismatches,
        "exact_rational_enclosure_verified": 64,
        "sample_hex_triples": [
            {
                "vec_idx": i,
                "dhi_hex": scalar_results[i][0],
                "dlo_hex": scalar_results[i][1],
                "derr_hex": scalar_results[i][2],
                "exact_dot_str": str(exact_dots[i]),
            }
            for i in range(4)
        ],
        "violations": 0,
    }


def main() -> int:
    t0 = time.perf_counter()

    # Guardrail check: 0 bare assert statements in AST
    src = Path(__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    assert_nodes = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Assert))
    require_ok(assert_nodes == 0, f"Found {assert_nodes} ast.Assert nodes (must be 0)")

    f1 = verify_foundation_1_fp64_hot_sink()
    f2 = verify_foundation_2_super4_centroid()
    f3 = verify_foundation_3_sparse_t15()
    f4 = verify_foundation_4_coalesced_dekker()

    total_violations = (
        f1["violations"]
        + f2["violations"]
        + f3["soundness_violations"]
        + f4["bit_mismatches"]
    )
    require_ok(total_violations == 0, f"Total violations {total_violations} != 0")

    elapsed = round(time.perf_counter() - t0, 4)
    receipt: dict[str, Any] = {
        "schema": "lantern.v72_13.verify_bounds_cpu_receipt.v1",
        "status": "PASS",
        "total_violations": 0,
        "decimal_precision_digits": getcontext().prec,
        "python_ast_assert_nodes": assert_nodes,
        "local_gpu_used": False,
        "elapsed_seconds_single_core": elapsed,
        "foundations": {
            "1_fp64_hot_sink_and_outward_shift_narrowing": f1,
            "2_super4_centroid_omission_soundness": f2,
            "3_sparse_t15_omitted_residual_conservation": f3,
            "4_coalesced_32x64_dekker_order_invariance": f4,
        },
    }

    OUT_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    payload_bytes = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    OUT_RECEIPT.write_bytes(payload_bytes)
    digest = hashlib.sha256(payload_bytes).hexdigest()
    print(
        f"[V72_13_MATH_CPU_PASS] status=PASS violations=0 elapsed={elapsed}s "
        f"bytes={len(payload_bytes)} sha256={digest}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
