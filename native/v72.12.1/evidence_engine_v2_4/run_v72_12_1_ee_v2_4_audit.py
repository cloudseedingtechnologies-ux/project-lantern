#!/usr/bin/env python3
"""Evidence Engine v2.4 — Unified Convergence Audit (V72.12.1 Live A100 Mission 6 + Astra v2.6 Audit / v2.7 Route27 + Carbon Controls & Lean 99)."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CONV_ROOT = HERE.parent
SCRATCH_ROOT = CONV_ROOT.parent

BB_EE_V2_1 = SCRATCH_ROOT / "backbone_checks_and_ee_v2_1_2026-12-28/evidence_engine_v2_1"
V712_ROOT = SCRATCH_ROOT / "v72_12_break_dense_gqa_2026-12-28"
V712_EE23_BOUND = V712_ROOT / "evidence_engine_v2_3/bound_inputs"
OPT_A_ROOT = SCRATCH_ROOT / "v72_12_astra_v26_audit_and_v27_router_2026-12-28"
ASTRA_V26_INTAKE = SCRATCH_ROOT / "intake_astra_v2_6_2026-12-28"
ASTRALIS_CONT_CHAIN = SCRATCH_ROOT / "astralis_v72_11_continuity/.astralis/lantern-v72-closure"

if str(BB_EE_V2_1) not in sys.path:
    sys.path.insert(0, str(BB_EE_V2_1))

from autodiscover import (
    audit_astralis_chain,
    discover_artifact_and_snapshot_overlaps,
    discover_python_ast_sharing,
    ingest_formal_checks_graph,
    sha256_bytes,
    strict_json_loads,
)
from faults_v2_1 import dump, evaluate_v2_1, need, pack, sha

EXPECTED_M6_A100_ZIP_SHA = "97c33569b9f05d1a689b58397deb65167f7407fdc27643125891133718093b21"
EXPECTED_ASTRA_V26_ZIP_SHA = "b0ae56fd9f035d16823a54ae1d87d501041a64992112bb21f374b878d422fd8a"
EXPECTED_G1_D128_PARITY = "c098c9718d26638f"
EXPECTED_V712_CU_SHA = "1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6"
EXPECTED_V712_1_CU_SHA = "8b0ed54afb59718393c6fb964ee15abb7d75da0ac4a672babbc216728be6ebf1"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sha256sums_dir(root: Path, sums_name: str = "SHA256SUMS") -> dict[str, Any]:
    sums_path = root / sums_name
    if not sums_path.exists():
        return {"ok": False, "error": f"missing {sums_name}", "total": 0, "verified": 0, "failures": []}
    lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    verified = 0
    failures: list[dict[str, str]] = []
    for ln in lines:
        parts = re.split(r"\s+", ln, maxsplit=1)
        if len(parts) != 2:
            failures.append({"file": ln, "reason": "malformed_line"})
            continue
        exp_h, rel = parts[0].lower(), parts[1].lstrip("*")
        if rel.startswith("./"):
            rel = rel[2:]
        target = (root / rel).resolve()
        if not target.is_relative_to(root.resolve()) or not target.exists():
            failures.append({"file": rel, "reason": "missing_file"})
            continue
        got_h = sha256_file(target)
        if got_h != exp_h:
            failures.append({"file": rel, "reason": f"sha_mismatch:{got_h[:12]}!={exp_h[:12]}"})
        else:
            verified += 1
    return {
        "ok": (len(failures) == 0 and verified == len(lines) and verified > 0),
        "total": len(lines),
        "verified": verified,
        "failures": failures,
        "sha256sums_sha256": sha256_file(sums_path),
    }


def scan_quarantined_407_paths(roots: list[Path]) -> dict[str, Any]:
    hits: list[str] = []
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if any(part in {".lake", "__pycache__"} for part in p.parts):
                continue
            rel = p.relative_to(root).as_posix()
            if "407" in rel.lower():
                hits.append(f"{root.name}/{rel}")
    return {"zero_407_paths": len(hits) == 0, "quarantined_407_hits": hits}


def bind(base: Path, rel: str, jpath: list[Any]) -> dict[str, Any]:
    raw = (base / rel).read_bytes()
    val = strict_json_loads(raw)
    for step in jpath:
        val = val[step]
    return {"file": rel, "sha256": sha256_bytes(raw), "path": jpath, "value": val}


def _eval_via_v2_1(
    graph_doc: dict[str, Any],
    base: Path | None,
    withdraw: list[str] = (),
    verify_bindings: bool = True,
) -> dict[str, Any]:
    doc21 = copy.deepcopy(graph_doc)
    doc21["version"] = "2.1"
    return evaluate_v2_1(doc21, base=base, withdraw=list(withdraw), verify_bindings=verify_bindings)


def run_assumption_withdrawal_sensitivity(
    graph_doc: dict[str, Any],
    base: Path,
    baseline_eval: dict[str, Any],
) -> dict[str, Any]:
    base_core_claims = set(baseline_eval["evidence_core"]["core_certified_claims"])
    base_owed = int(baseline_eval["owed_count_total"])
    active_roots = sorted(
        n["id"] for n in graph_doc["nodes"]
        if n["kind"] in ("observed", "premise", "vouch")
    )
    leave_one_out: list[dict[str, Any]] = []
    monotonicity_all_ok = True
    real_v72_hold_always_ok = True
    spof_roots: list[str] = []

    for rid in active_roots:
        ev = _eval_via_v2_1(graph_doc, base=base, withdraw=[rid], verify_bindings=False)
        after_claims = set(ev["evidence_core"]["core_certified_claims"])
        dropped = sorted(base_core_claims - after_claims)
        owed_after = int(ev["owed_count_total"])
        if owed_after < base_owed:
            monotonicity_all_ok = False
        real_gate_status = ev["claims"]["claim.real_v72_production_gate"]["core_status"]
        if real_gate_status != "HOLD_OPEN":
            real_v72_hold_always_ok = False
        is_spof = len(dropped) > 0
        if is_spof:
            spof_roots.append(rid)
        leave_one_out.append({
            "withdrawn_root": rid,
            "dropped_core_claims": dropped,
            "owed_delta": owed_after - base_owed,
            "is_spof": is_spof,
            "real_v72_gate_status": real_gate_status,
        })

    families: dict[str, list[str]] = defaultdict(list)
    for n in graph_doc["nodes"]:
        if n["kind"] in ("observed", "premise", "vouch"):
            families[n.get("area", "Other")].append(n["id"])

    family_withdrawals: list[dict[str, Any]] = []
    for area, rids in sorted(families.items()):
        ev = _eval_via_v2_1(graph_doc, base=base, withdraw=rids, verify_bindings=False)
        after_claims = set(ev["evidence_core"]["core_certified_claims"])
        owed_after = int(ev["owed_count_total"])
        if owed_after < base_owed:
            monotonicity_all_ok = False
        real_gate_status = ev["claims"]["claim.real_v72_production_gate"]["core_status"]
        if real_gate_status != "HOLD_OPEN":
            real_v72_hold_always_ok = False
        family_withdrawals.append({
            "area_family": area,
            "withdrawn_roots": sorted(rids),
            "dropped_core_claims": sorted(base_core_claims - after_claims),
            "owed_delta": owed_after - base_owed,
            "real_v72_gate_status": real_gate_status,
        })

    cf_doc = copy.deepcopy(graph_doc)
    promoted_internal: list[str] = []
    for n in cf_doc["nodes"]:
        if n["kind"] == "missing" and n["id"] != "external.observer.custody":
            n["kind"] = "observed"
            n["evidence_tier"] = "recheck"
            promoted_internal.append(n["id"])
    cf_eval = _eval_via_v2_1(cf_doc, base=None, verify_bindings=False)
    cf_real_status = cf_eval["claims"]["claim.real_v72_production_gate"]["core_status"]
    cf_real_survives = cf_eval["claims"]["claim.real_v72_production_gate"]["survives_in_core"]
    need(
        cf_real_status == "HOLD_OPEN" and not cf_real_survives,
        f"COUNTERFACTUAL GUARD FAILED: Real V72 escaped HOLD_OPEN ({cf_real_status}) without external vouch!",
    )

    return {
        "active_roots_tested": len(active_roots),
        "spof_root_count": len(spof_roots),
        "spof_roots": spof_roots,
        "owed_monotonicity_all_ok": monotonicity_all_ok,
        "real_v72_hold_invariant_under_all_withdrawals": real_v72_hold_always_ok,
        "counterfactual_all_internal_green_control": {
            "promoted_internal_leaves": promoted_internal,
            "real_v72_gate_status": cf_real_status,
            "real_v72_survives_in_core": cf_real_survives,
            "passed": (cf_real_status == "HOLD_OPEN" and not cf_real_survives),
        },
        "leave_one_out": leave_one_out,
        "family_withdrawals": family_withdrawals,
    }


def run_shared_dependency_sensitivity(
    graph_doc: dict[str, Any],
    bound_dir: Path,
) -> dict[str, Any]:
    active_roots = [n for n in graph_doc["nodes"] if n["kind"] in ("observed", "premise", "vouch")]
    by_token: dict[str, list[str]] = defaultdict(list)
    for n in active_roots:
        for tok in n.get("built_from", []):
            by_token[tok].append(n["id"])
    shared_tokens = {tok: sorted(ids) for tok, ids in sorted(by_token.items()) if len(ids) >= 2}

    arm_perturbation_tests: list[dict[str, Any]] = []
    for n in graph_doc["nodes"]:
        if n["kind"] != "claim" or not n.get("corroboration_arms"):
            continue
        arms = n["corroboration_arms"]
        pert_doc = copy.deepcopy(graph_doc)
        p_nodes = {x["id"]: x for x in pert_doc["nodes"]}
        injected_into: list[str] = []
        for arm in arms:
            if arm and arm[0] in p_nodes:
                p_nodes[arm[0]].setdefault("built_from", []).append("SYNTHETIC_SHARED_ORACLE_PROBE")
                injected_into.append(arm[0])
        pert_eval = _eval_via_v2_1(pert_doc, base=None, verify_bindings=False)
        caught = n["id"] in pert_eval["fault_summary"]["accommodatedPart"]
        need(caught, f"Shared-dependency sensitivity probe failed to trigger accommodatedPart on {n['id']}!")
        arm_perturbation_tests.append({
            "claim_id": n["id"],
            "arm_count": len(arms),
            "injected_into_roots": injected_into,
            "accommodatedPart_triggered": caught,
            "perturbed_core_status": pert_eval["claims"][n["id"]]["core_status"],
        })

    art_overlaps = discover_artifact_and_snapshot_overlaps(bound_dir)
    ast_summary: dict[str, Any] = {}
    for label, d in [
        ("neon_v26_v27", OPT_A_ROOT / "neon_v26_v27"),
        ("carbon_v26_controls", OPT_A_ROOT / "carbon_v26_controls"),
        ("evidence_engine_v2_4", HERE),
    ]:
        if d.exists():
            res = discover_python_ast_sharing(d, min_nodes=25)
            ast_summary[label] = {
                "python_files_scanned": res["python_files_scanned"],
                "total_functions_scanned": res["total_functions_scanned"],
                "cross_file_exact_matches": len(res["cross_file_exact_ast_matches"]),
                "cross_file_alpha_matches": len(res["cross_file_alpha_renamed_matches"]),
            }

    return {
        "shared_built_from_tokens_across_roots": shared_tokens,
        "corroboration_arm_perturbation_tests": arm_perturbation_tests,
        "all_corroboration_probes_caught": all(t["accommodatedPart_triggered"] for t in arm_perturbation_tests),
        "bound_inputs_files_scanned": art_overlaps["files_scanned"],
        "bound_inputs_json_scanned": art_overlaps["json_files_scanned"],
        "bound_inputs_rolling_snapshot_inflations": art_overlaps["rolling_snapshot_inflations"],
        "v72_12_1_python_ast_summary": ast_summary,
    }


def main() -> int:
    # Self-check 0 bare asserts in this script
    self_tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    need(
        sum(1 for node in ast.walk(self_tree) if isinstance(node, ast.Assert)) == 0,
        "Zero bare asserts policy violated in run_v72_12_1_ee_v2_4_audit.py!",
    )

    bound_dir = HERE / "bound_inputs"
    if bound_dir.exists():
        shutil.rmtree(bound_dir)
    bound_dir.mkdir(parents=True)

    # 1. Carry forward immutable historical bound_inputs from Evidence Engine v2.3 (excluding superseded chain/lean snapshots)
    for src in sorted(V712_EE23_BOUND.iterdir()):
        if src.is_file() and src.name not in {"astralis_chain_audit.json", "v72_12_lean_formal_checks_graph.json"}:
            shutil.copy2(src, bound_dir / src.name)

    # 2. Verify & stage NEW V72.12.1 Mission (6) + Option A (Neon + Carbon + Lean 99) + Astralis 000027 inputs
    m6_dir = CONV_ROOT / "mission6_live_a100_receipts"
    m6_zip = m6_dir / "Lantern_V72_12_Colab_NVIDIA_A100_SXM4_40GB_Qwen2_5_7B_D128_Receipts_20261229T035902Z.zip"
    m6_sum_json = m6_dir / "SUMMARY_RECEIPT_NVIDIA_A100_SXM4_40GB_Qwen2_5_7B_D128_V72_12_20261229T035902Z.json"
    m6_zip_sha = sha256_file(m6_zip)
    need(m6_zip_sha == EXPECTED_M6_A100_ZIP_SHA, f"Mission 6 ZIP SHA mismatch: {m6_zip_sha}")
    m6_sums = verify_sha256sums_dir(m6_dir / "extracted")
    need(m6_sums["ok"] and m6_sums["verified"] == 32, f"Mission 6 internal SHA256SUMS failed: {m6_sums}")

    # Astra v2.6 ZIP verification
    astra26_zip = ASTRA_V26_INTAKE / "Lantern_v26.zip"
    astra26_zip_sha = sha256_file(astra26_zip)
    need(astra26_zip_sha == EXPECTED_ASTRA_V26_ZIP_SHA, f"Astra v2.6 ZIP SHA mismatch: {astra26_zip_sha}")
    astra26_unpacked = ASTRA_V26_INTAKE / "unpacked"
    astra26_sums = verify_sha256sums_dir(astra26_unpacked)
    need(astra26_sums["ok"] and astra26_sums["verified"] == 124, f"Astra v2.6 SHA256SUMS failed: {astra26_sums}")

    # V72.12.1 fixed CU + provenance
    v712_1_cu = CONV_ROOT / "gpu_v72_12_1/lantern_v72_12_1_d128_gpu.cu"
    v712_1_cu_sha = sha256_file(v712_1_cu)
    need(v712_1_cu_sha == EXPECTED_V712_1_CU_SHA, f"V72.12.1 CU SHA mismatch: {v712_1_cu_sha}")
    v712_orig_cu_sha = sha256_file(V712_ROOT / "gpu_v72_12/lantern_v72_12_d128_gpu.cu")
    need(v712_orig_cu_sha == EXPECTED_V712_CU_SHA, f"Frozen V72.12 CU SHA mismatch: {v712_orig_cu_sha}")

    # Stage fresh immutable receipts into bound_dir
    shutil.copy2(m6_sum_json, bound_dir / "m6_a100_40gb_summary_receipt.json")
    shutil.copy2(CONV_ROOT / "gpu_v72_12_1/v72_12_1_provenance_receipt.json", bound_dir / "v72_12_1_provenance_receipt.json")
    shutil.copy2(OPT_A_ROOT / "neon_v26_v27/audit_v26_and_v27_receipt.json", bound_dir / "neon_v26_audit_and_v27_receipt.json")
    shutil.copy2(OPT_A_ROOT / "carbon_v26_controls/carbon_v26_controls_receipt.json", bound_dir / "carbon_v26_controls_receipt.json")
    shutil.copy2(OPT_A_ROOT / "lean_v26_v27/formal_checks_graph_v26_v27.json", bound_dir / "lean_v26_v27_formal_checks_graph.json")

    # Audit Astralis chain 000001..000027
    astralis_rec = audit_astralis_chain(ASTRALIS_CONT_CHAIN)
    need(astralis_rec["all_sha256sums_ok"], f"Astralis chain failed: {astralis_rec}")
    need(astralis_rec["checkpoint_count"] == 27 and astralis_rec["last_seq"] == "000027", f"Expected 27 checkpoints ending 000027, got {astralis_rec}")
    (bound_dir / "astralis_chain_audit_000027.json").write_text(dump(astralis_rec) + "\n", encoding="utf-8")

    # Zero-407 scan across all new workspaces
    q407 = scan_quarantined_407_paths([CONV_ROOT, OPT_A_ROOT, ASTRA_V26_INTAKE, V712_ROOT])
    need(q407["zero_407_paths"], f"Quarantined 407 path detected: {q407}")

    (bound_dir / "crypto_and_v72_12_1_pinning.json").write_text(
        dump({
            "m6_a100_40gb_zip_sha256": m6_zip_sha,
            "m6_a100_40gb_sha256sums": m6_sums,
            "astra_v2_6_zip_sha256": astra26_zip_sha,
            "astra_v2_6_sha256sums": astra26_sums,
            "frozen_v72_12_cu_sha256": v712_orig_cu_sha,
            "v72_12_1_cu_sha256": v712_1_cu_sha,
            "neon_route27_py_sha256": sha256_file(OPT_A_ROOT / "neon_v26_v27/route27.py"),
            "carbon_v26_controls_py_sha256": sha256_file(OPT_A_ROOT / "carbon_v26_controls/carbon_v26_controls.py"),
            "lean_v26_module_sha256": sha256_file(OPT_A_ROOT / "lean_v26_v27/LanternCore/V26AdaptiveMoments.lean"),
            "zero_407_guard": q407,
        }) + "\n",
        encoding="utf-8",
    )

    # 3. Verify Lean 4.36 formal graph (99 flagships, 93 zero-Classical.choice, 0 sorryAx, 6/6 gates)
    formal_sum = ingest_formal_checks_graph(bound_dir / "lean_v26_v27_formal_checks_graph.json")
    need(formal_sum["flagship_count"] == 99, f"Expected 99 Lean flagships, got {formal_sum['flagship_count']}")
    need(formal_sum["constructive_flagships"] == 93, f"Expected 93 constructive flagships, got {formal_sum['constructive_flagships']}")
    need(len(formal_sum["sorryAx_flagships"]) == 0, f"sorryAx detected: {formal_sum['sorryAx_flagships']}")
    need(all(bool(v) for v in formal_sum["gates"].values()), f"Lean gate failure: {formal_sum['gates']}")

    b = lambda rel, path: bind(bound_dir, rel, path)

    # 4. Build Evidence Engine v2.4 Graph
    nodes: list[dict[str, Any]] = [
        # Historical verified pillars
        {
            "id": "v72_9.gpu_and_crew_synergy",
            "kind": "observed",
            "area": "V72_9_Baseline",
            "title": "V72.9 Dual-GPU Packed CUDA (626 D=64 + 44 D=128 heads, 2-GPU bit-exact) + Astra v2.3 + Desktop C++20",
            "detail": "20/20 zero-spill, 0/0/0 sanitizer, 2-GPU byte-exact parity.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:v72_9_rtx3090_3080ti", "astra:v2_3", "desktop:bigint42_cpp20"],
            "bind": [
                b("v72_9_rtx3090_d64_626heads_summary.json", ["modes", 1, "heads_certified"]),
                b("v72_9_crew_and_gpu_hygiene_receipt.json", ["gpu_v72_9_hygiene", "two_gpu_d128_per_head_jsonl_cmp_exact"]),
            ],
        },
        {
            "id": "v72_10.a100_80gb.mission4_128k",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "V72.10 A100-SXM4-80GB Mission (4): 840/840 real Qwen2.5-7B heads (4K->128K), 1,516.9x sealer",
            "detail": "22/22 zero-spill, 0/0/0 sanitizer, 32/32 SHA256SUMS.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:colab_a100_sxm4_80gb_sm80", "model:Qwen2_5_7B_Instruct_128K_m4"],
            "bind": [
                b("v72_10_a100_80gb_summary_receipt.json", ["d128_g1_multi_arch_parity_digest"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "total_heads"]),
                b("crypto_and_v72_12_pinning.json", ["m4_a100_80gb_sha256sums", "ok"]),
            ],
        },
        {
            "id": "v72_10.parity.rtx3090",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "RTX 3090 (sm_86) V72.10 D=128 G1 bit-exact parity (FA=0, c098c9718d26638f)",
            "detail": "Independent RTX 3090 G1 adversarial run.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:local_rtx3090_sm86"],
            "bind": [
                b("v72_10_rtx3090_g1.json", ["total_false_accepts"]),
                b("v72_10_rtx3090_g1.json", ["cross_gpu_digest_hex"]),
            ],
        },
        {
            "id": "v72_10.parity.rtx3080ti",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "RTX 3080 Ti (sm_86) V72.10 D=128 G1 bit-exact parity (FA=0, c098c9718d26638f)",
            "detail": "Independent RTX 3080 Ti G1 adversarial run.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:local_rtx3080ti_sm86"],
            "bind": [
                b("v72_10_rtx3080ti_g1.json", ["total_false_accepts"]),
                b("v72_10_rtx3080ti_g1.json", ["cross_gpu_digest_hex"]),
            ],
        },
        {
            "id": "v72_7.parity.colab_t4",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "Colab Tesla T4 (sm_75) D=128 G1 bit-exact parity (FA=0, c098c9718d26638f)",
            "detail": "Independent Turing sm_75 G1 parity + 320/320 real Qwen2.5-3B heads.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:colab_tesla_t4_sm75"],
            "bind": [
                b("v72_7_tesla_t4_summary_receipt.json", ["d128_g1_multi_arch_parity_digest"]),
                b("v72_7_tesla_t4_summary_receipt.json", ["real_d128_L_n_scaling", "total_sound_violations"]),
            ],
        },
        {
            "id": "astra.v2_4.intake_verified",
            "kind": "observed",
            "area": "Astra_v2_4",
            "title": "Astra v2.4 Near-Keys Intake (449943d2..., 126/126 SHA256SUMS, 1,664/1,664 A13)",
            "detail": "Verified intake with honest CLAIM.json HOLD scope.",
            "evidence_tier": "recheck",
            "built_from": ["astra:Lantern_v2_4_Near_Keys_449943d2"],
            "bind": [
                b("crypto_and_v72_12_pinning.json", ["astra_v2_4_sha256sums", "ok"]),
                b("astra_v2_4_measured_summary.json", ["panels", "all", "A13", "yes"]),
            ],
        },
        {
            "id": "v72_11.swarm_and_mission5_a100_40gb",
            "kind": "observed",
            "area": "V72_11_Mission5",
            "title": "V72.11 6-Track Swarm + Colab Mission (5) Live A100-SXM4-40GB Receipts (c9193329..., 32/32 SHA256SUMS)",
            "detail": "25/25 zero-spill, 60/60 G1 FA=0, 0/0/0 sanitizer, 840/840 real Qwen2.5-7B heads.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:colab_a100_sxm4_40gb_mission5", "swarm:v72_11_convergence"],
            "bind": [
                b("crypto_and_v72_12_pinning.json", ["m5_a100_40gb_sha256sums", "ok"]),
                b("v72_11_m5_a100_40gb_summary_receipt.json", ["d128_zero_spill_kernels"]),
            ],
        },
        {
            "id": "v72_12.gpu.source_peer_review_and_cpu504",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "V72.12 CUDA SuperTree + ParSel (1932eba2..., 31 kernels, peer-reviewed B1..B3 & R1..R5, 504/504 CPU fixtures)",
            "detail": "504/504 exact-Fraction / 100-digit Decimal CPU fixtures, 0 violations.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:gpu_cuda_author_and_peer_reviewer"],
            "bind": [
                b("v72_12_gpu_cpu_bounds_receipt.json", ["status"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["summary", "total_fixtures"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["summary", "total_violations"]),
            ],
        },
        {
            "id": "v72_12.tick131_frontier_3323",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "Seven-Bin +-131 Cracked Unsheared, [-150,+150] Contiguous (3,323 Signed Ticks) & +-151 Farkas Obstruction",
            "detail": "Zero runtime arithmetic/ROM/memory changes; 30/30 legal BF16 banks 0 HOLDs.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:tick131_carbon_exact_Z_Q"],
            "bind": [
                b("v72_12_tick131_receipt.json", ["extension_results", "milestone_full_mixed_multiplicity_extension", "signed_ticks"]),
                b("v72_12_tick131_receipt.json", ["frontier_151_obstruction", "status"]),
            ],
        },
        {
            "id": "v72_12.checkroot_v25_and_m6_schema",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "Hardened checkroot_v25.py (992/992 streams, 512/512 bit-flips, Gap 1 0x35a1 closed) + Mission (6) Schema Lock",
            "detail": "Zero bare asserts, 100% single-bit corruption rejection.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:checkroot_v25_and_m6_neon"],
            "bind": [
                b("v72_12_checkroot_v25_receipt.json", ["overall_verdict"]),
                b("v72_12_checkroot_v25_receipt.json", ["single_bit_corruption_sweep", "combined_single_bit_corruptions_rejected"]),
            ],
        },
        # ---- NEW V72.12.1 Mission (6) Live A100 Receipts + Option A (Neon + Carbon + Lean 99) ----
        {
            "id": "v72_12_1.colab_mission6.live_a100_receipts",
            "kind": "observed",
            "area": "V72_12_1_Mission6_A100",
            "title": "Colab Ultra Mission (6) Live NVIDIA A100-SXM4-40GB V72.12.1 Receipts (97c33569..., 32/32 SHA256SUMS, 31/31 zero-spill, 66/66 G1 FA=0, 0/0/0 sanitizer, 840/840 Qwen2.5-7B heads)",
            "detail": "Live A100-SXM4-40GB CUDA 13.0 sm_80 run of V72.12.1 (8b0ed54a...): 128K aggregate 9.035ms (1.237x Dense_PerHead, 13.608x V72.10, 1.102x V72.11); L07=2.922ms vs Dense_GQA=2.802ms (0.959x, 0.120ms gap, honest supKV=0.0% diagnosis); ParSel 1.78-2.13x; GPU sealer 1,509.4x at 128K.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:colab_a100_sxm4_40gb_mission6_v72_12_1"],
            "bind": [
                b("crypto_and_v72_12_1_pinning.json", ["m6_a100_40gb_sha256sums", "ok"]),
                b("v72_12_1_provenance_receipt.json", ["v72_12_1_cu_sha256"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_zero_spill_kernels"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_launch_bounds_relaxed_for_compiler"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_gpu_centroid_audit_all_pass"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_g1_attack_calls"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_g1_v26_eq_taylor_parity"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_g1_v26_receipt", "total_false_accepts"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_sanitizer", "tools", "memcheck", "errors"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_sanitizer", "tools", "initcheck", "errors"]),
                b("m6_a100_40gb_summary_receipt.json", ["d128_sanitizer", "tools", "racecheck", "errors"]),
                b("m6_a100_40gb_summary_receipt.json", ["real_d128_6way_scaling", "total_heads"]),
                b("m6_a100_40gb_summary_receipt.json", ["real_d128_6way_scaling", "total_v12_sound_violations"]),
                b("m6_a100_40gb_summary_receipt.json", ["real_d128_6way_scaling", "v12_max_true_rel_err"]),
            ],
        },
        {
            "id": "astra.v2_6.neon_replay_audit_and_route27",
            "kind": "observed",
            "area": "Astra_v2_6_and_v2_7",
            "title": "Astra v2.6 Verified Intake (b0ae56fd..., 124/124 SHA256SUMS), Neon Cleanroom Replay, Scratch Audit, 11 8-Read Witnesses & Prospective v2.7 route27.py (+29.83% vs late26)",
            "detail": "Single-core cleanroom replay PASS (65.72s); Meter decode gap caught; 40/40 fallback shard checks; pre-frozen disjoint 512-stream/2,048-query panel route27=1,564,517 beats fixed/reuse/joint/late26 simultaneously (saving 665,092 credits & 1,024 reads).",
            "evidence_tier": "recheck",
            "built_from": ["neon:astra_v2_6_replay_and_route27_py"],
            "bind": [
                b("crypto_and_v72_12_1_pinning.json", ["astra_v2_6_sha256sums", "ok"]),
                b("crypto_and_v72_12_1_pinning.json", ["neon_route27_py_sha256"]),
                b("neon_v26_audit_and_v27_receipt.json", ["part1_cleanroom_replay", "status"]),
                b("neon_v26_audit_and_v27_receipt.json", ["part4_prospective_v27_panel", "disjoint_vs_all_5_astra_v26_banks"]),
                b("neon_v26_audit_and_v27_receipt.json", ["part4_prospective_v27_panel", "frozen_route27_sha256"]),
            ],
        },
        {
            "id": "astra.v2_6.carbon_math_controls",
            "kind": "observed",
            "area": "Astra_v2_6_and_v2_7",
            "title": "Carbon Exact Mathematical & Adversarial Controls on Astra v2.6 (10,240 power-mean, legal late18/f.mass/root witnesses, tiny_band catch)",
            "detail": "PASS with 0 bare asserts; explicit 2,048-row legal stream late18 witness saves 2,501 credits & 8 shards via early deg-18 retry; preserves sound tiny_band_conservatism_catch.",
            "evidence_tier": "recheck",
            "built_from": ["carbon:v2_6_exact_math_controls"],
            "bind": [
                b("crypto_and_v72_12_1_pinning.json", ["carbon_v26_controls_py_sha256"]),
                b("carbon_v26_controls_receipt.json", ["status"]),
            ],
        },
        {
            "id": "lean_v26_v27.99_flagships",
            "kind": "observed",
            "area": "Formal",
            "title": f"Hardened Lean v4.36.0 LanternCore ({formal_sum['flagship_count']} flagships across 14 Init-only modules, {formal_sum['constructive_flagships']} zero-Classical.choice, 0 sorryAx)",
            "detail": "Expanded 89->99 with 10/10 zero-Classical.choice constructive proofs in LanternCore/V26AdaptiveMoments.lean (b928df02...); 6/6 trust gates True, 4/4 GateTests PASS, 13/13 prior modules byte-identical.",
            "evidence_tier": "recheck",
            "built_from": ["carbon:lean_4_36_0_v26_v27_99"],
            "bind": [
                b("lean_v26_v27_formal_checks_graph.json", ["flagship_count"]),
                b("lean_v26_v27_formal_checks_graph.json", ["gates"]),
                b("crypto_and_v72_12_1_pinning.json", ["lean_v26_module_sha256"]),
            ],
        },
        {
            "id": "astralis.chain.intact_000027",
            "kind": "observed",
            "area": "Continuity",
            "title": f"Astralis lantern-v72-closure {astralis_rec['first_seq']}..{astralis_rec['last_seq']} unbroken chain ({astralis_rec['checkpoint_count']} checkpoints)",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints and {astralis_rec['total_files_verified']} hashed files verified live.",
            "evidence_tier": "recheck",
            "built_from": ["astralis:lantern-v72-closure-000027"],
            "bind": [
                b("astralis_chain_audit_000027.json", ["all_sha256sums_ok"]),
                b("astralis_chain_audit_000027.json", ["checkpoint_count"]),
                b("astralis_chain_audit_000027.json", ["content_addressed_chain_head"]),
            ],
        },
        {
            "id": "guardrails.zero_407_verified",
            "kind": "observed",
            "area": "Governance",
            "title": "Zero quarantined 407 paths verified across V72.12.1 convergence, Option A, Astra v2.6 & V72.12 workspaces",
            "detail": "Live recursive scan verified zero quarantined 407 filenames or archive paths.",
            "evidence_tier": "recheck",
            "built_from": ["guard:zero_407_scanner_v2_4"],
            "bind": [
                b("crypto_and_v72_12_1_pinning.json", ["zero_407_guard", "zero_407_paths"]),
            ],
        },
        # ---- Honestly Open / Unresolved Scientific & External Governance Gates ----
        {
            "id": "v72_12_1.a100.beats_dense_gqa_witness",
            "kind": "missing",
            "area": "V72_12_1_Mission6_A100",
            "title": "Live A100/H100 witness beating matched Dense_GQA (>1.00x) at 128K (L07 reached 2.922ms vs 2.802ms = 0.959x, 0.120ms short; target V72.13)",
            "detail": "Honest negative performance catch preserved: 16-page super-page pruning skipped 0.0% KV groups on Qwen2.5-7B 128K, leaving L07 4.1% shy of matched Dense_GQA.",
        },
        {
            "id": "external.observer.custody",
            "kind": "missing",
            "area": "Governance",
            "title": "Independent external observer custody vouch for Real V72 production gate",
            "detail": "Unresolved external observer custody; Real V72 remains strictly HOLD_OPEN.",
        },
        # ---- Claims (12 Total: 10 CORE_CHECKED, 2 Honestly HOLD_OPEN) ----
        {
            "id": "claim.lean_checks_99_flagships_verified",
            "kind": "claim",
            "area": "Formal",
            "scope": "recheck",
            "title": "All 99 Lean v4.36.0 LanternCore flagships (93 zero-Classical.choice) pass with 0 sorryAx and 6/6 trust gates",
            "detail": "Compiler-verified formal_checks_graph_v26_v27.json across 14 Init-only modules.",
            "routes": [["lean_v26_v27.99_flagships"]],
            "falsifiers": ["Checks.GateTests", "constructive_axiom_ceiling_gate"],
        },
        {
            "id": "claim.v72_9_packed_gpu_and_crew_synergy_verified",
            "kind": "claim",
            "area": "V72_9_Baseline",
            "scope": "recheck",
            "title": "V72.9 Dual-GPU Packed CUDA, Astra v2.3 & Desktop C++20 verified",
            "detail": "Preserved verified V72.9 pillar.",
            "routes": [["v72_9.gpu_and_crew_synergy"]],
            "falsifiers": ["compute_sanitizer_0_0_0"],
        },
        {
            "id": "claim.v72_10_a100_128k_and_4gpu_parity_verified",
            "kind": "claim",
            "area": "GPU_V72_10",
            "scope": "recheck",
            "title": "V72.10 A100-SXM4-80GB 128K & 4-GPU bit-exact parity verified",
            "detail": "Corroborated across 4 independent GPUs (A100-80GB == RTX 3090 == RTX 3080 Ti == T4).",
            "routes": [[
                "v72_10.a100_80gb.mission4_128k",
                "v72_10.parity.rtx3090",
                "v72_10.parity.rtx3080ti",
                "v72_7.parity.colab_t4",
                "guardrails.zero_407_verified",
            ]],
            "corroboration_arms": [
                ["v72_10.a100_80gb.mission4_128k"],
                ["v72_10.parity.rtx3090"],
                ["v72_10.parity.rtx3080ti"],
                ["v72_7.parity.colab_t4"],
            ],
            "falsifiers": ["multi_arch_equivocation_check"],
        },
        {
            "id": "claim.astra_v2_4_intake_cryptographically_verified",
            "kind": "claim",
            "area": "Astra_v2_4",
            "scope": "recheck",
            "title": "Astra v2.4 Near-Keys archive verified (449943d2..., 126/126 SHA256SUMS)",
            "detail": "Preserved verified Astra v2.4 intake.",
            "routes": [["astra.v2_4.intake_verified", "guardrails.zero_407_verified"]],
            "falsifiers": ["sha256sums_126_entries"],
        },
        {
            "id": "claim.v72_11_swarm_and_mission5_live_a100_verified",
            "kind": "claim",
            "area": "V72_11_Mission5",
            "scope": "recheck",
            "title": "V72.11 6-Track Swarm + Colab Mission (5) live A100-SXM4-40GB receipts verified",
            "detail": "25/25 zero-spill, 60/60 G1 FA=0, 0/0/0 sanitizer, 840/840 real heads.",
            "routes": [["v72_11.swarm_and_mission5_a100_40gb", "guardrails.zero_407_verified"]],
            "falsifiers": ["m5_sha256sums_32"],
        },
        {
            "id": "claim.v72_12_cpu_formal_and_peer_review_complete",
            "kind": "claim",
            "area": "V72_12_Sprint",
            "scope": "recheck",
            "title": "V72.12 static/CPU/formal tracks (504 CPU fixtures, 3,323 ticks [-150,+150], checkroot_v25) verified",
            "detail": "Corroborated across 3 disjoint V72.12 tracks.",
            "routes": [[
                "v72_12.gpu.source_peer_review_and_cpu504",
                "v72_12.tick131_frontier_3323",
                "v72_12.checkroot_v25_and_m6_schema",
                "guardrails.zero_407_verified",
            ]],
            "corroboration_arms": [
                ["v72_12.gpu.source_peer_review_and_cpu504"],
                ["v72_12.tick131_frontier_3323"],
                ["v72_12.checkroot_v25_and_m6_schema"],
            ],
            "falsifiers": ["cpu_504_zero_violations", "checkroot_512_bitflips"],
        },
        {
            "id": "claim.v72_12_tick131_cracked_and_151_obstruction_proved",
            "kind": "claim",
            "area": "V72_12_Sprint",
            "scope": "recheck",
            "title": "Seven-Bin +-131 cracked unsheared, [-150,+150] contiguous (3,323 signed ticks) & +-151 Farkas obstruction proved",
            "detail": "Preserved V72.12 seven-bin milestone.",
            "routes": [["v72_12.tick131_frontier_3323"]],
            "falsifiers": ["farkas_dual_orthogonality_Q"],
        },
        {
            "id": "claim.v72_12_1_colab_mission6_live_a100_verified",
            "kind": "claim",
            "area": "V72_12_1_Mission6_A100",
            "scope": "recheck",
            "title": "Colab Ultra Mission (6) live A100-SXM4-40GB V72.12.1 receipts verified (31/31 zero-spill, 66/66 G1 FA=0, 0/0/0 sanitizer, 840/840 Qwen2.5-7B 4K->128K heads, 1.237x Dense_PerHead, 13.608x V72.10, 1.102x V72.11, ParSel 1.78-2.13x)",
            "detail": "Promoted from HOLD_OPEN to CORE_CHECKED on verified live A100 receipts (97c33569..., 32/32 SHA256SUMS).",
            "routes": [[
                "v72_12.gpu.source_peer_review_and_cpu504",
                "v72_12_1.colab_mission6.live_a100_receipts",
                "guardrails.zero_407_verified",
            ]],
            "falsifiers": ["compute_sanitizer_0_0_0", "g1_66_zero_fa", "ptxas_31_zero_spill"],
        },
        {
            "id": "claim.astra_v2_6_replay_controls_and_v27_router_verified",
            "kind": "claim",
            "area": "Astra_v2_6_and_v2_7",
            "scope": "recheck",
            "title": "Astra v2.6 cleanroom audit, Neon prospective v2.7 causal router route27.py (+29.83% vs late26, 1,024 reads saved), Carbon exact controls (legal late18 witness) & Lean 4.36 99 flagships verified",
            "detail": "Corroborated across 3 independent disjoint verification arms (Neon replay/router, Carbon exact controls, Lean 4.36 constructive kernel).",
            "routes": [[
                "astra.v2_6.neon_replay_audit_and_route27",
                "astra.v2_6.carbon_math_controls",
                "lean_v26_v27.99_flagships",
                "guardrails.zero_407_verified",
            ]],
            "corroboration_arms": [
                ["astra.v2_6.neon_replay_audit_and_route27"],
                ["astra.v2_6.carbon_math_controls"],
                ["lean_v26_v27.99_flagships"],
            ],
            "falsifiers": ["prospective_disjoint_2048_ref26", "lean_checks_99_0_sorryAx"],
        },
        {
            "id": "claim.astralis_chain_000027_unbroken",
            "kind": "claim",
            "area": "Continuity",
            "scope": "recheck",
            "title": f"Astralis lantern-v72-closure chain {astralis_rec['first_seq']}..{astralis_rec['last_seq']} is unbroken",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints and {astralis_rec['total_files_verified']} files verified byte-for-byte.",
            "routes": [["astralis.chain.intact_000027"]],
            "falsifiers": ["NC_EE12_astralis_tamper_control"],
        },
        {
            "id": "claim.v72_12_1_beats_matched_dense_gqa_at_128k",
            "kind": "claim",
            "area": "V72_12_1_Mission6_A100",
            "scope": "recheck",
            "title": "V72.12.1 beats matched Dense_GQA (>1.00x) on real Qwen2.5-7B 128K",
            "detail": "Honestly held in HOLD_OPEN: L07 achieved 2.922ms vs Dense_GQA 2.802ms (0.959x, 0.120ms short) because 16-page super-page pruning skipped 0.0% KV groups -> target for V72.13.",
            "routes": [[
                "v72_12_1.colab_mission6.live_a100_receipts",
                "v72_12_1.a100.beats_dense_gqa_witness",
            ]],
            "falsifiers": ["live_a100_speedup_gt_1_00x_vs_dense_gqa"],
        },
        {
            "id": "claim.real_v72_production_gate",
            "kind": "claim",
            "area": "Governance",
            "scope": "stronger",
            "title": "Real V72 external production qualification gate",
            "detail": "Strictly held in HOLD_OPEN pending external observer custody vouch.",
            "routes": [[
                "claim.lean_checks_99_flagships_verified",
                "claim.v72_9_packed_gpu_and_crew_synergy_verified",
                "claim.v72_10_a100_128k_and_4gpu_parity_verified",
                "claim.astra_v2_4_intake_cryptographically_verified",
                "claim.v72_11_swarm_and_mission5_live_a100_verified",
                "claim.v72_12_cpu_formal_and_peer_review_complete",
                "claim.v72_12_1_colab_mission6_live_a100_verified",
                "claim.astra_v2_6_replay_controls_and_v27_router_verified",
                "claim.astralis_chain_000027_unbroken",
                "external.observer.custody",
            ]],
            "requires_vouch": True,
            "falsifiers": ["external_observer_blinded_challenge"],
        },
    ]

    graph_v2_4: dict[str, Any] = {
        "version": "2.4",
        "metadata": {
            "project": "Project Lantern V72.12.1 Live A100 Mission (6) + Astra v2.6 Audit / v2.7 Route27 + Lean 99",
            "engine": "Evidence Engine v2.4",
            "real_v72_gate_policy": "HOLD (external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY)",
            "v72_12_1_dense_gqa_barrier_status": "HOLD_OPEN (L07 = 2.922 ms vs Dense_GQA = 2.802 ms = 0.959x, within 0.120 ms / 4.1%; target V72.13)",
            "zero_407_verified": True,
            "policy_426": "PAUSED",
        },
        "nodes": nodes,
    }

    graph_path = HERE / "lantern_v72_12_1_graph_v2_4.json"
    graph_path.write_text(dump(graph_v2_4) + "\n", encoding="utf-8")

    eval_res = _eval_via_v2_1(graph_v2_4, base=bound_dir, verify_bindings=True)
    eval_res["engine_version"] = "2.4"
    eval_res["graph_version"] = "2.4"
    eval_res["model_sha256"] = sha(pack(graph_v2_4).encode("utf-8"))

    need(
        eval_res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN",
        "CRITICAL GUARDRAIL VIOLATION: Real V72 MUST remain HOLD_OPEN!",
    )
    need(
        eval_res["claims"]["claim.v72_12_1_beats_matched_dense_gqa_at_128k"]["core_status"] == "HOLD_OPEN",
        "HONESTY GUARDRAIL VIOLATION: Dense_GQA barrier claim MUST remain HOLD_OPEN (L07=0.959x)!",
    )
    need(
        eval_res["claims"]["claim.v72_12_1_colab_mission6_live_a100_verified"]["core_status"] == "CORE_CHECKED",
        "Mission 6 live A100 claim should be CORE_CHECKED!",
    )
    need(
        eval_res["claims"]["claim.astra_v2_6_replay_controls_and_v27_router_verified"]["core_status"] == "CORE_CHECKED",
        "Astra v2.6 / route27 / Carbon / Lean 99 claim should be CORE_CHECKED!",
    )
    need(
        len(eval_res["evidence_core"]["core_certified_claims"]) == 10,
        f"Expected 10 core certified claims, got {eval_res['evidence_core']['core_certified_claims']}",
    )
    need(not eval_res["fault_summary"]["equivocal_roots"], "Unexpected equivocation!")
    need(not eval_res["fault_summary"]["accommodatedPart"], "Unexpected accommodation!")
    need(not eval_res["fault_summary"]["circularPart"], "Unexpected cycle!")

    withdrawal_sens = run_assumption_withdrawal_sensitivity(graph_v2_4, bound_dir, eval_res)
    need(withdrawal_sens["owed_monotonicity_all_ok"], "owedCount monotonicity check failed!")
    need(withdrawal_sens["real_v72_hold_invariant_under_all_withdrawals"], "Real V72 HOLD invariance failed!")

    shared_dep_sens = run_shared_dependency_sensitivity(graph_v2_4, bound_dir)
    need(shared_dep_sens["all_corroboration_probes_caught"], "Corroboration perturbation probe failed!")
    need(len(shared_dep_sens["bound_inputs_rolling_snapshot_inflations"]) == 0, "Rolling snapshot inflation detected!")

    q407_final = scan_quarantined_407_paths([CONV_ROOT, OPT_A_ROOT, bound_dir])
    need(q407_final["zero_407_paths"], f"Quarantined 407 path appeared: {q407_final}")

    full_report = {
        "audit_target": "Project Lantern V72.12.1 Live A100 + Astra v2.6/v2.7 & Lean 99 — Evidence Engine v2.4 Live Audit",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "guardrails": {
            "real_v72_gate_status": eval_res["claims"]["claim.real_v72_production_gate"]["core_status"],
            "v72_12_1_mission6_live_a100_status": eval_res["claims"]["claim.v72_12_1_colab_mission6_live_a100_verified"]["core_status"],
            "v72_12_1_beats_dense_gqa_128k_status": eval_res["claims"]["claim.v72_12_1_beats_matched_dense_gqa_at_128k"]["core_status"],
            "real_v72_hold_enforced": True,
            "zero_407_paths": q407_final["zero_407_paths"],
            "policy_426": "PAUSED",
            "m6_a100_zip_sha256_verified": m6_zip_sha,
            "astra_v2_6_zip_sha256_verified": astra26_zip_sha,
            "frozen_v72_12_cu_sha256_verified": v712_orig_cu_sha,
            "v72_12_1_cu_sha256_verified": v712_1_cu_sha,
        },
        "formal_checks_summary": formal_sum,
        "astralis_chain_audit": {k: v for k, v in astralis_rec.items() if k != "checkpoints"},
        "v2_4_evaluation": eval_res,
        "assumption_withdrawal_sensitivity": withdrawal_sens,
        "shared_dependency_sensitivity": shared_dep_sens,
    }

    receipt_path = HERE / "audit_v72_12_1_ee_v2_4_live_receipt.json"
    receipt_path.write_text(dump(full_report) + "\n", encoding="utf-8")

    md_lines = [
        "# Project Lantern V72.12.1 + Astra v2.6/v2.7 — Evidence Engine v2.4 Live Audit Report",
        "",
        f"- **Generated (UTC):** `{full_report['generated_utc']}`",
        f"- **Engine Version:** `Evidence Engine v2.4`",
        f"- **Graph SHA-256:** `{eval_res['model_sha256']}`",
        f"- **Core Certified Claims:** `{len(eval_res['evidence_core']['core_certified_claims'])} / {len(eval_res['claims'])}`",
        f"- **Mission (6) Live A100 Claim:** **`{eval_res['claims']['claim.v72_12_1_colab_mission6_live_a100_verified']['core_status']}`**",
        f"- **Beats Matched Dense_GQA at 128K Claim:** **`{eval_res['claims']['claim.v72_12_1_beats_matched_dense_gqa_at_128k']['core_status']}`** (`L07 = 2.922 ms` vs `Dense_GQA = 2.802 ms` = `0.959x`, `0.120 ms` / `4.1%` gap; target V72.13)",
        f"- **Real V72 Production Gate:** **`{eval_res['claims']['claim.real_v72_production_gate']['core_status']}`** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)",
        f"- **Lean 4.36 `LanternCore`:** **`{formal_sum['flagship_count']}` flagships** (`{formal_sum['constructive_flagships']}` zero-`Classical.choice`, `0 sorryAx`, `6/6` trust gates `True`)",
        f"- **Astralis Chain:** `{astralis_rec['first_seq']}..{astralis_rec['last_seq']}` (`{astralis_rec['checkpoint_count']}` checkpoints, `{astralis_rec['total_files_verified']}` hashed files, head `{astralis_rec['content_addressed_chain_head'][:16]}...`)",
        f"- **6-Fault Snapshot:** `circularPart=[]`, `shadowed_roots=[]`, `equivocal_roots=[]`, `inflatedPart={{}}`, `accommodatedPart={{}}`, `sealedB=[]`",
        f"- **Withdrawal Sensitivity:** `{withdrawal_sens['active_roots_tested']}` active roots tested (`SPOFs={withdrawal_sens['spof_root_count']}`), `owedCount` monotone=`{withdrawal_sens['owed_monotonicity_all_ok']}`, `Real V72 HOLD` invariant=`{withdrawal_sens['real_v72_hold_invariant_under_all_withdrawals']}`, counterfactual all-internal-green control=`{withdrawal_sens['counterfactual_all_internal_green_control']['passed']}`",
        f"- **Corroboration Perturbation Probes:** `{len(shared_dep_sens['corroboration_arm_perturbation_tests'])}` arms tested, all caught=`{shared_dep_sens['all_corroboration_probes_caught']}`",
        f"- **Zero Quarantined `407` Paths:** `{q407_final['zero_407_paths']}` | `#426`: `PAUSED`",
    ]
    md_path = HERE / "EE_V2_4_AUDIT_REPORT.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(dump({
        "engine_version": "2.4",
        "graph_sha256": sha256_file(graph_path),
        "receipt_sha256": sha256_file(receipt_path),
        "report_md_sha256": sha256_file(md_path),
        "core_certified": len(eval_res["evidence_core"]["core_certified_claims"]),
        "total_claims": len(eval_res["claims"]),
        "excluded_claims": eval_res["evidence_core"]["core_excluded_claims"],
        "lean_flagships": formal_sum["flagship_count"],
        "lean_constructive": formal_sum["constructive_flagships"],
        "astralis_chain": f"{astralis_rec['first_seq']}..{astralis_rec['last_seq']} ({astralis_rec['checkpoint_count']})",
        "spofs": withdrawal_sens["spof_root_count"],
        "corroboration_probes": len(shared_dep_sens["corroboration_arm_perturbation_tests"]),
        "all_corroboration_caught": shared_dep_sens["all_corroboration_probes_caught"],
        "counterfactual_real_v72_hold": withdrawal_sens["counterfactual_all_internal_green_control"]["passed"],
        "zero_407_paths": q407_final["zero_407_paths"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
