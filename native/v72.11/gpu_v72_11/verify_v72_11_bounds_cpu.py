#!/usr/bin/env python3
"""
Exact-Rational & IEEE-754 Directed-Rounding CPU Verifier for Project Lantern V72.11:
  Part A: Exact Integer 2-Limb Biased-INT8 __dp4a Stage-0 Shadow8 (vs 1-limb & V72.10 FP32 k8)
  Part B: Split-K Parallel Tier-2 FP64 Dekker Tile + Reduce Merge (K_SPLIT = 1..128, up to T = 131,076)

ZERO GPU execution. Pure single-core exact-rational (Fraction / 100-digit Decimal) verification
of every directed-rounding hardware operation in lantern_v72_11_d128_gpu.cu.
"""

from __future__ import annotations

import decimal
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import re
import struct
import sys
import time

OUT_DIR = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11"
)
V711_CU = OUT_DIR / "lantern_v72_11_d128_gpu.cu"
RECEIPT_JSON = OUT_DIR / "verify_v72_11_bounds_cpu_receipt.json"

INF = float("inf")
NINF = float("-inf")
NAN = float("nan")
F32_MAX = struct.unpack("<f", struct.pack("<I", 0x7F7FFFFF))[0]
F32_MIN_SUB = struct.unpack("<f", struct.pack("<I", 0x00000001))[0]
F64_MIN_SUB = struct.unpack("<d", struct.pack("<Q", 0x0000000000000001))[0]
F64_MAX = struct.unpack("<d", struct.pack("<Q", 0x7FEFFFFFFFFFFFFF))[0]


# ============================================================================
# EXACT BIT-LEVEL IEEE-754 BINARY32 & BINARY64 DIRECTED ROUNDING ENGINE
# ============================================================================

def f32_to_u32(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def u32_to_f32(u: int) -> float:
    return struct.unpack("<f", struct.pack("<I", u & 0xFFFFFFFF))[0]


def f64_to_u64(x: float) -> int:
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def u64_to_f64(u: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", u & 0xFFFFFFFFFFFFFFFF))[0]


def f32_next_up(x: float) -> float:
    if math.isnan(x) or x == INF:
        return x
    if x == NINF:
        return -F32_MAX
    if x == 0.0:
        return F32_MIN_SUB
    u = f32_to_u32(x)
    if x > 0.0:
        return u32_to_f32(u + 1)
    u -= 1
    return 0.0 if (u & 0x7FFFFFFF) == 0 else u32_to_f32(u)


def f32_next_down(x: float) -> float:
    return -f32_next_up(-x)


def f32_rn(x: float) -> float:
    if math.isnan(x) or math.isinf(x):
        return x
    if x > F32_MAX:
        # Check exact midpoint between F32_MAX = (2 - 2^-23)*2^127 and 2^128: (2 - 2^-24)*2^127
        if x >= math.ldexp(2.0 - 2.0**-24, 127):
            return INF
        return F32_MAX
    if x < -F32_MAX:
        if x <= -math.ldexp(2.0 - 2.0**-24, 127):
            return NINF
        return -F32_MAX
    return struct.unpack("<f", struct.pack("<f", x))[0]


def round_frac_to_f32(q: Fraction, mode: str) -> float:
    """Exact IEEE-754 binary32 rounding of a Fraction in mode in {'rn', 'rd', 'ru'}."""
    if q == 0:
        return 0.0
    neg = q < 0
    if neg:
        q = -q
    # Represent q = num / den > 0
    num, den = q.numerator, q.denominator
    # Find floor(log2(q)) = bit_length(num) - bit_length(den) adjusted
    e = num.bit_length() - den.bit_length()
    if e >= 0:
        if num < (den << e):
            e -= 1
    else:
        if (num << (-e)) < den:
            e -= 1
    # Now 2^e <= q < 2^(e+1)
    if e > 127:
        if mode == "rn":
            return NINF if neg else INF
        if mode == "ru":
            return (-F32_MAX) if neg else INF
        return NINF if neg else F32_MAX
    # Unit step is 2^shift where shift = max(-149, e - 23)
    shift = e - 23 if e >= -126 else -149
    # Scale q / 2^shift = scaled_num / scaled_den
    if shift >= 0:
        s_num = num
        s_den = den << shift
    else:
        s_num = num << (-shift)
        s_den = den
    mant, rem = divmod(s_num, s_den)
    inc = False
    if rem != 0:
        if mode == "ru":
            inc = not neg
        elif mode == "rd":
            inc = neg
        else:  # rn even
            twice_rem = rem << 1
            if twice_rem > s_den or (twice_rem == s_den and (mant & 1)):
                inc = True
    if inc:
        mant += 1
    if mant == 0:
        return 0.0
    if shift == -149:
        if mant >= (1 << 23):
            # Promoted to min normal 2^-126
            u = (1 << 23) | (mant & 0x7FFFFF)
        else:
            u = mant
    else:
        exp_u = e + 127
        if mant >= (1 << 24):
            mant >>= 1
            exp_u += 1
        if exp_u >= 255:
            return NINF if neg else INF
        u = (exp_u << 23) | (mant & 0x7FFFFF)
    if neg:
        u |= 0x80000000
    return u32_to_f32(u)


def round_frac_to_f64(q: Fraction, mode: str) -> float:
    """Exact IEEE-754 binary64 rounding of a Fraction in mode in {'rn', 'rd', 'ru'}."""
    if q == 0:
        return 0.0
    neg = q < 0
    if neg:
        q = -q
    num, den = q.numerator, q.denominator
    e = num.bit_length() - den.bit_length()
    if e >= 0:
        if num < (den << e):
            e -= 1
    else:
        if (num << (-e)) < den:
            e -= 1
    if e > 1023:
        if mode == "rn":
            return NINF if neg else INF
        if mode == "ru":
            return (-F64_MAX) if neg else INF
        return NINF if neg else F64_MAX
    shift = e - 52 if e >= -1022 else -1074
    if shift >= 0:
        s_num = num
        s_den = den << shift
    else:
        s_num = num << (-shift)
        s_den = den
    mant, rem = divmod(s_num, s_den)
    inc = False
    if rem != 0:
        if mode == "ru":
            inc = not neg
        elif mode == "rd":
            inc = neg
        else:
            twice_rem = rem << 1
            if twice_rem > s_den or (twice_rem == s_den and (mant & 1)):
                inc = True
    if inc:
        mant += 1
    if mant == 0:
        return 0.0
    if shift == -1074:
        if mant >= (1 << 52):
            u = (1 << 52) | (mant & ((1 << 52) - 1))
        else:
            u = mant
    else:
        exp_u = e + 1023
        if mant >= (1 << 53):
            mant >>= 1
            exp_u += 1
        if exp_u >= 2047:
            return NINF if neg else INF
        u = (exp_u << 52) | (mant & ((1 << 52) - 1))
    if neg:
        u |= 1 << 63
    return u64_to_f64(u)


def _pair_to_f32(s: float, e: float, mode: str) -> float:
    """Round exact real s + e (where s, e are finite binary64 and s + e is exact) to binary32."""
    if not math.isfinite(s) or not math.isfinite(e):
        return f32_rn(s)
    # Fast exact path when s itself is well inside normal binary32 and e != 0 doesn't straddle midpoint
    if mode == "rn":
        if e == 0.0:
            return f32_rn(s)
        return round_frac_to_f32(Fraction(s) + Fraction(e), "rn")
    # For rd / ru, first round s to f32 in RN and check exact sign of (s + e) - r!
    if abs(s) > F32_MAX:
        return round_frac_to_f32(Fraction(s) + Fraction(e), mode)
    r = f32_rn(s)
    if math.isinf(r):
        return round_frac_to_f32(Fraction(s) + Fraction(e), mode)
    # Compare exact s + e with r: (s - r) + e
    # Note: since |r - s| <= 0.5 ulp_f32(s) and r is an exact f32, s - r is EXACT in f64!
    diff = (s - r) + e
    if diff == 0.0:
        # Check exactness if (s - r) and e could cancel partially
        if e == 0.0 or (s - r) == -e:
            return r
    # If |s - r| and |e| are tiny/close, check sign precisely:
    if (s - r) == -e:
        return r
    # Otherwise sign of (s - r) + e is exact if one dominates, else use Fraction
    sr = s - r
    if (sr >= 0.0 and e >= 0.0) or (sr <= 0.0 and e <= 0.0):
        pos = (sr > 0.0) or (e > 0.0)
    elif abs(sr) > 2.0 * abs(e):
        pos = sr > 0.0
    elif abs(e) > 2.0 * abs(sr):
        pos = e > 0.0
    else:
        return round_frac_to_f32(Fraction(s) + Fraction(e), mode)
    if mode == "ru":
        return f32_next_up(r) if pos else r
    return r if pos else f32_next_down(r)


def f32_add(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if math.isinf(a) or math.isinf(b):
        return a + b
    # Exact Knuth TwoSum in binary64 (binary32 range 1e-45..3.4e38 NEVER overflows/underflows binary64!)
    s = a + b
    bb = s - a
    e = (a - (s - bb)) + (b - bb)
    return _pair_to_f32(s, e, mode)


def f32_sub(a: float, b: float, mode: str) -> float:
    return f32_add(a, -b, mode)


def f32_mul(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if math.isinf(a) or math.isinf(b):
        return a * b
    # Exact product of two finite binary32 values is 100% EXACT in binary64 (24+24=48<=53 bits)!
    p = a * b
    return _pair_to_f32(p, 0.0, mode)


def f32_div(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if b == 0.0:
        if a == 0.0:
            return NAN
        return math.copysign(INF, a * b)
    if math.isinf(a) or math.isinf(b):
        return a / b
    return round_frac_to_f32(Fraction(a) / Fraction(b), mode)


def f64_add(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if math.isinf(a) or math.isinf(b):
        return a + b
    if a == 0.0:
        return b
    if b == 0.0:
        return a
    aa, ab = abs(a), abs(b)
    if 1e-290 < aa < 1e290 and 1e-290 < ab < 1e290:
        s = a + b
        if mode == "rn":
            return s
        bb = s - a
        e = (a - (s - bb)) + (b - bb)
        if e == 0.0:
            return s
        if mode == "ru":
            return math.nextafter(s, INF) if e > 0.0 else s
        return s if e > 0.0 else math.nextafter(s, NINF)
    return round_frac_to_f64(Fraction(a) + Fraction(b), mode)


def f64_sub(a: float, b: float, mode: str) -> float:
    return f64_add(a, -b, mode)


def f64_mul(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if math.isinf(a) or math.isinf(b):
        return a * b
    if a == 0.0 or b == 0.0:
        return a * b
    aa, ab = abs(a), abs(b)
    if 1e-140 < aa < 1e140 and 1e-140 < ab < 1e140:
        p = a * b
        if mode == "rn":
            return p
        kSplit = 134217729.0
        ca = kSplit * a
        a_hi = ca - (ca - a)
        a_lo = a - a_hi
        cb = kSplit * b
        b_hi = cb - (cb - b)
        b_lo = b - b_hi
        e = (((a_hi * b_hi - p) + a_hi * b_lo) + a_lo * b_hi) + a_lo * b_lo
        if e == 0.0:
            return p
        if mode == "ru":
            return math.nextafter(p, INF) if e > 0.0 else p
        return p if e > 0.0 else math.nextafter(p, NINF)
    return round_frac_to_f64(Fraction(a) * Fraction(b), mode)


def f64_div(a: float, b: float, mode: str) -> float:
    if math.isnan(a) or math.isnan(b):
        return NAN
    if b == 0.0:
        if a == 0.0:
            return NAN
        return math.copysign(INF, a * b)
    if math.isinf(a) or math.isinf(b):
        return a / b
    return round_frac_to_f64(Fraction(a) / Fraction(b), mode)


def f64_sqrt(a: float, mode: str) -> float:
    if math.isnan(a) or a < 0.0:
        return NAN
    if a == 0.0 or math.isinf(a):
        return a
    r = math.sqrt(a)
    if mode == "rn":
        return r
    fr = Fraction(r)
    fa = Fraction(a)
    sq = fr * fr
    if sq == fa:
        return r
    if mode == "ru":
        return math.nextafter(r, INF) if sq < fa else r
    return r if sq < fa else math.nextafter(r, NINF)


def bf16_quant_f32(x: float) -> float:
    """Exact BF16 RN-even quantization returned as exact float."""
    if math.isnan(x) or math.isinf(x):
        return x
    u = f32_to_u32(f32_rn(x))
    if (u & 0x7F800000) == 0x7F800000:
        return u32_to_f32(u & 0xFFFF0000)
    lsb = (u >> 16) & 1
    u = (u + 0x7FFF + lsb) & 0xFFFF0000
    return u32_to_f32(u)


def dp4a_s8(a_u32: int, b_u32: int, c_i32: int) -> int:
    """Exact bit-for-bit hardware signed __dp4a(int, int, int)."""
    acc = c_i32
    for shift in (0, 8, 16, 24):
        ba = (a_u32 >> shift) & 0xFF
        bb = (b_u32 >> shift) & 0xFF
        if ba >= 128:
            ba -= 256
        if bb >= 128:
            bb -= 256
        acc += ba * bb
    if acc < -(1 << 31) or acc >= (1 << 31):
        raise OverflowError(f"int32 overflow in __dp4a: {acc}")
    return acc


def float2int_rn(x: float) -> int:
    """IEEE-754 round-to-nearest-even to int."""
    return round(x)


# ============================================================================
# PART A: EXACT SIMULATION OF V72.11 2-LIMB __dp4a STAGE-0 SHADOW8
#         (vs 1-Limb __dp4a AND V72.10 FP32 k8 AND EXACT FRACTION REFERENCE)
# ============================================================================

def seal_k_page_exact(K_page: list[list[float]]) -> tuple[list[float], list[float], list[float], list[list[int]], bool]:
    """Exact Shadow8-K page sealer matching v77_gpu_seal_k_kernel / seal_bf16_pages_v74."""
    k_min = [0.0] * 128
    k_step = [0.0] * 128
    k_eps = [0.0] * 128
    q8 = [[0] * 128 for _ in range(128)]
    # Precompute Fraction(K) once per page for fast exact verification
    fK_page: list[list[Fraction]] = []
    for j in range(128):
        row = K_page[j]
        frow = []
        for c in range(128):
            if not math.isfinite(row[c]):
                return k_min, k_step, k_eps, q8, True, []
            frow.append(Fraction(row[c]))
        fK_page.append(frow)
    for c in range(128):
        mn = min(K_page[j][c] for j in range(128))
        mx = max(K_page[j][c] for j in range(128))
        kmin_f = f32_rn(mn)
        kstep_f = f32_rn((mx - mn) / 255.0)
        k_min[c] = kmin_f
        k_step[c] = kstep_f
        max_eps = Fraction(0)
        fkmin = Fraction(kmin_f)
        fkstep = Fraction(kstep_f)
        for j in range(128):
            kv = K_page[j][c]
            if kstep_f > 0.0:
                qi = int(round((kv - kmin_f) / kstep_f))
                qi = max(0, min(255, qi))
            else:
                qi = 0
            q8[j][c] = qi
            err = abs(fK_page[j][c] - (fkmin + qi * fkstep))
            if err > max_eps:
                max_eps = err
        k_eps[c] = round_frac_to_f32(max_eps, "ru")
    return k_min, k_step, k_eps, q8, False, fK_page


def sim_v710_fp32_s0(
    Q: list[float],
    k_min: list[float],
    k_step: list[float],
    k_eps: list[float],
    q8: list[list[int]],
) -> tuple[bool, list[float], list[float], float]:
    """Exact IEEE-754 simulation of V72.10 FP32 Stage-0 k8 enclosure."""
    poison = False
    qs_mid = [0.0] * 128
    blo = 0.0
    bhi = 0.0
    rad_eps = 0.0
    sum_qse = 0.0
    abs_qm = 0.0
    for c in range(128):
        q = Q[c]
        if not math.isfinite(q) or not math.isfinite(k_min[c]) or not math.isfinite(k_step[c]) or not math.isfinite(k_eps[c]):
            poison = True
        qsm = f32_mul(q, k_step[c], "rn")
        qs_mid[c] = qsm
        qsl = f32_mul(q, k_step[c], "rd")
        qsh = f32_mul(q, k_step[c], "ru")
        e1 = f32_sub(qsh, qsm, "ru")
        e2 = f32_sub(qsm, qsl, "ru")
        blo = f32_add(blo, f32_mul(q, k_min[c], "rd"), "rd")
        bhi = f32_add(bhi, f32_mul(q, k_min[c], "ru"), "ru")
        rad_eps = f32_add(rad_eps, f32_mul(abs(q), k_eps[c], "ru"), "ru")
        sum_qse = f32_add(sum_qse, e1 if e1 > e2 else e2, "ru")
        abs_qm = f32_add(abs_qm, abs(qsm), "ru")
    abs_ub = f32_mul(255.0, abs_qm, "ru")
    higham_ub = f32_add(f32_mul(f32_rn(7.76e-6), abs_ub, "ru"), f32_mul(128.0, F32_MIN_SUB, "ru"), "ru")
    rad_tot = f32_add(rad_eps, f32_add(f32_mul(255.0, sum_qse, "ru"), higham_ub, "ru"), "ru")
    if not (math.isfinite(blo) and math.isfinite(bhi) and math.isfinite(rad_tot)) or abs_ub > 1.0e30:
        poison = True
    slos, shis = [], []
    for j in range(128):
        dot = 0.0
        for c in range(128):
            dot = f32_add(dot, f32_mul(qs_mid[c], float(q8[j][c]), "rn"), "rn")
        slo = f32_sub(f32_add(blo, dot, "rd"), rad_tot, "rd")
        shi = f32_add(f32_add(bhi, dot, "ru"), rad_tot, "ru")
        if not (math.isfinite(slo) and math.isfinite(shi)) or slo > shi:
            poison = True
        slos.append(slo)
        shis.append(shi)
    return poison, slos, shis, rad_tot


def sim_v711_dp4a_s0(
    Q: list[float],
    k_min: list[float],
    k_step: list[float],
    k_eps: list[float],
    q8: list[list[int]],
    two_limb: bool = True,
) -> tuple[bool, list[float], list[float], float, float, int]:
    """Exact bit-for-bit IEEE-754 & __dp4a simulation of v711_s0_dp4a_shadow8_gqa_kernel."""
    poison = False
    kmid_lo = [0.0] * 128
    kmid_hi = [0.0] * 128
    for c in range(128):
        if (
            not math.isfinite(k_min[c])
            or not math.isfinite(k_step[c])
            or not math.isfinite(k_eps[c])
            or k_step[c] < 0.0
            or k_eps[c] < 0.0
        ):
            return True, [], [], INF, INF, 0
        kmid_lo[c] = f32_add(k_min[c], f32_mul(128.0, k_step[c], "rd"), "rd")
        kmid_hi[c] = f32_add(k_min[c], f32_mul(128.0, k_step[c], "ru"), "ru")
        if not (math.isfinite(kmid_lo[c]) and math.isfinite(kmid_hi[c])):
            return True, [], [], INF, INF, 0

    w_lo = [0.0] * 128
    w_hi = [0.0] * 128
    w_mid = [0.0] * 128
    w_abs_hi = [0.0] * 128
    for c in range(128):
        q = Q[c]
        if not math.isfinite(q):
            poison = True
        wl = f32_mul(q, k_step[c], "rd")
        wh = f32_mul(q, k_step[c], "ru")
        wm = f32_mul(q, k_step[c], "rn")
        w_lo[c], w_hi[c], w_mid[c] = wl, wh, wm
        if not (math.isfinite(wl) and math.isfinite(wh)):
            poison = True
            w_abs_hi[c] = INF
        else:
            w_abs_hi[c] = max(abs(wl), abs(wh))

    W_max = max(w_abs_hi)
    alpha_hi = 0.0
    q_hi_i = [0] * 128
    if W_max > 0.0 and math.isfinite(W_max):
        alpha_hi = f32_div(W_max, 127.0, "ru")
        if alpha_hi > 0.0 and math.isfinite(alpha_hi):
            for c in range(128):
                if math.isfinite(w_mid[c]):
                    sc1 = min(max(f32_div(w_mid[c], alpha_hi, "rn"), -127.0), 127.0)
                    qi = float2int_rn(sc1)
                    q_hi_i[c] = max(-127, min(127, qi))
        else:
            alpha_hi = 0.0
    elif not math.isfinite(W_max):
        poison = True

    wh_lo = [0.0] * 128
    wh_hi = [0.0] * 128
    r_mid = [0.0] * 128
    r_abs_hi = [0.0] * 128
    for c in range(128):
        qhf = float(q_hi_i[c])
        wh_lo[c] = f32_mul(alpha_hi, qhf, "rd")
        wh_hi[c] = f32_mul(alpha_hi, qhf, "ru")
        r_mid[c] = f32_sub(w_mid[c], f32_mul(alpha_hi, qhf, "rn"), "rn")
        e1 = f32_sub(w_hi[c], wh_lo[c], "ru")
        e2 = f32_sub(wh_hi[c], w_lo[c], "ru")
        if not (math.isfinite(e1) and math.isfinite(e2)):
            poison = True
            r_abs_hi[c] = INF
        else:
            r_abs_hi[c] = max(0.0, e1, e2)

    alpha_lo = 0.0
    q_lo_i = [0] * 128
    if two_limb:
        R_max = max(r_abs_hi)
        if R_max > 0.0 and math.isfinite(R_max):
            alpha_lo = f32_div(R_max, 127.0, "ru")
            if alpha_lo > 0.0 and math.isfinite(alpha_lo):
                for c in range(128):
                    if math.isfinite(r_mid[c]):
                        sc2 = min(max(f32_div(r_mid[c], alpha_lo, "rn"), -127.0), 127.0)
                        qi = float2int_rn(sc2)
                        q_lo_i[c] = max(-127, min(127, qi))
            else:
                alpha_lo = 0.0
        elif not math.isfinite(R_max):
            poison = True

    blo = 0.0
    bhi = 0.0
    rad_eps = 0.0
    sum_eta = 0.0
    for c in range(128):
        qlf = float(q_lo_i[c])
        wl_lo = f32_mul(alpha_lo, qlf, "rd")
        wl_hi = f32_mul(alpha_lo, qlf, "ru")
        wt_lo = f32_add(wh_lo[c], wl_lo, "rd")
        wt_hi = f32_add(wh_hi[c], wl_hi, "ru")
        e1 = f32_sub(w_hi[c], wt_lo, "ru")
        e2 = f32_sub(wt_hi, w_lo[c], "ru")
        eta_c = INF if not (math.isfinite(e1) and math.isfinite(e2)) else max(0.0, e1, e2)
        q = Q[c]
        qkm_lo = f32_mul(q, kmid_lo[c], "rd") if q >= 0.0 else f32_mul(q, kmid_hi[c], "rd")
        qkm_hi = f32_mul(q, kmid_hi[c], "ru") if q >= 0.0 else f32_mul(q, kmid_lo[c], "ru")
        blo = f32_add(blo, qkm_lo, "rd")
        bhi = f32_add(bhi, qkm_hi, "ru")
        rad_eps = f32_add(rad_eps, f32_mul(abs(q), k_eps[c], "ru"), "ru")
        sum_eta = f32_add(sum_eta, eta_c, "ru")

    r_qquant = f32_mul(128.0, sum_eta, "ru")
    rad_tot = f32_add(rad_eps, r_qquant, "ru")
    if not (math.isfinite(blo) and math.isfinite(bhi) and math.isfinite(rad_tot) and blo <= bhi and math.isfinite(alpha_hi) and math.isfinite(alpha_lo)):
        poison = True

    # Pack 32-bit int8 words identically to CUDA kernel
    qhi_words = []
    qlo_words = []
    for w in range(32):
        c0 = w * 4
        ph = (
            ((q_hi_i[c0 + 0] & 0xFF) << 0)
            | ((q_hi_i[c0 + 1] & 0xFF) << 8)
            | ((q_hi_i[c0 + 2] & 0xFF) << 16)
            | ((q_hi_i[c0 + 3] & 0xFF) << 24)
        )
        pl = (
            ((q_lo_i[c0 + 0] & 0xFF) << 0)
            | ((q_lo_i[c0 + 1] & 0xFF) << 8)
            | ((q_lo_i[c0 + 2] & 0xFF) << 16)
            | ((q_lo_i[c0 + 3] & 0xFF) << 24)
        )
        qhi_words.append(ph)
        qlo_words.append(pl)

    slos, shis = [], []
    max_abs_acc = 0
    for j in range(128):
        ah = 0
        al = 0
        for w in range(32):
            c0 = w * 4
            k_word = (
                (q8[j][c0 + 0] << 0)
                | (q8[j][c0 + 1] << 8)
                | (q8[j][c0 + 2] << 16)
                | (q8[j][c0 + 3] << 24)
            )
            k_s8 = k_word ^ 0x80808080
            ah = dp4a_s8(k_s8, qhi_words[w], ah)
            al = dp4a_s8(k_s8, qlo_words[w], al)
        max_abs_acc = max(max_abs_acc, abs(ah), abs(al))
        if max_abs_acc > 2080768:
            raise RuntimeError(f"Impossible |acc| > 2,080,768: {max_abs_acc}")
        # Verify exact int32 -> binary32 conversion!
        af_hi = f32_rn(float(ah))
        af_lo = f32_rn(float(al))
        if int(af_hi) != ah or int(af_lo) != al:
            raise RuntimeError("int32->float was not exact!")
        dot_lo = f32_add(f32_mul(alpha_hi, af_hi, "rd"), f32_mul(alpha_lo, af_lo, "rd"), "rd")
        dot_hi = f32_add(f32_mul(alpha_hi, af_hi, "ru"), f32_mul(alpha_lo, af_lo, "ru"), "ru")
        slo = f32_sub(f32_add(blo, dot_lo, "rd"), rad_tot, "rd")
        shi = f32_add(f32_add(bhi, dot_hi, "ru"), rad_tot, "ru")
        if not (math.isfinite(slo) and math.isfinite(shi)) or slo > shi:
            poison = True
        slos.append(slo)
        shis.append(shi)
    return poison, slos, shis, rad_tot, r_qquant, max_abs_acc


# ============================================================================
# PART B: EXACT SIMULATION OF V72.11 SPLIT-K PARALLEL TIER-2 FP64 DEKKER
#         (WITH EXACT ASTRA v2.6 5-TABLE CONSTANT-CACHE EXP FROM .cu FILE!)
# ============================================================================

def load_v26_tables_from_cu() -> tuple[list[list[float]], list[list[float]]]:
    txt = V711_CU.read_text(encoding="utf-8")

    def parse_tbl(name: str) -> list[list[float]]:
        m = re.search(rf"__constant__\s+int64_t\s+{name}\[5\]\[64\]\s*=\s*\{{(.*?)\}};", txt, re.DOTALL)
        if not m:
            raise RuntimeError(f"Could not find {name} in {V711_CU}")
        hexes = re.findall(r"0x([0-9a-fA-F]+)LL", m.group(1))
        if len(hexes) != 320:
            raise RuntimeError(f"Expected 320 entries in {name}, got {len(hexes)}")
        out = []
        for row in range(5):
            out.append([u64_to_f64(int(hexes[row * 64 + i], 16)) for i in range(64)])
        return out

    return parse_tbl("kV26ExpLo"), parse_tbl("kV26ExpHi")


KV26_LO, KV26_HI = load_v26_tables_from_cu()


def d_pow2_64(e: int) -> float:
    if e > 1023:
        return INF
    if e >= -1022:
        return u64_to_f64((e + 1023) << 52)
    if e >= -1074:
        return u64_to_f64(1 << (e + 1074))
    return 0.0


def d_decompose_pos64(x: float) -> tuple[int, int]:
    b = f64_to_u64(x)
    ef = (b >> 52) & 0x7FF
    fr = b & ((1 << 52) - 1)
    if ef == 0:
        sh = 53 - fr.bit_length()
        return fr << sh, -1074 - sh
    return (1 << 52) | fr, ef - 1075


def d_next_up_64(x: float) -> float:
    if not math.isfinite(x):
        return INF
    if x <= 0.0:
        return F64_MIN_SUB
    return u64_to_f64(f64_to_u64(x) + 1)


def d_two_sum64(a: float, b: float) -> tuple[bool, float, float]:
    s = a + b
    if not math.isfinite(s):
        return False, s, 0.0
    bb = s - a
    e = (a - (s - bb)) + (b - bb)
    return math.isfinite(e), s, e


def d_two_prod_dekker64(a: float, b: float) -> tuple[bool, float, float, float]:
    if not (math.isfinite(a) and math.isfinite(b)):
        return False, 0.0, 0.0, 0.0
    if a == 0.0 or b == 0.0:
        return True, 0.0, 0.0, 0.0
    aa, ab = abs(a), abs(b)
    if d_pow2_64(-450) <= aa <= d_pow2_64(450) and d_pow2_64(-450) <= ab <= d_pow2_64(450):
        kSplit = 134217729.0
        ca = kSplit * a
        a_hi = ca - (ca - a)
        a_lo = a - a_hi
        cb = kSplit * b
        b_hi = cb - (cb - b)
        b_lo = b - b_hi
        p = a * b
        e = (((a_hi * b_hi - p) + a_hi * b_lo) + a_lo * b_hi) + a_lo * b_lo
        return math.isfinite(p) and math.isfinite(e), p, e, 0.0
    p = a * b
    if not math.isfinite(p):
        return False, 0.0, 0.0, 0.0
    err_hi = F64_MIN_SUB if p == 0.0 else f64_add(f64_mul(abs(p), 1.1102230246251565e-16, "ru"), F64_MIN_SUB, "ru")
    return True, p, 0.0, err_hi


def d_scaled_to_f64_up(m: float, exp2: int) -> float:
    if not math.isfinite(m):
        return INF
    if not (m > 0.0):
        return 0.0
    mant, em = d_decompose_pos64(m)
    tot = em + 52 + exp2
    if tot > 1023:
        return INF
    if tot < -1074:
        return F64_MIN_SUB
    base = float(mant) * d_pow2_64(-52)
    e1 = int(tot / 2)
    e2 = tot - e1
    res = f64_mul(f64_mul(base, d_pow2_64(e1), "ru"), d_pow2_64(e2), "ru")
    return res if res > 0.0 else F64_MIN_SUB


def d_scaled_to_f64_down(m: float, exp2: int) -> float:
    if not math.isfinite(m) or not (m > 0.0):
        return 0.0
    mant, em = d_decompose_pos64(m)
    tot = em + 52 + exp2
    if tot > 1023:
        return d_pow2_64(1023)
    if tot < -1074:
        return 0.0
    base = float(mant) * d_pow2_64(-52)
    e1 = int(tot / 2)
    e2 = tot - e1
    return f64_mul(f64_mul(base, d_pow2_64(e1), "rd"), d_pow2_64(e2), "rd")


def d_exp_reduce64(g: float) -> tuple[bool, int, float, float]:
    kLn2A = u64_to_f64(0x3FE62E42F8000000)
    kLn2BLo = u64_to_f64(0x3E4BE8E7BCD5E4F1)
    kLn2BHi = u64_to_f64(0x3E4BE8E7BCD5E4F2)
    k = int(g * 1.4426950408889627)
    if k < 0:
        k = 0
    if k >= (1 << 27):
        return False, 0, 0.0, 0.0
    while k > 0 and float(k) * kLn2A > g:
        k -= 1
    kf = float(k)
    ok, rem1, rem1_err = d_two_sum64(g, -(kf * kLn2A))
    if not ok:
        return False, 0, 0.0, 0.0
    rem1_lo = f64_sub(rem1, -rem1_err, "rd") if rem1_err < 0.0 else rem1
    rem1_hi = f64_add(rem1, rem1_err, "ru") if rem1_err > 0.0 else rem1
    if rem1_lo < 0.0:
        rem1_lo = 0.0
    kb_lo = f64_mul(kf, kLn2BLo, "rd")
    kb_hi = f64_mul(kf, kLn2BHi, "ru")
    if rem1_hi < kb_lo:
        if k > 0:
            k -= 1
            kf2 = float(k)
            ok, rem1, rem1_err = d_two_sum64(g, -(kf2 * kLn2A))
            if not ok:
                return False, 0, 0.0, 0.0
            rem1_lo = f64_sub(rem1, -rem1_err, "rd") if rem1_err < 0.0 else rem1
            rem1_hi = f64_add(rem1, rem1_err, "ru") if rem1_err > 0.0 else rem1
            if rem1_lo < 0.0:
                rem1_lo = 0.0
            kb2_hi = f64_mul(kf2, kLn2BHi, "ru")
            kb2_lo = f64_mul(kf2, kLn2BLo, "rd")
            r_lo = f64_sub(rem1_lo, kb2_hi, "rd") if rem1_lo > kb2_hi else 0.0
            r_hi = f64_sub(rem1_hi, kb2_lo, "ru") if rem1_hi > kb2_lo else 0.0
            return r_lo <= r_hi, k, r_lo, r_hi
        return False, 0, 0.0, 0.0
    r_lo = f64_sub(rem1_lo, kb_hi, "rd") if rem1_lo > kb_hi else 0.0
    r_hi = f64_sub(rem1_hi, kb_lo, "ru") if rem1_hi > kb_lo else 0.0
    return r_lo <= r_hi, k, r_lo, r_hi


def d_fast_exp_hi64(x_hi: float) -> tuple[float, int]:
    if x_hi >= 0.0:
        return 1.0, 0
    if not math.isfinite(x_hi):
        return 1.0, -1000000000
    g = -x_hi
    if g >= 9.0e7:
        return 1.0, (-1000000000 if g >= 1.0e9 else -int(g * 1.4426950408889627))
    ok, k, r_lo, _ = d_exp_reduce64(g)
    if not ok or r_lo == 0.0 or r_lo > 0.90:
        return 1.0, -k
    q30 = int(f64_mul(r_lo, 1073741824.0, "rd"))
    u_lo = f64_sub(r_lo, float(q30) * 9.31322574615478515625e-10, "rd")
    u_pos = u_lo if u_lo > 0.0 else 0.0
    u2_hi = f64_mul(0.5, f64_mul(u_pos, u_pos, "ru"), "ru")
    rem_hi = f64_add(f64_sub(1.0, u_pos, "ru"), u2_hi, "ru")
    if rem_hi > 1.0:
        rem_hi = 1.0
    p = KV26_HI[0][(q30 >> 24) & 63]
    p = f64_mul(p, KV26_HI[1][(q30 >> 18) & 63], "ru")
    p = f64_mul(p, KV26_HI[2][(q30 >> 12) & 63], "ru")
    p = f64_mul(p, KV26_HI[3][(q30 >> 6) & 63], "ru")
    p = f64_mul(p, KV26_HI[4][q30 & 63], "ru")
    p = f64_mul(p, rem_hi, "ru")
    if not math.isfinite(p) or p > 1.0:
        p = 1.0
    if not (p > 0.0):
        p = F64_MIN_SUB
    return p, -k


def d_fast_exp_lo64(x_lo: float) -> tuple[float, int]:
    if x_lo >= 0.0:
        return 1.0, 0
    if not math.isfinite(x_lo):
        return 0.0, -1000000000
    g = -x_lo
    if g >= 9.0e7:
        return 0.0, -1000000000
    ok, k, _, r_hi = d_exp_reduce64(g)
    if not ok or r_hi > 0.90:
        return 0.0, -k
    if r_hi == 0.0:
        return 1.0, -k
    q30 = int(f64_mul(r_hi, 1073741824.0, "rd"))
    u_hi = f64_sub(r_hi, float(q30) * 9.31322574615478515625e-10, "ru")
    u_pos = u_hi if u_hi > 0.0 else 0.0
    u2_lo = f64_mul(0.5, f64_mul(u_pos, u_pos, "rd"), "rd")
    u3_hi = f64_mul(0.16666666666666669, f64_mul(u_pos, f64_mul(u_pos, u_pos, "ru"), "ru"), "ru")
    quad_lo = f64_sub(u2_lo, u3_hi, "rd") if u2_lo > u3_hi else 0.0
    rem_lo = f64_add(f64_sub(1.0, u_pos, "rd"), quad_lo, "rd")
    rem_lo = max(0.0, min(1.0, rem_lo))
    p = KV26_LO[0][(q30 >> 24) & 63]
    p = f64_mul(p, KV26_LO[1][(q30 >> 18) & 63], "rd")
    p = f64_mul(p, KV26_LO[2][(q30 >> 12) & 63], "rd")
    p = f64_mul(p, KV26_LO[3][(q30 >> 6) & 63], "rd")
    p = f64_mul(p, KV26_LO[4][q30 & 63], "rd")
    p = f64_mul(p, rem_lo, "rd")
    if not math.isfinite(p) or p < 0.0:
        p = 0.0
    if p > 1.0:
        p = 1.0
    return p, -k


def d_norm2_bounds_64(v: list[float]) -> tuple[float, float]:
    m = 0.0
    nz_cnt = 0
    for vc in v:
        if not math.isfinite(vc):
            return 0.0, INF
        a = abs(vc)
        if a > 0.0:
            nz_cnt += 1
        if a > m:
            m = a
    if m == 0.0:
        return 0.0, 0.0
    if nz_cnt == 1:
        return m, m
    _, em = d_decompose_pos64(m)
    e_m = em + 52
    s1 = int(-e_m / 2)
    s2 = -e_m - s1
    sc1, sc2 = d_pow2_64(s1), d_pow2_64(s2)
    sl, sh = 0.0, 0.0
    any_uf = False
    for vc in v:
        a = abs(vc)
        s_lo = f64_mul(f64_mul(a, sc1, "rd"), sc2, "rd")
        s_hi = f64_mul(f64_mul(a, sc1, "ru"), sc2, "ru")
        if a > 0.0 and s_hi == 0.0:
            any_uf = True
        sl = f64_add(sl, f64_mul(s_lo, s_lo, "rd"), "rd")
        sh = f64_add(sh, f64_mul(s_hi, s_hi, "ru"), "ru")
    b1 = int(e_m / 2)
    b2 = e_m - b1
    lo = f64_mul(f64_mul(f64_sqrt(sl, "rd"), d_pow2_64(b1), "rd"), d_pow2_64(b2), "rd")
    hi = f64_mul(f64_mul(f64_sqrt(sh, "ru"), d_pow2_64(b1), "ru"), d_pow2_64(b2), "ru")
    if lo < m:
        lo = m
    if hi <= m or any_uf:
        mh = d_next_up_64(m)
        if hi < mh:
            hi = mh
    if hi < lo:
        hi = d_next_up_64(lo)
    return lo, hi


def d_accum_scaled_wv64(w_m: float, w_exp: int, v_c: float, acc: float, err_hi: float) -> tuple[bool, float, float]:
    if w_m == 0.0 or v_c == 0.0:
        return True, acc, err_hi
    if not (math.isfinite(w_m) and math.isfinite(v_c)):
        return False, acc, err_hi
    neg = v_c < 0.0
    mw, ew = d_decompose_pos64(w_m)
    mv, ev = d_decompose_pos64(abs(v_c))
    a = float(mw) * d_pow2_64(-52)
    b = float(mv) * d_pow2_64(-52)
    tot_e = (ew + 52) + w_exp + (ev + 52)
    ok, ab, ab_lo, _ = d_two_prod_dekker64(a, b)
    if not ok:
        return False, acc, err_hi
    if tot_e > 1022:
        if tot_e > 1023 or ab >= 2.0:
            return False, acc, err_hi
        pm = (ab * d_pow2_64(511)) * d_pow2_64(tot_e - 511)
        if not math.isfinite(pm):
            return False, acc, err_hi
        pe = d_scaled_to_f64_up(abs(ab_lo), tot_e)
    elif tot_e >= -1022:
        e1 = int(tot_e / 2)
        e2 = tot_e - e1
        pm = (ab * d_pow2_64(e1)) * d_pow2_64(e2)
        if not math.isfinite(pm):
            return False, acc, err_hi
        pe = 0.0 if ab_lo == 0.0 else d_scaled_to_f64_up(abs(ab_lo), tot_e)
    elif tot_e >= -1075:
        e1 = int(tot_e / 2)
        e2 = tot_e - e1
        pm = (ab * d_pow2_64(e1)) * d_pow2_64(e2)
        pe = f64_add(F64_MIN_SUB, F64_MIN_SUB, "ru")
    else:
        pm = 0.0
        pe = F64_MIN_SUB
    ok2, s, se = d_two_sum64(acc, -pm if neg else pm)
    if not ok2:
        return False, acc, err_hi
    err_hi = f64_add(err_hi, f64_add(pe, d_next_up_64(abs(se)) if se != 0.0 else 0.0, "ru"), "ru")
    return math.isfinite(err_hi), s, err_hi


def d_quantize_deliv64(x: float, fmt: int) -> float:
    if not math.isfinite(x) or x == 0.0 or fmt == 0:
        return x
    if fmt == 1:
        return f32_rn(x)
    # BF16 RN-even directly from binary64 (matching d_quantize_deliv64 in .cu)
    b = f64_to_u64(x)
    sign = b >> 63
    exp2 = ((b >> 52) & 0x7FF) - 1023
    fr = b & ((1 << 52) - 1)
    if exp2 > 127:
        return NINF if sign else INF
    if exp2 < -134:
        return 0.0
    if exp2 >= -126:
        top7 = fr >> 45
        rem = fr & ((1 << 45) - 1)
        if rem > (1 << 44) or (rem == (1 << 44) and (top7 & 1)):
            top7 += 1
        e_bf = exp2 + 127
        if top7 >= 128:
            top7 = 0
            e_bf += 1
        if e_bf >= 255:
            return NINF if sign else INF
        return float(u32_to_f32((sign << 31) | (e_bf << 23) | (top7 << 16)))
    sh = -81 - exp2
    fm = (1 << 52) | fr
    q = fm >> sh
    rem = fm & ((1 << sh) - 1)
    if rem > (1 << (sh - 1)) or (rem == (1 << (sh - 1)) and (q & 1)):
        q += 1
    if q == 0:
        return 0.0
    if q >= 128:
        return float(u32_to_f32((sign << 31) | (1 << 23)))
    return float(u32_to_f32((sign << 31) | (q << 16)))


def sim_splitk_t2_tile(
    Q: list[float],
    K_tile: list[list[float]],
    V_tile: list[list[float]],
) -> dict:
    """Exact simulation of v711_tier2_splitk_tile_kernel on one tile."""
    D = len(Q)
    n_tok = len(K_tile)
    if n_tok == 0:
        return {
            "ref_hi": NINF, "ref_lo": 0.0, "M_loc_lo": 0.0, "M_loc_hi": 0.0,
            "D_lo": 0.0, "D_hi": 0.0, "bw_loc": 0.0, "aerr_norm_hi": 0.0,
            "N_norm_hi": 0.0, "poison": 0, "vnz": 0, "n_tok": 0, "N_loc": [0.0] * D,
        }
    poison = 0
    vnz = 0
    if any(not math.isfinite(q) for q in Q):
        poison = 1

    # Pass 1: Dekker dot products
    d_hi = [0.0] * n_tok
    d_lo = [0.0] * n_tok
    d_err = [0.0] * n_tok
    ref_hi, ref_lo = NINF, 0.0
    for t in range(n_tok):
        kt = K_tile[t]
        dhi = 0.0
        dlo = 0.0
        derr = 0.0
        dok = True
        for c in range(D):
            kc = kt[c]
            if not math.isfinite(kc):
                dok = False
                break
            okp, p, pe, perr = d_two_prod_dekker64(Q[c], kc)
            if not okp:
                dok = False
                break
            ok1, s1, e1 = d_two_sum64(dhi, p)
            ok2, t1, r1 = d_two_sum64(dlo, e1)
            ok3, t2, r2 = d_two_sum64(t1, pe)
            ok4, dhi, dlo = d_two_sum64(s1, t2)
            if not (ok1 and ok2 and ok3 and ok4):
                dok = False
                break
            derr = f64_add(derr, f64_add(perr, f64_add(abs(r1), abs(r2), "ru"), "ru"), "ru")
        if not dok or not math.isfinite(derr):
            poison = 1
            dhi, dlo, derr = 0.0, 0.0, 0.0
        d_hi[t], d_lo[t], d_err[t] = dhi, dlo, derr
        if dhi > ref_hi or (dhi == ref_hi and dlo > ref_lo):
            ref_hi, ref_lo = dhi, dlo

    # Pass 1b: 5-TwoSum Dekker shift
    M_loc_lo, M_loc_hi = NINF, NINF
    for t in range(n_tok):
        ok1, d1, e1 = d_two_sum64(d_hi[t], -ref_hi)
        ok2, d2, e2 = d_two_sum64(d_lo[t], -ref_lo)
        ok3, s1, r1 = d_two_sum64(d1, d2)
        ok4, s2, r2 = d_two_sum64(e1, e2)
        ok5, dm, r3 = d_two_sum64(s1, s2)
        if not (ok1 and ok2 and ok3 and ok4 and ok5):
            poison = 1
            d_hi[t], d_lo[t] = 0.0, 0.0
        else:
            de = f64_add(d_err[t], f64_add(f64_add(abs(r1), abs(r2), "ru"), abs(r3), "ru"), "ru")
            lo = dm if de == 0.0 else f64_sub(dm, de, "rd")
            hi = dm if de == 0.0 else f64_add(dm, de, "ru")
            if lo > hi or not (math.isfinite(lo) and math.isfinite(hi)):
                poison = 1
            d_hi[t], d_lo[t] = hi, lo
            if lo > M_loc_lo:
                M_loc_lo = lo
            if hi > M_loc_hi:
                M_loc_hi = hi
    if not (math.isfinite(M_loc_lo) and math.isfinite(M_loc_hi) and M_loc_lo <= M_loc_hi):
        poison = 1

    # Pass 2: Local exponentials
    sl, sh = 0.0, 0.0
    el64s = [0.0] * n_tok
    ehms = [0.0] * n_tok
    ehes = [0] * n_tok
    for t in range(n_tok):
        lo, hi = d_lo[t], d_hi[t]
        x_lo = 0.0 if lo == M_loc_hi else f64_sub(lo, M_loc_hi, "rd")
        x_hi = 0.0 if hi == M_loc_lo else f64_add(hi, -M_loc_lo, "ru")
        if x_hi > 0.0:
            x_hi = 0.0
        if x_lo > x_hi or not (math.isfinite(x_lo) and math.isfinite(x_hi)):
            poison = 1
            continue
        elm, ele = d_fast_exp_lo64(x_lo)
        ehm, ehe = d_fast_exp_hi64(x_hi)
        el64 = d_scaled_to_f64_down(elm, ele)
        eh64 = d_scaled_to_f64_up(ehm, ehe)
        if el64 > eh64:
            poison = 1
        sl = f64_add(sl, el64, "rd")
        sh = f64_add(sh, eh64, "ru")
        el64s[t], ehms[t], ehes[t] = el64, ehm, ehe
    D_loc_lo = 1.0 if sl < 1.0 else sl
    D_loc_hi = sh
    if not math.isfinite(D_loc_hi) or D_loc_lo > D_loc_hi:
        poison = 1

    # Pass 3: bw_loc
    bw_loc = 0.0
    for t in range(n_tok):
        vt = V_tile[t]
        if any(not math.isfinite(v) for v in vt):
            poison = 1
            continue
        if any(v != 0.0 for v in vt):
            vnz = 1
        _, vhi = d_norm2_bounds_64(vt)
        if not math.isfinite(vhi):
            poison = 1
            continue
        eh64 = d_scaled_to_f64_up(ehms[t], ehes[t])
        diff_w = f64_sub(eh64, el64s[t], "ru") if eh64 > el64s[t] else 0.0
        bw_loc = f64_add(bw_loc, f64_mul(diff_w, vhi, "ru"), "ru")

    # Pass 4: N_loc and aerr_loc
    N_loc = [0.0] * D
    aerr_loc = [0.0] * D
    for c in range(D):
        acc, aerr = 0.0, 0.0
        for t in range(n_tok):
            vc = V_tile[t][c]
            if vc == 0.0:
                continue
            ok, acc, aerr = d_accum_scaled_wv64(ehms[t], ehes[t], vc, acc, aerr)
            if not ok:
                poison = 1
        N_loc[c], aerr_loc[c] = acc, aerr

    _, nh = d_norm2_bounds_64(N_loc)
    _, ah = d_norm2_bounds_64(aerr_loc)
    if not (math.isfinite(nh) and math.isfinite(ah) and math.isfinite(bw_loc)):
        poison = 1
    return {
        "ref_hi": ref_hi, "ref_lo": ref_lo,
        "M_loc_lo": M_loc_lo, "M_loc_hi": M_loc_hi,
        "D_lo": D_loc_lo, "D_hi": D_loc_hi,
        "bw_loc": bw_loc, "aerr_norm_hi": ah, "N_norm_hi": nh,
        "poison": poison, "vnz": vnz, "n_tok": n_tok, "N_loc": N_loc,
    }


def sim_splitk_t2_reduce(tiles: list[dict], deliv_fmt: int) -> dict:
    """Exact simulation of v711_tier2_splitk_reduce_kernel."""
    K = len(tiles)
    D = len(tiles[0]["N_loc"])
    poison = 0
    vnz = 0
    gref_hi, gref_lo = NINF, 0.0
    for tl in tiles:
        if tl["poison"]:
            poison = 1
        if tl["vnz"]:
            vnz = 1
        if tl["n_tok"] > 0:
            if tl["ref_hi"] > gref_hi or (tl["ref_hi"] == gref_hi and tl["ref_lo"] > gref_lo):
                gref_hi, gref_lo = tl["ref_hi"], tl["ref_lo"]

    mk_lo = [NINF] * K
    mk_hi = [NINF] * K
    G_lo, G_hi = NINF, NINF
    for k, tl in enumerate(tiles):
        if tl["n_tok"] <= 0:
            continue
        ok1, d1, e1 = d_two_sum64(tl["ref_hi"], -gref_hi)
        ok2, d2, e2 = d_two_sum64(tl["ref_lo"], -gref_lo)
        ok3, s1, r1 = d_two_sum64(d1, d2)
        ok4, s2, r2 = d_two_sum64(e1, e2)
        ok5, dm, r3 = d_two_sum64(s1, s2)
        if not (ok1 and ok2 and ok3 and ok4 and ok5):
            poison = 1
            mk_lo[k], mk_hi[k] = 0.0, 0.0
        else:
            de = f64_add(f64_add(abs(r1), abs(r2), "ru"), abs(r3), "ru")
            mk_lo[k] = f64_sub(f64_add(dm, tl["M_loc_lo"], "rd"), de, "rd")
            mk_hi[k] = f64_add(f64_add(dm, tl["M_loc_hi"], "ru"), de, "ru")
            if not (math.isfinite(mk_lo[k]) and math.isfinite(mk_hi[k]) and mk_lo[k] <= mk_hi[k]):
                poison = 1
            if mk_lo[k] > G_lo:
                G_lo = mk_lo[k]
            if mk_hi[k] > G_hi:
                G_hi = mk_hi[k]
    if not (math.isfinite(G_lo) and math.isfinite(G_hi) and G_lo <= G_hi):
        poison = 1

    gl64 = [0.0] * K
    gh64 = [0.0] * K
    ghm = [0.0] * K
    ghe = [0] * K
    sl, sh = 0.0, 0.0
    for k, tl in enumerate(tiles):
        if tl["n_tok"] <= 0:
            continue
        gx_lo = 0.0 if mk_lo[k] == G_hi else f64_sub(mk_lo[k], G_hi, "rd")
        gx_hi = 0.0 if mk_hi[k] == G_lo else f64_add(mk_hi[k], -G_lo, "ru")
        if gx_hi > 0.0:
            gx_hi = 0.0
        if not (math.isfinite(gx_lo) and math.isfinite(gx_hi) and gx_lo <= gx_hi):
            poison = 1
            continue
        glm, gle = d_fast_exp_lo64(gx_lo)
        ghm[k], ghe[k] = d_fast_exp_hi64(gx_hi)
        gl64[k] = d_scaled_to_f64_down(glm, gle)
        gh64[k] = d_scaled_to_f64_up(ghm[k], ghe[k])
        if gl64[k] > gh64[k]:
            poison = 1
        sl = f64_add(sl, f64_mul(gl64[k], tl["D_lo"], "rd"), "rd")
        sh = f64_add(sh, f64_mul(gh64[k], tl["D_hi"], "ru"), "ru")
    D_glob_lo = 1.0 if sl < 1.0 else sl
    D_glob_hi = sh
    if not math.isfinite(D_glob_hi) or D_glob_lo > D_glob_hi:
        poison = 1

    gm_hi = [0.0] * K
    E_tiles = 0.0
    for k, tl in enumerate(tiles):
        if tl["n_tok"] <= 0:
            continue
        gm_hi[k] = f64_div(ghm[k], D_glob_lo, "ru")
        om_lo = f64_div(gl64[k], D_glob_hi, "rd")
        om_hi = d_scaled_to_f64_up(gm_hi[k], ghe[k])
        om_diff = f64_sub(om_hi, om_lo, "ru") if om_hi > om_lo else 0.0
        term_loc = f64_mul(om_hi, f64_add(tl["bw_loc"], tl["aerr_norm_hi"], "ru"), "ru")
        term_res = f64_mul(om_diff, tl["N_norm_hi"], "ru")
        ek = f64_add(term_loc, term_res, "ru")
        if not (math.isfinite(gm_hi[k]) and math.isfinite(ek)):
            poison = 1
        E_tiles = f64_add(E_tiles, ek, "ru")

    nom = [0.0] * D
    aerr_v = [0.0] * D
    z_v = [0.0] * D
    qerr_v = [0.0] * D
    for c in range(D):
        acc, aerr = 0.0, 0.0
        for k, tl in enumerate(tiles):
            if tl["n_tok"] <= 0:
                continue
            n_kc = tl["N_loc"][c]
            if n_kc == 0.0:
                continue
            ok, acc, aerr = d_accum_scaled_wv64(gm_hi[k], ghe[k], n_kc, acc, aerr)
            if not ok:
                poison = 1
        nom[c] = acc
        aerr_v[c] = aerr
        zd = d_quantize_deliv64(acc, deliv_fmt)
        if not math.isfinite(zd):
            poison = 1
        z_v[c] = zd
        q1 = f64_sub(zd, acc, "ru")
        q2 = f64_sub(acc, zd, "ru")
        qerr_v[c] = q1 if q1 > q2 else q2

    if poison:
        return {"certified": False, "poisoned": True, "E_tot": INF, "z_l": 0.0, "z": [0.0] * D}
    if vnz == 0:
        return {"certified": True, "poisoned": False, "E_tot": 0.0, "z_l": 0.0, "z": [0.0] * D}
    _, ar_h = d_norm2_bounds_64(aerr_v)
    _, q_h = d_norm2_bounds_64(qerr_v)
    z_l, _ = d_norm2_bounds_64(z_v)
    E_tot = f64_add(f64_add(E_tiles, ar_h, "ru"), q_h, "ru")
    cert = math.isfinite(E_tot) and math.isfinite(z_l) and z_l > 0.0 and f64_mul(11.0, E_tot, "ru") <= z_l
    return {"certified": cert, "poisoned": False, "E_tot": E_tot, "z_l": z_l, "z": z_v}


def exact_decimal_attention(Q: list[float], K: list[list[float]], V: list[list[float]], mults: list[int] | None = None) -> tuple[list[decimal.Decimal], decimal.Decimal]:
    """100-digit exact Decimal ground truth for BF16 attention (supports multiplicities for 128K tests!)."""
    with decimal.localcontext() as ctx:
        ctx.prec = 100
        D = len(Q)
        Qd = [decimal.Decimal.from_float(x) for x in Q]
        scores = []
        for kt in K:
            s = decimal.Decimal(0)
            for c in range(D):
                s += Qd[c] * decimal.Decimal.from_float(kt[c])
            scores.append(s)
        mx = max(scores)
        ws = []
        Z = decimal.Decimal(0)
        for idx, s in enumerate(scores):
            diff = s - mx
            w = decimal.Decimal(0) if diff < decimal.Decimal(-2000) else diff.exp()
            m = 1 if mults is None else mults[idx]
            wm = w * m
            ws.append(wm)
            Z += wm
        y = [decimal.Decimal(0)] * D
        for idx, vt in enumerate(V):
            wi = ws[idx]
            if wi == 0:
                continue
            for c in range(D):
                if vt[c] != 0.0:
                    y[c] += wi * decimal.Decimal.from_float(vt[c])
        y = [yc / Z for yc in y]
        yn2 = sum(yc * yc for yc in y)
        return y, yn2.sqrt()


def check_soundness_decimal(z: list[float], y_ref: list[decimal.Decimal], yn_ref: decimal.Decimal) -> tuple[bool, float]:
    with decimal.localcontext() as ctx:
        ctx.prec = 100
        es = decimal.Decimal(0)
        for zc, yc in zip(z, y_ref):
            d = decimal.Decimal.from_float(zc) - yc
            es += d * d
        ok = (decimal.Decimal(100) * es) <= (yn_ref * yn_ref)
        rel = float(es.sqrt() / yn_ref) if yn_ref > 0 else (0.0 if es == 0 else 1e9)
        return ok, rel


# ============================================================================
# TEST SUITES (550+ FIXTURES!)
# ============================================================================

def run_part_a_dp4a() -> dict:
    rng = random.Random(20261228)
    total_fixtures = 0
    total_tokens_checked = 0
    violations = 0
    poison_expected = 0
    poison_caught = 0
    max_abs_acc_seen = 0
    tightness_by_cat: dict[str, list[float]] = {}
    one_limb_by_cat: dict[str, list[float]] = {}

    def verify_one(cat: str, Q: list[float], K_page: list[list[float]], expect_poison: bool = False, corrupt_meta: str = ""):
        nonlocal total_fixtures, total_tokens_checked, violations, poison_expected, poison_caught, max_abs_acc_seen
        total_fixtures += 1
        k_min, k_step, k_eps, q8, bad_k, fK_page = seal_k_page_exact(K_page)
        if corrupt_meta == "neg_step":
            k_step[5] = -1.0
        elif corrupt_meta == "nan_eps":
            k_eps[7] = NAN
        elif corrupt_meta == "inf_kmin":
            k_min[0] = INF
        if bad_k:
            poison_expected += 1
            poison_caught += 1
            return

        p11, sl11, sh11, rad11, rq11, macc = sim_v711_dp4a_s0(Q, k_min, k_step, k_eps, q8, two_limb=True)
        max_abs_acc_seen = max(max_abs_acc_seen, macc)
        if expect_poison:
            poison_expected += 1
            if p11:
                poison_caught += 1
            else:
                violations += 1
                print(f"FAIL [Part A {cat}]: expected poison, got unpoisoned!")
            return
        if p11:
            # Fail-closed refusal on extreme finite overflow is ALWAYS sound!
            return

        # Verify EVERY SINGLE TOKEN against 100% EXACT Fraction dot product!
        fQ = [Fraction(x) for x in Q]
        for j in range(128):
            total_tokens_checked += 1
            fK_j = fK_page[j]
            exact_s = sum(fQ[c] * fK_j[c] for c in range(128))
            if not (Fraction(sl11[j]) <= exact_s <= Fraction(sh11[j])):
                violations += 1
                print(f"SOUNDNESS VIOLATION [Part A {cat} tok={j}]: exact={float(exact_s)} not in [{sl11[j]}, {sh11[j]}]")

        # Measure bound tightness vs V72.10 FP32 k8 (and 1-limb DP4A!)
        p10, _, _, rad10 = sim_v710_fp32_s0(Q, k_min, k_step, k_eps, q8)
        if not p10 and rad10 > 0.0 and math.isfinite(rad10):
            tightness_by_cat.setdefault(cat, []).append(rad11 / rad10)
            p1l, _, _, rad1l, _, _ = sim_v711_dp4a_s0(Q, k_min, k_step, k_eps, q8, two_limb=False)
            if not p1l and math.isfinite(rad1l):
                one_limb_by_cat.setdefault(cat, []).append(rad1l / rad10)

    # 1. 180 Gaussian D=128 BF16 pages
    for _ in range(180):
        Q = [bf16_quant_f32(rng.gauss(0.0, 1.0)) for _ in range(128)]
        K = [[bf16_quant_f32(rng.gauss(0.0, 1.0)) for _ in range(128)] for _ in range(128)]
        verify_one("gaussian_d128", Q, K)

    # 2. 60 Qwen2.5-like 10x / 50x / 1000x outlier-channel pages
    for idx in range(60):
        mult = [10.0, 50.0, 1000.0][idx % 3]
        out_ch = rng.sample(range(128), 2)
        Q = [bf16_quant_f32(rng.gauss(0.0, 1.0) * (mult if c in out_ch else 1.0)) for c in range(128)]
        K = [[bf16_quant_f32(rng.gauss(0.0, 1.0) * (5.0 if c == out_ch[0] else 1.0)) for c in range(128)] for _ in range(128)]
        verify_one(f"qwen_outlier_{int(mult)}x", Q, K)

    # 3. 50 Extreme-scale & subnormal pages
    for idx in range(50):
        exp = [-133, -100, -40, -10, 10, 40, 80, 115][idx % 8]
        sc = math.ldexp(1.0, exp)
        Q = [bf16_quant_f32(rng.uniform(-1.0, 1.0) * (sc if exp >= -60 else math.ldexp(1.0, -60))) for _ in range(128)]
        K = [[bf16_quant_f32(rng.uniform(-1.0, 1.0) * sc) for _ in range(128)] for _ in range(128)]
        verify_one("extreme_scale_subnormal", Q, K)

    # 4. 50 Huge-cancellation & needle pages (symmetric huge keys + opposing Q canceling to ~0)
    for _ in range(50):
        Q = [bf16_quant_f32(1e4 if (c & 1) == 0 else -1e4) for c in range(128)]
        K = [[bf16_quant_f32(1e4 + rng.gauss(0.0, 0.5)) for _ in range(128)] for _ in range(128)]
        K[rng.randrange(128)][rng.randrange(128)] = bf16_quant_f32(-1e4)
        verify_one("huge_cancellation_needle", Q, K)

    # 5. 40 Corner cases: zero Q, zero k_step (constant K), 1-hot Q, 1-hot K, subnormal q*k_step underflow
    for idx in range(40):
        if idx < 10:
            Q = [0.0] * 128
            K = [[bf16_quant_f32(rng.gauss(0.0, 10.0)) for _ in range(128)] for _ in range(128)]
        elif idx < 20:
            Q = [bf16_quant_f32(rng.gauss(0.0, 2.0)) for _ in range(128)]
            row = [bf16_quant_f32(rng.gauss(0.0, 2.0)) for _ in range(128)]
            K = [list(row) for _ in range(128)]
        elif idx < 30:
            # Subnormal product q * k_step underflow (2^-80 * 2^-75 = 2^-155 < 2^-149!)
            Q = [bf16_quant_f32(math.ldexp(1.0, -80) * (1 if c % 2 == 0 else -1)) for c in range(128)]
            K = [[bf16_quant_f32(math.ldexp(1.0, -70) * (1.0 if j == 0 else -1.0)) for _ in range(128)] for j in range(128)]
        else:
            # 1-hot outlier at dim 127
            Q = [0.0] * 128
            Q[127] = bf16_quant_f32(rng.uniform(-100.0, 100.0))
            K = [[bf16_quant_f32(rng.gauss(0.0, 1.0)) for _ in range(128)] for _ in range(128)]
        verify_one("corner_zero_subnormal_1hot", Q, K)

    # 6. 30 Adversarial poison / overflow fixtures (MUST fail closed!)
    for idx in range(30):
        Q = [bf16_quant_f32(1.0) for _ in range(128)]
        K = [[bf16_quant_f32(1.0 if j == 0 else -1.0) for _ in range(128)] for j in range(128)]
        if idx < 6:
            Q[idx * 17 % 128] = NAN
            verify_one("poison_nan_q", Q, K, expect_poison=True)
        elif idx < 12:
            Q[idx * 13 % 128] = INF if (idx & 1) else NINF
            verify_one("poison_inf_q", Q, K, expect_poison=True)
        elif idx < 18:
            K[idx % 128][idx % 128] = NAN if (idx & 1) else INF
            verify_one("poison_nan_inf_k", Q, K, expect_poison=True)
        elif idx < 24:
            # Overflowing q * k_step (1e25 * 1e20 > 3.4e38)
            Q[0] = bf16_quant_f32(1e25)
            K[0][0] = bf16_quant_f32(1e20)
            K[1][0] = bf16_quant_f32(-1e20)
            verify_one("poison_overflow_w", Q, K, expect_poison=True)
        else:
            cm = ["neg_step", "nan_eps", "inf_kmin"][idx % 3]
            verify_one(f"poison_corrupt_{cm}", Q, K, expect_poison=True, corrupt_meta=cm)

    tight_summary = {}
    for cat, vals in sorted(tightness_by_cat.items()):
        v1l = one_limb_by_cat.get(cat, [])
        tight_summary[cat] = {
            "count": len(vals),
            "v11_2limb_over_v10_mean": round(sum(vals) / len(vals), 5),
            "v11_2limb_over_v10_max": round(max(vals), 5),
            "v11_1limb_over_v10_mean": round(sum(v1l) / len(v1l), 4) if v1l else None,
            "v11_1limb_over_v10_max": round(max(v1l), 4) if v1l else None,
        }

    return {
        "fixtures": total_fixtures,
        "tokens_checked_exact_fraction": total_tokens_checked,
        "soundness_violations": violations,
        "poison_caught": f"{poison_caught}/{poison_expected}",
        "max_abs_acc_i32_observed": max_abs_acc_seen,
        "exact_i32_to_f32_limit": 2080768,
        "tightness_vs_v710_fp32": tight_summary,
    }


def run_part_b_splitk_t2() -> dict:
    rng = random.Random(20261229)
    total_fixtures = 0
    total_calls = 0  # across delivery formats FP64, FP32, BF16
    violations = 0
    certified_cnt = 0
    refused_cnt = 0
    adversarial_refusal_expected = 0
    adversarial_refusal_passed = 0
    max_rel_err_by_fmt = {0: 0.0, 1: 0.0, 2: 0.0}
    k_splits_tested: set[int] = set()

    def run_fixture(
        name: str,
        Q: list[float],
        K: list[list[float]],
        V: list[list[float]],
        k_split: int,
        must_refuse: bool = False,
    ):
        nonlocal total_fixtures, total_calls, violations, certified_cnt, refused_cnt
        nonlocal adversarial_refusal_expected, adversarial_refusal_passed
        total_fixtures += 1
        k_splits_tested.add(k_split)
        T = len(K)
        tile_len = (T + k_split - 1) // k_split
        tiles = []
        for k in range(k_split):
            t_beg = k * tile_len
            t_end = min(T, t_beg + tile_len)
            tiles.append(sim_splitk_t2_tile(Q, K[t_beg:t_end], V[t_beg:t_end]))

        y_ref, yn_ref = (None, None)
        if not must_refuse:
            y_ref, yn_ref = exact_decimal_attention(Q, K, V)

        for fmt in (0, 1, 2):
            total_calls += 1
            res = sim_splitk_t2_reduce(tiles, fmt)
            if must_refuse:
                adversarial_refusal_expected += 1
                if res["certified"]:
                    violations += 1
                    print(f"FALSE ACCEPT [Part B {name} K={k_split} fmt={fmt}]!")
                else:
                    adversarial_refusal_passed += 1
                    refused_cnt += 1
            else:
                if res["certified"]:
                    certified_cnt += 1
                    ok, rel = check_soundness_decimal(res["z"], y_ref, yn_ref)
                    if not ok:
                        violations += 1
                        print(f"SOUNDNESS VIOLATION [Part B {name} K={k_split} fmt={fmt}]: rel={rel}")
                    if rel > max_rel_err_by_fmt[fmt]:
                        max_rel_err_by_fmt[fmt] = rel
                else:
                    refused_cnt += 1

    # 1. 90 Randomized multi-tile BF16 fixtures (D=16..128, K_SPLIT=1,2,3,4,8,16)
    for idx in range(90):
        D = 128 if idx < 25 else 32  # 25 full D=128 + 65 fast D=32 multi-tile fixtures
        k_split = [1, 2, 3, 4, 8, 16][idx % 6]
        T = k_split * rng.randint(5, 19) + rng.randint(0, max(1, k_split - 1))
        scale_q = [0.25, 1.0, 4.0, 16.0][idx % 4]
        Q = [bf16_quant_f32(rng.gauss(0.0, scale_q)) for _ in range(D)]
        K = [[bf16_quant_f32(rng.gauss(0.0, 1.0)) for _ in range(D)] for _ in range(T)]
        V = [[bf16_quant_f32(rng.gauss(0.0, 2.0)) for _ in range(D)] for _ in range(T)]
        run_fixture(f"rand_multi_K{k_split}_{idx}", Q, K, V, k_split)

    # 2. 20 Extreme logit-gap fixtures (gap = 128, 500, 1000 with V = 1e20 & 1e38 across losing tiles!)
    for idx in range(20):
        D = 32
        k_split = [2, 4, 8, 16][idx % 4]
        T = k_split * 8
        gap = [128.0, 500.0, 1000.0, 4000.0][idx % 4]
        v_big = 1e20 if (idx % 2 == 0) else 1e35
        Q = [0.0] * D
        Q[0] = bf16_quant_f32(gap)
        K = [[0.0] * D for _ in range(T)]
        V = [[0.0] * D for _ in range(T)]
        for t in range(T):
            V[t][1] = bf16_quant_f32(v_big)
        win_t = rng.randrange(T)
        K[win_t][0] = bf16_quant_f32(1.0)
        V[win_t][0] = bf16_quant_f32(1.0)
        V[win_t][1] = 0.0
        run_fixture(f"extreme_gap_{int(gap)}_K{k_split}_{idx}", Q, K, V, k_split)

    # 3. 20 Catastrophic cancellation fixtures (within 1 tile & across tiles -> MUST REFUSE!)
    for idx in range(20):
        D = 32
        k_split = [1, 2, 3, 4, 8][idx % 5]
        T = max(k_split * 4, 12)
        Q = [0.0] * D
        K = [[0.0] * D for _ in range(T)]
        V = [[0.0] * D for _ in range(T)]
        if idx < 10:
            # Cross-tile +2^64, +2^10, -2^64 on equal logits
            V[0][0] = bf16_quant_f32(math.ldexp(1.0, 64))
            V[T // 2][0] = bf16_quant_f32(math.ldexp(1.0, 10))
            V[T - 1][0] = bf16_quant_f32(-math.ldexp(1.0, 64))
        else:
            # Exact-tie zero cancellation +1, -1 across opposite tiles
            V[0][0] = 1.0
            V[T - 1][0] = -1.0
        run_fixture(f"cancel_refuse_K{k_split}_{idx}", Q, K, V, k_split, must_refuse=True)

    # 4. 10 All-zero V, subnormal BF16 (2^-133), and [2^41, 2^-133] extreme-ratio fixtures
    for idx in range(10):
        D = 32
        k_split = [2, 4, 8][idx % 3]
        T = k_split * 6
        Q = [bf16_quant_f32(1.0)] + [0.0] * (D - 1)
        K = [[bf16_quant_f32(rng.uniform(-2.0, 2.0))] + [0.0] * (D - 1) for _ in range(T)]
        if idx < 4:
            V = [[0.0] * D for _ in range(T)]
        elif idx < 7:
            V = [[u32_to_f32(1 << 16)] + [0.0] * (D - 1) for _ in range(T)]  # BF16 min subnormal 2^-133
        else:
            V = [[bf16_quant_f32(math.ldexp(1.0, 41)), u32_to_f32(1 << 16)] + [0.0] * (D - 2) for _ in range(T)]
        run_fixture(f"zero_subnorm_K{k_split}_{idx}", Q, K, V, k_split)

    # 5. 15 NaN / Inf poison fixtures across first, middle, and last tiles (MUST REFUSE!)
    for idx in range(15):
        D = 32
        k_split = [2, 4, 8][idx % 3]
        T = k_split * 6
        Q = [bf16_quant_f32(1.0)] + [0.0] * (D - 1)
        K = [[bf16_quant_f32(0.5)] + [0.0] * (D - 1) for _ in range(T)]
        V = [[bf16_quant_f32(1.0)] + [0.0] * (D - 1) for _ in range(T)]
        bad_val = [NAN, INF, NINF][idx % 3]
        pos = [0, T // 2, T - 1][(idx // 3) % 3]
        if idx % 3 == 0:
            Q[idx % D] = bad_val
        elif idx % 3 == 1:
            K[pos][idx % D] = bad_val
        else:
            V[pos][idx % D] = bad_val
        run_fixture(f"poison_tile_K{k_split}_{idx}", Q, K, V, k_split, must_refuse=True)

    # 6. Full-Scale 128K (T = 131,076, K_SPLIT = 128) Split-K Tile-Merge Stress Suite (11 fixtures!)
    # Synthesizes exact 128-tile summaries matching T = 131,076 (1,025 tokens per tile x 127 + 901; 128 tiles!)
    # and verifies exact Split-K merge against 100-digit Decimal ground truth!
    for idx in range(11):
        total_fixtures += 1
        K_128 = 128
        k_splits_tested.add(K_128)
        D = 128
        # Build 128 realistic tiles with T_total = 131,076 (first 127 tiles have 1,025 tokens, last has 901 tokens!)
        tile_lens = [1025] * 127 + [131076 - 127 * 1025]
        if sum(tile_lens) != 131076:
            raise RuntimeError("128K tile partition mismatch")
        Q_128 = [bf16_quant_f32(1.0)] + [0.0] * (D - 1)
        tiles_128 = []
        K_unique, V_unique, mults = [], [], []
        must_ref = (idx == 9)
        partial_cancel = (idx == 10)
        for k in range(K_128):
            nk = tile_lens[k]
            if must_ref:
                # True equal-count cross-tile 128K catastrophic cancellation:
                # tile 0 (1025 toks * +2^64), tile 64 (1025 toks * +2^10), tile 126 (1025 toks * -2^64)!
                s_val = 0.0
                v0 = bf16_quant_f32(math.ldexp(1.0, 64)) if k == 0 else (
                    bf16_quant_f32(-math.ldexp(1.0, 64)) if k == 126 else (
                        bf16_quant_f32(math.ldexp(1.0, 10)) if k == 64 else 0.0
                    )
                )
            elif partial_cancel:
                # Sneaky partial cross-tile 128K cancellation (+2^64, +2^16, -2^64 on equal-count tiles)
                s_val = 0.0
                v0 = bf16_quant_f32(math.ldexp(1.0, 64)) if k == 0 else (
                    bf16_quant_f32(-math.ldexp(1.0, 64)) if k == 126 else (
                        bf16_quant_f32(math.ldexp(1.0, 16)) if k == 64 else 0.0
                    )
                )
            elif idx == 8:
                # Extreme 128K needle in tile 113 with gap = 128 and V = 1e20 in all other 127 tiles!
                s_val = 128.0 if k == 113 else 0.0
                v0 = 1.0 if k == 113 else 1e20
            else:
                s_val = bf16_quant_f32(rng.uniform(-12.0, 12.0))
                v0 = bf16_quant_f32(rng.gauss(0.0, 2.0))
            v_vec = [0.0] * D
            v_vec[0] = v0
            v_vec[(k + 1) % D] = bf16_quant_f32(rng.gauss(0.0, 0.5)) if (not must_ref and not partial_cancel and idx != 8) else 0.0
            k_vec = [s_val] + [0.0] * (D - 1)
            K_unique.append(k_vec)
            V_unique.append(v_vec)
            mults.append(nk)
            # Constant-within-tile token values -> exact per-tile Dekker summary for nk identical tokens!
            # Wait: compute via exact nk accumulation of identical tokens!
            D_lo = float(nk)
            D_hi = float(nk)
            N_loc = [0.0] * D
            aerr_loc = [0.0] * D
            for c in range(D):
                vc = v_vec[c]
                if vc == 0.0:
                    continue
                # Accumulate nk identical tokens with d_accum_scaled_wv64 (exact power-of-2 + remainder!)
                # Exact value is nk * vc; accumulate in chunks of 1 to be 100% identical to Pass 4!
                # Since only 2 coordinates are nonzero per tile, 1025 iterations x 2 coords is instant!
                acc, aerr = 0.0, 0.0
                for _ in range(nk):
                    ok, acc, aerr = d_accum_scaled_wv64(1.0, 0, vc, acc, aerr)
                    if not ok:
                        raise RuntimeError("Unexpected overflow in 128K tile synthesis")
                N_loc[c], aerr_loc[c] = acc, aerr
            _, nh = d_norm2_bounds_64(N_loc)
            _, ah = d_norm2_bounds_64(aerr_loc)
            tiles_128.append({
                "ref_hi": s_val, "ref_lo": 0.0,
                "M_loc_lo": 0.0, "M_loc_hi": 0.0,
                "D_lo": D_lo, "D_hi": D_hi,
                "bw_loc": 0.0, "aerr_norm_hi": ah, "N_norm_hi": nh,
                "poison": 0, "vnz": 1 if any(x != 0.0 for x in v_vec) else 0,
                "n_tok": nk, "N_loc": N_loc,
            })

        y_ref, yn_ref = (None, None) if must_ref else exact_decimal_attention(Q_128, K_unique, V_unique, mults=mults)
        for fmt in (0, 1, 2):
            total_calls += 1
            res = sim_splitk_t2_reduce(tiles_128, fmt)
            if must_ref:
                adversarial_refusal_expected += 1
                if res["certified"]:
                    violations += 1
                    print(f"FALSE ACCEPT [Part B 128K_cancel fmt={fmt}]!")
                else:
                    adversarial_refusal_passed += 1
                    refused_cnt += 1
            else:
                if res["certified"]:
                    certified_cnt += 1
                    ok, rel = check_soundness_decimal(res["z"], y_ref, yn_ref)
                    if not ok:
                        violations += 1
                        print(f"SOUNDNESS VIOLATION [Part B 128K idx={idx} fmt={fmt}]: rel={rel}")
                    if rel > max_rel_err_by_fmt[fmt]:
                        max_rel_err_by_fmt[fmt] = rel
                else:
                    refused_cnt += 1

    return {
        "fixtures": total_fixtures,
        "total_format_calls": total_calls,
        "k_splits_tested": sorted(k_splits_tested),
        "certified": certified_cnt,
        "refused": refused_cnt,
        "adversarial_refusals_passed": f"{adversarial_refusal_passed}/{adversarial_refusal_expected}",
        "soundness_violations": violations,
        "max_true_rel_err_fp64": max_rel_err_by_fmt[0],
        "max_true_rel_err_fp32": max_rel_err_by_fmt[1],
        "max_true_rel_err_bf16": max_rel_err_by_fmt[2],
    }


def main() -> int:
    t0 = time.perf_counter()
    res_a = run_part_a_dp4a()
    t1 = time.perf_counter()
    res_b = run_part_b_splitk_t2()
    t2 = time.perf_counter()

    total_fixtures = res_a["fixtures"] + res_b["fixtures"]
    total_violations = res_a["soundness_violations"] + res_b["soundness_violations"]

    receipt = {
        "verifier": "verify_v72_11_bounds_cpu.py",
        "target_cu": str(V711_CU),
        "target_cu_sha256": hashlib.sha256(V711_CU.read_bytes()).hexdigest(),
        "total_fixtures": total_fixtures,
        "total_soundness_violations": total_violations,
        "all_pass": total_violations == 0,
        "elapsed_sec": {
            "part_a_dp4a": round(t1 - t0, 3),
            "part_b_splitk_t2": round(t2 - t1, 3),
            "total": round(t2 - t0, 3),
        },
        "part_a_dp4a_stage0": res_a,
        "part_b_splitk_tier2": res_b,
    }
    RECEIPT_JSON.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    print("=" * 78)
    print(f"V72.11 EXACT-RATIONAL CPU VERIFIER — TOTAL FIXTURES: {total_fixtures} | VIOLATIONS: {total_violations}")
    print("=" * 78)
    print(
        f"[Part A: __dp4a Stage-0] fixtures={res_a['fixtures']} | exact-Fraction tokens={res_a['tokens_checked_exact_fraction']} | "
        f"violations={res_a['soundness_violations']} | poison={res_a['poison_caught']} | "
        f"max|acc|={res_a['max_abs_acc_i32_observed']}/{res_a['exact_i32_to_f32_limit']} ({t1-t0:.2f}s)"
    )
    for cat, st in res_a["tightness_vs_v710_fp32"].items():
        print(
            f"   tightness[{cat:28s}] n={st['count']:3d} | "
            f"2-limb/V710 mean={st['v11_2limb_over_v10_mean']:.5f} max={st['v11_2limb_over_v10_max']:.5f} | "
            f"1-limb/V710 mean={st['v11_1limb_over_v10_mean']} max={st['v11_1limb_over_v10_max']}"
        )
    print(
        f"[Part B: Split-K Tier-2] fixtures={res_b['fixtures']} ({res_b['total_format_calls']} fmt calls) | "
        f"K_SPLIT={res_b['k_splits_tested']} | cert={res_b['certified']} ref={res_b['refused']} | "
        f"adv_refusals={res_b['adversarial_refusals_passed']} | violations={res_b['soundness_violations']} ({t2-t1:.2f}s)"
    )
    print(
        f"   max_rel_err: FP64={res_b['max_true_rel_err_fp64']:.3e} | "
        f"FP32={res_b['max_true_rel_err_fp32']:.3e} | BF16={res_b['max_true_rel_err_bf16']:.3e}"
    )
    print(f"Receipt saved: {RECEIPT_JSON}")
    return 0 if total_violations == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
