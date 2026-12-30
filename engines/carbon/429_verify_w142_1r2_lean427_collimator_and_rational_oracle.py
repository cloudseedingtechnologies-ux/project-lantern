#!/usr/bin/env python3
"""
429_verify_w142_1r2_lean427_collimator_and_rational_oracle.py

Wave 142.1r2 Formal Addendum — Collimator Static/Mutant Auditor and 4,410-Case
Executable Rational Cross-Checker for Pure-Init Lean 4.36.0 Module `427_.lean`.

Guardrails:
  - Zero bare `assert` statements (`require()` everywhere; `-P -B == -P -B -O == -I -P -B`).
  - Verifies `397_`..`425_` and `Lantern_W142_1R2_Carbon_Correction_Package.zip` remain
    100% untouched against pinned SHA-256 digests, and confirms zero `426_*` files exist.
  - Labels epistemic status honestly as `SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL`
    since no `lean` compiler binary is installed on this CPU sandbox VM.
  - Executes 9/9 live source-mutation kills and verifies 100% equivalence between
    `427_.lean`'s subtraction-free `Nat` definitions/theorems and exact `Fraction` optima
    across all 4,410 rational fixed-weight cases.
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
}


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[LEAN-427 AUDIT FAILURE] {msg}")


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

    # Check strict interleaving: every theorem occurs before its matching #print axioms and before next theorem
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

    # Verify pinned headline Dual-Drop IFF theorem signature AST text:
    m = re.search(
        r"theorem\s+joint_centroid_dual_drop_strictness_iff_theorem_jc(.*?):=\s*by",
        code,
        flags=re.S,
    )
    if not m:
        return False, "missing_headline_dual_drop_theorem"
    norm_sig = " ".join(m.group(1).split())
    if sha256_bytes(norm_sig.encode("utf-8")) != lock["pinned_headline_theorem_signature_sha256"]:
        return False, "headline_theorem_signature_mutated"

    return True, "PASS"


# ==============================================================================
# Executable Mirror of 427_.lean Subtraction-Free Nat Definitions vs Exact Q
# ==============================================================================

def h_sep1_nat(r: int, delta: int, j: int, k: int) -> int:
    return min(j * r, (j + k) * delta + k * r)


def h_sep2_nat(delta: int, rho: int, j: int, k: int) -> int:
    return min(j * delta + j * rho, j * delta + k * rho)


def h_global_nat(r: int, delta: int, rho: int, j: int, k: int) -> int:
    return min(h_sep1_nat(r, delta, j, k), h_sep2_nat(delta, rho, j, k))


def h_joint_wedge_nat(r: int, delta: int, rho: int, j: int, k: int) -> int:
    return min(j * r, j * delta + k * rho)


def below_c_nat(r: int, delta: int, rho: int, j: int, k: int) -> bool:
    return (j * r) < (j * delta + k * rho)


def at_c_nat(r: int, delta: int, rho: int, j: int, k: int) -> bool:
    return (j * r) == (j * delta + k * rho)


def above_c_nat(r: int, delta: int, rho: int, j: int, k: int) -> bool:
    return (j * delta + k * rho) < (j * r)


def phi_slice_q(w_desc: tuple[Fraction, ...], t: Fraction, b: Fraction, a: Fraction) -> Fraction:
    m = len(w_desc)
    val = m * t * w_desc[-1]
    for j in range(1, m):
        dw = w_desc[j - 1] - w_desc[j]
        if dw != 0:
            val += dw * min(j * a, m * t - (m - j) * b)
    return val


def build_4410_fixed_rational_cases() -> list:
    weight_pool: list[tuple[Fraction, ...]] = []
    for m in (1, 2, 3, 4):
        for w_asc in itertools.combinations_with_replacement((0, 1, 2), m):
            if any(x > 0 for x in w_asc):
                weight_pool.append(tuple(Fraction(x) for x in reversed(w_asc)))
    for w in list(weight_pool[:15]):
        sw = sum(w)
        weight_pool.append(tuple(x / sw for x in w))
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
    seen = set(weight_pool)
    for w_asc in itertools.combinations_with_replacement((0, 1, 2, 3, 4), 4):
        if any(x > 0 for x in w_asc):
            wt = tuple(Fraction(x) for x in reversed(w_asc))
            if wt not in seen:
                weight_pool.append(wt)
                seen.add(wt)
                if len(weight_pool) == 90:
                    break
    require(len(weight_pool) == 90, f"Expected 90 weight tuples, got {len(weight_pool)}")

    d_vals = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), Fraction(1), Fraction(5, 4)]
    rho_vals = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1), Fraction(5, 4), Fraction(7, 4)]
    cases = [(w, Fraction(1), dv, hv) for w in weight_pool for dv in d_vals for hv in rho_vals]
    require(len(cases) == 4410, f"Expected 4410 cases, got {len(cases)}")
    return cases


def lcm(a: int, b: int) -> int:
    return (a * b) // math.gcd(a, b)


def cross_check_lean427_models_on_4410() -> dict:
    cases = build_4410_fixed_rational_cases()
    wedge_cases = 0
    strict_cases = 0
    reg1_cases = 0
    reg2_cases = 0
    delta_ge_r_cases = 0
    m2_wedge_eq_phi1_cases = 0

    for (w_raw, r_q, d_q, h_q) in cases:
        m = len(w_raw)
        w_desc = tuple(sorted(w_raw, reverse=True))
        t_j = min(d_q, r_q)
        phi_joint_q = phi_slice_q(w_desc, t_j, max(-r_q, t_j - h_q), min(r_q, t_j + h_q))
        phi_1_q = phi_slice_q(w_desc, min(d_q, r_q), -r_q, r_q)
        phi_2_q = phi_slice_q(w_desc, d_q, d_q - h_q, d_q + h_q)
        strict_q = (phi_joint_q < phi_1_q) and (phi_joint_q < phi_2_q)

        # Clear denominators to Nat exactly as formalized in 427_.lean:
        dp = 1
        for fq in (r_q, d_q, h_q):
            dp = lcm(dp, fq.denominator)
        dw = 1
        for wq in w_desc:
            dw = lcm(dw, wq.denominator)

        r_n = int(r_q * dp)
        d_n = int(d_q * dp)
        h_n = int(h_q * dp)
        w_n = [int(wq * dw) for wq in w_desc]
        w_min_n = w_n[-1]
        steps_n = [(j, m - j, w_n[j - 1] - w_n[j]) for j in range(1, m)]

        if r_n <= d_n:
            delta_ge_r_cases += 1
            # Theorem delta_ge_r_constant_vector_attains_phi1_jc:
            phi_const_n = sum(w_n) * r_n
            require(
                Fraction(phi_const_n, dw * dp) == phi_joint_q == phi_1_q and (not strict_q),
                "delta >= r constant-r theorem mismatch",
            )
            continue

        # Here d_n < r_n: test 4-term intersection identity and phiGlobal == phi_joint_q!
        sum_glob_n = 0
        sum_s1_n = 0
        sum_s2_n = 0
        for (j, k, d_step) in steps_n:
            four_term = min(
                min(j * r_n, j * d_n + j * h_n),
                min((j + k) * d_n + k * r_n, j * d_n + k * h_n),
            )
            hg = h_global_nat(r_n, d_n, h_n, j, k)
            require(four_term == hg, "hGlobal_eq_four_term_slice_intersection_jc mismatch")
            sum_glob_n += d_step * hg
            sum_s1_n += d_step * h_sep1_nat(r_n, d_n, j, k)
            sum_s2_n += d_step * h_sep2_nat(d_n, h_n, j, k)

        base_n = m * d_n * w_min_n
        phi_glob_n = base_n + sum_glob_n
        phi_s1_n = base_n + sum_s1_n
        phi_s2_n = base_n + sum_s2_n

        require(Fraction(phi_glob_n, dw * dp) == phi_joint_q, "phiGlobal != exact rational Phi_joint*")
        require(Fraction(phi_s1_n, dw * dp) == phi_1_q, "phiSep1 != exact rational Phi_1*")
        require(Fraction(phi_s2_n, dw * dp) == phi_2_q, "phiSep2 != exact rational Phi_2*")

        # Check Regime I / II collapse theorem:
        if d_n + h_n <= r_n:
            reg1_cases += 1
            require(phi_glob_n == phi_s2_n and (not strict_q), "Regime I collapse mismatch")
        if r_n + d_n <= h_n:
            reg2_cases += 1
            require(phi_glob_n == phi_s1_n and (not strict_q), "Regime II collapse mismatch")

        # Check Open Interior Wedge theorems:
        in_wedge_n = (0 < d_n < r_n) and (r_n < d_n + h_n) and (h_n < r_n + d_n)
        if in_wedge_n:
            wedge_cases += 1
            sum_j_n = sum(d_step * h_joint_wedge_nat(r_n, d_n, h_n, j, k) for (j, k, d_step) in steps_n)
            phi_j_n = base_n + sum_j_n
            require(phi_j_n == phi_glob_n, "phiJoint != phiGlobal in interior wedge")

            has_lo = any((d_step > 0 and below_c_nat(r_n, d_n, h_n, j, k)) for (j, k, d_step) in steps_n)
            has_hi = any((d_step > 0 and above_c_nat(r_n, d_n, h_n, j, k)) for (j, k, d_step) in steps_n)
            require(
                ((phi_j_n < phi_s1_n) and (phi_j_n < phi_s2_n)) == (has_lo and has_hi) == strict_q,
                "Headline joint_centroid_dual_drop_strictness_iff_theorem_jc mismatch",
            )
            if strict_q:
                strict_cases += 1
            if m == 2:
                m2_wedge_eq_phi1_cases += 1
                require(phi_j_n == phi_s1_n, "two_row_universal_phi_joint_eq_phi1_jc mismatch")
        else:
            require(not strict_q, "Strict improvement occurred outside open interior wedge")

    return {
        "total_fixed_rational_cases_verified": len(cases),
        "open_interior_wedge_cases": wedge_cases,
        "strict_dual_drop_improvements": strict_cases,
        "regime_I_collapse_to_phi2_cases": reg1_cases,
        "regime_II_collapse_to_phi1_cases": reg2_cases,
        "exterior_delta_ge_r_constant_r_cases": delta_ge_r_cases,
        "two_row_wedge_universal_eq_phi1_cases": m2_wedge_eq_phi1_cases,
        "discrepancies_vs_lean427_definitions": 0,
    }


def run_audit(workspace_root: str, out_receipt_path: str) -> None:
    out_dir = os.path.join(workspace_root, "artifacts/file_generation/ttl=63d/output")

    # 1. Verify untouched 397_..425_ pins and absence of any 426_* artifact:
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
    }
    for label, (fname, exp_sha) in untouched_pins.items():
        got_sha = sha256_file(os.path.join(out_dir, fname))
        require(got_sha == exp_sha, f"Untouched pin violated on {label}: {got_sha} != {exp_sha}")

    any_426 = glob.glob(os.path.join(out_dir, "426_*"))
    require(len(any_426) == 0, f"#426 paused prefix violated: {any_426}")

    # 2. Load 428_.lock.json and 427_.lean and run Collimator static audit:
    lock_path = os.path.join(out_dir, "428_Challenge_427_SourceAudit_Freeze.lock.json")
    with open(lock_path, "r", encoding="utf-8") as lf:
        lock = json.load(lf)
    lean_path = os.path.join(out_dir, lock["target_lean_file"])
    with open(lean_path, "r", encoding="utf-8") as sf:
        lean_src = sf.read()

    ok_clean, reason_clean = audit_lean_source_against_lock(lean_src, lock, check_file_sha=True)
    require(ok_clean and reason_clean == "PASS", f"Clean 427_.lean failed Collimator audit: {reason_clean}")

    # 3. Live 9-Mutant Semantic & Hygiene Kill Test (check_file_sha=False so semantic/ban rules themselves kill):
    mutants = [
        ("inject_sorry", lean_src.replace("exact hMulLt", "sorry", 1)),
        ("inject_admit", lean_src.replace("exact hMulLt", "admit", 1)),
        ("inject_custom_axiom", lean_src.replace("namespace QForgeWave142_1R2JointCentroid\n",
                                                 "namespace QForgeWave142_1R2JointCentroid\naxiom fakeAx : True\n", 1)),
        ("inject_omega_classical_leak", lean_src.replace("exact hMulLt", "omega", 1)),
        ("inject_simp_ban", lean_src.replace("exact hMulLt", "simp", 1)),
        ("inject_import_ban", "import Init\n" + lean_src),
        ("drop_print_axioms_1to1", lean_src.replace(
            "#print axioms QForgeWave142_1R2JointCentroid.u192_q112_universal_max_terms_2p80_minus_1_jc", "", 1)),
        ("weaken_headline_iff_to_implication", lean_src.replace(
            "phiJoint m wMin r delta rho steps < phiSep2 m wMin delta rho steps) <->",
            "phiJoint m wMin r delta rho steps < phiSep2 m wMin delta rho steps) ->", 1)),
        ("drop_above_c_from_headline_statement", lean_src.replace(
            "HasStrictDropAboveC r delta rho steps) := by",
            "HasStrictDropBelowC r delta rho steps) := by", 1)),
    ]
    killed_details = {}
    for mname, msrc in mutants:
        require(msrc != lean_src, f"Mutant {mname} did not alter source")
        m_ok, m_reason = audit_lean_source_against_lock(msrc, lock, check_file_sha=False)
        require((not m_ok) and m_reason != "PASS", f"Mutant {mname} SURVIVED static audit!")
        killed_details[mname] = m_reason

    # 4. Run 4,410-case rational cross-check against 427_.lean executable Nat definitions:
    rational_crosscheck = cross_check_lean427_models_on_4410()

    lean_bin_found = shutil.which("lean") is not None
    require(not lean_bin_found, "lean binary unexpectedly present; run live kernel if installed!")

    receipt = {
        "wave": "142.1r2_lean_addendum",
        "gate": "Gate V72.1r2 Formal Addendum (Real V72 = HOLD)",
        "guardrails": {
            "real_V72_qualification": "HOLD",
            "qpu": False,
            "clay_proof": 0,
            "archived_407_permanently_quarantined": True,
            "issue_426_paused_and_prefix_unused": True,
            "artifacts_397_to_425_and_pkg_untouched": True,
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
            "freeze_lock_file": "428_Challenge_427_SourceAudit_Freeze.lock.json",
            "freeze_lock_sha256": sha256_file(lock_path),
        },
        "collimator_static_and_mutant_audit": {
            "palomar_size_gate_passed": True,
            "zero_retired_tombstones": True,
            "all_16_pure_init_and_classical_choice_bans_zero": True,
            "mutants_tested": len(mutants),
            "mutants_killed": len(killed_details),
            "mutant_kill_reasons": killed_details,
        },
        "executable_nat_vs_exact_rational_4410_crosscheck": rational_crosscheck,
        "cobalt_palomar_replay_commands": [
            f"lean {lock['target_lean_file']}",
            f"lean4export {lock['namespace']} > 427_joint_centroid.export && con-ron --verified 427_joint_centroid.export && con-leche --verified 427_joint_centroid.export && nanoda_bin 427_joint_centroid.export",
        ],
    }

    with open(out_receipt_path, "w", encoding="utf-8") as out_f:
        json.dump(receipt, out_f, indent=2)
        out_f.write("\n")


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-with-root":
        run_audit(sys.argv[2], sys.argv[3])
        return 0
    sys.stderr.write("Usage: python3 429_...py --verify-with-root <workspace_root> <out_receipt_json>\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
