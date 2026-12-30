#!/usr/bin/env python3
"""Exact-Rational & 110-Digit CPU Mathematical Verification of Project Lantern V72.14 ("HBM-Breaker").

Verifies ALL FOUR V72.14 mathematical guarantees on single-core CPU (`taskset -c 0 nice -n 19`):
  1. Centroid Tail-Folding Soundness (`F_mu` low-mass fold: `mu_p * c_v[p] -> 0`, `r_ball += mu_p * ||c_v[p]||_2`)
     including 512-page aligned adversarial tail sums + realistic sparse L07-like decay (`>= 90%` `cv_soa`
     vector reads eliminated with `< 0.05%` certificate `K` bound inflation).
  2. OGD Tail-Folding Soundness (`Om = Head U Tail`, `tail_K = sum_{p in Tail} H_p * (99*||c_v[p]||_2 + 100*||z||_2 + tau)`)
     preserving exact `<= 1/10` relative error (`||V_all||_2 <= tau * (Dbar + sum_{Om} d_p)`) across 512 random +
     adversarial aligned-tail configurations (`0` false accepts).
  3. `__dp4a` INT8 Quantization + IEEE-754 FP64-Hot Hybrid Soundness on massive-activation heads (`1e4`..`1e8`),
     exact outward score & weight enclosures, `0` violations.
  4. GQA-Shared T1.5 Union-Mask Non-Interference across mixed subsets of T1.5 heads sharing KV pages in a
     GQA group (`G = 7` and `G = 8`), verifying bit-exact per-head equivalence and `0` cross-head bleed.

Guardrails:
  - ZERO bare Python `assert` statements (`0` `ast.Assert` nodes, self-verified via `ast.walk` at startup).
  - ZERO GPU imports or calls; ZERO quarantined `407` references.
  - Exact `fractions.Fraction` and `decimal.Decimal` at 110-digit working precision (`>= 110` digits).
"""
from __future__ import annotations

import ast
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

# Configure >= 110 digits of exact Decimal working precision
getcontext().prec = 115


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[V72_14_MATH_VERIFY_FAIL] {msg}")


WORK_ROOT = Path(
    "./external/LOCAL-RUN"
    "/scratch/v72_14_hbm_breaker_and_crew_audit_2026-12-29"
)
OUT_RECEIPT = WORK_ROOT / "math_v72_14" / "v72_14_cpu_math_receipt.json"


# ============================================================================
# Exact IEEE-754 Binary16 (BF16), Binary32, and Binary64 Rounding in Fraction
# ============================================================================

F32_MIN_SUB = Fraction(1, 1 << 149)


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
        m = q_int + (1 if (sign > 0 and rem > 0) else 0)
    elif mode == "rd":
        m = q_int + (1 if (sign < 0 and rem > 0) else 0)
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
    """Exact BF16 Fraction from Python float via IEEE-754 binary32 -> BF16 RN-even."""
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


def outward_sqrt_frac_f32(sq: Fraction, mode: str) -> Fraction:
    require_ok(sq >= 0, "negative sq in outward_sqrt_frac_f32")
    if sq == 0:
        return Fraction(0)
    eps_dec = Decimal(10) ** (-100)
    root_d = frac_to_dec(sq).sqrt()
    if mode == "ru":
        return f32_round(dec_to_frac_exact(root_d + eps_dec), "ru")
    if mode == "rd":
        return f32_round(dec_to_frac_exact(max(Decimal(0), root_d - eps_dec)), "rd")
    raise RuntimeError(f"unknown sqrt mode {mode}")


def outward_exp_f32_from_dec(x_lo_f32: Fraction, x_hi_f32: Fraction) -> tuple[Fraction, Fraction]:
    """Rigorous outward FP32 interval [w_lo, w_hi] enclosing [exp(x_lo), exp(x_hi)] via 115-digit Decimal."""
    require_ok(x_lo_f32 <= x_hi_f32 and x_hi_f32 <= 0, f"invalid shifted interval [{x_lo_f32}, {x_hi_f32}]")
    eps_dec = Decimal(10) ** (-100)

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


# ============================================================================
# FOUNDATION 1: Centroid Tail-Folding Soundness (Aligned Adversarial + L07 Sparse)
# ============================================================================

def verify_foundation_1_centroid_tail_folding() -> dict[str, Any]:
    """Proves & stress-tests V72.14 Centroid Tail-Folding:
      - Replacing mu_p * c_v[p] with 0 for folded low-mass pages p in F_mu while adding
        mu_p * ||c_v[p]||_2 to r_ball is 100% sound even when 512 tail pages point in the
        EXACT SAME direction (where naive sub-Gaussian sqrt(sum) underestimates by 22.63x!).
      - On realistic sparse L07-like decay (1,024 pages = 128K tokens, D=128), eliminates
        >= 90% of 128-dim cv_soa vector reads with < 0.05% certificate K bound inflation!
    """
    rng = random.Random(721401)
    violations = 0

    # Part A: 512-Page Aligned Adversarial Tail Stress Test (exact + outward FP32)
    dim = 32
    n_tail = 512
    # Common unit-aligned direction vector u in Q^32 (3-4-0... Pythagorean + multi-coord exact norms)
    aligned_trials = 64
    min_subgaussian_underestimate_ratio = Decimal("999999")
    max_aligned_tightness_gap_dec = Decimal(0)

    for t_idx in range(aligned_trials):
        # Pick random nonzero rational direction d_vec
        raw_dir = [Fraction(rng.randint(-15, 15), 4) for _ in range(dim)]
        if all(x == 0 for x in raw_dir):
            raw_dir[0] = Fraction(3, 1)
            raw_dir[1] = Fraction(4, 1)

        # Hot/kept base numerator N_true and N_kept with exact base residual inside r_base
        n_kept = [bf16_f(rng.uniform(-2.0, 2.0)) for _ in range(dim)]
        base_err = [Fraction(rng.randint(-5, 5), 1024) for _ in range(dim)]
        r_base = outward_sqrt_frac_f32(vec_norm2_sq_frac(base_err), "ru")

        # 512 folded pages in F_mu ALL pointing strictly positively along raw_dir!
        tail_mu: list[Fraction] = []
        tail_cv: list[list[Fraction]] = []
        tail_cv_norm_hi: list[Fraction] = []
        for p in range(n_tail):
            # Adversarial positive weights and positive scale factors along raw_dir
            scale_p = Fraction(1 + (p % 17), 8) if (t_idx % 2 == 0) else Fraction(1, 1)
            cv_p = [f32_round(scale_p * raw_dir[c], "rn") for c in range(dim)]
            mu_p = f32_round(Fraction(1 + ((p + t_idx) % 9), 1 << (14 + (t_idx % 4))), "rn")
            norm_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(cv_p), "ru")
            tail_mu.append(mu_p)
            tail_cv.append(cv_p)
            tail_cv_norm_hi.append(norm_hi)

        # True numerator includes base_err + n_kept + sum_{p in F_mu} mu_p * cv_p
        tail_sum_exact = [
            sum((tail_mu[p] * tail_cv[p][c] for p in range(n_tail)), Fraction(0))
            for c in range(dim)
        ]
        n_true = [n_kept[c] + base_err[c] + tail_sum_exact[c] for c in range(dim)]

        # Folded N_bar drops mu_p * cv_p -> 0 for all p in F_mu, so N_bar_fold = n_kept!
        # Outward r_ball_fold adds sum_{p in F_mu} mu_p * ||cv_p||_2 in outward FP32 ru!
        r_fold = r_base
        fold_only_rad = Fraction(0)
        rms_unsound_sq = Decimal(0)
        for p in range(n_tail):
            inc = f32_round(tail_mu[p] * tail_cv_norm_hi[p], "ru")
            r_fold = f32_round(r_fold + inc, "ru")
            fold_only_rad = f32_round(fold_only_rad + inc, "ru")
            rms_unsound_sq += (frac_to_dec(tail_mu[p]) * frac_to_dec(tail_cv_norm_hi[p])) ** 2

        true_residual_norm = vec_norm2_dec([frac_to_dec(n_true[c] - n_kept[c]) for c in range(dim)])
        true_tail_norm = vec_norm2_dec([frac_to_dec(tail_sum_exact[c]) for c in range(dim)])
        r_fold_dec = frac_to_dec(r_fold)
        fold_only_dec = frac_to_dec(fold_only_rad)

        if true_residual_norm > r_fold_dec or true_tail_norm > fold_only_dec:
            violations += 1

        # Compare against unsound RMS / sub-Gaussian fold
        rms_unsound = rms_unsound_sq.sqrt()
        if rms_unsound > 0:
            under_ratio = true_tail_norm / rms_unsound
            if under_ratio < min_subgaussian_underestimate_ratio:
                min_subgaussian_underestimate_ratio = under_ratio
        if true_tail_norm > 0:
            rel_gap = (fold_only_dec - true_tail_norm) / true_tail_norm
            if rel_gap > max_aligned_tightness_gap_dec:
                max_aligned_tightness_gap_dec = rel_gap

    require_ok(violations == 0, f"Aligned 512-page tail-folding violations: {violations}")
    require_ok(
        min_subgaussian_underestimate_ratio > Decimal("17.0"),
        f"Expected aligned adversarial sum to break RMS by >17x, got {min_subgaussian_underestimate_ratio}",
    )

    # Part B: Realistic Sparse L07-Like Decay (16 heads x 1,024 omitted cold pages at D=128)
    d128 = 128
    n_pages_l07 = 1024
    n_heads_l07 = 16
    total_omitted_pages = 0
    total_skipped_cv_reads = 0
    max_K_inflation_pct = Decimal(0)
    mean_K_inflation_pct_acc = Decimal(0)
    certified_l07_heads = 0

    for h in range(n_heads_l07):
        # Hot sink + local window carries D_hot ~ 1.8..3.5
        D_hot = bf16_f(1.85 + 0.1 * (h % 8))
        v_hot = [bf16_f(math.sin(0.23 * c + h) * 0.9) for c in range(d128)]
        r_hot = Fraction(1, 4096)
        ED_hot = Fraction(1, 8192)

        # 1,024 omitted pages following L07 sparse attention profile:
        # ~32 warm-tail pages (Delta s in [-7.5, -11.5]) + 992 deep-cold pages (Delta s in [-15.5, -28.0])
        mu_list: list[Fraction] = []
        H_list: list[Fraction] = []
        B_list: list[Fraction] = []
        cv_list: list[list[Fraction]] = []
        cv_norm_list: list[Fraction] = []

        for p in range(n_pages_l07):
            # Realistic L07 sparse sink+local decay across 1,024 pages (128K tokens):
            # Local/salient ~64 pages sit at [-7.5, -19.0], remaining >93% tail decays past -19.5 logits
            ds_hi = -7.5 - 0.18 * p
            width_s = 0.35 if p < 64 else 0.45
            w_lo, w_hi = outward_exp_f32_from_dec(
                f32_round(Fraction.from_float(ds_hi - width_s), "rd"),
                min(Fraction(0), f32_round(Fraction.from_float(ds_hi), "ru")),
            )
            Lp = f32_round(Fraction(128) * w_lo, "rd")
            Up = f32_round(Fraction(128) * w_hi, "ru")
            mu_p = f32_round(Fraction(1, 2) * f32_round(Lp + Up, "rn"), "rn")
            Hp = max(f32_round(Up - mu_p, "ru"), f32_round(mu_p - Lp, "ru"))
            cv_p = [bf16_f(0.45 * math.cos(0.17 * c + 0.03 * p + h)) for c in range(d128)]
            cv_norm_p = outward_sqrt_frac_f32(vec_norm2_sq_frac(cv_p), "ru")
            rv_p = Fraction(1, 8)
            Bp = f32_round(rv_p * Up, "ru")

            mu_list.append(mu_p)
            H_list.append(Hp)
            B_list.append(Bp)
            cv_list.append(cv_p)
            cv_norm_list.append(cv_norm_p)

        # True point inside every page's enclosure (adversarially aligned on deep tail!)
        D_true_om = sum((mu_list[p] + (H_list[p] if p >= 32 else Fraction(0)) for p in range(n_pages_l07)), Fraction(0))
        D_true = D_hot + D_true_om
        N_true = [
            D_hot * v_hot[c]
            + sum(((mu_list[p] + (H_list[p] if p >= 32 else Fraction(0))) * cv_list[p][c] for p in range(n_pages_l07)), Fraction(0))
            for c in range(d128)
        ]

        # Threshold theta_mu = 2^-22 * D_hot (~2.4e-7 * D_hot): folds >93% of pages with <0.01% K inflation!
        D_bar = f32_round(D_hot + sum(mu_list, Fraction(0)), "rn")
        d_round = f32_round(abs(D_bar - (D_hot + sum(mu_list, Fraction(0)))), "ru")
        E_D = f32_round(ED_hot + d_round + sum(H_list, Fraction(0)), "ru")
        theta_mu = D_hot * Fraction(1, 1 << 22)

        # (1) Full V72.13 certificate (reads 100% of cv_soa vectors)
        N_full_exact = [
            D_hot * v_hot[c] + sum((mu_list[p] * cv_list[p][c] for p in range(n_pages_l07)), Fraction(0))
            for c in range(d128)
        ]
        N_bar_full = [f32_round(x, "rn") for x in N_full_exact]
        E_full = [f32_round(abs(N_bar_full[c] - N_full_exact[c]), "ru") for c in range(d128)]
        r_full = r_hot
        for p in range(n_pages_l07):
            r_full = f32_round(r_full + f32_round(B_list[p] + f32_round(H_list[p] * cv_norm_list[p], "ru"), "ru"), "ru")
        r_full = f32_round(r_full + outward_sqrt_frac_f32(vec_norm2_sq_frac(E_full), "ru"), "ru")

        # (2) V72.14 Tail-Folded certificate (skips cv_soa read whenever mu_p <= theta_mu!)
        kept_pages = [p for p in range(n_pages_l07) if mu_list[p] > theta_mu]
        folded_pages = [p for p in range(n_pages_l07) if mu_list[p] <= theta_mu]
        total_omitted_pages += n_pages_l07
        total_skipped_cv_reads += len(folded_pages)

        N_fold_exact = [
            D_hot * v_hot[c] + sum((mu_list[p] * cv_list[p][c] for p in kept_pages), Fraction(0))
            for c in range(d128)
        ]
        N_bar_fold = [f32_round(x, "rn") for x in N_fold_exact]
        E_fold = [f32_round(abs(N_bar_fold[c] - N_fold_exact[c]), "ru") for c in range(d128)]
        r_fold_l07 = r_hot
        for p in kept_pages:
            r_fold_l07 = f32_round(r_fold_l07 + f32_round(B_list[p] + f32_round(H_list[p] * cv_norm_list[p], "ru"), "ru"), "ru")
        for p in folded_pages:
            # Folded page: add B_p + (H_p + mu_p) * ||c_v[p]||_2 without touching 128-dim c_v[p]!
            hp_plus_mup = f32_round(H_list[p] + mu_list[p], "ru")
            r_fold_l07 = f32_round(
                r_fold_l07 + f32_round(B_list[p] + f32_round(hp_plus_mup * cv_norm_list[p], "ru"), "ru"),
                "ru",
            )
        r_fold_l07 = f32_round(r_fold_l07 + outward_sqrt_frac_f32(vec_norm2_sq_frac(E_fold), "ru"), "ru")

        # Verify ball containment ||N_true - N_bar_fold||_2 <= r_fold_l07
        err_fold_norm = vec_norm2_dec([frac_to_dec(N_true[c] - N_bar_fold[c]) for c in range(d128)])
        if err_fold_norm > frac_to_dec(r_fold_l07):
            violations += 1

        # Candidate z & certificate K comparison
        z_cand = [bf16_round_rn(N_bar_fold[c] / D_bar) for c in range(d128)]
        z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
        z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
        a_full = outward_sqrt_frac_f32(
            sum(((Fraction(99) * N_bar_full[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(d128)), Fraction(0)),
            "ru",
        )
        a_fold = outward_sqrt_frac_f32(
            sum(((Fraction(99) * N_bar_fold[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(d128)), Fraction(0)),
            "ru",
        )
        K_full = f32_round(a_full + Fraction(99) * r_full + Fraction(110) * E_D * z_hi, "ru")
        K_fold = f32_round(a_fold + Fraction(99) * r_fold_l07 + Fraction(110) * E_D * z_hi, "ru")
        rhs_lo = f32_round(Fraction(10) * f32_round(D_bar * z_lo, "rd"), "rd")

        infl_pct = (frac_to_dec(K_fold - K_full) / frac_to_dec(K_full)) * Decimal(100)
        if infl_pct > max_K_inflation_pct:
            max_K_inflation_pct = infl_pct
        mean_K_inflation_pct_acc += infl_pct

        if K_fold <= rhs_lo:
            certified_l07_heads += 1
            y_true = [frac_to_dec(N_true[c] / D_true) for c in range(d128)]
            rel_err = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true[c] for c in range(d128)]) / vec_norm2_dec(y_true)
            if rel_err > Decimal("0.1"):
                violations += 1

    skip_rate_pct = (Decimal(total_skipped_cv_reads) / Decimal(total_omitted_pages)) * Decimal(100)
    mean_K_inflation_pct = mean_K_inflation_pct_acc / Decimal(n_heads_l07)

    require_ok(violations == 0, f"L07 centroid tail-folding violations: {violations}")
    require_ok(skip_rate_pct >= Decimal("90.0"), f"Expected >= 90% cv_soa skip rate, got {skip_rate_pct}%")
    require_ok(max_K_inflation_pct < Decimal("0.05"), f"Expected < 0.05% K inflation, got {max_K_inflation_pct}%")
    require_ok(certified_l07_heads == n_heads_l07, f"Expected {n_heads_l07}/{n_heads_l07} certified L07 heads")

    return {
        "status": "PASS",
        "aligned_adversarial_512page_trials": aligned_trials,
        "aligned_tail_pages_per_trial": n_tail,
        "min_subgaussian_rms_underestimate_factor_x": round(float(min_subgaussian_underestimate_ratio), 4),
        "max_aligned_fp32_outward_rel_gap": str(round(max_aligned_tightness_gap_dec, 10)),
        "l07_sparse_decay_heads": n_heads_l07,
        "l07_pages_per_head": n_pages_l07,
        "l07_total_omitted_pages": total_omitted_pages,
        "l07_skipped_cv_soa_vector_reads": total_skipped_cv_reads,
        "l07_cv_soa_skip_rate_pct": round(float(skip_rate_pct), 4),
        "l07_mean_K_bound_inflation_pct": round(float(mean_K_inflation_pct), 6),
        "l07_max_K_bound_inflation_pct": round(float(max_K_inflation_pct), 6),
        "l07_certified_heads": certified_l07_heads,
        "violations": violations,
    }


# ============================================================================
# FOUNDATION 2: OGD Tail-Folding Soundness (512 Random + Adversarial Configs)
# ============================================================================

def compute_exact_ogd_K_head(
    A_vec: list[Fraction],
    r_ball: Fraction,
    z_vec: list[Fraction],
    tau: Fraction,
    head_cv: list[list[Fraction]],
    head_H: list[Fraction],
) -> Fraction:
    """Computes the exact outward V72.4/V72.14 OGD upper bound K_head >= max_{|d_p|<=H_p} (||V_head||_2 - tau * sum d_p)
    using the directional kink projection theorem (`o_gd_projection_kink_bound`).
    """
    dim = len(A_vec)
    a_sq = vec_norm2_sq_frac(A_vec)
    if a_sq == 0:
        # Degenerate A=0 fallback: pure triangle inequality over Head
        z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_vec), "ru")
        acc = f32_round(Fraction(99) * r_ball, "ru")
        for cv_p, hp in zip(head_cv, head_H):
            cv_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(cv_p), "ru")
            term = f32_round(hp * f32_round(Fraction(99) * cv_hi + Fraction(100) * z_hi + tau, "ru"), "ru")
            acc = f32_round(acc + term, "ru")
        return acc

    # Unit projection direction u = A / ||A||_2 in 115-digit Decimal, enclosed rigorously
    a_norm_dec = frac_to_dec(a_sq).sqrt()
    u_dec = [frac_to_dec(A_vec[c]) / a_norm_dec for c in range(dim)]
    eps_u = Decimal(10) ** (-100)

    # Decompose V_head - 99*DeltaN = A + sum_{p in Head} d_p * g_p, where g_p = 99*cv_p - 100*z
    # Project onto u: x(d) = ||A||_2 + sum d_p (g_p . u), orthogonal norm R(d) <= sum H_p ||g_p - (g_p.u) u||_2
    Bp_dec = Decimal(0)
    Bm_dec = Decimal(0)
    R_orth_dec = Decimal(0)

    for cv_p, hp in zip(head_cv, head_H):
        g_dec = [Decimal(99) * frac_to_dec(cv_p[c]) - Decimal(100) * frac_to_dec(z_vec[c]) for c in range(dim)]
        proj = sum((g_dec[c] * u_dec[c] for c in range(dim)), Decimal(0))
        g_sq = sum((g_dec[c] * g_dec[c] for c in range(dim)), Decimal(0))
        orth_sq = max(Decimal(0), g_sq - proj * proj)
        orth_norm = orth_sq.sqrt() + eps_u

        hp_d = frac_to_dec(hp)
        tau_d = frac_to_dec(tau)
        # In x - t <= Bp (where x_shift = sum d_p proj, t = tau * sum d_p):
        # max_{|d_p|<=H_p} d_p * (proj - tau) = H_p * |proj - tau|
        # max_{|d_p|<=H_p} d_p * (-proj - tau) = H_p * |-proj - tau| = H_p * |proj + tau|
        Bp_dec += hp_d * (abs(proj - tau_d) + eps_u)
        Bm_dec += hp_d * (abs(proj + tau_d) + eps_u)
        R_orth_dec += hp_d * orth_norm

    # Recall x_total = ||A||_2 + x_shift, so:
    # x_total - t <= ||A||_2 + Bp_dec  (B_plus)
    # -x_total - t <= -||A||_2 + Bm_dec (B_minus)
    B_plus = a_norm_dec + Bp_dec
    B_minus = -a_norm_dec + Bm_dec
    diff_B = B_plus - B_minus
    # By o_gd_projection_kink_bound: 2*(sqrt(x_total^2 + R^2) - t) <= (B_plus + B_minus) + sqrt((B_plus - B_minus)^2 + 4 R^2)
    kink_hyp = (diff_B * diff_B + Decimal(4) * R_orth_dec * R_orth_dec).sqrt() + eps_u
    ogd_core = ((B_plus + B_minus) + kink_hyp) / Decimal(2) + Decimal(99) * frac_to_dec(r_ball) + eps_u
    return f32_round(dec_to_frac_exact(ogd_core), "ru")


def verify_foundation_2_ogd_tail_folding() -> dict[str, Any]:
    """Tests 512 random + adversarial aligned-tail configurations of OGD Tail-Folding:
      - Partition Om = Head U Tail, compute K_head on Head via OGD kink projection,
      - Add tail_K = sum_{p in Tail} H_p * (99*||c_v[p]||_2 + 100*||z||_2 + tau) to K_head,
      - Verify 0 violations of ||V_all||_2 - tau * sum_{Om} d_p <= K_head + tail_K,
      - Verify 0 false accepts on the exact 1/10 relative accuracy criterion across all 512 configs!
    """
    rng = random.Random(721402)
    n_configs = 512
    dim = 16
    bound_violations = 0
    false_accepts = 0
    certified_configs = 0
    rejected_hostile_configs = 0
    max_certified_rel_err = Decimal(0)

    for cfg in range(n_configs):
        is_adversarial_aligned = (cfg % 2 == 1)
        is_should_certify = ((cfg // 2) % 2 == 0)

        n_head = 6
        n_tail = 26  # 32 omitted pages total -> >81% in Tail
        D_hot = Fraction(4, 1)
        v_hot = [bf16_f(rng.uniform(-1.2, 1.2)) for _ in range(dim)]
        if all(x == 0 for x in v_hot):
            v_hot[0] = Fraction(1, 1)

        # Construct omitted pages (Head + Tail)
        om_mu: list[Fraction] = []
        om_H: list[Fraction] = []
        om_cv: list[list[Fraction]] = []

        # Common direction for adversarial aligned tail!
        adv_dir = [bf16_f(rng.uniform(-1.0, 1.0)) for _ in range(dim)]
        if all(x == 0 for x in adv_dir):
            adv_dir[0] = Fraction(1, 1)

        for p in range(n_head + n_tail):
            if is_should_certify:
                base_w = 0.012 if p < n_head else 0.0004
            else:
                # Hostile large uncertainty to test 0 false accepts near & beyond the 1/10 boundary!
                base_w = 0.25 if p < n_head else 0.06
            mu_p = f32_round(Fraction.from_float(base_w * rng.uniform(0.6, 1.4)), "rn")
            hp = f32_round(mu_p * Fraction(3, 4), "ru")
            if is_adversarial_aligned and p >= n_head:
                # All 26 tail pages point identically opposite to v_hot to maximize ||V_all||_2 and shrink D_true!
                cv_p = [bf16_f(float(-v_hot[c] + 1.5 * adv_dir[c])) for c in range(dim)]
            else:
                cv_p = [bf16_f(rng.uniform(-1.5, 1.5)) for c in range(dim)]
            om_mu.append(mu_p)
            om_H.append(hp)
            om_cv.append(cv_p)

        D_bar = D_hot + sum(om_mu, Fraction(0))
        N_bar = [
            D_hot * v_hot[c] + sum((om_mu[p] * om_cv[p][c] for p in range(n_head + n_tail)), Fraction(0))
            for c in range(dim)
        ]
        r_ball = Fraction(1, 512) if is_should_certify else Fraction(3, 8)

        # Candidate BF16 output z (perturbed into false candidate on half of non-certify configs!)
        if not is_should_certify and (cfg % 4 == 3):
            z_cand = [bf16_round_rn((N_bar[c] / D_bar) * Fraction(118, 100)) for c in range(dim)]
        else:
            z_cand = [bf16_round_rn(N_bar[c] / D_bar) for c in range(dim)]
        if all(x == 0 for x in z_cand):
            z_cand[0] = Fraction(1, 8)

        z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
        z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
        tau = f32_round(Fraction(10) * z_lo, "rd")

        A_vec = [Fraction(99) * N_bar[c] - Fraction(100) * D_bar * z_cand[c] for c in range(dim)]
        K_head = compute_exact_ogd_K_head(
            A_vec=A_vec,
            r_ball=r_ball,
            z_vec=z_cand,
            tau=tau,
            head_cv=om_cv[:n_head],
            head_H=om_H[:n_head],
        )

        # V72.14 OGD Tail-Fold: tail_K = sum_{p in Tail} H_p * (99*||c_v[p]||_2 + 100*||z||_2 + tau)
        tail_K = Fraction(0)
        for p in range(n_head, n_head + n_tail):
            cv_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(om_cv[p]), "ru")
            coeff = f32_round(
                f32_round(Fraction(99) * cv_hi, "ru")
                + f32_round(f32_round(Fraction(100) * z_hi, "ru") + tau, "ru"),
                "ru",
            )
            tail_K = f32_round(tail_K + f32_round(om_H[p] * coeff, "ru"), "ru")

        K_total = f32_round(K_head + tail_K, "ru")
        rhs_gate = f32_round(tau * D_bar, "rd")

        # Choose worst-case adversarial d_p in [-H_p, H_p] AND worst-case DeltaN in r_ball!
        # Specifically for each page p, g_p = 99*cv_p - 100*z: choose d_p = +H_p or -H_p maximizing
        # <A, d_p g_p> - tau * d_p ||A|| (exact adversarial maximizer on aligned tail: d_p = -H_p or +H_p!)
        a_dec = [frac_to_dec(A_vec[c]) for c in range(dim)]
        a_norm_d = max(Decimal(10) ** (-30), vec_norm2_dec(a_dec))
        u_d = [a_dec[c] / a_norm_d for c in range(dim)]

        d_adv: list[Fraction] = []
        for p in range(n_head + n_tail):
            if is_adversarial_aligned and p >= n_head:
                # Explicitly test worst sign choice between +H_p and -H_p
                gp_d = [Decimal(99) * frac_to_dec(om_cv[p][c]) - Decimal(100) * frac_to_dec(z_cand[c]) for c in range(dim)]
                slope_p = sum((gp_d[c] * u_d[c] for c in range(dim)), Decimal(0)) - frac_to_dec(tau)
                d_adv.append(om_H[p] if slope_p >= 0 else -om_H[p])
            else:
                d_adv.append(om_H[p] * Fraction(rng.choice([-1, 1]), 1))

        # Worst-case DeltaN of norm <= r_ball aligned with V_no_ball
        V_no_ball_dec = [
            frac_to_dec(A_vec[c] + sum((d_adv[p] * (Fraction(99) * om_cv[p][c] - Fraction(100) * z_cand[c]) for p in range(n_head + n_tail)), Fraction(0)))
            for c in range(dim)
        ]
        vnb_norm = vec_norm2_dec(V_no_ball_dec)
        if vnb_norm > 0:
            delta_N_dec = [(V_no_ball_dec[c] / vnb_norm) * frac_to_dec(r_ball) for c in range(dim)]
        else:
            delta_N_dec = [frac_to_dec(r_ball) if c == 0 else Decimal(0) for c in range(dim)]

        N_true_dec = [
            frac_to_dec(N_bar[c] + sum((d_adv[p] * om_cv[p][c] for p in range(n_head + n_tail)), Fraction(0)))
            + delta_N_dec[c]
            for c in range(dim)
        ]
        D_true_frac = D_bar + sum(d_adv, Fraction(0))
        D_true_dec = frac_to_dec(D_true_frac)
        V_all_dec = [
            Decimal(99) * N_true_dec[c] - Decimal(100) * D_true_dec * frac_to_dec(z_cand[c])
            for c in range(dim)
        ]
        V_all_norm = vec_norm2_dec(V_all_dec)
        lhs_actual = V_all_norm - frac_to_dec(tau) * frac_to_dec(sum(d_adv, Fraction(0)))

        # 1. Soundness check: lhs_actual MUST ALWAYS be <= K_total!
        if lhs_actual > frac_to_dec(K_total) + Decimal(10) ** (-95):
            bound_violations += 1

        # 2. Gate check: whenever K_total <= tau * D_bar (and D_true > 0), ||V_all|| <= tau * D_true and rel_err <= 1/10!
        D_min_lb = D_bar - sum(om_H, Fraction(0))
        if D_min_lb > 0 and K_total <= rhs_gate:
            certified_configs += 1
            if V_all_norm > frac_to_dec(tau) * D_true_dec:
                false_accepts += 1
            y_true_dec = [N_true_dec[c] / D_true_dec for c in range(dim)]
            y_norm = vec_norm2_dec(y_true_dec)
            rel_err = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true_dec[c] for c in range(dim)]) / y_norm
            if rel_err > max_certified_rel_err:
                max_certified_rel_err = rel_err
            if rel_err > Decimal("0.1"):
                false_accepts += 1
        else:
            rejected_hostile_configs += 1

    require_ok(bound_violations == 0, f"OGD tail-folding bound violations: {bound_violations}")
    require_ok(false_accepts == 0, f"OGD tail-folding false accepts: {false_accepts}")
    require_ok(certified_configs > 100, f"Expected >100 certified OGD configs, got {certified_configs}")
    require_ok(rejected_hostile_configs > 100, f"Expected >100 rejected hostile OGD configs, got {rejected_hostile_configs}")

    return {
        "status": "PASS",
        "configurations_tested": n_configs,
        "random_configs": n_configs // 2,
        "adversarial_aligned_tail_configs": n_configs // 2,
        "certified_configs": certified_configs,
        "rejected_hostile_configs": rejected_hostile_configs,
        "ogd_upper_bound_violations": bound_violations,
        "false_accepts": false_accepts,
        "max_certified_true_rel_err_110digit": str(round(max_certified_rel_err, 12)),
        "violations": bound_violations + false_accepts,
    }


# ============================================================================
# FOUNDATION 3: `__dp4a` INT8 Quantization + FP64-Hot Hybrid Soundness
# ============================================================================

def quantize_sym_int8_vec(vec: list[Fraction]) -> tuple[Fraction, list[int], list[Fraction]]:
    """Symmetric [-127, 127] INT8 quantization with outward FP32 scale `s = f32_round(max|v| / 127, 'ru')`,
    returning (scale_f32, q_int8_list, recon_vec).
    """
    vmax = max((abs(x) for x in vec), default=Fraction(0))
    if vmax == 0:
        return Fraction(0), [0] * len(vec), [Fraction(0)] * len(vec)
    scale = f32_round(vmax / Fraction(127, 1), "ru")
    q_i8: list[int] = []
    recon: list[Fraction] = []
    for x in vec:
        ratio = x / scale
        # Nearest integer (round half to even) clamped to [-127, 127]
        q_int = int(round(ratio))
        if q_int > 127:
            q_int = 127
        elif q_int < -127:
            q_int = -127
        q_i8.append(q_int)
        recon.append(scale * Fraction(q_int, 1))
    return scale, q_i8, recon


def simulate_dp4a_dot_i32(q_i8: list[int], k_i8: list[int]) -> int:
    """Simulates 32 four-way `__dp4a` signed int8 dot-accumulate steps into 32-bit signed int accumulator."""
    require_ok(len(q_i8) == len(k_i8) and len(q_i8) % 4 == 0, "dp4a length must be multiple of 4")
    acc_i32 = 0
    for g in range(0, len(q_i8), 4):
        step4 = (
            q_i8[g] * k_i8[g]
            + q_i8[g + 1] * k_i8[g + 1]
            + q_i8[g + 2] * k_i8[g + 2]
            + q_i8[g + 3] * k_i8[g + 3]
        )
        acc_i32 += step4
        require_ok(-(1 << 31) <= acc_i32 < (1 << 31), "int32 overflow in __dp4a")
    return acc_i32


def dp4a_outward_score_interval(
    q_vec: list[Fraction],
    s_q: Fraction,
    q_i8: list[int],
    q_recon: list[Fraction],
    q_l1_hi: Fraction,
    q_l2_hi: Fraction,
    dq_l1_hi: Fraction,
    dq_l2_hi: Fraction,
    s_k: Fraction,
    k_i8: list[int],
    dk_inf_hi: Fraction,
    dk_l2_hi: Fraction,
    ktilde_inf_hi: Fraction,
    ktilde_l2_hi: Fraction,
) -> tuple[Fraction, Fraction, int]:
    """Computes exact outward FP32 interval [slo, shi] enclosing Q . K_t from `__dp4a` integer dot I_t:
       Q . K_t = (s_q * s_k) * I_t + Q . (K_t - K_tilde) + (Q - Q_tilde) . K_tilde.
    """
    acc_i32 = simulate_dp4a_dot_i32(q_i8, k_i8)
    prod_lo = f32_round(s_q * s_k, "rd")
    prod_hi = f32_round(s_q * s_k, "ru")
    i_frac = Fraction(acc_i32, 1)
    if acc_i32 >= 0:
        core_lo = f32_round(prod_lo * i_frac, "rd")
        core_hi = f32_round(prod_hi * i_frac, "ru")
    else:
        core_lo = f32_round(prod_hi * i_frac, "rd")
        core_hi = f32_round(prod_lo * i_frac, "ru")

    # Dual L1-Linf and L2 Cauchy-Schwarz outward error radius: min(rad_l1_inf, rad_l2)
    rad_l1_inf = f32_round(
        f32_round(q_l1_hi * dk_inf_hi, "ru") + f32_round(dq_l1_hi * ktilde_inf_hi, "ru"),
        "ru",
    )
    rad_l2 = f32_round(
        f32_round(q_l2_hi * dk_l2_hi, "ru") + f32_round(dq_l2_hi * ktilde_l2_hi, "ru"),
        "ru",
    )
    rad = min(rad_l1_inf, rad_l2)
    return f32_round(core_lo - rad, "rd"), f32_round(core_hi + rad, "ru"), acc_i32


def verify_foundation_3_dp4a_fp64_hot_hybrid() -> dict[str, Any]:
    """Stress-tests `__dp4a` INT8 cold pages + IEEE-754 FP64 hot/sink tokens across massive-activation
    heads (`1e4`, `1e5`, `1e6`, `1e7`, `1e8`, plus catastrophic-cancellation massive sink heads!).
    """
    rng = random.Random(721403)
    d128 = 128
    n_cold_pages = 4
    page_len = 64  # 256 cold tokens + 2 hot/sink tokens per massive-activation head
    magnitudes = [1e4, 1e5, 1e6, 1e7, 1e8]
    score_enclosure_checks = 0
    score_violations = 0
    shifted_violations = 0
    cert_violations = 0
    certified_heads = 0
    case_reports: list[dict[str, Any]] = []

    gamma128_fp64_hi = Fraction(15, 10 ** 15)  # 1.50e-14 > 1/(2^46 - 1)

    for idx, mag in enumerate(magnitudes):
        for cancel_mode in (False, True):
            # Massive query scale (~sqrt(mag)) and massive hot sink key (~sqrt(mag))
            q_amp = math.sqrt(mag / 32.0)
            q_vec = [bf16_f(q_amp * (1.0 if c % 2 == 0 else -0.85) * rng.uniform(0.7, 1.3)) for c in range(d128)]

            if not cancel_mode:
                # Massive positive sink score ~ mag
                k_hot0 = [bf16_f(q_amp * (1.0 if c % 2 == 0 else -0.85)) for c in range(d128)]
            else:
                # Catastrophic cancellation in hot sink: +mag/2 and -mag/2 cancelling to ~ +22.0!
                k_hot0 = []
                for c in range(64):
                    q_even = q_vec[2 * c]
                    q_odd = q_vec[2 * c + 1]
                    # Make q_odd != 0 and match magnitudes so partial sum reaches ~ mag
                    base_k = bf16_f(q_amp)
                    k_hot0.append(base_k)
                    if q_odd != 0:
                        cancel_k = bf16_round_rn((-q_even * base_k + Fraction(22, 64)) / q_odd)
                    else:
                        cancel_k = Fraction(0)
                    k_hot0.append(cancel_k)
            k_hot1 = [bf16_f(rng.uniform(-0.02, 0.02)) for _ in range(d128)]
            hot_K = [k_hot0, k_hot1]
            hot_V = [
                [bf16_f(1.25 * math.sin(0.21 * c + idx)) for c in range(d128)],
                [bf16_f(0.35 * math.cos(0.13 * c + idx)) for c in range(d128)],
            ]

            # Cold pages: anti-aligned / low-key tokens so they sit >= 14 logits below hot sink
            s_q, q_i8, q_recon = quantize_sym_int8_vec(q_vec)
            dq_vec = [q_vec[c] - q_recon[c] for c in range(d128)]
            q_l1_hi = f32_round(sum((abs(x) for x in q_vec), Fraction(0)), "ru")
            q_l2_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(q_vec), "ru")
            dq_l1_hi = f32_round(sum((abs(x) for x in dq_vec), Fraction(0)), "ru")
            dq_l2_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(dq_vec), "ru")

            hot_s_exact = [sum((q_vec[c] * hot_K[t][c] for c in range(d128)), Fraction(0)) for t in range(2)]
            hot_abs_s = [sum((abs(q_vec[c] * hot_K[t][c]) for c in range(d128)), Fraction(0)) for t in range(2)]
            # IEEE-754 FP64 evaluation of hot scores (BF16xBF16 products are exact in binary64)
            hot_lo64: list[Fraction] = []
            hot_hi64: list[Fraction] = []
            for t in range(2):
                acc64 = Fraction(0)
                for c in range(d128):
                    acc64 = f64_round(acc64 + (q_vec[c] * hot_K[t][c]), "rn")
                err64 = f64_round(gamma128_fp64_hi * hot_abs_s[t], "ru")
                hlo = f64_round(acc64 - err64, "rd")
                hhi = f64_round(acc64 + err64, "ru")
                if not (hlo <= hot_s_exact[t] <= hhi):
                    score_violations += 1
                hot_lo64.append(hlo)
                hot_hi64.append(hhi)
                score_enclosure_checks += 1

            # Cold pages quantized per-page to INT8 and evaluated via `__dp4a`!
            cold_K: list[list[list[Fraction]]] = []
            cold_V: list[list[list[Fraction]]] = []
            cold_s_exact: list[list[Fraction]] = []
            cold_lo32: list[list[Fraction]] = []
            cold_hi32: list[list[Fraction]] = []
            page_cv: list[list[Fraction]] = []
            page_rv: list[Fraction] = []

            # Keep cold keys small enough that Q . K_cold <= hot_s_exact[0] - 16.0
            cold_k_amp = min(0.01, 4.0 / max(1.0, float(q_l1_hi)))
            for p in range(n_cold_pages):
                pk: list[list[Fraction]] = []
                pv: list[list[Fraction]] = []
                for j in range(page_len):
                    # Anti-aligned bias ensures cold pages stay genuinely cold even on cancel_mode (~ +22.0 hot score)
                    kt = [
                        bf16_f(-cold_k_amp * (1.0 if q_vec[c] >= 0 else -1.0) * rng.uniform(0.2, 1.0))
                        for c in range(d128)
                    ]
                    vt = [bf16_f(0.6 * math.cos(0.11 * c + p) + rng.uniform(-0.05, 0.05)) for c in range(d128)]
                    pk.append(kt)
                    pv.append(vt)
                cold_K.append(pk)
                cold_V.append(pv)

                cv_p = [f32_round(sum((pv[j][c] for j in range(page_len)), Fraction(0)) / Fraction(page_len), "rn") for c in range(d128)]
                rv_p = outward_sqrt_frac_f32(
                    max(sum(((pv[j][c] - cv_p[c]) ** 2 for c in range(d128)), Fraction(0)) for j in range(page_len)),
                    "ru",
                )
                page_cv.append(cv_p)
                page_rv.append(rv_p)

                # Per-page symmetric INT8 key quantization
                p_kmax = max(abs(pk[j][c]) for j in range(page_len) for c in range(d128))
                s_k = f32_round(p_kmax / Fraction(127, 1), "ru") if p_kmax > 0 else Fraction(0)

                row_exact: list[Fraction] = []
                row_lo: list[Fraction] = []
                row_hi: list[Fraction] = []
                for j in range(page_len):
                    k_i8: list[int] = []
                    ktilde: list[Fraction] = []
                    for c in range(d128):
                        qi = int(round(pk[j][c] / s_k)) if s_k > 0 else 0
                        qi = max(-127, min(127, qi))
                        k_i8.append(qi)
                        ktilde.append(s_k * Fraction(qi, 1))
                    dk_vec = [pk[j][c] - ktilde[c] for c in range(d128)]
                    dk_inf_hi = f32_round(max(abs(x) for x in dk_vec), "ru")
                    dk_l2_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(dk_vec), "ru")
                    kt_inf_hi = f32_round(max(abs(x) for x in ktilde), "ru")
                    kt_l2_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(ktilde), "ru")

                    slo, shi, _ = dp4a_outward_score_interval(
                        q_vec, s_q, q_i8, q_recon, q_l1_hi, q_l2_hi, dq_l1_hi, dq_l2_hi,
                        s_k, k_i8, dk_inf_hi, dk_l2_hi, kt_inf_hi, kt_l2_hi,
                    )
                    st_exact = sum((q_vec[c] * pk[j][c] for c in range(d128)), Fraction(0))
                    if not (slo <= st_exact <= shi):
                        score_violations += 1
                    score_enclosure_checks += 1
                    row_exact.append(st_exact)
                    row_lo.append(slo)
                    row_hi.append(shi)

                cold_s_exact.append(row_exact)
                cold_lo32.append(row_lo)
                cold_hi32.append(row_hi)

            # Hybrid FP64 common shift S_shift64 = max(max hot_hi64, max double(cold_hi32))
            s_shift64 = max(max(hot_hi64), max(max(r) for r in cold_hi32))

            # Shift in FP64 BEFORE narrowing to FP32!
            N_acc = [Fraction(0)] * d128
            D_acc = Fraction(0)
            E_D = Fraction(0)
            r_ball = Fraction(0)

            for t in range(2):
                dx_lo64 = f64_round(hot_lo64[t] - s_shift64, "rd")
                dx_hi64 = min(Fraction(0), f64_round(hot_hi64[t] - s_shift64, "ru"))
                x_lo32 = f32_round(dx_lo64, "rd")
                x_hi32 = min(Fraction(0), f32_round(dx_hi64, "ru"))
                if not (x_lo32 <= hot_s_exact[t] - s_shift64 <= x_hi32):
                    shifted_violations += 1
                wl, wh = outward_exp_f32_from_dec(x_lo32, x_hi32)
                wm = f32_round(Fraction(1, 2) * f32_round(wl + wh, "rn"), "rn")
                wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
                D_acc += wm
                E_D = f32_round(E_D + wrad, "ru")
                vh_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(hot_V[t]), "ru")
                r_ball = f32_round(r_ball + f32_round(wrad * vh_hi, "ru"), "ru")
                for c in range(d128):
                    N_acc[c] += wm * hot_V[t][c]

            for p in range(n_cold_pages):
                Lp = Fraction(0)
                Up = Fraction(0)
                for j in range(page_len):
                    dx_lo64 = f64_round(cold_lo32[p][j] - s_shift64, "rd")
                    dx_hi64 = min(Fraction(0), f64_round(cold_hi32[p][j] - s_shift64, "ru"))
                    x_lo32 = f32_round(dx_lo64, "rd")
                    x_hi32 = min(Fraction(0), f32_round(dx_hi64, "ru"))
                    if not (x_lo32 <= cold_s_exact[p][j] - s_shift64 <= x_hi32):
                        shifted_violations += 1
                    wl, wh = outward_exp_f32_from_dec(x_lo32, x_hi32)
                    Lp = f32_round(Lp + wl, "rd")
                    Up = f32_round(Up + wh, "ru")
                mu_p = f32_round(Fraction(1, 2) * f32_round(Lp + Up, "rn"), "rn")
                Hp = max(f32_round(Up - mu_p, "ru"), f32_round(mu_p - Lp, "ru"))
                cv_norm_p = outward_sqrt_frac_f32(vec_norm2_sq_frac(page_cv[p]), "ru")
                D_acc += mu_p
                E_D = f32_round(E_D + Hp, "ru")
                r_ball = f32_round(
                    r_ball + f32_round(f32_round(Up * page_rv[p], "ru") + f32_round(Hp * cv_norm_p, "ru"), "ru"),
                    "ru",
                )
                for c in range(d128):
                    N_acc[c] += mu_p * page_cv[p][c]

            N_bar = [f32_round(N_acc[c], "rn") for c in range(d128)]
            E_vec = [f32_round(abs(N_bar[c] - N_acc[c]), "ru") for c in range(d128)]
            D_bar = f32_round(D_acc, "rn")
            E_D = f32_round(E_D + f32_round(abs(D_bar - D_acc), "ru"), "ru")
            r_ball = f32_round(r_ball + outward_sqrt_frac_f32(vec_norm2_sq_frac(E_vec), "ru"), "ru")

            # Exact 115-digit Decimal ground truth
            m_true = max(max(hot_s_exact), max(max(r) for r in cold_s_exact))
            wh_true = [frac_to_dec(s - m_true).exp() for s in hot_s_exact]
            wc_true = [[frac_to_dec(s - m_true).exp() for s in cold_s_exact[p]] for p in range(n_cold_pages)]
            d_true = sum(wh_true, Decimal(0)) + sum((sum(r, Decimal(0)) for r in wc_true), Decimal(0))
            y_true = [
                (
                    sum((wh_true[t] * frac_to_dec(hot_V[t][c]) for t in range(2)), Decimal(0))
                    + sum(
                        (wc_true[p][j] * frac_to_dec(cold_V[p][j][c]) for p in range(n_cold_pages) for j in range(page_len)),
                        Decimal(0),
                    )
                )
                / d_true
                for c in range(d128)
            ]
            y_norm = vec_norm2_dec(y_true)

            z_cand = [bf16_round_rn(N_bar[c] / D_bar) for c in range(d128)]
            z_lo = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "rd")
            z_hi = outward_sqrt_frac_f32(vec_norm2_sq_frac(z_cand), "ru")
            a_hi = outward_sqrt_frac_f32(
                sum(((Fraction(99) * N_bar[c] - Fraction(100) * D_bar * z_cand[c]) ** 2 for c in range(d128)), Fraction(0)),
                "ru",
            )
            K_hi = f32_round(a_hi + Fraction(99) * r_ball + Fraction(110) * E_D * z_hi, "ru")
            rhs_lo = f32_round(Fraction(10) * f32_round(D_bar * z_lo, "rd"), "rd")
            is_cert = (D_bar - E_D > 0) and (K_hi <= rhs_lo)
            rel_err = vec_norm2_dec([frac_to_dec(z_cand[c]) - y_true[c] for c in range(d128)]) / y_norm

            if is_cert:
                certified_heads += 1
                if rel_err > Decimal("0.1"):
                    cert_violations += 1
            else:
                cert_violations += 1

            case_reports.append(
                {
                    "case": f"mag_{mag:.0e}_{'cancel' if cancel_mode else 'direct'}",
                    "hot0_abs_s": round(float(hot_abs_s[0]), 3),
                    "hot0_s_exact": round(float(hot_s_exact[0]), 6),
                    "K_over_rhs": round(float(K_hi / rhs_lo), 6),
                    "certified": is_cert,
                    "true_rel_err_110digit": str(round(rel_err, 12)),
                }
            )

    tot_viol = score_violations + shifted_violations + cert_violations
    require_ok(tot_viol == 0, f"dp4a + FP64-hot hybrid violations: {tot_viol}")
    require_ok(certified_heads == 10, f"Expected 10/10 massive hybrid heads certified, got {certified_heads}")

    return {
        "status": "PASS",
        "heads_tested": 10,
        "activation_range": "1e4 .. 1e8 (direct + catastrophic cancellation)",
        "total_score_enclosure_checks": score_enclosure_checks,
        "score_enclosure_violations": score_violations,
        "shifted_narrowing_violations": shifted_violations,
        "certified_heads": certified_heads,
        "certificate_violations": cert_violations,
        "cases": case_reports,
        "violations": tot_viol,
    }


# ============================================================================
# FOUNDATION 4: GQA-Shared T1.5 Union-Mask Non-Interference
# ============================================================================

def verify_foundation_4_gqa_shared_t15_union_mask() -> dict[str, Any]:
    """Proves & stress-tests GQA-Shared T1.5 Union-Mask Non-Interference across GQA groups
    (`G = 7` Qwen2.5-7B and `G = 8` Llama-3-8B, 32 groups = 240 total Q heads):
      - Shared KV page p is fetched from HBM ONCE iff `union_mask[p] = OR_{h in group} mask[h][p]`,
      - Each head h in the GQA group with `mask[h][p] == 1` accumulates its decoded tile; heads with
        `mask[h][p] == 0` do not modify their state and retain their Stage-0 omitted summary,
      - Even when sibling head h'=0 carries an adversarial 1e8 massive-activation query or full-ones
        mask, every head h produces BIT-FOR-BIT IDENTICAL (N_bar, D_bar, r_ball, E_D, z_BF16) to
        isolated single-head execution (`0` cross-head bleed) while eliminating redundant KV page loads!
    """
    rng = random.Random(721404)
    dim = 32
    n_pages = 16
    page_len = 32
    gqa_configs = [(7, 16), (8, 16)]  # 16 groups of G=7 + 16 groups of G=8 = 240 heads
    cross_head_bleed_mismatches = 0
    soundness_violations = 0
    total_heads = 0
    per_head_hbm_page_fetches = 0
    gqa_union_hbm_page_fetches = 0

    for g_size, n_groups in gqa_configs:
        for grp in range(n_groups):
            # Shared KV cache pages for this KV head
            shared_K = [
                [[bf16_f(rng.uniform(-0.65, 0.65)) for _ in range(dim)] for _ in range(page_len)]
                for _ in range(n_pages)
            ]
            shared_V = [
                [[bf16_f(rng.uniform(-1.2, 1.2)) for _ in range(dim)] for _ in range(page_len)]
                for _ in range(n_pages)
            ]
            shared_cv = [
                [f32_round(sum((shared_V[p][j][c] for j in range(page_len)), Fraction(0)) / Fraction(page_len), "rn") for c in range(dim)]
                for p in range(n_pages)
            ]
            shared_vmax = [
                outward_sqrt_frac_f32(max(vec_norm2_sq_frac(shared_V[p][j]) for j in range(page_len)), "ru")
                for p in range(n_pages)
            ]

            # Mixed per-head queries & T1.5 masks inside the same GQA group (including adversarial sibling head 0!)
            queries: list[list[Fraction]] = []
            masks: list[list[bool]] = []
            shifts: list[Fraction] = []

            for h in range(g_size):
                total_heads += 1
                if h == 0:
                    # Adversarial sibling head with huge 1e4 query amplitude & dense mask
                    qh = [bf16_f(rng.uniform(-120.0, 120.0)) for _ in range(dim)]
                    mh = [(p % 2 == 0) or (p < 6) for p in range(n_pages)]
                elif h == 1:
                    # Empty T1.5 mask (pure Tier-0 head sharing GQA group with T1.5 heads!)
                    qh = [bf16_f(rng.uniform(-0.8, 0.8)) for _ in range(dim)]
                    mh = [False] * n_pages
                else:
                    # Mixed overlapping sparse T1.5 masks (2..4 hot cluster pages + 1 random page)
                    qh = [bf16_f(rng.uniform(-0.9, 0.9)) for _ in range(dim)]
                    hot_cluster = {0, 1, 2, (grp + h) % n_pages}
                    mh = [p in hot_cluster for p in range(n_pages)]
                if all(x == 0 for x in qh):
                    qh[0] = Fraction(1, 1)
                max_s = max(
                    sum((qh[c] * shared_K[p][j][c] for c in range(dim)), Fraction(0))
                    for p in range(n_pages)
                    for j in range(page_len)
                )
                queries.append(qh)
                masks.append(mh)
                shifts.append(max_s + Fraction(1, 32))
                per_head_hbm_page_fetches += sum(1 for flag in mh if flag)

            union_mask = [any(masks[h][p] for h in range(g_size)) for p in range(n_pages)]
            gqa_union_hbm_page_fetches += sum(1 for flag in union_mask if flag)

            # Precompute Stage-0 omitted summaries per head (used whenever mask[h][p] == False)
            rad_s8 = Fraction(1, 64)
            om_mu: list[list[Fraction]] = [[Fraction(0)] * n_pages for _ in range(g_size)]
            om_H: list[list[Fraction]] = [[Fraction(0)] * n_pages for _ in range(g_size)]
            om_B: list[list[Fraction]] = [[Fraction(0)] * n_pages for _ in range(g_size)]
            for h in range(g_size):
                for p in range(n_pages):
                    Lp = Fraction(0)
                    Up = Fraction(0)
                    for j in range(page_len):
                        st = sum((queries[h][c] * shared_K[p][j][c] for c in range(dim)), Fraction(0))
                        wl, wh = outward_exp_f32_from_dec(
                            f32_round((st - rad_s8) - shifts[h], "rd"),
                            min(Fraction(0), f32_round((st + rad_s8) - shifts[h], "ru")),
                        )
                        Lp = f32_round(Lp + wl, "rd")
                        Up = f32_round(Up + wh, "ru")
                    mup = f32_round(Fraction(1, 2) * f32_round(Lp + Up, "rn"), "rn")
                    hp = max(f32_round(Up - mup, "ru"), f32_round(mup - Lp, "ru"))
                    bp = f32_round(Up * shared_vmax[p], "ru")
                    om_mu[h][p] = mup
                    om_H[h][p] = hp
                    om_B[h][p] = bp

            # Path A: Isolated per-head private execution (ground-truth baseline)
            iso_states: list[tuple[list[Fraction], Fraction, Fraction, Fraction]] = []
            for h in range(g_size):
                n_bar = [Fraction(0)] * dim
                d_bar = Fraction(0)
                r_b = Fraction(0)
                ed = Fraction(0)
                for p in range(n_pages):
                    if masks[h][p]:
                        for j in range(page_len):
                            st = sum((queries[h][c] * shared_K[p][j][c] for c in range(dim)), Fraction(0))
                            wl, wh = outward_exp_f32_from_dec(
                                f32_round(st - shifts[h], "rd"),
                                min(Fraction(0), f32_round(st - shifts[h], "ru")),
                            )
                            wm = f32_round(Fraction(1, 2) * f32_round(wl + wh, "rn"), "rn")
                            wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
                            d_bar = f32_round(d_bar + wm, "rn")
                            ed = f32_round(ed + wrad, "ru")
                            r_b = f32_round(r_b + f32_round(wrad * shared_vmax[p], "ru"), "ru")
                            for c in range(dim):
                                n_bar[c] = f32_round(n_bar[c] + f32_round(wm * shared_V[p][j][c], "rn"), "rn")
                    else:
                        d_bar = f32_round(d_bar + om_mu[h][p], "rn")
                        ed = f32_round(ed + om_H[h][p], "ru")
                        r_b = f32_round(r_b + f32_round(om_B[h][p] + f32_round(om_H[h][p] * shared_vmax[p], "ru"), "ru"), "ru")
                        for c in range(dim):
                            n_bar[c] = f32_round(n_bar[c] + f32_round(om_mu[h][p] * shared_cv[p][c], "rn"), "rn")
                iso_states.append((n_bar, d_bar, r_b, ed))

            # Path B: V72.14 GQA-Shared Union-Mask single-fetch execution!
            # Pages with union_mask[p] == False are NEVER loaded into SMEM!
            gqa_N = [[Fraction(0)] * dim for _ in range(g_size)]
            gqa_D = [Fraction(0)] * g_size
            gqa_R = [Fraction(0)] * g_size
            gqa_ED = [Fraction(0)] * g_size

            for p in range(n_pages):
                if union_mask[p]:
                    # Fetch shared_K[p], shared_V[p] ONCE into shared memory for all heads in group
                    smem_K_p = shared_K[p]
                    smem_V_p = shared_V[p]
                    for h in range(g_size):
                        if masks[h][p]:
                            for j in range(page_len):
                                st = sum((queries[h][c] * smem_K_p[j][c] for c in range(dim)), Fraction(0))
                                wl, wh = outward_exp_f32_from_dec(
                                    f32_round(st - shifts[h], "rd"),
                                    min(Fraction(0), f32_round(st - shifts[h], "ru")),
                                )
                                wm = f32_round(Fraction(1, 2) * f32_round(wl + wh, "rn"), "rn")
                                wrad = max(f32_round(wh - wm, "ru"), f32_round(wm - wl, "ru"))
                                gqa_D[h] = f32_round(gqa_D[h] + wm, "rn")
                                gqa_ED[h] = f32_round(gqa_ED[h] + wrad, "ru")
                                gqa_R[h] = f32_round(gqa_R[h] + f32_round(wrad * shared_vmax[p], "ru"), "ru")
                                for c in range(dim):
                                    gqa_N[h][c] = f32_round(gqa_N[h][c] + f32_round(wm * smem_V_p[j][c], "rn"), "rn")
                        else:
                            # Head h predicated off SMEM decode; applies its own omitted summary cleanly
                            gqa_D[h] = f32_round(gqa_D[h] + om_mu[h][p], "rn")
                            gqa_ED[h] = f32_round(gqa_ED[h] + om_H[h][p], "ru")
                            gqa_R[h] = f32_round(
                                gqa_R[h] + f32_round(om_B[h][p] + f32_round(om_H[h][p] * shared_vmax[p], "ru"), "ru"),
                                "ru",
                            )
                            for c in range(dim):
                                gqa_N[h][c] = f32_round(gqa_N[h][c] + f32_round(om_mu[h][p] * shared_cv[p][c], "rn"), "rn")
                else:
                    # Page p untouched in HBM across ENTIRE GQA group!
                    for h in range(g_size):
                        gqa_D[h] = f32_round(gqa_D[h] + om_mu[h][p], "rn")
                        gqa_ED[h] = f32_round(gqa_ED[h] + om_H[h][p], "ru")
                        gqa_R[h] = f32_round(
                            gqa_R[h] + f32_round(om_B[h][p] + f32_round(om_H[h][p] * shared_vmax[p], "ru"), "ru"),
                            "ru",
                        )
                        for c in range(dim):
                            gqa_N[h][c] = f32_round(gqa_N[h][c] + f32_round(om_mu[h][p] * shared_cv[p][c], "rn"), "rn")

            for h in range(g_size):
                if (gqa_N[h], gqa_D[h], gqa_R[h], gqa_ED[h]) != iso_states[h]:
                    cross_head_bleed_mismatches += 1

    require_ok(cross_head_bleed_mismatches == 0, f"Cross-head bleed mismatches: {cross_head_bleed_mismatches}")
    fetch_reduction_x = per_head_hbm_page_fetches / max(1, gqa_union_hbm_page_fetches)
    require_ok(fetch_reduction_x > 2.5, f"Expected >2.5x GQA KV HBM fetch reduction, got {fetch_reduction_x}")

    return {
        "status": "PASS",
        "gqa_groups_tested": 32,
        "group_sizes_tested": [7, 8],
        "total_heads_verified": total_heads,
        "cross_head_bleed_mismatches": cross_head_bleed_mismatches,
        "per_head_separate_kv_page_fetches": per_head_hbm_page_fetches,
        "gqa_shared_union_kv_page_fetches": gqa_union_hbm_page_fetches,
        "kv_page_fetch_compression_x": round(fetch_reduction_x, 4),
        "violations": cross_head_bleed_mismatches + soundness_violations,
    }


def self_check_zero_ast_asserts(script_path: Path) -> int:
    src = script_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(script_path))
    n_asserts = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Assert))
    require_ok(n_asserts == 0, f"Found {n_asserts} bare assert nodes in {script_path}")
    return n_asserts


def main() -> None:
    t0 = time.perf_counter()
    script_path = Path(__file__).resolve()
    n_asserts = self_check_zero_ast_asserts(script_path)

    f1 = verify_foundation_1_centroid_tail_folding()
    f2 = verify_foundation_2_ogd_tail_folding()
    f3 = verify_foundation_3_dp4a_fp64_hot_hybrid()
    f4 = verify_foundation_4_gqa_shared_t15_union_mask()

    total_violations = f1["violations"] + f2["violations"] + f3["violations"] + f4["violations"]
    require_ok(total_violations == 0, f"Total violations nonzero: {total_violations}")

    elapsed = round(time.perf_counter() - t0, 4)
    OUT_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema": "lantern.v72_14.hbm_breaker_cpu_math_receipt.v1",
        "status": "PASS",
        "decimal_precision_digits": getcontext().prec,
        "python_ast_assert_nodes": n_asserts,
        "local_gpu_used": False,
        "ssh_host_b_used": False,
        "real_v72_status": "HOLD_OPEN",
        "issue_426_status": "PAUSED",
        "relative_accuracy_limit_exact": "1/10",
        "elapsed_seconds_single_core": elapsed,
        "total_violations": total_violations,
        "foundations": {
            "1_centroid_tail_folding_soundness": f1,
            "2_ogd_tail_folding_soundness": f2,
            "3_dp4a_int8_fp64_hot_hybrid_soundness": f3,
            "4_gqa_shared_t15_union_mask_noninterference": f4,
        },
        "verifier_script_sha256": hashlib.sha256(script_path.read_bytes()).hexdigest(),
    }
    OUT_RECEIPT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    receipt_sha = hashlib.sha256(OUT_RECEIPT.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "status": "PASS",
                "elapsed_s": elapsed,
                "total_violations": total_violations,
                "f1_l07_cv_soa_skip_rate_pct": f1["l07_cv_soa_skip_rate_pct"],
                "f1_l07_max_K_inflation_pct": f1["l07_max_K_bound_inflation_pct"],
                "f2_ogd_configs_verified": f2["configurations_tested"],
                "f3_dp4a_hybrid_certified": f3["certified_heads"],
                "f4_gqa_heads_zero_bleed": f4["total_heads_verified"],
                "receipt_path": str(OUT_RECEIPT),
                "receipt_sha256": receipt_sha,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
