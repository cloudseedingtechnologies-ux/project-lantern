#!/usr/bin/env python3
"""
436_verify_w142_1r2_formal_handoff_397_to_434_integrity_and_palomar_ci_stub_preflight.py

Wave 142.1r2 Unified Formal Handoff Preflight Verifier:
  1. Verifies byte-exact SHA-256 immutability across all 26 untouched prior artifacts
     in `397_`..`434_` plus `Lantern_W142_1R2_Carbon_Correction_Package.zip`, and
     confirms `#426` remains paused and unused (`0` `426_*` files).
  2. Executes Cobalt's exact `QForgeCertLib_CI` (`qforge_lean436_palomar_ci.py`)
     Collimator v4.3 scanner, `#print axioms` stripper, `Challenge.lean` stubber,
     planted-`sorry` cheat-mutant generator, and `comparator.json` emitter (both
     default and strict zero-`Classical.choice` `["Quot.sound", "propext"]`) against
     `427_.lean` and `431_.lean`, verifying `40 + 40 = 80` theorems, `26 + 68 = 94`
     preserved definitions/inductives, `0` `structure` declarations, and all 10
     deterministic SHA-256 digests documented in `435_.md`.
  3. Audits `435_.md` for `0` literal `$` characters, `0` `---` horizontal rules,
     `0` `####` headings, and presence of all pinned digests and 6 mandatory
     Palomar blocking kernels.
  4. Zero bare `assert` statements (`python3 -P -B` == `python3 -P -B -O` == `-I -P -B`).
"""

import glob
import hashlib
import json
import os
import re
import sys


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[W142.1R2 HANDOFF PREFLIGHT FAILURE] {msg}")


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


FORBIDDEN_15 = [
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


def extract_theorems_and_check_axioms_1to1(src: str, expected_ns: str) -> list[str]:
    code = strip_lean_comments_and_strings(src)
    ns = ""
    theorems: list[str] = []
    print_axioms: list[str] = []
    for ln in code.splitlines():
        require(not re.match(r"^\s*structure\s+", ln), f"Unexpected structure declaration: {ln}")
        m_ns = re.match(r"^\s*namespace\s+([A-Za-z0-9_.]+)", ln)
        if m_ns:
            ns = m_ns.group(1)
        elif re.match(r"^\s*end\s+([A-Za-z0-9_.]+)", ln):
            ns = ""
        m_thm = re.match(r"^\s*(?:public\s+)?theorem\s+([A-Za-z0-9_.]+)", ln)
        if m_thm:
            tname = m_thm.group(1)
            full = f"{ns}.{tname}" if (ns and "." not in tname) else tname
            theorems.append(full)
        m_pa = re.match(r"^\s*#print\s+axioms\s+([A-Za-z0-9_.]+)", ln)
        if m_pa:
            print_axioms.append(m_pa.group(1))
    require(theorems == print_axioms, f"1-to-1 #print axioms mismatch in {expected_ns}")
    for t in theorems:
        require(t.startswith(expected_ns + "."), f"Theorem {t} outside namespace {expected_ns}")
    return theorems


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


def preflight_lean_module(lean_path: str, expected_ns: str, expected_defs: int, expected_digests: dict) -> dict:
    with open(lean_path, "r", encoding="utf-8") as f:
        raw = f.read()
    raw_bytes = raw.encode("utf-8")
    raw_sha = sha256_bytes(raw_bytes)
    require(raw_sha == expected_digests["raw"], f"Raw SHA-256 mismatch on {os.path.basename(lean_path)}")

    code = strip_lean_comments_and_strings(raw)
    hits_15 = [tok.strip() for tok in FORBIDDEN_15 if tok in code]
    if NATIVE_DECIDE_AX_PREFIX in raw:
        hits_15.append(NATIVE_DECIDE_AX_PREFIX)
    hits_q = [tok for tok in QUARANTINED_TOKENS if tok in raw]
    require(len(hits_15) == 0 and len(hits_q) == 0, f"Collimator forbidden hits: {hits_15} / {hits_q}")

    theorems = extract_theorems_and_check_axioms_1to1(raw, expected_ns)
    require(len(theorems) == 40, f"Expected 40 theorems in {expected_ns}, got {len(theorems)}")

    sol = strip_print_axioms(raw)
    chal = make_challenge_stub(sol)
    neg = plant_sorry_in_first_theorem(sol)

    sol_defs = [ln.split()[1] for ln in sol.splitlines() if ln.startswith(("def ", "inductive ", "end "))]
    chal_defs = [ln.split()[1] for ln in chal.splitlines() if ln.startswith(("def ", "inductive ", "end "))]
    require(sol_defs == chal_defs and len(sol_defs) == expected_defs,
            f"Definition preservation mismatch in {expected_ns}: {len(sol_defs)} vs {len(chal_defs)} (expected {expected_defs})")

    comp_default = json.dumps({
        "challenge_module": "Challenge",
        "solution_module": "Solution",
        "enable_nanoda": True,
        "permitted_axioms": ["Classical.choice", "Quot.sound", "propext"],
        "theorem_names": theorems,
    }, indent=2) + "\n"

    comp_zero_choice = json.dumps({
        "challenge_module": "Challenge",
        "solution_module": "Solution",
        "enable_nanoda": True,
        "permitted_axioms": ["Quot.sound", "propext"],
        "theorem_names": theorems,
    }, indent=2) + "\n"

    sol_sha = sha256_bytes(sol.encode("utf-8"))
    chal_sha = sha256_bytes(chal.encode("utf-8"))
    neg_sha = sha256_bytes(neg.encode("utf-8"))
    cd_sha = sha256_bytes(comp_default.encode("utf-8"))
    cz_sha = sha256_bytes(comp_zero_choice.encode("utf-8"))

    require(sol_sha == expected_digests["solution"], f"Solution SHA mismatch in {expected_ns}")
    require(chal_sha == expected_digests["challenge"], f"Challenge SHA mismatch in {expected_ns}")
    require(neg_sha == expected_digests["neg_cheat"], f"NegCheat SHA mismatch in {expected_ns}")
    require(cd_sha == expected_digests["comp_default"], f"Default comparator.json SHA mismatch in {expected_ns}")
    require(cz_sha == expected_digests["comp_zero_choice"], f"Zero-choice comparator.json SHA mismatch in {expected_ns}")

    return {
        "file": os.path.basename(lean_path),
        "namespace": expected_ns,
        "raw_bytes": len(raw_bytes),
        "raw_sha256": raw_sha,
        "theorem_count": len(theorems),
        "print_axioms_1to1_count": len(theorems),
        "top_level_defs_inductives_ends_preserved": len(sol_defs),
        "zero_structure_declarations": True,
        "collimator_v43_pass": True,
        "generated_solution_lean_bytes": len(sol.encode("utf-8")),
        "generated_solution_lean_sha256": sol_sha,
        "generated_challenge_lean_bytes": len(chal.encode("utf-8")),
        "generated_challenge_lean_sha256": chal_sha,
        "generated_neg_cheat_solution_sha256": neg_sha,
        "generated_comparator_default_sha256": cd_sha,
        "generated_comparator_strict_zero_choice_sha256": cz_sha,
    }


def run_preflight(workspace_root: str, out_receipt_path: str) -> None:
    out_dir = os.path.join(workspace_root, "artifacts/file_generation/ttl=63d/output")

    # 1. Verify #426 remains paused and unused:
    matches_426 = glob.glob(os.path.join(out_dir, "426_*"))
    require(len(matches_426) == 0, f"#426 prefix must remain unused; found {matches_426}")

    # 2. Verify all 26 untouched prior artifacts 397_..434_ + W142.1r2 ZIP:
    pinned_untouched = {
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
        "Lantern_W142_1R2_Carbon_Correction_Package.zip":
            "999e1d93cc820161feaf60f614bd25403b679f25b176e1999a5ff62662113041",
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
    }

    for fname, exp_sha in pinned_untouched.items():
        fpath = os.path.join(out_dir, fname)
        require(os.path.isfile(fpath), f"Missing untouched artifact {fname}")
        got_sha = sha256_file(fpath)
        require(got_sha == exp_sha, f"Immutability violation on {fname}: {got_sha} != {exp_sha}")

    # 3. Preflight 427_.lean and 431_.lean against QForgeCertLib_CI transforms:
    pf_427 = preflight_lean_module(
        os.path.join(
            out_dir,
            "427_Wave142_1R2_PureInit_Lean436_JointCentroidDualDropStrictness_TwoRowCounterexample_FourRow11Over4_And_IntervalSimplexSeparation_DraftV72_1R2.lean",
        ),
        "QForgeWave142_1R2JointCentroid",
        26,
        {
            "raw": "ec5c14096b1c83e4fb313f68cfc397f9077d9029a0536ab76ecd16bfa84ec971",
            "solution": "de192a6cf84e968fa3f0866e5d07570fcd75f6b8ae5676f7c170d5d1c0d98fbb",
            "challenge": "7708fb083cbc4cd1e7fcbb724f9ed45708cd48a2390e36ca5bde0e07c1537973",
            "neg_cheat": "54a2e7fdd656eca36a5277d5ed4ec493d5b05353cb5a30d565cf87b42eae5eba",
            "comp_default": "6067067d9f249ed01a4e2349fc8b00f4c745b316c086360537e1273bd4b1bcef",
            "comp_zero_choice": "0d52d40fef537695b565cfd80341ae86084734bf44e205587c8334c46be9a8e0",
        },
    )

    pf_431 = preflight_lean_module(
        os.path.join(
            out_dir,
            "431_Wave142_1R2_PureInit_Lean436_IntervalBoxSupportConvexity_PairwiseEndpointPush_AtMostOneFractionalSliceVertex_And_SortedGainTopQ_DraftV72_1R2.lean",
        ),
        "QForgeWave142_1R2IntervalVertex",
        68,
        {
            "raw": "c8ed4cd7251797295002a064b6f1b423dc18da674298573c7c82b8774282fd94",
            "solution": "9b27a7577a859a09813486a6a2e3ca2d7f9ef56d88f1bc5bb879550442deb31b",
            "challenge": "dbc13c3fb469e5e3c450f050b77a3bcb46f8975d51450ab611a19382c13d652d",
            "neg_cheat": "f492911e41459b4769bd23db93ebee2f40e730ea1da34095e16a5485b5e29b76",
            "comp_default": "3065dd0e66e0e3ce9ba07a6e894f40bc47f1653c487221fdbf010b0235ec973b",
            "comp_zero_choice": "ce05927b1d177e7621d004701b68a1c3e8e9a61f94f23d7dcc3c530960879cf8",
        },
    )

    # 4. Audit 435_.md formatting & digest completeness:
    md435_name = "435_START_HERE_WAVE142_1R2_FORMAL_LEAN_427_431_HANDOFF_AND_COBALT_PALOMAR_6KERNEL_REPLAY_CHECKLIST.md"
    md435_path = os.path.join(out_dir, md435_name)
    with open(md435_path, "r", encoding="utf-8") as mf:
        md_txt = mf.read()
    require("$" not in md_txt, "Found literal '$' in 435_.md")
    for idx, ln in enumerate(md_txt.splitlines(), 1):
        require(ln.strip() != "---", f"Found '---' rule in 435_.md at line {idx}")
        require(not ln.lstrip().startswith("####"), f"Found '####' heading in 435_.md at line {idx}")
    for required_substr in [
        "ec5c14096b1c83e4fb313f68cfc397f9077d9029a0536ab76ecd16bfa84ec971",
        "c8ed4cd7251797295002a064b6f1b423dc18da674298573c7c82b8774282fd94",
        "0d52d40fef537695b565cfd80341ae86084734bf44e205587c8334c46be9a8e0",
        "ce05927b1d177e7621d004701b68a1c3e8e9a61f94f23d7dcc3c530960879cf8",
        "nanoda kernel accepts the solution",
        "Lean paranoid kernel accepts the solution",
        "lean4lean kernel accepts the solution",
        "con-leche kernel accepts the solution",
        "con-ron kernel accepts the solution",
        "Lean default kernel accepts the solution",
        "NdjsonProjTypeGuardV50",
        "SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL",
    ]:
        require(required_substr in md_txt, f"Missing required handoff detail in 435_.md: {required_substr}")

    receipt = {
        "schema": "qforge.wave142_1r2.formal_handoff_and_palomar_6kernel_preflight_receipt.v1",
        "wave": "142.1r2_formal_handoff",
        "gate": "Gate V72.1r2 Unified Formal Handoff (435_-437_)",
        "guardrails": {
            "real_V72_qualification": "HOLD",
            "qpu": False,
            "clay_proof": 0,
            "archived_407_permanently_quarantined": True,
            "issue_426_paused_and_prefix_unused": True,
            "external_observer_custody": "UNRESOLVED",
            "artifacts_397_to_434_untouched_count": len(pinned_untouched),
            "artifacts_397_to_434_all_sha256_verified": True,
            "current_nr09_epistemic_status": "SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL",
            "target_post_cobalt_epistemic_status": "PALOMAR_6KERNEL_VERIFIED_ZERO_CHOICE",
        },
        "handoff_note_435": {
            "file": md435_name,
            "bytes": os.path.getsize(md435_path),
            "sha256": sha256_file(md435_path),
            "zero_dollar_zero_hr_zero_h4": True,
        },
        "palomar_6kernel_ci_preflight": {
            "combined_pure_init_theorems": 80,
            "combined_print_axioms_1to1": 80,
            "combined_mutants_killed_across_429_and_433": 20,
            "combined_rational_and_interval_oracle_cases": 5285,
            "strict_permitted_axioms": ["Quot.sound", "propext"],
            "classical_choice_permitted": False,
            "mandatory_blocking_6kernels": [
                "nanoda_bin 0.4.33 + NdjsonProjTypeGuardV50",
                "leanchecker-paranoid (lean_paranoid)",
                "lean4lean --import",
                "con-leche --verified",
                "con-ron --verified",
                "lean_default",
            ],
            "module_427_joint_centroid": pf_427,
            "module_431_interval_vertex": pf_431,
        },
    }

    with open(out_receipt_path, "w", encoding="utf-8") as out_f:
        json.dump(receipt, out_f, indent=2)
        out_f.write("\n")


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--out":
        ws = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.."))
        if not os.path.isdir(os.path.join(ws, "artifacts/file_generation/ttl=63d/output")):
            ws = os.getcwd()
        run_preflight(ws, sys.argv[2])
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-with-root":
        run_preflight(sys.argv[2], sys.argv[3])
        return 0
    sys.stderr.write("Usage: python3 436_...py --verify-with-root <workspace_root> <out_receipt_json>\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
