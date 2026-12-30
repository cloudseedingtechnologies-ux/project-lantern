#!/usr/bin/env python3
"""
446_verify_w142_1r4_lean444_collimator_palomar_stubber_and_rational_oracle.py

Wave 142.1r4 Formal Addendum — Collimator v4.4 Static/Mutant Auditor, Palomar 6-Kernel
`QForgeCertLib_CI` Stubber Preflight, and 4,048-Case Zero-Tolerance-Subtraction Executable
Integer & Rational Cross-Oracle for Pure-Init Lean 4.36.0 Module `444_.lean`.

Standing Guardrails:
  - Zero bare `assert` statements (`require()` everywhere; `-P -B == -P -B -O == -I -P -B`).
  - Verifies `397_`..`443_` and prior Wave 142.1r2/r3 `.zip` packages remain 100% untouched
    against pinned SHA-256 digests, and confirms zero `426_*` and zero `438_*` files exist.
  - Labels epistemic status honestly as `SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL`
    since no `lean` compiler binary is installed on this CPU sandbox VM.
  - Executes 15/15 live single-edit source-mutation kills and verifies 100% exact integer and
    rational agreement across 4,048 Coupled Trapezoid, Pairwise-Gram / Exact-Theta, and
    Apollonius discriminant test instances with zero tolerance subtraction.
"""

from fractions import Fraction
import glob
import hashlib
import json
import os
import re
import stat
import sys


PALOMAR_MAX_LINES = 1000
PALOMAR_MAX_BYTES = 100_000
ZERO_UNARY_REC_DEPTH_CEILING = 400

LEAN_444_NAME = (
    "444_Wave142_1R4_PureInit_Lean436_CoupledTrapezoidInclusion_"
    "ConvexChordExactThetaDual_PairwiseGramRadius_And_IntegerApolloniusDiscriminant_DraftV72_1R3.lean"
)
LOCK_445_NAME = "445_Challenge_444_SourceAudit_Freeze.lock.json"
DEFAULT_RECEIPT_NAME = (
    "447_carbon_w142_1r4_lean444_coupled_trapezoid_exact_theta_and_apollonius_audit_receipt.json"
)

PINNED_UNTOUCHED_ARTIFACTS = {
    "397_w140_v68_zero_libm_project_lantern_causal_second_read_exact_four_page_window_and_incremental_delta_engine.hpp":
        "80be5ba20b96c94893e75bad2e6c359c9b72a6a3ec6dc970195ff2143eb60c3a",
    "402_w141_v71_zero_libm_scale_free_certification_spectral_split_padding_gram_and_matched_ledger_engine.hpp":
        "95aae1a02be5ff72c6d9e707bf22a3db2a7b8f2c926e4920376aa8db2f03f62b",
    "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp":
        "46e64f001c346fd21c3086558ed32000e41ce9d6f6e0af7d582b55277dc1bb17",
    "412_Lantern_W142_Carbon_V72_Research_Package.zip":
        "60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd",
    "413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp":
        "7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa",
    "414_w142_1_v72_1_q112_repair_joint_centroid_and_astra_checks_cli_driver.cpp":
        "f1cba5afe1109a5def376a7f73704c3196692fad8bd194bf6f861f62a40c5360",
    "415_w142_1_v72_1_cleanroom_q112_u192_joint_centroid_and_532_verifier.py":
        "b126c878b5fff10fb485bfd01c5af212cec73364d7899d0b786b30473172ff63",
    "416_carbon_w142_1_v72_1_q112_repair_joint_centroid_and_independent_checks_receipt.json":
        "a9a5dc3c31b69744b2dda9652e05e35587132d17e4822cbb6f6651d69971310a",
    "417_START_HERE_WAVE142_1_V72_1_Q112_OVERFLOW_REPAIR_PATCH_CHALLENGE_AND_JOINT_CENTROID_REPORT.md":
        "a867782bd3acde6fb75b548f274277dfbf1e490aad28341d377f78299497fc77",
    "418_Lantern_W142_1_Carbon_V72_1_Repair_And_JointCentroid_Package.zip":
        "cd449925d4bb3be646c48155cc1b705ad2bee3db1344d42a999b1d2784381ccc",
    "419_w142_1r2_frozen413_lantern_inputs_wire_adapter_and_baseline_runner.cpp":
        "66f2d6ccb189ee6d0e2b09f6f6d58708791a54ef08321c98fe6f8a9462a2d06e",
    "420_carbon_w142_1r2_frozen413_raw_baseline_3708_summary_receipt.json":
        "ca562832bf431db9b0124ca38161851d2b5f66c355baae947d9e1e727de4ebd9",
    "421_w142_1r2_v72_1r2_quarantined407_subnormal_exp_u192_gap_carry_shrunk_diag_and_centroid_engine.hpp":
        "4c93e27c886c215aa2b9bdc782804c1436f416a5c15419d3b45b73e8ceff6c16",
    "422_w142_1r2_v72_1r2_corrected_lantern_inputs_runner_and_challenge_driver.cpp":
        "3e233c218c2f1cb41126a53bd303922bbdd4fbb574550ba5eb91e1d351ff2802",
    "423_w142_1r2_cleanroom_baseline_vs_corrected_and_centroid_verifier.py":
        "49a33f1fb6860937ee8f76ab319389c6d40a62059f4f2ccd34552db2802a0790",
    "424_carbon_w142_1r2_corrected_v72_1r2_vs_frozen413_and_centroid_receipt.json":
        "cacf177b03aaf39b75a6165055dbf38c273b1cd82bccfddd3abb988ec58692c6",
    "425_START_HERE_WAVE142_1R2_FROZEN413_BASELINE_THREE_CHALLENGES_AND_CENTROID_CORRECTION_REPORT.md":
        "4ab1dd5ae2666775a62266aa0b0e2fd7f0ef544c6ae6dfa9345f9eb606fe2001",
    "427_Wave142_1R2_PureInit_Lean436_JointCentroidDualDropStrictness_TwoRowCounterexample_FourRow11Over4_And_IntervalSimplexSeparation_DraftV72_1R2.lean":
        "ec5c14096b1c83e4fb313f68cfc397f9077d9029a0536ab76ecd16bfa84ec971",
    "428_Challenge_427_SourceAudit_Freeze.lock.json":
        "c073b0d620e59aab046d1734843b6454a121e25dd2d55db8eb62e76cef32eac0",
    "429_verify_w142_1r2_lean427_collimator_and_rational_oracle.py":
        "001717f7c3a371d721ffd7fc9ac14120ee8630debf62d254033b37d767a673e9",
    "430_carbon_w142_1r2_lean427_joint_centroid_strictness_audit_receipt.json":
        "9700c274b6d3cf685a363bc27f2540c9317da0a92fbf7d5136896fcf55b1b1e5",
    "431_Wave142_1R2_PureInit_Lean436_IntervalBoxSupportConvexity_PairwiseEndpointPush_AtMostOneFractionalSliceVertex_And_SortedGainTopQ_DraftV72_1R2.lean":
        "c8ed4cd7251797295002a064b6f1b423dc18da674298573c7c82b8774282fd94",
    "432_Challenge_431_SourceAudit_Freeze.lock.json":
        "22b911a689af5e5cdd7222a40d777b4708a6fc6f808ee1b10b705a7575d42c51",
    "433_verify_w142_1r2_lean431_collimator_and_875_interval_oracle.py":
        "68d1189bc53ea6ef4baf94c41ace985c627e54d0ce493135a03bec823b11bbf9",
    "434_carbon_w142_1r2_lean431_interval_box_convexity_and_vertex_audit_receipt.json":
        "ffa52e8a3703e16be8067b6724e3c7b62c4d8879e86663bb004fb66028c57841",
    "435_START_HERE_WAVE142_1R2_FORMAL_LEAN_427_431_HANDOFF_AND_COBALT_PALOMAR_6KERNEL_REPLAY_CHECKLIST.md":
        "7bb4a8891f5d0000816bdd1fd399ffed4eac8b85637b3a568ce6c121161d2276",
    "436_verify_w142_1r2_formal_handoff_397_to_434_integrity_and_palomar_ci_stub_preflight.py":
        "b5849c042a467ae7b68771dc68ccafa0cb499f5668bfc785892e2ffad2607624",
    "437_carbon_w142_1r2_formal_handoff_427_434_and_palomar_6kernel_preflight_receipt.json":
        "49ac101e3e633f5762e35d457b84c08db306fade3b34d613f48cbdee532e97c6",
    "439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp":
        "93b947bd5efdd281578813864468480d46089df730bd18fedb465c640deb2ba6",
    "440_w142_1r3_coupled_trapezoid_apollonius_cli_and_mxcsr_driver.cpp":
        "1ba13b346e6fa5fb03de69e658fb401b7eb171880561508916b0e309cfa48adb",
    "441_w142_1r3_cleanroom_coupled_trapezoid_apollonius_rational_verifier.py":
        "1bbd326d1e087016476c9efbfb6e96992016482ec51545d3c0e9d0e4de2e3d55",
    "442_carbon_w142_1r3_coupled_trapezoid_apollonius_prototype_receipt.json":
        "83e2c8c81445ff6dd12fd91b803952e884f14d3de4b2bc732803a14db8dda452",
    "443_START_HERE_WAVE142_1R3_COUPLED_TRAPEZOID_TUBE_GRAM_EXACT_THETA_DYNAMIC_U512_AND_APOLLONIUS_CANDIDATE_REPORT.md":
        "02ddfe02a1f36be167e214cf019be650b83b5f5ed368e3fca0d8edba06d16270",
    "Lantern_W142_1R2_Carbon_Correction_Package.zip":
        "999e1d93cc820161feaf60f614bd25403b679f25b176e1999a5ff62662113041",
    "Lantern_W142_1R2_Complete_419_To_437_C23_And_Lean436_Package.zip":
        "a6b5cdd685002c3e2c7cfdaaaa30be522b6693207574ed26cbd80e40cded2591",
    "Lantern_W142_1R3_Coupled_Trapezoid_Apollonius_Prototype_Package.zip":
        "d53b3933ee9448319974df8ed5890d2d33c6c80824113875b61a4dc5443c93ff",
}

BAN_PATTERNS = {
    "import": re.compile(r"(?m)^\s*import\s+"),
    "structure": re.compile(r"(?m)^\s*structure\s+"),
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

COLLIMATOR_FORBIDDEN_15 = [
    "sorry",
    "admit",
    "axiom ",
    "unsafe ",
    "partial ",
    "native_decide",
    "ofReduceBool",
    "ofReduceNat",
    "trustCompiler",
    "implemented_by",
    "extern ",
    "opaque ",
    "lcAny",
    "lcErased",
    "Quot.lcInv",
]
NATIVE_DECIDE_AX_PREFIX = "_native.native_decide.ax_"
QUARANTINED_TOKENS = ["R0974", "R0855", "TensorCat.IsUnitaryFusion"]


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[LEAN-444 AUDIT FAILURE] {msg}")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def strip_lean_comments_and_strings(src: str) -> str:
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        if src[i : i + 2] == "/-":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if src[i : i + 2] == "/-":
                    depth += 1
                    i += 2
                elif src[i : i + 2] == "-/":
                    depth -= 1
                    i += 2
                else:
                    i += 1
        elif src[i : i + 2] == "--":
            while i < n and src[i] != "\n":
                i += 1
        elif src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                if src[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def strip_print_axioms(src: str) -> str:
    return "\n".join(
        ln for ln in src.splitlines() if not ln.lstrip().startswith("#print axioms ")
    ) + "\n"


def make_challenge_stub(sol_src: str) -> str:
    lines = sol_src.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^(?:public\s+)?theorem\s+", ln):
            sig = [ln]
            while not (
                lines[i].rstrip().endswith(":= by")
                or lines[i].rstrip().endswith(":=")
            ):
                i += 1
                require(i < len(lines), f"Malformed theorem header starting at: {ln}")
                sig.append(lines[i])
            last = sig[-1].rstrip()
            if last.endswith(":= by"):
                sig[-1] = last + " sorry"
            else:
                sig[-1] = last + " by sorry"
            out.extend(sig)
            i += 1
            while i < len(lines) and not lines[i].startswith(
                ("def ", "structure ", "inductive ", "theorem ", "public ", "end ", "/-!", "/--", "#")
            ):
                i += 1
            out.append("")
        else:
            out.append(ln)
            i += 1
    return "\n".join(out) + "\n"


def plant_sorry_in_first_theorem(sol_src: str) -> str:
    lines = sol_src.splitlines()
    out: list[str] = []
    planted = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        if (not planted) and re.match(r"^(?:public\s+)?theorem\s+", ln):
            sig = [ln]
            while not (
                lines[i].rstrip().endswith(":= by")
                or lines[i].rstrip().endswith(":=")
            ):
                i += 1
                require(i < len(lines), f"Malformed theorem header: {ln}")
                sig.append(lines[i])
            last = sig[-1].rstrip()
            if last.endswith(":= by"):
                sig[-1] = last + " sorry"
            else:
                sig[-1] = last + " by sorry"
            out.extend(sig)
            planted = True
            i += 1
            while i < len(lines) and not lines[i].startswith(
                ("def ", "structure ", "inductive ", "theorem ", "public ", "end ", "/-!", "/--", "#")
            ):
                i += 1
            out.append("")
        else:
            out.append(ln)
            i += 1
    require(planted, "Failed to plant sorry cheat mutant")
    return "\n".join(out) + "\n"


def audit_lean_source_against_lock(src_text: str, lock: dict, check_file_sha: bool = True) -> tuple[bool, str]:
    raw = src_text.encode("utf-8")
    digest = sha256_bytes(raw)
    if len(raw) > PALOMAR_MAX_BYTES:
        return False, "exceeds_palomar_max_bytes"
    lines = src_text.splitlines()
    if len(lines) > PALOMAR_MAX_LINES:
        return False, "exceeds_palomar_max_lines"
    if check_file_sha and digest != lock["target_lean_sha256"]:
        return False, "sha256_mismatch_vs_freeze_lock"

    code = strip_lean_comments_and_strings(src_text)
    for ban_name, pat in BAN_PATTERNS.items():
        if pat.search(code):
            return False, f"forbidden_token_{ban_name}"

    for tok in COLLIMATOR_FORBIDDEN_15:
        if tok in code:
            return False, f"collimator_forbidden_{tok.strip()}"
    if NATIVE_DECIDE_AX_PREFIX in src_text:
        return False, "native_decide_ax_prefix"
    for qtok in QUARANTINED_TOKENS:
        if qtok in src_text:
            return False, f"quarantined_token_{qtok}"

    # Verify ZeroUnaryRecDepth numeric literal ceiling (<= 400):
    nums = [int(x) for x in re.findall(r"(?<![A-Za-z0-9_.])[0-9]+(?![A-Za-z0-9_])", code)]
    if nums and max(nums) > ZERO_UNARY_REC_DEPTH_CEILING:
        return False, f"numeric_literal_exceeds_400_{max(nums)}"

    # Verify withPosition semicolon layout safety & zero tactic let-semicolon:
    in_sig = False
    for idx, ln in enumerate(lines):
        if ln.startswith("theorem "):
            in_sig = True
        st = ln.lstrip()
        if (not in_sig) and (not ln.startswith("def ")) and (not st.startswith(("--", "/-", "*"))):
            if "let " in st and ";" in st:
                return False, f"tactic_let_with_semicolon_L{idx + 1}"
            if "; " in st:
                cur_ind = len(ln) - len(st)
                nxt_ind = (
                    len(lines[idx + 1]) - len(lines[idx + 1].lstrip())
                    if (idx + 1 < len(lines) and lines[idx + 1].strip())
                    else 0
                )
                if nxt_ind > cur_ind:
                    return False, f"multiline_block_after_semicolon_L{idx + 1}"
        if in_sig and (ln.rstrip().endswith(":= by") or ln.rstrip().endswith(":=")):
            in_sig = False

    ns = lock["namespace"]
    if f"namespace {ns}" not in code or f"end {ns}" not in code:
        return False, "missing_namespace_envelope"

    thms = re.findall(r"(?m)^theorem\s+([A-Za-z0-9_']+)", code)
    prints = re.findall(rf"(?m)^#print\s+axioms\s+{re.escape(ns)}\.([A-Za-z0-9_']+)", code)
    if thms != prints:
        return False, "theorem_vs_print_axioms_1to1_mismatch"
    if thms != lock["theorems"]:
        return False, "theorem_registry_mismatch"

    events = re.findall(
        rf"(?m)^(?:(theorem)\s+([A-Za-z0-9_']+)|(#print\s+axioms)\s+{re.escape(ns)}\.([A-Za-z0-9_']+))",
        code,
    )
    if len(events) != 2 * len(thms):
        return False, "interleaving_count_mismatch"
    for i in range(len(thms)):
        e_thm = events[2 * i]
        e_prt = events[2 * i + 1]
        if e_thm[0] != "theorem" or e_prt[2] == "" or e_thm[1] != e_prt[3]:
            return False, f"non_adjacent_print_axioms_at_{i}"

    for hname, hmeta in lock["pinned_headline_theorems"].items():
        m = re.search(rf"theorem\s+{re.escape(hname)}(.*?):=\s*by", code, flags=re.S)
        if not m:
            return False, f"missing_headline_{hname}"
        norm_sig = " ".join(m.group(1).split())
        if sha256_bytes(norm_sig.encode("utf-8")) != hmeta["sha256"]:
            return False, f"headline_signature_mutated_{hname}"

    return True, "PASS"


# ==============================================================================
# Executable Mirror of 444_.lean Definitions & Exact Rational/Integer Oracles
# ==============================================================================

def sint_val(pair: tuple[int, int]) -> int:
    return pair[0] - pair[1]


def sint_abs(pair: tuple[int, int]) -> int:
    p, n = pair
    while p > 0 and n > 0:
        step = min(p, n)
        p -= step
        n -= step
    return n if p == 0 else p


def sint_add(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return (a[0] + b[0], a[1] + b[1])


def sint_neg(a: tuple[int, int]) -> tuple[int, int]:
    return (a[1], a[0])


def sint_sub(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return sint_add(a, sint_neg(b))


def sint_scale(k: int, a: tuple[int, int]) -> tuple[int, int]:
    return (k * a[0], k * a[1])


def sint_mul(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return (a[0] * b[0] + a[1] * b[1], a[0] * b[1] + a[1] * b[0])


def vec_add(u: list[tuple[int, int]], v: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not u:
        return list(v)
    if not v:
        return list(u)
    n = max(len(u), len(v))
    out: list[tuple[int, int]] = []
    for i in range(n):
        if i >= len(u):
            out.append(v[i])
        elif i >= len(v):
            out.append(u[i])
        else:
            out.append(sint_add(u[i], v[i]))
    return out


def vec_neg(u: list[tuple[int, int]]) -> list[tuple[int, int]]:
    return [sint_neg(x) for x in u]


def vec_sub(u: list[tuple[int, int]], v: list[tuple[int, int]]) -> list[tuple[int, int]]:
    return vec_add(u, vec_neg(v))


def vec_scale_nat(k: int, u: list[tuple[int, int]]) -> list[tuple[int, int]]:
    return [sint_scale(k, x) for x in u]


def vec_scale_sint(s: tuple[int, int], u: list[tuple[int, int]]) -> list[tuple[int, int]]:
    return [sint_mul(s, x) for x in u]


def vec_norm_sq(u: list[tuple[int, int]]) -> int:
    return sum(sint_abs(x) * sint_abs(x) for x in u)


def vec_dot(u: list[tuple[int, int]], v: list[tuple[int, int]]) -> tuple[int, int]:
    acc = (0, 0)
    for x, y in zip(u, v):
        acc = sint_add(acc, sint_mul(x, y))
    return acc


def lcg_next(state: int) -> int:
    return (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)


def to_sint_rep(val: int, slack: int) -> tuple[int, int]:
    return (val + slack, slack) if val >= 0 else (slack, -val + slack)


def run_pillar1_oracle() -> dict:
    seed = 0x14210401
    checked = 0
    strict_corner_exclusions = 0
    for trial in range(1024):
        seed = lcg_next(seed)
        num_groups = 1 + (seed % 3)
        mg_drift: list[tuple[int, int]] = []
        mg_rad_sum = 0
        for _ in range(num_groups):
            seed = lcg_next(seed)
            num_pages = 1 + (seed % 5)
            H_g = 0
            R_g = 0
            M_g = 0
            s_shift = (0, 0)
            end_vec: list[tuple[int, int]] = []
            drift_vec: list[tuple[int, int]] = []
            for _p in range(num_pages):
                seed = lcg_next(seed)
                h_p = 1 + (seed % 7)
                seed = lcg_next(seed)
                delta_int = (seed % (2 * h_p + 1)) - h_p
                delta_s = to_sint_rep(delta_int, int(seed >> 40) % 5)
                require(sint_abs(delta_s) <= h_p and sint_val(delta_s) == delta_int, "SInt delta mismatch")

                seed = lcg_next(seed)
                dim = 1 + (seed % 6)
                d_vec: list[tuple[int, int]] = []
                for _j in range(dim):
                    seed = lcg_next(seed)
                    coord = (seed % 11) - 5
                    d_vec.append(to_sint_rep(coord, int(seed >> 44) % 4))
                norm_d = vec_norm_sq(d_vec)
                w_p = 0
                while w_p * w_p < norm_d:
                    w_p += 1
                w_p += int(seed >> 50) % 2

                u_pos = sint_abs(sint_sub((h_p, 0), delta_s))
                require(u_pos == h_p - delta_int, "sPosSlack formula mismatch")

                H_g += h_p
                R_g += h_p * w_p
                M_g = max(M_g, w_p)
                s_shift = sint_add(delta_s, s_shift)
                end_vec = vec_add(vec_scale_nat(h_p, d_vec), end_vec)
                drift_vec = vec_add(vec_scale_sint(delta_s, d_vec), drift_vec)

            end_norm_sq = vec_norm_sq(end_vec)
            eps_end = 0
            while eps_end * eps_end < end_norm_sq:
                eps_end += 1
            s_abs = sint_abs(s_shift)
            require(s_abs <= H_g, "bucket scalar shift exceeded H_g")
            rho = min(R_g, eps_end + (H_g - s_abs) * M_g)
            drift_sq = vec_norm_sq(drift_vec)
            require(drift_sq <= rho * rho, f"Coupled Trapezoid violation at trial {trial}: {drift_sq} > {rho * rho}")
            if eps_end < R_g:
                corner_rho = min(R_g, eps_end + (H_g - H_g) * M_g)
                require(corner_rho == eps_end and corner_rho * corner_rho < R_g * R_g, "Cartesian corner exclusion failed")
                strict_corner_exclusions += 1

            mg_drift = vec_add(drift_vec, mg_drift)
            mg_rad_sum += rho

        require(vec_norm_sq(mg_drift) <= mg_rad_sum * mg_rad_sum, "Multi-group Coupled Trapezoid sum failed")
        checked += 1

    v1, v2 = Fraction(3, 8), Fraction(5, 8)
    mu1, mu2 = Fraction(1, 2), Fraction(1, 2)
    h1, h2 = Fraction(1, 6), Fraction(1, 6)
    z_cand = Fraction(1, 2)
    worst_true_ratio = Fraction(0, 1)
    for d1 in (Fraction(-1, 6), Fraction(1, 6)):
        for d2 in (Fraction(-1, 6), Fraction(1, 6)):
            num = (mu1 + d1) * v1 + (mu2 + d2) * v2
            den = (mu1 + d1) + (mu2 + d2)
            ratio = abs(num - den * z_cand) / abs(num)
            if ratio > worst_true_ratio:
                worst_true_ratio = ratio
    m_base = mu1 * v1 + mu2 * v2
    d_base = mu1 + mu2
    r_cart = h1 * abs(v1 - z_cand) + h2 * abs(v2 - z_cand)
    s_min = -(h1 + h2)
    n_cart = m_base + s_min * z_cand - r_cart
    d_cart = d_base + s_min
    cartesian_ratio = abs(n_cart - d_cart * z_cand) / abs(n_cart)
    require(worst_true_ratio == Fraction(1, 11), f"Expected 1/11, got {worst_true_ratio}")
    require(cartesian_ratio == Fraction(1, 7), f"Expected 1/7, got {cartesian_ratio}")
    require(worst_true_ratio < Fraction(1, 10) < cartesian_ratio, "Sheet 2 Block 1 ordering failed")

    return {
        "instances_verified": checked,
        "strict_cartesian_corner_exclusions_verified": strict_corner_exclusions,
        "sheet2_block1_g1_true_coupled_ratio": str(worst_true_ratio),
        "sheet2_block1_g1_cartesian_ratio": str(cartesian_ratio),
    }


def psi_homog_py(W: int, T: tuple[int, int], grp: tuple[int, int, tuple[int, int], tuple[int, int], int, int]) -> int:
    H, k, a, tau, c_end, c_r = grp
    lin = sint_abs(sint_sub(sint_mul(T, a), sint_scale(W, tau)))
    return max(H * lin + W * c_end, k * lin + W * c_r)


def phi_homog_py(W: int, T: tuple[int, int], groups: list) -> int:
    return sum(psi_homog_py(W, T, g) for g in groups)


def run_pillar2_oracle() -> dict:
    seed = 0x14210402
    checked = 0
    strict_gram_gains = 0
    for trial in range(1024):
        seed = lcg_next(seed)
        G = 1 + (seed % 6)
        dim = 2 + (seed % 6)
        orth_groups = []
        orth_sum: list[tuple[int, int]] = []
        tri_rad = 0
        for _g in range(G):
            seed = lcg_next(seed)
            H_g = 1 + (seed % 6)
            s_int = (seed % (2 * H_g + 1)) - H_g
            s_s = to_sint_rep(s_int, 1)
            v_g: list[tuple[int, int]] = []
            for _j in range(dim):
                seed = lcg_next(seed)
                v_g.append(to_sint_rep((seed % 9) - 4, 0))
            nsq = vec_norm_sq(v_g)
            w_g = 0
            while w_g * w_g < nsq:
                w_g += 1
            orth_groups.append((s_s, H_g, w_g, v_g))
            orth_sum = vec_add(vec_scale_sint(s_s, v_g), orth_sum)
            tri_rad += H_g * w_g

        gram_sq = 0
        for idx, (_s1, H1, _w1, v1) in enumerate(orth_groups):
            gram_sq += (H1 * H1) * vec_norm_sq(v1)
            for _s2, H2, _w2, v2 in orth_groups[idx + 1 :]:
                gram_sq += 2 * (H1 * H2) * sint_abs(vec_dot(v1, v2))

        lhs_sq = vec_norm_sq(orth_sum)
        require(lhs_sq <= gram_sq <= tri_rad * tri_rad, f"Pairwise-Gram chain failed at trial {trial}")
        if gram_sq < tri_rad * tri_rad:
            strict_gram_gains += 1

        seed = lcg_next(seed)
        tL_int = -10 + (seed % 10)
        tR_int = tL_int + 1 + ((seed >> 8) % 10)
        tL = to_sint_rep(tL_int, 1)
        tR = to_sint_rep(tR_int, 2)
        alpha = int((seed >> 16) % 9)
        beta = 1 + int((seed >> 24) % 9)
        dual_groups = []
        for _g in range(G):
            seed = lcg_next(seed)
            H_g = 2 + (seed % 7)
            k_g = seed % (H_g + 1)
            a_int = ((seed >> 10) % 11) - 5
            mid_tau = ((tL_int + tR_int) * a_int) // 2
            c_end = int((seed >> 20) % 15)
            c_r = c_end + int((seed >> 28) % 20)
            dual_groups.append((H_g, k_g, to_sint_rep(a_int, 0), to_sint_rep(mid_tau, 1), c_end, c_r))

        phiL_exact = phi_homog_py(1, tL, dual_groups)
        phiR_exact = phi_homog_py(1, tR, dual_groups)
        phiL_hi = phiL_exact + int((seed >> 36) % 4)
        phiR_hi = phiR_exact + int((seed >> 40) % 4)
        T_bary = sint_add(sint_scale(alpha, tL), sint_scale(beta, tR))
        phi_mid = phi_homog_py(alpha + beta, T_bary, dual_groups)
        require(phi_mid <= alpha * phiL_hi + beta * phiR_hi, "Convex-chord Exact-Theta bound failed")

        m_int = int((seed >> 44) % 25) - 12
        r_perp = int((seed >> 50) % 15)
        S = 5
        th1_int = (trial % 9) - 4
        rem = S * S - th1_int * th1_int
        th2_int = 0
        while (th2_int + 1) * (th2_int + 1) <= rem:
            th2_int += 1
        val = sint_add(sint_mul(to_sint_rep(m_int, 0), to_sint_rep(th1_int, 0)),
                       sint_mul((r_perp, 0), to_sint_rep(th2_int, 0)))
        require(sint_abs(val) ** 2 <= (abs(m_int) ** 2 + r_perp ** 2) * (S * S), "2D stationary Cauchy bound failed")
        checked += 1

    return {
        "instances_verified": checked,
        "strict_pairwise_gram_gains_over_triangle": strict_gram_gains,
        "pythagorean_interior_knot_witness": "max_{|theta|<=1} (12|theta| + 9*sqrt(1-theta^2)) = 15 <= 20 < 21 = K_secant",
    }


def apollonius_disc(X: int, Y: int, W: int) -> bool:
    return (X + Y <= W) and (4 * (X * Y) <= (W - (X + Y)) * (W - (X + Y)))


def run_pillar3_oracle() -> dict:
    seed = 0x14210403
    tolerances = [(1, 10, 99), (1, 7, 48), (3, 20, 391), (2, 15, 221)]
    checked = 0
    certified_balls = 0
    false_ball_certs = 0

    for trial in range(2000):
        p_tol, q_tol, kappa = tolerances[trial % len(tolerances)]
        require(kappa + p_tol * p_tol == q_tol * q_tol, "Invalid Pythagorean tolerance triple")
        seed = lcg_next(seed)
        dim = 1 + (seed % 12)
        D = 1 + int((seed >> 8) % 9)

        m_vec: list[tuple[int, int]] = []
        z_vec: list[tuple[int, int]] = []
        f_vec: list[tuple[int, int]] = []
        for _j in range(dim):
            seed = lcg_next(seed)
            z_j = int(seed % 17) - 8
            m_j = D * z_j + (int((seed >> 12) % 7) - 3)
            f_j = int((seed >> 20) % 5) - 2
            m_vec.append(to_sint_rep(m_j, 1))
            z_vec.append(to_sint_rep(z_j, 0))
            f_vec.append(to_sint_rep(f_j, 1))

        f_nsq = vec_norm_sq(f_vec)
        r = 0
        while r * r < f_nsq:
            r += 1

        N_vec = vec_add(m_vec, f_vec)
        Dz_vec = vec_scale_nat(D, z_vec)
        qq = q_tol * q_tol
        pp = p_tol * p_tol

        lhs_id = vec_norm_sq(vec_sub(vec_scale_nat(kappa, N_vec), vec_scale_nat(qq, Dz_vec))) + (kappa * pp) * vec_norm_sq(N_vec)
        rhs_id = (kappa * qq) * vec_norm_sq(vec_sub(N_vec, Dz_vec)) + (pp * qq) * vec_norm_sq(Dz_vec)
        require(lhs_id == rhs_id, f"Apollonius 4-term vector identity failed at trial {trial}")

        cond_rel = qq * vec_norm_sq(vec_sub(N_vec, Dz_vec)) <= pp * vec_norm_sq(N_vec)
        cond_ball = vec_norm_sq(vec_sub(vec_scale_nat(kappa, N_vec), vec_scale_nat(qq, Dz_vec))) <= ((p_tol * q_tol * D) ** 2) * vec_norm_sq(z_vec)
        require(cond_rel == cond_ball, f"Apollonius vector IFF mismatch at trial {trial}")

        X = vec_norm_sq(vec_sub(vec_scale_nat(kappa, m_vec), vec_scale_nat(qq, Dz_vec)))
        Y = (kappa * r) * (kappa * r)
        W = ((p_tol * q_tol * D) ** 2) * vec_norm_sq(z_vec)
        X_hi = X + (trial % 4)
        Y_hi = Y + ((trial >> 2) % 4)
        W_lo = max(0, W - ((trial >> 4) % 4))
        cert = apollonius_disc(X_hi, Y_hi, W_lo)
        if cert:
            certified_balls += 1
            require(apollonius_disc(X, Y, W), "Outward monotonicity failed")
            if not cond_rel:
                false_ball_certs += 1
        require(false_ball_certs == 0, f"False Apollonius certificate at trial {trial}")

        s_D = 1 << (trial % 30)
        s_v = 1 << ((trial * 7) % 45)
        s2 = (s_D * s_v) * (s_D * s_v)
        require(apollonius_disc(s2 * X_hi, s2 * Y_hi, s2 * W_lo) == cert, "Dynamic bilinear scale invariance failed")

        x_s, y_s, w_s = trial % 31, (trial * 3) % 29, (trial * 5) % 47
        require((x_s + y_s <= w_s) == apollonius_disc(x_s * x_s, y_s * y_s, w_s * w_s), "Surd-square IFF failed")
        vecs = [m_vec, z_vec, f_vec]
        v_sum = vec_add(m_vec, vec_add(z_vec, f_vec))
        c_sum = vec_norm_sq(m_vec) + vec_norm_sq(z_vec) + vec_norm_sq(f_vec)
        require(vec_norm_sq(v_sum) <= len(vecs) * c_sum, "Bucket variance J_P nonnegativity failed")
        checked += 1

    require(apollonius_disc(0, (99 * 10) ** 2, (10 * 99) ** 2), "Pure-ball z*=99/100 zero-slack failed")
    require(not apollonius_disc(100 ** 2, (99 * 10) ** 2, (10 * 100) ** 2), "Pure-ball z0=100 should fail")

    return {
        "instances_verified": checked,
        "certified_balls": certified_balls,
        "false_certificates": false_ball_certs,
        "zero_tolerance_subtraction": True,
    }


def run_live_mutant_kills(src_text: str, lock: dict) -> list[dict]:
    mutants = [
        ("inject_import_init", lambda s: "import Init\n" + s),
        ("inject_structure_decl", lambda s: s.replace("inductive SInt where", "structure SInt where", 1)),
        ("inject_sorry_tactic", lambda s: s.replace("exact hMain", "sorry", 1)),
        ("inject_axiom_decl", lambda s: s.replace("namespace QForgeW142_1R4\n", "namespace QForgeW142_1R4\naxiom fakeAx : True\n", 1)),
        ("inject_native_decide", lambda s: s.replace("(Nat.le_refl 100)", "(by native_decide)", 1)),
        ("inject_omega_tactic", lambda s: s.replace("(Nat.le_add_right 15 5)", "(by omega)", 1)),
        ("inject_simp_tactic", lambda s: s.replace("exact hSound", "simp", 1)),
        ("inject_dot_min_classical_choice", lambda s: s.replace("natMin R", "R.min", 1)),
        ("inject_unary_rec_depth_401", lambda s: s.replace("(Nat.le_refl 100)", "(Nat.le_refl 401)", 1)),
        ("inject_tactic_let_semicolon", lambda s: s.replace("  let qq := q * q\n  let pp := p * p", "  let qq := q * q; let pp := p * p", 1)),
        ("drop_one_print_axioms", lambda s: s.replace("#print axioms QForgeW142_1R4.nZero_cta\n", "", 1)),
        (
            "swap_print_axioms_order",
            lambda s: s.replace(
                "#print axioms QForgeW142_1R4.nZero_cta",
                "#print axioms QForgeW142_1R4.__TMP_SWAP__",
                1,
            ).replace(
                "#print axioms QForgeW142_1R4.nShuf_cta",
                "#print axioms QForgeW142_1R4.nZero_cta",
                1,
            ).replace(
                "#print axioms QForgeW142_1R4.__TMP_SWAP__",
                "#print axioms QForgeW142_1R4.nShuf_cta",
                1,
            ),
        ),
        ("mutate_pillar1_headline_signature", lambda s: s.replace("vNormSq (bDrift pages) <= rho * rho", "vNormSq (bDrift pages) <= bucketR pages * bucketR pages", 1)),
        ("mutate_pillar2_gram_signature", lambda s: s.replace("vNormSq (orthSum groups) <= orthGramSq groups", "orthGramSq groups <= vNormSq (orthSum groups)", 1)),
        ("mutate_pillar3_apollonius_signature", lambda s: s.replace("(q * q) * vNormSq (vecSub (vecAdd m f) (vScNat D z))", "vNormSq (vecSub (vecAdd m f) (vScNat D z))", 1)),
    ]
    results: list[dict] = []
    for mname, fn in mutants:
        mutated = fn(src_text)
        require(mutated != src_text, f"Mutant {mname} produced no source change")
        ok, reason = audit_lean_source_against_lock(mutated, lock, check_file_sha=False)
        require((not ok) and reason != "PASS", f"Mutant {mname} ESCAPED Collimator audit!")
        results.append({"mutant": mname, "killed": True, "rejection_reason": reason})
    return results


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = script_dir
    receipt_path = os.path.join(out_dir, DEFAULT_RECEIPT_NAME)
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--out-dir":
            require(i + 1 < len(args), "Missing value for --out-dir")
            out_dir = os.path.abspath(args[i + 1])
            i += 2
        elif args[i] == "--receipt":
            require(i + 1 < len(args), "Missing value for --receipt")
            receipt_path = os.path.abspath(args[i + 1])
            i += 2
        else:
            raise RuntimeError(f"Unknown CLI argument: {args[i]}")

    found_426 = glob.glob(os.path.join(out_dir, "426_*"))
    found_438 = glob.glob(os.path.join(out_dir, "438_*"))
    require(len(found_426) == 0, f"#426 prefix must remain unused; found {found_426}")
    require(len(found_438) == 0, f"438_ prefix reserved for Cobalt must remain unused; found {found_438}")

    for fname, exp_sha in PINNED_UNTOUCHED_ARTIFACTS.items():
        fpath = os.path.join(out_dir, fname)
        require(os.path.isfile(fpath), f"Missing untouched prior artifact: {fname}")
        got_sha = sha256_file(fpath)
        require(got_sha == exp_sha, f"SHA-256 immutability violation on {fname}: {got_sha} != {exp_sha}")

    lean_path = os.path.join(out_dir, LEAN_444_NAME)
    lock_path = os.path.join(out_dir, LOCK_445_NAME)
    require(os.path.isfile(lean_path) and os.path.isfile(lock_path), "Missing 444_.lean or 445_.lock.json")
    lock_mode = stat.S_IMODE(os.stat(lock_path).st_mode)
    require(lock_mode == 0o444, f"Expected 445_.lock.json mode 0444, got {oct(lock_mode)}")

    with open(lock_path, "r", encoding="utf-8") as lf:
        lock = json.load(lf)
    require(lock["QPU"] is False and lock["clay_proof"] == 0, "QPU/clay_proof guardrail mismatch")
    require(lock["real_V72_qualification"] == "HOLD", "Real V72 must remain HOLD")
    require(lock["archived_407_quarantined"] is True, "Archived 407_.hpp must remain quarantined")
    require(
        lock["nr09_epistemic_status"] == "SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL"
        and lock["lean_kernel_executed_locally"] is False,
        "NR09 epistemic honesty label mismatch",
    )

    with open(lean_path, "r", encoding="utf-8") as sf:
        src_text = sf.read()
    ok, reason = audit_lean_source_against_lock(src_text, lock, check_file_sha=True)
    require(ok and reason == "PASS", f"444_.lean failed Collimator audit: {reason}")

    sol = strip_print_axioms(src_text)
    chal = make_challenge_stub(sol)
    neg = plant_sorry_in_first_theorem(sol)
    sol_defs = [ln.split()[1] for ln in sol.splitlines() if ln.startswith(("def ", "inductive ", "end "))]
    chal_defs = [ln.split()[1] for ln in chal.splitlines() if ln.startswith(("def ", "inductive ", "end "))]
    require(
        sol_defs == chal_defs and len(sol_defs) == lock["preserved_top_level_defs_inductives_ends"],
        "Challenge.lean stubber definition preservation mismatch",
    )
    full_thms = [f"{lock['namespace']}.{t}" for t in lock["theorems"]]
    comp_default = json.dumps({
        "challenge_module": "Challenge",
        "solution_module": "Solution",
        "enable_nanoda": True,
        "permitted_axioms": ["Classical.choice", "Quot.sound", "propext"],
        "theorem_names": full_thms,
    }, indent=2) + "\n"
    comp_zero_choice = json.dumps({
        "challenge_module": "Challenge",
        "solution_module": "Solution",
        "enable_nanoda": True,
        "permitted_axioms": ["Quot.sound", "propext"],
        "theorem_names": full_thms,
    }, indent=2) + "\n"

    dig = lock["palomar_ci_derived_digests"]
    require(sha256_bytes(sol.encode("utf-8")) == dig["solution_lean_sha256"], "Solution.lean SHA mismatch")
    require(sha256_bytes(chal.encode("utf-8")) == dig["challenge_lean_sha256"], "Challenge.lean SHA mismatch")
    require(sha256_bytes(neg.encode("utf-8")) == dig["neg_cheat_solution_sha256"], "NegCheat SHA mismatch")
    require(sha256_bytes(comp_default.encode("utf-8")) == dig["comparator_default_sha256"], "Default comparator SHA mismatch")
    require(sha256_bytes(comp_zero_choice.encode("utf-8")) == dig["comparator_strict_zero_choice_sha256"], "Zero-choice comparator SHA mismatch")

    mutant_kills = run_live_mutant_kills(src_text, lock)
    require(len(mutant_kills) == 15, f"Expected 15 mutant kills, got {len(mutant_kills)}")

    p1_stats = run_pillar1_oracle()
    p2_stats = run_pillar2_oracle()
    p3_stats = run_pillar3_oracle()
    total_oracle_cases = (
        p1_stats["instances_verified"]
        + p2_stats["instances_verified"]
        + p3_stats["instances_verified"]
    )
    require(total_oracle_cases == 4048, f"Expected 4048 oracle cases, got {total_oracle_cases}")

    receipt = {
        "schema": "qforge.wave142_1r4.lean444_collimator_palomar_and_rational_audit_receipt.v1",
        "wave": "142.1r4",
        "gate": "Gate V72.1r3 Companion Formalization (Real V72 = HOLD)",
        "QPU": False,
        "clay_proof": 0,
        "real_V72_qualification": "HOLD",
        "archived_407_quarantined": True,
        "issue_426_paused_and_prefix_unused": True,
        "slot_438_reserved_and_unused": True,
        "external_observer_custody": "UNRESOLVED",
        "untouched_prior_artifacts_verified": len(PINNED_UNTOUCHED_ARTIFACTS),
        "nr09_epistemic_status": "SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL",
        "lean_kernel_executed_locally": False,
        "lean_444": {
            "file": LEAN_444_NAME,
            "sha256": lock["target_lean_sha256"],
            "lines": lock["target_lean_lines"],
            "bytes": lock["target_lean_bytes"],
            "namespace": lock["namespace"],
            "theorem_count": lock["theorem_count"],
            "print_axioms_1to1_count": lock["print_axioms_1to1_count"],
            "preserved_top_level_defs_inductives_ends": len(sol_defs),
            "zero_structure_declarations": True,
            "max_numeric_literal": 160,
            "palomar_ci_derived_digests": dig,
        },
        "freeze_lock_445": {
            "file": LOCK_445_NAME,
            "sha256": sha256_file(lock_path),
            "mode_octal": "0444",
        },
        "collimator_v44_and_mutant_audit": {
            "forbidden_tokens_found": 0,
            "with_position_semicolon_hazards": 0,
            "tactic_let_semicolon_hazards": 0,
            "live_mutants_tested": len(mutant_kills),
            "live_mutants_killed": len(mutant_kills),
            "mutant_results": mutant_kills,
        },
        "zero_tolerance_subtraction_rational_cross_oracle": {
            "total_instances_verified": total_oracle_cases,
            "false_certificates": 0,
            "pillar1_coupled_trapezoid": p1_stats,
            "pillar2_pairwise_gram_and_exact_theta": p2_stats,
            "pillar3_integer_apollonius_discriminant": p3_stats,
        },
    }

    with open(receipt_path, "wb") as rf:
        rf.write((json.dumps(receipt, indent=2) + "\n").encode("utf-8"))

    print(
        f"[W142.1R4 PASS] 444_.lean ({lock['target_lean_lines']}L, {lock['target_lean_bytes']}B, "
        f"{lock['theorem_count']} thms), {len(PINNED_UNTOUCHED_ARTIFACTS)}/36 untouched pins, "
        f"15/15 mutants killed, {total_oracle_cases}/4048 exact rational/integer oracle checks!"
    )


if __name__ == "__main__":
    main()
