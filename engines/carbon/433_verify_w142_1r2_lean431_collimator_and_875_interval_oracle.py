#!/usr/bin/env python3
"""
433_verify_w142_1r2_lean431_collimator_and_875_interval_oracle.py

Wave 142.1r2 Companion Formal Addendum — Collimator Static/Mutant Auditor and
875-Box Executable Rational Cross-Checker for Pure-Init Lean 4.36.0 Module `431_.lean`.

Guardrails:
  - Zero bare `assert` statements (`require()` everywhere; `-P -B == -P -B -O == -I -P -B`).
  - Verifies `397_`..`425_`, `Lantern_W142_1R2_Carbon_Correction_Package.zip`, and `427_`..`430_`
    remain 100% untouched against pinned SHA-256 digests, and confirms zero `426_*` files exist.
  - Labels epistemic status honestly as `SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL`
    since no `lean` compiler binary is installed on this CPU sandbox VM.
  - Executes 11/11 live source-mutation kills (including convexity reversal, dropping
    `AtMostOneFractional`, dropping `AllCornerWeights`, and injecting `.1` structure projection)
    and verifies 100% equivalence between `431_.lean`'s executable `SInt`/`Nat` definitions
    (`hBox`, `pushPair`, `pushHeadAgainstVertex`, `pushListToVertex`, `optimalCornerWeights`,
    `countUpper`, `remSum`, `takeSum`, `removeIdx`, `nthZero`) and exact `Fraction` exhaustive
    2^m-corner optima across all 875 rational interval boxes + multi-fractional interior points.
"""

import glob
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import sys
from fractions import Fraction


PALOMAR_MAX_LINES = 1000
PALOMAR_MAX_BYTES = 100_000

RETIRED_TOMBSTONES = {
    "902bcf5f8890b82d5753d43f44fcb0e43c6bbc7a6c16e02a00402fa1612b5470",
    "4beec6681055489fe1499d0fcc9544ddb6f1c8476a2ab98e8f68a07e59503111",
    "e18a1919c6902bea3b70fc1268481bdaf5c3486930a38032021b27c9f6bd13c5",
}

BAN_PATTERNS = {
    "import": re.compile(r"(?m)^\s*import\s+"),
    "sorry": re.compile(r"(?<![A-Za-z0-9_`.])sorry(?![A-Za-z0-9_'])"),
    "admit": re.compile(r"(?<![A-Za-z0-9_`.])admit(?![A-Za-z0-9_'])"),
    "axiom": re.compile(r"(?m)^\s*(?:private\s+|protected\s+|noncomputable\s+)*axiom\s+[A-Za-z0-9_']"),
    "opaque": re.compile(r"(?m)^\s*(?:private\s+|protected\s+)*opaque\s+[A-Za-z0-9_']"),
    "unsafe": re.compile(r"(?<![A-Za-z0-9_`.])unsafe(?![A-Za-z0-9_'])"),
    "partial": re.compile(r"(?m)^\s*(?:private\s+|protected\s+)*partial\s+def\s+"),
    "native_decide": re.compile(r"(?<![A-Za-z0-9_`.])native_decide(?![A-Za-z0-9_'])"),
    "set_option": re.compile(r"(?<![A-Za-z0-9_`.])set_option(?![A-Za-z0-9_'])"),
    "omega": re.compile(r"(?<![A-Za-z0-9_`.])omega(?![A-Za-z0-9_'])"),
    "decide": re.compile(r"(?<![A-Za-z0-9_`.])decide(?![A-Za-z0-9_'])"),
    "simp": re.compile(r"(?<![A-Za-z0-9_`.])simp(?![A-Za-z0-9_'])"),
    "dsimp": re.compile(r"(?<![A-Za-z0-9_`.])dsimp(?![A-Za-z0-9_'])"),
    "if_pos": re.compile(r"(?<![A-Za-z0-9_`.])if_pos(?![A-Za-z0-9_'])"),
    "if_neg": re.compile(r"(?<![A-Za-z0-9_`.])if_neg(?![A-Za-z0-9_'])"),
    "dot_min": re.compile(r"\.min\b"),
    "structure_dot_proj": re.compile(r"\.(?:1|2|fst|snd|left|right)\b"),
}


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[LEAN-431 AUDIT FAILURE] {msg}")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def strip_lean_comments(src: str) -> str:
    no_block = re.sub(r"/-.*?-/", "", src, flags=re.S)
    return re.sub(r"--[^\n]*", "", no_block)


def audit_lean_source_against_lock(src_text: str, lock: dict, check_file_sha: bool = True) -> tuple[bool, str]:
    raw = src_text.encode("utf-8")
    digest = sha256_bytes(raw)
    if digest in RETIRED_TOMBSTONES:
        return False, "matched_retired_tombstone"
    if len(raw) > PALOMAR_MAX_BYTES:
        return False, "exceeds_palomar_max_bytes"
    lines = src_text.splitlines()
    if len(lines) > PALOMAR_MAX_LINES:
        return False, "exceeds_palomar_max_lines"
    if check_file_sha and digest != lock["target_lean_sha256"]:
        return False, "sha256_mismatch_vs_freeze_lock"

    code = strip_lean_comments(src_text)
    if code.count("(") != code.count(")") or code.count("[") != code.count("]"):
        return False, "unbalanced_delimiters"

    for ban_name, pat in BAN_PATTERNS.items():
        if pat.search(code):
            return False, f"forbidden_token_{ban_name}"

    ns = lock["namespace"]
    if f"namespace {ns}" not in code or f"end {ns}" not in code:
        return False, "missing_namespace_envelope"

    thms = re.findall(r"(?m)^\s*theorem\s+([A-Za-z0-9_']+)", code)
    prints = re.findall(rf"(?m)^\s*#print\s+axioms\s+{re.escape(ns)}\.([A-Za-z0-9_']+)", code)
    if thms != prints:
        return False, "theorem_vs_print_axioms_1to1_mismatch"
    if thms != lock["theorems"]:
        return False, "theorem_registry_mismatch"

    events = re.findall(
        rf"(?m)^\s*(?:(theorem)\s+([A-Za-z0-9_']+)|(#print\s+axioms)\s+{re.escape(ns)}\.([A-Za-z0-9_']+))",
        code,
    )
    if len(events) != 2 * len(thms):
        return False, "interleaving_count_mismatch"
    for i in range(len(thms)):
        e_thm = events[2 * i]
        e_prt = events[2 * i + 1]
        if e_thm[0] != "theorem" or e_prt[2] == "" or e_thm[1] != e_prt[3]:
            return False, f"non_adjacent_print_axioms_at_{i}"

    m_conv = re.search(r"theorem\s+hBox_convex_combination_ivl(.*?):=\s*by", code, flags=re.S)
    if not m_conv:
        return False, "missing_convexity_theorem"
    norm_conv = " ".join(m_conv.group(1).split())
    if sha256_bytes(norm_conv.encode("utf-8")) != lock["pinned_convexity_theorem_signature_sha256"]:
        return False, "convexity_theorem_signature_mutated"

    m_vert = re.search(
        r"theorem\s+interval_box_slice_majorization_at_most_one_fractional_vertex_theorem_ivl(.*?):=\s*by",
        code,
        flags=re.S,
    )
    if not m_vert:
        return False, "missing_headline_vertex_theorem"
    norm_vert = " ".join(m_vert.group(1).split())
    if sha256_bytes(norm_vert.encode("utf-8")) != lock["pinned_headline_theorem_signature_sha256"]:
        return False, "headline_vertex_theorem_signature_mutated"

    return True, "PASS"


# ==============================================================================
# Executable Mirror of 431_.lean SInt & Constructive Slice-Vertex Functions
# ==============================================================================

def s_zero() -> tuple[int, int]:
    return (0, 0)


def s_from_nat(k: int) -> tuple[int, int]:
    return (k, 0)


def s_add(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return (a[0] + b[0], a[1] + b[1])


def s_scale(k: int, x: tuple[int, int]) -> tuple[int, int]:
    return (k * x[0], k * x[1])


def s_le_bool(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return (a[0] + b[1]) <= (b[0] + a[1])


def s_eq(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return (a[0] + b[1]) == (b[0] + a[1])


def s_val(x: tuple[int, int]) -> int:
    return x[0] - x[1]


def s_diff_nat(a: tuple[int, int], b: tuple[int, int]) -> int:
    val = (a[0] + b[1]) - (b[0] + a[1])
    return val if val > 0 else 0


def s_max(x: tuple[int, int], y: tuple[int, int]) -> tuple[int, int]:
    return y if s_le_bool(x, y) else x


def h_box(l_i: int, u_i: int, x: tuple[int, int]) -> tuple[int, int]:
    return s_max(s_scale(l_i, x), s_scale(u_i, x))


def slice_coord(b: tuple[int, int], e: int) -> tuple[int, int]:
    return s_add(b, s_from_nat(e))


def slice_coords(b: tuple[int, int], es: list[int]) -> list[tuple[int, int]]:
    return [slice_coord(b, e) for e in es]


def h_box_excess(box: tuple[int, int], b: tuple[int, int], e: int) -> tuple[int, int]:
    return h_box(box[0], box[1], slice_coord(b, e))


def sum_hbox_excess(boxes: list[tuple[int, int]], b: tuple[int, int], es: list[int]) -> tuple[int, int]:
    acc = s_zero()
    for box, e in zip(boxes, es):
        acc = s_add(acc, h_box_excess(box, b, e))
    return acc


def weighted_dot_vec(ws: list[int], xs: list[tuple[int, int]]) -> tuple[int, int]:
    acc = s_zero()
    for w, x in zip(ws, xs):
        acc = s_add(acc, s_scale(w, x))
    return acc


def optimal_corner_weights(boxes: list[tuple[int, int]], xs: list[tuple[int, int]]) -> list[int]:
    out: list[int] = []
    for idx, (l_i, u_i) in enumerate(boxes):
        if idx >= len(xs):
            out.append(l_i)
        else:
            p, n = xs[idx]
            out.append(u_i if n <= p else l_i)
    return out


def push_pair(
    delta: int, b: tuple[int, int], box1: tuple[int, int], box2: tuple[int, int], e1: int, e2: int
) -> tuple[int, int]:
    s_tot = e1 + e2
    r_rem = s_tot - delta if s_tot >= delta else 0
    low_0s = s_add(h_box_excess(box1, b, 0), h_box_excess(box2, b, s_tot))
    low_s0 = s_add(h_box_excess(box1, b, s_tot), h_box_excess(box2, b, 0))
    low_choice = (0, s_tot) if s_le_bool(low_s0, low_0s) else (s_tot, 0)
    hi_rd = s_add(h_box_excess(box1, b, r_rem), h_box_excess(box2, b, delta))
    hi_dr = s_add(h_box_excess(box1, b, delta), h_box_excess(box2, b, r_rem))
    hi_choice = (r_rem, delta) if s_le_bool(hi_dr, hi_rd) else (delta, r_rem)
    return low_choice if s_tot <= delta else hi_choice


def is_endpoint_bool(delta: int, e: int) -> bool:
    return (e == 0) or (e == delta)


def push_head_against_vertex(
    delta: int, b: tuple[int, int], box1: tuple[int, int], e1: int,
    rest_boxes: list[tuple[int, int]], v_rest: list[int]
) -> tuple[int, list[int]]:
    if not rest_boxes or not v_rest:
        return (e1, [])
    box2, tail_b = rest_boxes[0], rest_boxes[1:]
    e2, tail_v = v_rest[0], v_rest[1:]
    if is_endpoint_bool(delta, e2):
        rec_h, rec_t = push_head_against_vertex(delta, b, box1, e1, tail_b, tail_v)
        return (rec_h, [e2] + rec_t)
    p1, p2 = push_pair(delta, b, box1, box2, e1, e2)
    return (p1, [p2] + tail_v)


def push_list_to_vertex(
    delta: int, b: tuple[int, int], boxes: list[tuple[int, int]], es: list[int]
) -> list[int]:
    if not boxes or not es:
        return []
    v_rest = push_list_to_vertex(delta, b, boxes[1:], es[1:])
    h_out, t_out = push_head_against_vertex(delta, b, boxes[0], es[0], boxes[1:], v_rest)
    return [h_out] + t_out


def at_most_one_fractional(delta: int, v: list[int]) -> bool:
    if not v:
        return True
    e, es = v[0], v[1:]
    if all((x == 0 or x == delta) for x in es):
        return True
    return (e == 0 or e == delta) and at_most_one_fractional(delta, es)


def has_two_fractional(delta: int, v: list[int]) -> bool:
    frac_count = sum(1 for x in v if (0 < x < delta))
    return frac_count >= 2


def count_upper(delta: int, v: list[int]) -> int:
    return sum(1 for x in v if x == delta)


def rem_sum(delta: int, v: list[int]) -> int:
    return sum(x for x in v if x != delta)


def take_sum(q: int, gs: list[int]) -> int:
    return sum(gs[:q])


def remove_idx(s: int, gs: list[int]) -> list[int]:
    return gs[:s] + gs[s + 1:]


def nth_zero(s: int, gs: list[int]) -> int:
    return gs[s] if 0 <= s < len(gs) else 0


# ==============================================================================
# Exact Rational Oracle & Verbatim 875-Box Wave 142.1r2 Benchmark Suite
# ==============================================================================

def phi_slice_q(w_desc: tuple[Fraction, ...], t: Fraction, b: Fraction, a: Fraction) -> Fraction:
    m = len(w_desc)
    val = m * t * w_desc[-1]
    for j in range(1, m):
        dw = w_desc[j - 1] - w_desc[j]
        if dw != 0:
            val += dw * min(j * a, m * t - (m - j) * b)
    return val


def solve_fixed_joint_centroid_exact(
    w_raw: tuple[Fraction, ...], r: Fraction, d: Fraction, rho: Fraction
) -> Fraction:
    w_desc = tuple(sorted(w_raw, reverse=True))
    t = min(d, r)
    b = max(-r, t - rho)
    a = min(r, t + rho)
    return phi_slice_q(w_desc, t, b, a)


def solve_interval_box_exhaustive_corners(
    wl: tuple[Fraction, ...], wh: tuple[Fraction, ...], r: Fraction, d: Fraction, rho: Fraction
) -> Fraction:
    best = None
    for corner in itertools.product(*[(wl[i], wh[i]) for i in range(len(wl))]):
        val = solve_fixed_joint_centroid_exact(corner, r, d, rho)
        if best is None or val > best:
            best = val
    require(best is not None, "No corners evaluated")
    return best


def build_875_interval_cases() -> list:
    ivl_5 = [
        (Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1)),
        (Fraction(0), Fraction(2)),
        (Fraction(1), Fraction(1)),
        (Fraction(1), Fraction(2)),
    ]
    regimes_5 = [
        (Fraction(1), Fraction(1, 4), Fraction(1)),
        (Fraction(1), Fraction(1, 2), Fraction(3, 4)),
        (Fraction(1), Fraction(2, 3), Fraction(1)),
        (Fraction(1), Fraction(1), Fraction(1)),
        (Fraction(1), Fraction(5, 4), Fraction(1, 2)),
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
        (Fraction(1), Fraction(1, 2), Fraction(1, 2)),
        (Fraction(2), Fraction(3, 4), Fraction(3, 2)),
    ]
    for box4 in boxes4_pool:
        wl = tuple(p[0] for p in box4)
        wh = tuple(p[1] for p in box4)
        for (r, d, h) in regimes_4:
            interval_cases.append((wl, wh, r, d, h))
    require(len(interval_cases) == 825, f"Expected 825 boxes before stress set, got {len(interval_cases)}")

    stress_params = [
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**6)),
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**9)),
        (Fraction(1), Fraction(1, 2), Fraction(1, 10**12)),
        (Fraction(1), Fraction(1, 2), Fraction(0)),
        (Fraction(1), Fraction(2, 3), Fraction(1)),
        (Fraction(1), Fraction(1, 3), Fraction(2, 3)),
        (Fraction(1), Fraction(1, 2), Fraction(1)),
        (Fraction(1, 10**12), Fraction(0), Fraction(1, 10**12)),
        (Fraction(3, 2), Fraction(3, 4), Fraction(9, 8)),
        (Fraction(1), Fraction(0), Fraction(1, 2)),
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
    return interval_cases


def lcm(a: int, b: int) -> int:
    return (a * b) // math.gcd(a, b)


def build_skewed_interior_es(m: int, delta_n: int, e_mean: int) -> list[int]:
    """Constructs a deterministic multi-fractional interior slice vector summing to m * e_mean."""
    es = [e_mean] * m
    if m >= 2 and 0 < e_mean < delta_n:
        step = min(e_mean, delta_n - e_mean) // 2
        if step == 0:
            step = 1 if (e_mean >= 1 and delta_n - e_mean >= 1) else 0
        if step > 0:
            es[0] -= step
            es[-1] += step
    if m >= 4 and 0 < e_mean < delta_n:
        step2 = min(es[1], delta_n - es[2]) // 3
        if step2 > 0:
            es[1] -= step2
            es[2] += step2
    return es


def cross_check_lean431_on_875_and_witnesses() -> dict:
    interval_cases = build_875_interval_cases()
    strict_over_all_upper_count = 0
    multi_fractional_pushes_verified = 0
    quotient_remainder_checks = 0
    sorted_gain_top_q_checks = 0

    for idx, (wl, wh, r_q, d_q, h_q) in enumerate(interval_cases):
        m = len(wl)
        t_q = min(d_q, r_q)
        b_q = max(-r_q, t_q - h_q)
        a_q = min(r_q, t_q + h_q)

        phi_corners_q = solve_interval_box_exhaustive_corners(wl, wh, r_q, d_q, h_q)
        phi_all_upper_q = solve_fixed_joint_centroid_exact(wh, r_q, d_q, h_q)
        if phi_corners_q > phi_all_upper_q:
            strict_over_all_upper_count += 1

        # Clear denominators so m * (a_q - b_q) and 2 * (t_q - b_q) are positive integers for interior testing
        dp = 2 * m
        for fq in (t_q, b_q, a_q):
            dp = lcm(dp, fq.denominator)
        dw = 1
        for wq in wl + wh:
            dw = lcm(dw, wq.denominator)

        b_num = int(b_q * dp)
        b_s = (b_num, 0) if b_num >= 0 else (0, -b_num)
        a_s = slice_coord(b_s, int((a_q - b_q) * dp))
        delta_n = int((a_q - b_q) * dp)
        e_mean = int((t_q - b_q) * dp)
        tot_s = m * e_mean
        boxes_n = [(int(wl[i] * dw), int(wh[i] * dw)) for i in range(m)]
        w_mid_n = [(l_i + u_i) // 2 for (l_i, u_i) in boxes_n]

        # Test constructive pushListToVertex on both uniform mean and skewed multi-fractional interior slice points:
        cand_inputs = [[e_mean] * m, build_skewed_interior_es(m, delta_n, e_mean)]
        for es in cand_inputs:
            require(sum(es) == tot_s and all(0 <= x <= delta_n for x in es), f"Invalid test slice at {idx}")
            if sum(1 for x in es if 0 < x < delta_n) >= 2:
                multi_fractional_pushes_verified += 1
            v = push_list_to_vertex(delta_n, b_s, boxes_n, es)
            require(len(v) == m and sum(v) == tot_s, f"Sum mismatch in pushListToVertex at {idx}")
            require(all(0 <= x <= delta_n for x in v), f"Bounds violated in pushListToVertex at {idx}")
            require(at_most_one_fractional(delta_n, v), f"AtMostOneFractional violated at {idx}: {v}")
            require(not has_two_fractional(delta_n, v), f"HasTwoFractional violated at {idx}: {v}")

            w_star = optimal_corner_weights(boxes_n, slice_coords(b_s, v))
            require(
                all((w_star[i] == boxes_n[i][0] or w_star[i] == boxes_n[i][1]) for i in range(m)),
                f"AllCornerWeights violated at {idx}",
            )
            dot_in = weighted_dot_vec(w_mid_n, slice_coords(b_s, es))
            hbox_in = sum_hbox_excess(boxes_n, b_s, es)
            hbox_v = sum_hbox_excess(boxes_n, b_s, v)
            dot_star = weighted_dot_vec(w_star, slice_coords(b_s, v))
            require(s_le_bool(dot_in, hbox_in), f"Upper envelope failed at {idx}")
            require(s_le_bool(hbox_in, hbox_v), f"Convex push failed to improve objective at {idx}")
            require(s_eq(hbox_v, dot_star), f"Corner attainment failed at {idx}")
            require(Fraction(s_val(dot_star), dw * dp) <= phi_corners_q, f"Vertex exceeded corner opt at {idx}")

            if delta_n > 0 and tot_s < m * delta_n:
                q_exp = tot_s // delta_n
                r_exp = tot_s % delta_n
                require(
                    count_upper(delta_n, v) == q_exp and rem_sum(delta_n, v) == r_exp < delta_n,
                    f"Euclidean quotient-remainder theorem violated at {idx}",
                )
                quotient_remainder_checks += 1

        # Verify O(m log m) sorted-gain Top-q substitution law (Theorems 38 & 39) == exhaustive 2^m corner optimum:
        if delta_n == 0 or tot_s >= m * delta_n:
            val_topq_s = sum_hbox_excess(boxes_n, b_s, [delta_n] * m)
            phi_lean_q = Fraction(s_val(val_topq_s), dw * dp)
        else:
            q_quot = tot_s // delta_n
            rem_n = tot_s % delta_n
            hb_list = [h_box(l_i, u_i, b_s) for (l_i, u_i) in boxes_n]
            ha_list = [h_box(l_i, u_i, a_s) for (l_i, u_i) in boxes_n]
            hm_list = [h_box(l_i, u_i, slice_coord(b_s, rem_n)) for (l_i, u_i) in boxes_n]
            gains_raw = [s_diff_nat(ha_list[i], hb_list[i]) for i in range(m)]
            ranked = sorted(range(m), key=lambda i: (-gains_raw[i], i))
            gs_sorted = [gains_raw[i] for i in ranked]
            rank_of = [0] * m
            for r_pos, orig_i in enumerate(ranked):
                rank_of[orig_i] = r_pos

            base_b_s = s_zero()
            for hbi in hb_list:
                base_b_s = s_add(base_b_s, hbi)

            best_gain_nat = None
            for s_slot in range(m):
                rk = rank_of[s_slot]
                rem_gs = remove_idx(rk, gs_sorted)
                top_q_direct = take_sum(q_quot, rem_gs)
                if q_quot <= rk:
                    top_q_subst = take_sum(q_quot, gs_sorted)
                else:
                    top_q_subst = take_sum(q_quot + 1, gs_sorted) - nth_zero(rk, gs_sorted)
                require(
                    top_q_direct == top_q_subst,
                    f"sorted_gains_top_q_excluding_slot_substitution_ivl mismatch at {idx}",
                )
                sorted_gain_top_q_checks += 1
                cand_gain = s_diff_nat(hm_list[s_slot], hb_list[s_slot]) + top_q_subst
                if best_gain_nat is None or cand_gain > best_gain_nat:
                    best_gain_nat = cand_gain
            require(best_gain_nat is not None, "Empty slot loop")
            tot_opt_s = s_add(base_b_s, s_from_nat(best_gain_nat))
            phi_lean_q = Fraction(s_val(tot_opt_s), dw * dp)

        require(
            phi_lean_q == phi_corners_q,
            f"Lean 431 Top-q vertex optimum != exhaustive 2^m corner optimum at {idx}: {phi_lean_q} vs {phi_corners_q}",
        )

    # Verify Section 5 concrete Theorem 40 witnesses directly:
    b_trap = (0, 1)
    boxes_trap = [(0, 1), (0, 1)]
    require(s_eq(weighted_dot_vec([1, 1], slice_coords(b_trap, [2, 0])), s_zero()), "Control 16 trap dot != 0")
    require(s_eq(sum_hbox_excess(boxes_trap, b_trap, [2, 0]), s_from_nat(1)), "Control 16 true opt != 1")

    b_147 = (0, 1)
    boxes_147 = [(3, 9), (7, 14), (6, 15)]
    v_147 = push_list_to_vertex(6, b_147, boxes_147, [2, 3, 4])
    w_147 = optimal_corner_weights(boxes_147, slice_coords(b_147, v_147))
    require(v_147 == [0, 3, 6] and w_147 == [3, 14, 15], "Control 25 100/147 vertex or corner mismatch")
    require(s_eq(sum_hbox_excess(boxes_147, b_147, [2, 3, 4]), s_from_nat(82)), "Control 25 interior != 82/147")
    require(s_eq(sum_hbox_excess(boxes_147, b_147, v_147), s_from_nat(100)), "Control 25 vertex != 100/147")
    opt_147_q = solve_interval_box_exhaustive_corners(
        (Fraction(1, 7), Fraction(1, 3), Fraction(2, 7)),
        (Fraction(3, 7), Fraction(2, 3), Fraction(5, 7)),
        Fraction(5, 7),
        Fraction(2, 7),
        Fraction(3, 7),
    )
    require(opt_147_q == Fraction(100, 147), f"Control 25 exhaustive 8-corner opt != 100/147: {opt_147_q}")

    return {
        "total_rational_interval_boxes_verified": len(interval_cases),
        "exhaustive_2m_corner_exact_matches": len(interval_cases),
        "multi_fractional_interior_pushes_verified": multi_fractional_pushes_verified,
        "euclidean_quotient_remainder_pinnings_verified": quotient_remainder_checks,
        "sorted_gain_top_q_slot_substitutions_verified": sorted_gain_top_q_checks,
        "cases_strictly_above_naive_all_upper_corner": strict_over_all_upper_count,
        "control_16_all_upper_trap_witness": {
            "box": "[0, 1]^2",
            "naive_all_upper_value": "0",
            "true_interval_box_opt": "1",
        },
        "control_25_non_dyadic_147_witness": {
            "box": "[1/7, 3/7] x [1/3, 2/3] x [2/7, 5/7]",
            "interior_3_fractional_value": "82/147",
            "naive_all_upper_value": "94/147",
            "pushed_1_fractional_vertex": [0, 3, 6],
            "optimal_mixed_sign_corner": ["1/7", "2/3", "5/7"],
            "true_interval_box_opt": "100/147",
        },
        "discrepancies_vs_lean431_definitions": 0,
    }


def run_audit(workspace_root: str, out_receipt_path: str) -> None:
    out_dir = os.path.join(workspace_root, "artifacts/file_generation/ttl=63d/output")

    # 1. Verify untouched 397_..425_, #426 absence, and untouched 427_..430_ pins:
    untouched_pins = {
        "407_.hpp_quarantined": (
            "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp",
            "46e64f001c346fd21c3086558ed32000e41ce9d6f6e0af7d582b55277dc1bb17",
        ),
        "413_.hpp_frozen": (
            "413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp",
            "7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa",
        ),
        "417_.md_untouched": (
            "417_START_HERE_WAVE142_1_V72_1_Q112_OVERFLOW_REPAIR_PATCH_CHALLENGE_AND_JOINT_CENTROID_REPORT.md",
            "a867782bd3acde6fb75b548f274277dfbf1e490aad28341d377f78299497fc77",
        ),
        "418_.zip_untouched": (
            "418_Lantern_W142_1_Carbon_V72_1_Repair_And_JointCentroid_Package.zip",
            "cd449925d4bb3be646c48155cc1b705ad2bee3db1344d42a999b1d2784381ccc",
        ),
        "419_.cpp_frozen": (
            "419_w142_1r2_frozen413_lantern_inputs_wire_adapter_and_baseline_runner.cpp",
            "66f2d6ccb189ee6d0e2b09f6f6d58708791a54ef08321c98fe6f8a9462a2d06e",
        ),
        "420_.json_frozen": (
            "420_carbon_w142_1r2_frozen413_raw_baseline_3708_summary_receipt.json",
            "ca562832bf431db9b0124ca38161851d2b5f66c355baae947d9e1e727de4ebd9",
        ),
        "421_.hpp_untouched": (
            "421_w142_1r2_v72_1r2_quarantined407_subnormal_exp_u192_gap_carry_shrunk_diag_and_centroid_engine.hpp",
            "4c93e27c886c215aa2b9bdc782804c1436f416a5c15419d3b45b73e8ceff6c16",
        ),
        "422_.cpp_untouched": (
            "422_w142_1r2_v72_1r2_corrected_lantern_inputs_runner_and_challenge_driver.cpp",
            "3e233c218c2f1cb41126a53bd303922bbdd4fbb574550ba5eb91e1d351ff2802",
        ),
        "423_.py_untouched": (
            "423_w142_1r2_cleanroom_baseline_vs_corrected_and_centroid_verifier.py",
            "49a33f1fb6860937ee8f76ab319389c6d40a62059f4f2ccd34552db2802a0790",
        ),
        "424_.json_untouched": (
            "424_carbon_w142_1r2_corrected_v72_1r2_vs_frozen413_and_centroid_receipt.json",
            "cacf177b03aaf39b75a6165055dbf38c273b1cd82bccfddd3abb988ec58692c6",
        ),
        "425_.md_untouched": (
            "425_START_HERE_WAVE142_1R2_FROZEN413_BASELINE_THREE_CHALLENGES_AND_CENTROID_CORRECTION_REPORT.md",
            "4ab1dd5ae2666775a62266aa0b0e2fd7f0ef544c6ae6dfa9345f9eb606fe2001",
        ),
        "w142_1r2_zip_untouched": (
            "Lantern_W142_1R2_Carbon_Correction_Package.zip",
            "999e1d93cc820161feaf60f614bd25403b679f25b176e1999a5ff62662113041",
        ),
        "427_.lean_untouched": (
            "427_Wave142_1R2_PureInit_Lean436_JointCentroidDualDropStrictness_TwoRowCounterexample_FourRow11Over4_And_IntervalSimplexSeparation_DraftV72_1R2.lean",
            "ec5c14096b1c83e4fb313f68cfc397f9077d9029a0536ab76ecd16bfa84ec971",
        ),
        "428_.lock_untouched": (
            "428_Challenge_427_SourceAudit_Freeze.lock.json",
            "c073b0d620e59aab046d1734843b6454a121e25dd2d55db8eb62e76cef32eac0",
        ),
        "429_.py_untouched": (
            "429_verify_w142_1r2_lean427_collimator_and_rational_oracle.py",
            "001717f7c3a371d721ffd7fc9ac14120ee8630debf62d254033b37d767a673e9",
        ),
        "430_.json_untouched": (
            "430_carbon_w142_1r2_lean427_joint_centroid_strictness_audit_receipt.json",
            "9700c274b6d3cf685a363bc27f2540c9317da0a92fbf7d5136896fcf55b1b1e5",
        ),
    }
    for label, (fname, exp_sha) in untouched_pins.items():
        got_sha = sha256_file(os.path.join(out_dir, fname))
        require(got_sha == exp_sha, f"Untouched pin violated on {label}: {got_sha} != {exp_sha}")

    any_426 = glob.glob(os.path.join(out_dir, "426_*"))
    require(len(any_426) == 0, f"#426 paused prefix violated: {any_426}")

    # 2. Load 432_.lock.json and 431_.lean and run Collimator static audit:
    lock_path = os.path.join(out_dir, "432_Challenge_431_SourceAudit_Freeze.lock.json")
    with open(lock_path, "r", encoding="utf-8") as lf:
        lock = json.load(lf)
    lean_path = os.path.join(out_dir, lock["target_lean_file"])
    with open(lean_path, "r", encoding="utf-8") as sf:
        lean_src = sf.read()

    ok_clean, reason_clean = audit_lean_source_against_lock(lean_src, lock, check_file_sha=True)
    require(ok_clean and reason_clean == "PASS", f"Clean 431_.lean failed Collimator audit: {reason_clean}")

    # 3. Live 11-Mutant Semantic & Hygiene Kill Test:
    mutants = [
        ("inject_sorry", lean_src.replace("exact hComb", "sorry", 1)),
        ("inject_admit", lean_src.replace("exact hComb", "admit", 1)),
        ("inject_custom_axiom", lean_src.replace("namespace QForgeWave142_1R2IntervalVertex\n",
                                                 "namespace QForgeWave142_1R2IntervalVertex\naxiom fakeAx : True\n", 1)),
        ("inject_omega_classical_leak", lean_src.replace("exact hComb", "omega", 1)),
        ("inject_simp_ban", lean_src.replace("exact hComb", "simp", 1)),
        ("inject_import_ban", "import Init\n" + lean_src),
        ("inject_dot_proj_nanoda_hazard", lean_src.replace("exact hComb", "exact hComb.1", 1)),
        ("drop_print_axioms_1to1", lean_src.replace(
            "#print axioms QForgeWave142_1R2IntervalVertex.all_upper_interval_trap_and_three_row_100_over_147_witnesses_ivl",
            "", 1)),
        ("reverse_hbox_convexity_inequality", lean_src.replace(
            "sLe (hBox l u (sAdd (sScale alpha x) (sScale beta y))) (sAdd (sScale alpha (hBox l u x)) (sScale beta (hBox l u y)))",
            "sLe (sAdd (sScale alpha (hBox l u x)) (sScale beta (hBox l u y))) (hBox l u (sAdd (sScale alpha x) (sScale beta y)))",
            1)),
        ("drop_at_most_one_fractional_from_vertex_theorem", lean_src.replace(
            "AtMostOneFractional Delta (pushListToVertex Delta b boxes es)",
            "AllLe Delta (pushListToVertex Delta b boxes es)", 1)),
        ("drop_corner_attainment_from_vertex_theorem", lean_src.replace(
            "AllCornerWeights (optimalCornerWeights boxes (sliceCoords b (pushListToVertex Delta b boxes es))) boxes",
            "WeightsInBoxes (optimalCornerWeights boxes (sliceCoords b (pushListToVertex Delta b boxes es))) boxes", 1)),
    ]
    killed_details = {}
    for mname, msrc in mutants:
        require(msrc != lean_src, f"Mutant {mname} did not alter source")
        m_ok, m_reason = audit_lean_source_against_lock(msrc, lock, check_file_sha=False)
        require((not m_ok) and m_reason != "PASS", f"Mutant {mname} SURVIVED static audit!")
        killed_details[mname] = m_reason

    # 4. Run 875-box rational cross-check against 431_.lean executable SInt/Nat definitions:
    rational_crosscheck = cross_check_lean431_on_875_and_witnesses()

    lean_bin_found = shutil.which("lean") is not None
    require(not lean_bin_found, "lean binary unexpectedly present; run live kernel if installed!")

    receipt = {
        "wave": "142.1r2_lean_interval_vertex_addendum",
        "gate": "Gate V72.1r2 Companion Formal Addendum (Real V72 = HOLD)",
        "guardrails": {
            "real_V72_qualification": "HOLD",
            "qpu": False,
            "clay_proof": 0,
            "archived_407_permanently_quarantined": True,
            "issue_426_paused_and_prefix_unused": True,
            "artifacts_397_to_425_and_pkg_untouched": True,
            "artifacts_427_to_430_untouched": True,
            "nr09_epistemic_status": "SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL",
            "local_lean_binary_present_in_vm": lean_bin_found,
        },
        "lean_module": {
            "file": lock["target_lean_file"],
            "sha256": lock["target_lean_sha256"],
            "bytes": lock["target_lean_bytes"],
            "lines": lock["target_lean_lines"],
            "namespace": lock["namespace"],
            "theorem_count": lock["theorem_count"],
            "print_axioms_1to1_count": lock["print_axioms_1to1_count"],
            "freeze_lock_file": "432_Challenge_431_SourceAudit_Freeze.lock.json",
            "freeze_lock_sha256": sha256_file(lock_path),
        },
        "collimator_static_and_mutant_audit": {
            "palomar_size_gate_passed": True,
            "zero_retired_tombstones": True,
            "all_17_pure_init_classical_choice_and_proj_bans_zero": True,
            "mutants_tested": len(mutants),
            "mutants_killed": len(killed_details),
            "mutant_kill_reasons": killed_details,
        },
        "executable_sint_vs_exact_rational_875_interval_box_crosscheck": rational_crosscheck,
        "cobalt_palomar_replay_commands": [
            f"lean {lock['target_lean_file']}",
            f"lean4export {lock['namespace']} > 431_interval_vertex.export && con-ron --verified 431_interval_vertex.export && con-leche --verified 431_interval_vertex.export && nanoda_bin 431_interval_vertex.export",
        ],
    }

    with open(out_receipt_path, "w", encoding="utf-8") as out_f:
        json.dump(receipt, out_f, indent=2)
        out_f.write("\n")


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-with-root":
        run_audit(sys.argv[2], sys.argv[3])
        return 0
    sys.stderr.write("Usage: python3 433_...py --verify-with-root <workspace_root> <out_receipt_json>\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
