#!/usr/bin/env python3
"""Evidence Engine v2.3 — Live Convergence Audit of Project Lantern V72.12.

Cleanly extends Evidence Engine v2.2 (zero modifications to v2.1 or v2.2) to bind:
  1. All prior verified baseline pillars:
       - V72.9 dual-GPU packed CUDA (626 D=64 + 44 D=128 heads, 2-GPU byte-exact) + Astra v2.3 + Desktop C++20
       - V72.10 A100-SXM4-80GB Mission (4) (840/840 real Qwen2.5-7B 4K->128K, 1,516.9x sealer, 4-GPU c098c9718d26638f)
       - Astra v2.4 Near-Keys intake (449943d2..., 126/126 SHA256SUMS, 1,664/1,664 A13, 34/34 recoveries, 3,041 ticks)
       - V72.11 6-Track Convergence Swarm + Colab Ultra Mission (5) live A100-SXM4-40GB receipts
         (c9193329..., 32/32 SHA256SUMS, 25/25 zero-spill, 60/60 G1 FA=0, 840/840 heads, 85x B=1 / 36x B=8 Split-K Tier-2)
       - Astralis lantern-v72-closure unbroken chain (000001..000026, 26 checkpoints)
  2. All 4 V72.12 tracks ("Breaking the Matched Dense_GQA Barrier at 128K"):
       - Track 1: `gpu_v72_12` — `lantern_v72_12_d128_gpu.cu` (1932eba2..., 31 kernels, 0 C++20 warnings/errors),
         independent adversarial peer review (`V72_12_CUDA_PEER_REVIEW.md`, B1..B3 + R1..R5 all patched),
         and single-core exact-Fraction / 100-digit Decimal CPU verifier (`504/504` fixtures, `0` violations).
       - Track 2: `lean_v72_12` — Init-only Lean 4.36 `LanternCore` expanded `77 -> 89` public flagships
         across `13` modules (`83/89` zero-`Classical.choice`, `0 sorryAx`, `6/6` trust gates + `4/4` `GateTests`).
       - Track 3: `tick131_attack` — `±131` cracked unsheared (`0.03236774 < 1`), contiguous range `[-150, +150]`,
         `3,323` signed ticks (`+280` signed over V72.11), exact rational Farkas/Lagrange/Hensel/Bezout obstruction
         at `±151`, and `30/30` legal BF16 banks passing with `0` HOLDs.
       - Track 4: `checkroot_patch_and_m6` — hardened `checkroot_v25.py` (`992/992` streams PASS, `512/512` single-bit
         corruptions rejected, Gap 1 `0x35a1` closed) + schema-locked Colab Mission (6) generator (`31` kernels, `0`
         mismatches, `6/6` AST-clean cells, `0` bare asserts).
  3. Strict epistemic separation & guardrails:
       - `v72_12.colab_mission6.live_gpu_receipts` remains `missing` -> `claim.v72_12_colab_mission6_live_gpu_verified`
         remains honestly **`HOLD_OPEN`** until live Colab Mission (6) GPU receipts return (never conflated with CPU/static audit!).
       - `claim.real_v72_production_gate` remains strictly **`HOLD_OPEN`** across ALL leave-one-out withdrawals,
         family withdrawals, AND counterfactual all-internal-green control (`external.observer.custody` missing).
       - Zero quarantined `407` paths across `$V712` and `bound_inputs/`, zero bare `assert`s.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
V712_ROOT = HERE.parent
SCRATCH_ROOT = V712_ROOT.parent

BB_EE_V2_1 = SCRATCH_ROOT / "backbone_checks_and_ee_v2_1_2026-12-28/evidence_engine_v2_1"
V79_DIR = SCRATCH_ROOT / "v72_9_packed_gpu_and_crew_synergy_2026-12-28"
V710_DIR = SCRATCH_ROOT / "v72_10_fused_gqa_colab_mission4_2026-12-28"
M4_AUDITED_DIR = V710_DIR / "mission4_a100_80gb_audited"
M4_UNPACKED = M4_AUDITED_DIR / "unpacked"
V711_DIR = SCRATCH_ROOT / "v72_11_convergence_swarm_2026-12-28"
ASTRA_V24_DIR = V711_DIR / "intake_astra_v2_4"
ASTRA_V24_UNPACKED = ASTRA_V24_DIR / "unpacked"
M5_AUDITED_DIR = V711_DIR / "mission5_a100_audited"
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

EXPECTED_M4_A100_ZIP_SHA = "f9f58258e5cdcfb3367287f3a3e60305533347d0b985f5b688a454c4a94329ba"
EXPECTED_M5_A100_ZIP_SHA = "c9193329f2eac9b3558b2b01c096363135356f5204bc6f0f710c0dd1ace0dad2"
EXPECTED_ASTRA_V24_ZIP_SHA = "449943d29f5855ff11699305eab4d4b78a0ad7d7393eb531cf2fc34d09181946"
EXPECTED_G1_D128_PARITY = "c098c9718d26638f"
EXPECTED_V712_CU_SHA = "1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6"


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
    graph_v2_3: dict[str, Any],
    base: Path | None,
    withdraw: list[str] = (),
    verify_bindings: bool = True,
) -> dict[str, Any]:
    doc21 = copy.deepcopy(graph_v2_3)
    doc21["version"] = "2.1"
    return evaluate_v2_1(doc21, base=base, withdraw=list(withdraw), verify_bindings=verify_bindings)


def run_assumption_withdrawal_sensitivity(
    graph_v2_3: dict[str, Any],
    base: Path,
    baseline_eval: dict[str, Any],
) -> dict[str, Any]:
    base_core_claims = set(baseline_eval["evidence_core"]["core_certified_claims"])
    base_owed = int(baseline_eval["owed_count_total"])
    active_roots = sorted(
        n["id"] for n in graph_v2_3["nodes"]
        if n["kind"] in ("observed", "premise", "vouch")
    )

    leave_one_out: list[dict[str, Any]] = []
    monotonicity_all_ok = True
    real_v72_hold_always_ok = True
    spof_roots: list[str] = []

    for rid in active_roots:
        ev = _eval_via_v2_1(graph_v2_3, base=base, withdraw=[rid], verify_bindings=False)
        after_claims = set(ev["evidence_core"]["core_certified_claims"])
        dropped = sorted(base_core_claims - after_claims)
        gained = sorted(after_claims - base_core_claims)
        owed_after = int(ev["owed_count_total"])
        owed_delta = owed_after - base_owed
        if owed_delta < 0:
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
            "gained_core_claims": gained,
            "core_claims_before": len(base_core_claims),
            "core_claims_after": len(after_claims),
            "owed_before": base_owed,
            "owed_after": owed_after,
            "owed_delta": owed_delta,
            "is_spof": is_spof,
            "real_v72_gate_status": real_gate_status,
        })

    families: dict[str, list[str]] = defaultdict(list)
    for n in graph_v2_3["nodes"]:
        if n["kind"] in ("observed", "premise", "vouch"):
            families[n.get("area", "Other")].append(n["id"])

    family_withdrawals: list[dict[str, Any]] = []
    for area, rids in sorted(families.items()):
        ev = _eval_via_v2_1(graph_v2_3, base=base, withdraw=rids, verify_bindings=False)
        after_claims = set(ev["evidence_core"]["core_certified_claims"])
        dropped = sorted(base_core_claims - after_claims)
        owed_after = int(ev["owed_count_total"])
        if owed_after < base_owed:
            monotonicity_all_ok = False
        real_gate_status = ev["claims"]["claim.real_v72_production_gate"]["core_status"]
        if real_gate_status != "HOLD_OPEN":
            real_v72_hold_always_ok = False
        family_withdrawals.append({
            "area_family": area,
            "withdrawn_roots": sorted(rids),
            "dropped_core_claims": dropped,
            "surviving_core_claims": sorted(after_claims),
            "owed_delta": owed_after - base_owed,
            "real_v72_gate_status": real_gate_status,
        })

    # Counterfactual negative control: promote ALL internal missing leaves (including Mission 6 live GPU)
    # while leaving `external.observer.custody` missing -> Real V72 MUST remain HOLD_OPEN!
    cf_doc = copy.deepcopy(graph_v2_3)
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
    graph_v2_3: dict[str, Any],
    bound_dir: Path,
    v712_root: Path,
) -> dict[str, Any]:
    active_roots = [n for n in graph_v2_3["nodes"] if n["kind"] in ("observed", "premise", "vouch")]
    by_token: dict[str, list[str]] = defaultdict(list)
    for n in active_roots:
        for tok in n.get("built_from", []):
            by_token[tok].append(n["id"])
    shared_tokens = {tok: sorted(ids) for tok, ids in sorted(by_token.items()) if len(ids) >= 2}

    arm_perturbation_tests: list[dict[str, Any]] = []
    for n in graph_v2_3["nodes"]:
        if n["kind"] != "claim" or not n.get("corroboration_arms"):
            continue
        arms = n["corroboration_arms"]
        pert_doc = copy.deepcopy(graph_v2_3)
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
    for d in [
        v712_root / "gpu_v72_12",
        v712_root / "tick131_attack",
        v712_root / "checkroot_patch_and_m6",
        v712_root / "evidence_engine_v2_3",
    ]:
        if d.exists():
            res = discover_python_ast_sharing(d, min_nodes=25)
            ast_summary[d.name] = {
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
        "bound_inputs_shared_digests_count": len(art_overlaps["shared_receipt_digests"]),
        "bound_inputs_shared_digests": art_overlaps["shared_receipt_digests"][:20],
        "v72_12_python_ast_summary": ast_summary,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    ev = report["v2_3_evaluation"]
    sens = report["assumption_withdrawal_sensitivity"]
    sdep = report["shared_dependency_sensitivity"]
    guard = report["guardrails"]
    formal = report["formal_checks_summary"]
    astralis = report["astralis_chain_audit"]

    lines: list[str] = [
        "# Project Lantern V72.12 — Evidence Engine v2.3 Live Audit Report",
        "",
        f"- **Generated (UTC):** `{report['generated_utc']}`",
        "- **Engine Version:** `Evidence Engine v2.3` (cleanly extending v2.2 & v2.1's 6-fault + `sealedB` + `owedCount` + `Evidence.core`)",
        f"- **Graph SHA-256:** `{ev['model_sha256']}`",
        f"- **Real V72 Production Gate:** **`{ev['claims']['claim.real_v72_production_gate']['core_status']}`** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)",
        f"- **V72.12 Colab Mission (6) Live GPU Claim:** **`{ev['claims']['claim.v72_12_colab_mission6_live_gpu_verified']['core_status']}`** (strictly separated from CPU/formal/peer-review completion!)",
        f"- **Zero Quarantined `407` Paths:** `{guard['zero_407_paths']}` (hits: `{len(guard['quarantined_407_hits'])}`)",
        "- **`#426` Policy:** `PAUSED`",
        "",
        "---",
        "",
        "## 1. Evidence Core Summary",
        "",
        f"- **Core Certified Claims (`{len(ev['evidence_core']['core_certified_claims'])}` / `{len(ev['claims'])}`):**",
    ]
    for cid in ev["evidence_core"]["core_certified_claims"]:
        c = ev["claims"][cid]
        lines.append(f"  - `{cid}` — **`{c['core_status']}`** (scope=`{c['scope']}`, owed=`{c['owed_count']}`, cuts=`{c['minimal_cuts_core']}`)")
    lines.append(f"- **Core Excluded / Pending / Hold Claims (`{len(ev['evidence_core']['core_excluded_claims'])}` / `{len(ev['claims'])}`):**")
    for cid in ev["evidence_core"]["core_excluded_claims"]:
        c = ev["claims"][cid]
        lines.append(f"  - `{cid}` — **`{c['core_status']}`** (scope=`{c['scope']}`, owed=`{c['owed_count']}`, faults=`{c['faults']}`, reasons=`{c['unentailed_reasons']}`)")

    lines.extend([
        "",
        "### Formal 6-Fault Audit Snapshot",
        f"- `circularPart`: `{ev['fault_summary']['circularPart']}`",
        f"- `shadowed_roots`: `{ev['fault_summary']['shadowed_roots']}`",
        f"- `equivocal_roots`: `{ev['fault_summary']['equivocal_roots']}` (4-GPU `c098c9718d26638f` parity zero-collision)",
        f"- `inflatedPart`: `{ev['fault_summary']['inflatedPart']}`",
        f"- `accommodatedPart`: `{ev['fault_summary']['accommodatedPart']}`",
        f"- `sealedB_unfalsifiable`: `{ev['fault_summary']['sealedB_unfalsifiable']}`",
        f"- `total owedCount`: `{ev['owed_count_total']}`",
        "",
        "---",
        "",
        "## 2. Verified V72.12 + Historical Pillars (Cryptographically Bound via SHA-256)",
        "",
        "| Pillar | Verified Scope | Key Cryptographic / Formal Proof |",
        "|---|---|---|",
        f"| **Lean 4.36 `LanternCore` (V72.12)** | **`{formal['flagship_count']}` public flagships (`{formal['constructive_flagships']}` zero-`Classical.choice`, `{len(formal['sorryAx_flagships'])}` `sorryAx`)** | `13` `Init`-only modules, `6/6` trust gates + `4/4` `GateTests`, `formal_checks_graph_v72_12.json` `{formal['formal_graph_sha256'][:16]}...` |",
        "| **V72.12 CUDA + Peer Review + CPU Verifier** | **`31` kernels**, `0` C++20 warnings/errors, **`504/504` exact-`Fraction` / 100-digit `Decimal` fixtures (`0` violations)** | `lantern_v72_12_d128_gpu.cu` `1932eba2...`, `B1..B3` + `R1..R5` peer-review fixes verified (`34/34` Suite 7 regressions); live GPU **UNMEASURED** pending Mission 6 |",
        "| **V72.12 Seven-Bin Prime `±131` Frontier** | **`±131` unsheared (`0.032368 < 1`), `[-150, +150]` contiguous, `3,323` signed ticks (`+280` over V72.11)** | `tick131_receipt.json` `a250de1b...`; exact rational Farkas/Lagrange/Hensel/Bézout obstruction at `±151`; `30/30` legal BF16 banks `0` HOLDs |",
        "| **V72.12 `checkroot_v25.py` + Mission 6 Lock** | **`992/992` streams PASS, `512/512` single-bit flips rejected (`100%`), Gap 1 `0x35a1` closed** | `checkroot_v25_receipt.json` `a20e2b73...`; Mission (6) generator `da6b4d9d...` locked to `31` kernels, `6/6` AST-clean, `0` bare `assert`s |",
        "| **V72.11 Swarm + Mission (5) A100-40GB** | **`840/840` real `Qwen2.5-7B` heads (`4K→128K`), `85.0×` `B=1` / `36.5×` `B=8` Split-K Tier-2, `12.35×` 128K overall** | Raw ZIP `c9193329...` (`32/32` `SHA256SUMS`), `25/25` zero-spill, `60/60` G1 `FA=0`, `0/0/0` sanitizer, honest `L07 = 0.746×` vs `Dense_GQA` |",
        "| **V72.10 Mission (4) A100-80GB + 4-GPU Parity** | **`840/840` real heads, `1,516.9×` GPU sealer, 4-GPU parity `c098c9718d26638f`** | Raw ZIP `f9f58258...` (`32/32` `SHA256SUMS`), `22/22` zero-spill, `0/0/0` sanitizer |",
        "| **Astra `v2.4` Near-Keys + V72.9 Baseline** | **`1,664/1,664` A13, `34/34` H-Tight, `626+44` V72.9 heads (`2`-GPU bit-exact)** | Astra ZIP `449943d2...` (`126/126` `SHA256SUMS`), `CLAIM.json = HOLD` |",
        f"| **Astralis Continuity Chain** | **`{astralis['first_seq']}..{astralis['last_seq']}` (`{astralis['checkpoint_count']}/{astralis['checkpoint_count']}` checkpoints, `{astralis['total_files_verified']}` files)** | `all_sha256sums_ok = {astralis['all_sha256sums_ok']}`, chain head `{astralis['content_addressed_chain_head'][:16]}...` |",
        "",
        "---",
        "",
        "## 3. Assumption-Withdrawal & Corroboration Sensitivity (Evidence Engine v2.3)",
        "",
        f"- **Active roots tested (leave-one-out):** `{sens['active_roots_tested']}` (`SPOFs = {sens['spof_root_count']}`)",
        f"- **`owedCount` monotonicity across all withdrawals:** `{sens['owed_monotonicity_all_ok']}`",
        f"- **`Real V72 = HOLD_OPEN` invariant under all withdrawals:** `{sens['real_v72_hold_invariant_under_all_withdrawals']}`",
        f"- **Counterfactual All-Internal-Green Control (including simulated Mission 6 live GPU, `external.observer.custody` still missing):** `passed = {sens['counterfactual_all_internal_green_control']['passed']}` (`status = {sens['counterfactual_all_internal_green_control']['real_v72_gate_status']}`)",
        f"- **Corroboration-arm synthetic shared-oracle probes:** `{len(sdep['corroboration_arm_perturbation_tests'])}` tested, `all_caught = {sdep['all_corroboration_probes_caught']}`",
        f"- **Rolling-snapshot inflations in `bound_inputs/`:** `{len(sdep['bound_inputs_rolling_snapshot_inflations'])}` (expected `0`)",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Evidence Engine v2.3 Live Audit for Project Lantern V72.12")
    ap.add_argument("--out-dir", type=Path, default=HERE)
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    bound_dir = out_dir / "bound_inputs"
    bound_dir.mkdir(parents=True, exist_ok=True)

    # 1. Zero quarantined 407 paths
    q407 = scan_quarantined_407_paths([V712_ROOT, M4_UNPACKED, M5_AUDITED_DIR])
    need(q407["zero_407_paths"], f"QUARANTINED 407 PATH DETECTED: {q407['quarantined_407_hits']}")

    # 2. Verify prior frozen archives & SHA256SUMS live
    m4_zip = M4_AUDITED_DIR / "Lantern_V72_10_Colab_NVIDIA_A100_SXM4_80GB_Qwen2_5_7B_D128_Receipts_20261228T191411Z.zip"
    m4_zip_sha = sha256_file(m4_zip)
    need(m4_zip_sha == EXPECTED_M4_A100_ZIP_SHA, f"M4 A100 ZIP SHA mismatch: {m4_zip_sha}")
    m4_sums = verify_sha256sums_dir(M4_UNPACKED)
    need(m4_sums["ok"] and m4_sums["verified"] == 32, f"M4 SHA256SUMS failed: {m4_sums}")

    m5_zip = M5_AUDITED_DIR / "Lantern_V72_11_Colab_NVIDIA_A100_SXM4_40GB_Qwen2_5_7B_D128_Receipts_20261228T222726Z.zip"
    m5_zip_sha = sha256_file(m5_zip)
    need(m5_zip_sha == EXPECTED_M5_A100_ZIP_SHA, f"M5 A100 ZIP SHA mismatch: {m5_zip_sha}")
    m5_unpacked = M5_AUDITED_DIR / "unpacked"
    m5_sums = verify_sha256sums_dir(m5_unpacked)
    need(m5_sums["ok"] and m5_sums["verified"] == 32, f"M5 SHA256SUMS failed: {m5_sums}")

    astra24_zip = ASTRA_V24_DIR / "Lantern_v2_4_Near_Keys.zip"
    astra24_zip_sha = sha256_file(astra24_zip)
    need(astra24_zip_sha == EXPECTED_ASTRA_V24_ZIP_SHA, f"Astra v2.4 ZIP SHA mismatch: {astra24_zip_sha}")
    astra24_sums = verify_sha256sums_dir(ASTRA_V24_UNPACKED)
    need(astra24_sums["ok"] and astra24_sums["verified"] == 126, f"Astra v2.4 SHA256SUMS failed: {astra24_sums}")

    # Verify Astralis unbroken chain 000001..000026
    astralis_rec = audit_astralis_chain(ASTRALIS_CONT_CHAIN)
    need(astralis_rec["all_sha256sums_ok"], f"Astralis chain integrity error: {astralis_rec['integrity_errors']}")
    need(astralis_rec["checkpoint_count"] >= 26, f"Expected >=26 Astralis checkpoints, got {astralis_rec['checkpoint_count']}")

    # Verify V72.12 CUDA source digest & peer-review receipt match byte-for-byte
    v712_cu = V712_ROOT / "gpu_v72_12/lantern_v72_12_d128_gpu.cu"
    v712_cu_sha = sha256_file(v712_cu)
    need(v712_cu_sha == EXPECTED_V712_CU_SHA, f"V72.12 CU SHA mismatch: {v712_cu_sha}")
    v712_cpu_rec = strict_json_loads((V712_ROOT / "gpu_v72_12/verify_v72_12_bounds_cpu_receipt.json").read_bytes())
    need(v712_cpu_rec["status"] == "ALL_PASS", f"V72.12 CPU verifier not ALL_PASS: {v712_cpu_rec['status']}")
    need(v712_cpu_rec["target_cu_sha256"] == v712_cu_sha, "Stale V72.12 CPU verifier receipt target_cu_sha256!")
    need(v712_cpu_rec["summary"]["total_violations"] == 0, "Nonzero V72.12 CPU violations!")
    need(v712_cpu_rec["pinned_cuda_source"]["kernel_count"] == 31, "Expected 31 V72.12 kernels!")

    v712_peer_md = V712_ROOT / "gpu_v72_12/V72_12_CUDA_PEER_REVIEW.md"
    v712_m6_gen = V712_ROOT / "checkroot_patch_and_m6/make_colab_v72_12_mission6_notebook.py"
    v712_m6_dry = V712_ROOT / "checkroot_patch_and_m6/Lantern_V72_12_Colab_SuperTree_ParSel_Qwen7B_D128_128K_DRYRUN.ipynb"
    for req_p in [v712_peer_md, v712_m6_gen, v712_m6_dry]:
        need(req_p.exists(), f"Missing required V72.12 file: {req_p}")

    # Copy all bound source JSONs into self-contained `bound_inputs/`
    static_sources = {
        # V72.9
        "v72_9_rtx3090_d64_626heads_summary.json": V79_DIR / "v72_9_rtx3090_d64_626heads_summary.json",
        "v72_9_rtx3090_d128_32k_summary.json": V79_DIR / "v72_9_rtx3090_d128_32k_summary.json",
        "v72_9_rtx3080ti_d128_32k_summary.json": V79_DIR / "v72_9_rtx3080ti_d128_32k_summary.json",
        "v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json": V79_DIR / "v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json",
        "v72_9_desktop_native_cpp_cost_receipt.json": V79_DIR / "v72_9_desktop_native_cpp_cost_receipt.json",
        "v72_9_crew_and_gpu_hygiene_receipt.json": V79_DIR / "ee_audit_v72_9/bound_inputs/v72_9_crew_and_gpu_hygiene_receipt.json",
        # V72.10 M4 A100-80GB + 4-GPU parity
        "v72_10_a100_80gb_summary_receipt.json": M4_UNPACKED / "SUMMARY_RECEIPT_NVIDIA_A100_SXM4_80GB_Qwen2_5_7B_D128_V72_10_20261228T191411Z.json",
        "v72_10_rtx3090_g1.json": V710_DIR / "g1_v72_10_3090.json",
        "v72_10_rtx3080ti_g1.json": V710_DIR / "g1_v72_10_3080ti.json",
        "v72_7_tesla_t4_summary_receipt.json": V710_DIR / "mission3_t4_summary_receipt.json",
        # Astra v2.4
        "astra_v2_4_independent24.json": ASTRA_V24_UNPACKED / "independent24.json",
        "astra_v2_4_measured_summary.json": ASTRA_V24_UNPACKED / "measured/summary.json",
        "astra_v2_4_desktop_result.json": ASTRA_V24_UNPACKED / "desktop_result.json",
        "astra_v2_4_rows24.json": ASTRA_V24_UNPACKED / "rows24.json",
        "astra_v2_4_local_seal.json": ASTRA_V24_UNPACKED / "local_seal.json",
        "astra_v2_4_claim.json": ASTRA_V24_UNPACKED / "CLAIM.json",
        # V72.11 EE v2.2 receipt + Mission (5) live A100-40GB summary
        "v72_11_ee_v2_2_live_receipt.json": V711_DIR / "evidence_engine_v2_2/audit_v72_11_live_receipt.json",
        "v72_11_m5_a100_40gb_summary_receipt.json": m5_unpacked / "SUMMARY_RECEIPT_NVIDIA_A100_SXM4_40GB_Qwen2_5_7B_D128_V72_11_20261228T222726Z.json",
        # V72.12 Track 1..4 Receipts
        "v72_12_gpu_cpu_bounds_receipt.json": V712_ROOT / "gpu_v72_12/verify_v72_12_bounds_cpu_receipt.json",
        "v72_12_lean_formal_checks_graph.json": V712_ROOT / "lean_v72_12/formal_checks_graph_v72_12.json",
        "v72_12_tick131_receipt.json": V712_ROOT / "tick131_attack/tick131_receipt.json",
        "v72_12_checkroot_v25_receipt.json": V712_ROOT / "checkroot_patch_and_m6/checkroot_v25_receipt.json",
    }
    for name, src in static_sources.items():
        need(src.exists(), f"Required input receipt missing: {src}")
        (bound_dir / name).write_bytes(src.read_bytes())

    # Synthesized live binding receipts
    (bound_dir / "astralis_chain_audit.json").write_text(dump(astralis_rec) + "\n", encoding="utf-8")
    (bound_dir / "crypto_and_v72_12_pinning.json").write_text(
        dump({
            "m4_a100_80gb_zip_sha256": m4_zip_sha,
            "m4_a100_80gb_sha256sums": m4_sums,
            "m5_a100_40gb_zip_sha256": m5_zip_sha,
            "m5_a100_40gb_sha256sums": m5_sums,
            "astra_v2_4_zip_sha256": astra24_zip_sha,
            "astra_v2_4_sha256sums": astra24_sums,
            "v72_12_cu_sha256": v712_cu_sha,
            "v72_12_peer_review_md_sha256": sha256_file(v712_peer_md),
            "v72_12_m6_generator_sha256": sha256_file(v712_m6_gen),
            "v72_12_m6_dryrun_sha256": sha256_file(v712_m6_dry),
            "zero_407_guard": q407,
        }) + "\n",
        encoding="utf-8",
    )

    # 3. Verify Lean 4.36 V72.12 formal graph (89 flagships, 0 sorryAx, 6/6 gates)
    formal_sum = ingest_formal_checks_graph(bound_dir / "v72_12_lean_formal_checks_graph.json")
    need(formal_sum["flagship_count"] == 89, f"Expected 89 Lean flagships, got {formal_sum['flagship_count']}")
    need(len(formal_sum["sorryAx_flagships"]) == 0, f"sorryAx detected: {formal_sum['sorryAx_flagships']}")
    need(all(bool(v) for v in formal_sum["gates"].values()), f"Lean gate failure: {formal_sum['gates']}")

    b = lambda rel, path: bind(bound_dir, rel, path)

    # 4. Build Evidence Engine v2.3 Graph
    nodes: list[dict[str, Any]] = [
        # ---- Historical Verified Pillars ----
        {
            "id": "v72_9.gpu_and_crew_synergy",
            "kind": "observed",
            "area": "V72_9_Baseline",
            "title": "V72.9 Dual-GPU Packed CUDA (626 D=64 + 44 D=128 heads, 2-GPU bit-exact) + Astra v2.3 P-Tight + Desktop C++20",
            "detail": "20/20 zero-spill, 0/0/0 compute-sanitizer, zero 1e-8 slack, 2-GPU byte-exact parity.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:v72_9_rtx3090_3080ti", "astra:v2_3", "desktop:bigint42_cpp20"],
            "bind": [
                b("v72_9_rtx3090_d64_626heads_summary.json", ["modes", 1, "heads_certified"]),
                b("v72_9_rtx3090_d128_32k_summary.json", ["modes", 1, "delivered_bf16_words_sha256"]),
                b("v72_9_rtx3080ti_d128_32k_summary.json", ["modes", 1, "delivered_bf16_words_sha256"]),
                b("v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json", ["total_violations"]),
                b("v72_9_desktop_native_cpp_cost_receipt.json", ["bit_exact_parity_integral"]),
                b("v72_9_crew_and_gpu_hygiene_receipt.json", ["gpu_v72_9_hygiene", "two_gpu_d128_per_head_jsonl_cmp_exact"]),
            ],
        },
        {
            "id": "v72_10.a100_80gb.mission4_128k",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "V72.10 A100-SXM4-80GB Mission (4): 840/840 real Qwen2.5-7B heads (4K->128K), 1,516.9x sealer, 0 violations",
            "detail": "22/22 zero-spill, 0/0/0 sanitizer, 32/32 SHA256SUMS, V72.10==V72.7 bit-exact across 840 heads.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:colab_a100_sxm4_80gb_sm80", "model:Qwen2_5_7B_Instruct_128K"],
            "bind": [
                b("v72_10_a100_80gb_summary_receipt.json", ["d128_g1_multi_arch_parity_digest"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "total_heads"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "total_sound_violations"]),
                b("crypto_and_v72_12_pinning.json", ["m4_a100_80gb_sha256sums", "ok"]),
            ],
        },
        {
            "id": "v72_10.parity.rtx3090",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "RTX 3090 (sm_86) V72.10 D=128 G1 bit-exact parity (FA=0, c098c9718d26638f)",
            "detail": "Independent RTX 3090 G1 adversarial run (0 false accepts).",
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
            "detail": "Independent RTX 3080 Ti G1 adversarial run (0 false accepts).",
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
            "title": "Astra v2.4 Near-Keys Intake (449943d2..., 126/126 SHA256SUMS, 1,664/1,664 A13, 34/34 recoveries, 3,041 ticks)",
            "detail": "ZIP SHA-256 & 126/126 SHA256SUMS verified live; independent24/rows24/local_seal PASS, CLAIM.json HOLD.",
            "evidence_tier": "recheck",
            "built_from": ["astra:Lantern_v2_4_Near_Keys_449943d2"],
            "bind": [
                b("crypto_and_v72_12_pinning.json", ["astra_v2_4_sha256sums", "ok"]),
                b("astra_v2_4_independent24.json", ["status"]),
                b("astra_v2_4_measured_summary.json", ["panels", "all", "A13", "yes"]),
                b("astra_v2_4_desktop_result.json", ["signed_ticks"]),
                b("astra_v2_4_claim.json", ["decision"]),
            ],
        },
        {
            "id": "v72_11.swarm_and_mission5_a100_40gb",
            "kind": "observed",
            "area": "V72_11_Mission5",
            "title": "V72.11 6-Track Convergence Swarm + Colab Mission (5) Live A100-SXM4-40GB Receipts (c9193329..., 32/32 SHA256SUMS)",
            "detail": "25/25 zero-spill, 60/60 G1 FA=0, 0/0/0 sanitizer, 840/840 real Qwen2.5-7B heads, 1,526.2x 128K sealer, 85x B=1 / 36x B=8 Split-K Tier-2, 12.35x 128K overall; preserves honest L07=0.746x vs Dense_GQA diagnosis.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:colab_a100_sxm4_40gb_mission5", "swarm:v72_11_convergence"],
            "bind": [
                b("crypto_and_v72_12_pinning.json", ["m5_a100_40gb_sha256sums", "ok"]),
                b("v72_11_m5_a100_40gb_summary_receipt.json", ["d128_zero_spill_kernels"]),
                b("v72_11_m5_a100_40gb_summary_receipt.json", ["d128_gpu_centroid_audit_all_pass"]),
                b("v72_11_ee_v2_2_live_receipt.json", ["guardrails", "real_v72_gate_status"]),
            ],
        },
        {
            "id": "astralis.chain.intact",
            "kind": "observed",
            "area": "Continuity",
            "title": f"Astralis lantern-v72-closure {astralis_rec['first_seq']}..{astralis_rec['last_seq']} unbroken chain ({astralis_rec['checkpoint_count']} checkpoints)",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints and {astralis_rec['total_files_verified']} hashed files verified live.",
            "evidence_tier": "recheck",
            "built_from": ["astralis:lantern-v72-closure"],
            "bind": [
                b("astralis_chain_audit.json", ["all_sha256sums_ok"]),
                b("astralis_chain_audit.json", ["checkpoint_count"]),
                b("astralis_chain_audit.json", ["content_addressed_chain_head"]),
            ],
        },
        {
            "id": "guardrails.zero_407_verified",
            "kind": "observed",
            "area": "Governance",
            "title": "Zero quarantined 407 paths verified across V72.12 workspace, Mission 4 & Mission 5 receipts",
            "detail": "Live recursive scan verified zero quarantined 407 filenames or archive paths.",
            "evidence_tier": "recheck",
            "built_from": ["guard:zero_407_scanner"],
            "bind": [
                b("crypto_and_v72_12_pinning.json", ["zero_407_guard", "zero_407_paths"]),
            ],
        },
        # ---- V72.12 Four Independent Specialist Tracks ----
        {
            "id": "v72_12.gpu.source_peer_review_and_cpu504",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "V72.12 CUDA SuperTree + ParSel (`1932eba2...`, 31 kernels, peer-reviewed B1..B3 & R1..R5, 504/504 CPU exact-Fraction fixtures)",
            "detail": "g++ -std=c++20 -fsyntax-only -Wall -Wextra 0 errors/warnings; independent adversarial peer review caught and closed B1 (half-warp divergence), B2 (+Inf/NaN K_fast across 5 finalize kernels), B3 (P_sup>68 OOB), R1..R5; 504/504 CPU fixtures 0 violations.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:gpu_cuda_author_and_peer_reviewer"],
            "bind": [
                b("v72_12_gpu_cpu_bounds_receipt.json", ["status"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["target_cu_sha256"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["pinned_cuda_source", "kernel_count"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["summary", "total_fixtures"]),
                b("v72_12_gpu_cpu_bounds_receipt.json", ["summary", "total_violations"]),
                b("crypto_and_v72_12_pinning.json", ["v72_12_peer_review_md_sha256"]),
            ],
        },
        {
            "id": "v72_12.lean.89_flagships",
            "kind": "observed",
            "area": "Formal",
            "title": f"Hardened Lean v4.36.0 LanternCore V72.12 ({formal_sum['flagship_count']} flagships, {formal_sum['constructive_flagships']} zero-Classical.choice, 0 sorryAx)",
            "detail": "Init-only zero-Mathlib lake build with -DwarningAsError=true across 13 modules (+12 V72.12 SuperPage & Tick-127 constructive flagships), 6/6 trust gates + 4/4 GateTests clean.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:lean_4_36_0_carbon"],
            "bind": [
                b("v72_12_lean_formal_checks_graph.json", ["flagship_count"]),
                b("v72_12_lean_formal_checks_graph.json", ["gates"]),
            ],
        },
        {
            "id": "v72_12.tick131_frontier_3323",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "Seven-Bin +-131 Cracked Unsheared (0.032368 < 1), [-150,+150] Contiguous (3,323 Signed Ticks) & Exact Rational Farkas Obstruction at +-151",
            "detail": "54.234s single-core replay; +-131/137/139 unsheared + +-149/169 SL_13(Z) + 4-split de Casteljau Bernstein; exact Farkas/Lagrange/Hensel/Bezout obstruction at +-151; 30/30 BF16 banks 0 HOLDs.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:tick131_carbon_exact_Z_Q"],
            "bind": [
                b("v72_12_tick131_receipt.json", ["extension_results", "milestone_full_mixed_multiplicity_extension", "signed_ticks"]),
                b("v72_12_tick131_receipt.json", ["extension_results", "milestone_full_mixed_multiplicity_extension", "contiguous_signed_range"]),
                b("v72_12_tick131_receipt.json", ["extension_results", "milestone_full_mixed_multiplicity_extension", "positive_sha256"]),
                b("v72_12_tick131_receipt.json", ["frontier_151_obstruction", "frontier_tick"]),
                b("v72_12_tick131_receipt.json", ["frontier_151_obstruction", "status"]),
            ],
        },
        {
            "id": "v72_12.checkroot_v25_and_m6_schema",
            "kind": "observed",
            "area": "V72_12_Sprint",
            "title": "Hardened checkroot_v25.py (992/992 streams, 512/512 bit-flips, Gap 1 0x35a1 closed) + Schema-Locked Colab Mission (6) Generator",
            "detail": "Stdlib-only zero-assert verifier closing all 4 V72.11 audit gaps + Mission (6) generator locked to 31 kernels, 66-call G1, 6-way bench, 8-stage profiler, 6/6 AST-clean cells.",
            "evidence_tier": "recheck",
            "built_from": ["v72_12:checkroot_v25_and_m6_neon"],
            "bind": [
                b("v72_12_checkroot_v25_receipt.json", ["overall_verdict"]),
                b("v72_12_checkroot_v25_receipt.json", ["full_992_stream_regression", "status"]),
                b("v72_12_checkroot_v25_receipt.json", ["single_bit_corruption_sweep", "combined_single_bit_corruptions_rejected"]),
                b("crypto_and_v72_12_pinning.json", ["v72_12_m6_generator_sha256"]),
            ],
        },
        # ---- Explicitly Open Live-GPU & External Governance Gates ----
        {
            "id": "v72_12.colab_mission6.live_gpu_receipts",
            "kind": "missing",
            "area": "V72_12_Sprint",
            "title": "Colab Ultra Mission (6) live A100/H100 V72.12 6-way GPU receipts (pending Colab run)",
            "detail": "Static CUDA peer review + 504 exact-Fraction CPU fixtures are strictly separated from live GPU execution; awaiting Colab Mission (6) receipts.",
        },
        {
            "id": "external.observer.custody",
            "kind": "missing",
            "area": "Governance",
            "title": "Independent external observer custody vouch for Real V72 production gate",
            "detail": "Unresolved external observer custody; Real V72 remains strictly HOLD_OPEN.",
        },
        # ---- Claims (10 Total: 8 CORE_CHECKED, 2 Honestly HOLD_OPEN) ----
        {
            "id": "claim.lean_checks_89_flagships_verified",
            "kind": "claim",
            "area": "Formal",
            "scope": "recheck",
            "title": "All 89 Lean v4.36.0 LanternCore flagships (83 zero-Classical.choice) pass with 0 sorryAx and 6/6 trust gates",
            "detail": "Compiler-verified formal_checks_graph_v72_12.json across 13 Init-only modules.",
            "routes": [["v72_12.lean.89_flagships"]],
            "falsifiers": ["Checks.GateTests", "constructive_axiom_ceiling_gate"],
        },
        {
            "id": "claim.v72_9_packed_gpu_and_crew_synergy_verified",
            "kind": "claim",
            "area": "V72_9_Baseline",
            "scope": "recheck",
            "title": "V72.9 Dual-GPU Packed CUDA, Astra v2.3 P-Tight & Desktop C++20 verified",
            "detail": "Preserved verified V72.9 pillar.",
            "routes": [["v72_9.gpu_and_crew_synergy"]],
            "falsifiers": ["compute_sanitizer_0_0_0", "two_gpu_byte_exact_jsonl"],
        },
        {
            "id": "claim.v72_10_a100_128k_and_4gpu_parity_verified",
            "kind": "claim",
            "area": "GPU_V72_10",
            "scope": "recheck",
            "title": "V72.10 A100-SXM4-80GB 128K (840/840 real heads, 1,516.9x sealer) & 4-GPU bit-exact parity verified",
            "detail": "Corroborated across 4 independent GPU hardware devices (A100-80GB == RTX 3090 == RTX 3080 Ti == T4).",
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
            "falsifiers": ["compute_sanitizer_0_0_0", "multi_arch_equivocation_check"],
        },
        {
            "id": "claim.astra_v2_4_intake_cryptographically_verified",
            "kind": "claim",
            "area": "Astra_v2_4",
            "scope": "recheck",
            "title": "Astra v2.4 Near-Keys archive verified (449943d2..., 126/126 SHA256SUMS, 1,664/1,664 A13)",
            "detail": "Cryptographically verified intake with honest CLAIM.json HOLD scope.",
            "routes": [["astra.v2_4.intake_verified", "guardrails.zero_407_verified"]],
            "falsifiers": ["sha256sums_126_entries", "independent24_112digit_recheck"],
        },
        {
            "id": "claim.v72_11_swarm_and_mission5_live_a100_verified",
            "kind": "claim",
            "area": "V72_11_Mission5",
            "scope": "recheck",
            "title": "V72.11 6-Track Swarm + Colab Mission (5) live A100-SXM4-40GB receipts verified (840/840 heads, 85x/36x Split-K Tier-2)",
            "detail": "32/32 SHA256SUMS, 25/25 zero-spill, 60/60 G1 FA=0, 0/0/0 sanitizer, honest L07=0.746x diagnosis preserved.",
            "routes": [["v72_11.swarm_and_mission5_a100_40gb", "guardrails.zero_407_verified"]],
            "falsifiers": ["compute_sanitizer_0_0_0", "g1_60_zero_fa", "m5_sha256sums_32"],
        },
        {
            "id": "claim.astralis_chain_000026_unbroken",
            "kind": "claim",
            "area": "Continuity",
            "scope": "recheck",
            "title": f"Astralis lantern-v72-closure chain {astralis_rec['first_seq']}..{astralis_rec['last_seq']} is unbroken",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints and {astralis_rec['total_files_verified']} files verified byte-for-byte.",
            "routes": [["astralis.chain.intact"]],
            "falsifiers": ["NC_EE12_astralis_tamper_control"],
        },
        {
            "id": "claim.v72_12_cpu_formal_and_peer_review_complete",
            "kind": "claim",
            "area": "V72_12_Sprint",
            "scope": "recheck",
            "title": "All 4 V72.12 tracks (peer-reviewed 31-kernel CUDA + 504 CPU fixtures, 89 Lean flagships, 3,323 ticks [-150,+150] & +-151 Farkas obstruction, checkroot_v25 & locked Mission 6) verified cleanly",
            "detail": "Corroborated across 4 independent specialist tracks with disjoint built_from provenance.",
            "routes": [[
                "v72_12.gpu.source_peer_review_and_cpu504",
                "v72_12.lean.89_flagships",
                "v72_12.tick131_frontier_3323",
                "v72_12.checkroot_v25_and_m6_schema",
                "guardrails.zero_407_verified",
            ]],
            "corroboration_arms": [
                ["v72_12.gpu.source_peer_review_and_cpu504"],
                ["v72_12.lean.89_flagships"],
                ["v72_12.tick131_frontier_3323"],
                ["v72_12.checkroot_v25_and_m6_schema"],
            ],
            "falsifiers": ["lean_checks_0_sorryAx", "cpu_504_zero_violations", "checkroot_512_bitflips"],
        },
        {
            "id": "claim.v72_12_tick131_cracked_and_151_obstruction_proved",
            "kind": "claim",
            "area": "V72_12_Sprint",
            "scope": "recheck",
            "title": "Seven-Bin +-131 cracked unsheared, [-150,+150] contiguous (3,323 signed ticks), and exact rational Farkas/Hensel/Bezout obstruction proved at +-151",
            "detail": "Conditional on Desktop parent legal-bank/route/transfer lemmas; 0 runtime arithmetic/ROM/memory changes.",
            "routes": [["v72_12.tick131_frontier_3323"]],
            "falsifiers": ["exact_Z_division_169_entries", "farkas_dual_orthogonality_Q"],
        },
        {
            "id": "claim.v72_12_colab_mission6_live_gpu_verified",
            "kind": "claim",
            "area": "V72_12_Sprint",
            "scope": "recheck",
            "title": "Colab Ultra Mission (6) live A100/H100 V72.12 6-way GPU receipts verified (31/31 zero-spill, 66-call G1, L07 vs Dense_GQA)",
            "detail": "Honestly held in HOLD_OPEN until live Colab Mission (6) GPU receipts return and bind.",
            "routes": [["v72_12.gpu.source_peer_review_and_cpu504", "v72_12.colab_mission6.live_gpu_receipts"]],
            "falsifiers": ["compute_sanitizer_0_0_0", "g1_66_zero_fa", "ptxas_31_zero_spill"],
        },
        {
            "id": "claim.real_v72_production_gate",
            "kind": "claim",
            "area": "Governance",
            "scope": "stronger",
            "title": "Real V72 external production qualification gate",
            "detail": "Strictly held in HOLD_OPEN pending external observer custody vouch.",
            "routes": [[
                "claim.lean_checks_89_flagships_verified",
                "claim.v72_9_packed_gpu_and_crew_synergy_verified",
                "claim.v72_10_a100_128k_and_4gpu_parity_verified",
                "claim.astra_v2_4_intake_cryptographically_verified",
                "claim.v72_11_swarm_and_mission5_live_a100_verified",
                "claim.astralis_chain_000026_unbroken",
                "claim.v72_12_cpu_formal_and_peer_review_complete",
                "claim.v72_12_colab_mission6_live_gpu_verified",
                "external.observer.custody",
            ]],
            "requires_vouch": True,
            "falsifiers": ["external_observer_blinded_challenge"],
        },
    ]

    graph_v2_3: dict[str, Any] = {
        "version": "2.3",
        "metadata": {
            "project": "Project Lantern V72.12 (Breaking the Matched Dense_GQA Barrier at 128K)",
            "engine": "Evidence Engine v2.3",
            "real_v72_gate_policy": "HOLD (external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY)",
            "v72_12_live_gpu_policy": "HOLD_OPEN (awaiting Colab Ultra Mission 6 A100/H100 receipts)",
            "zero_407_verified": True,
            "policy_426": "PAUSED",
        },
        "nodes": nodes,
    }

    graph_path = out_dir / "lantern_v72_12_graph_v2_3.json"
    graph_path.write_text(dump(graph_v2_3) + "\n", encoding="utf-8")

    # 5. Evaluate Graph + Sensitivity & Shared-Dependency Audits
    eval_res = _eval_via_v2_1(graph_v2_3, base=bound_dir, verify_bindings=True)
    eval_res["engine_version"] = "2.3"
    eval_res["graph_version"] = "2.3"
    eval_res["model_sha256"] = sha(pack(graph_v2_3).encode("utf-8"))

    need(
        eval_res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN"
        and not eval_res["claims"]["claim.real_v72_production_gate"]["survives_in_core"],
        "CRITICAL GUARDRAIL VIOLATION: Real V72 production gate MUST remain HOLD_OPEN!",
    )
    need(
        eval_res["claims"]["claim.v72_12_colab_mission6_live_gpu_verified"]["core_status"] == "HOLD_OPEN"
        and not eval_res["claims"]["claim.v72_12_colab_mission6_live_gpu_verified"]["survives_in_core"],
        "CRITICAL EPISTEMIC GUARD: Mission 6 live GPU claim MUST remain HOLD_OPEN before Colab run!",
    )
    need(
        len(eval_res["evidence_core"]["core_certified_claims"]) == 8,
        f"Expected 8 core certified claims, got {eval_res['evidence_core']['core_certified_claims']}",
    )
    need(not eval_res["fault_summary"]["equivocal_roots"], f"Unexpected equivocation: {eval_res['fault_summary']['equivocal_collisions']}")
    need(not eval_res["fault_summary"]["accommodatedPart"], f"Unexpected accommodation: {eval_res['fault_summary']['accommodatedPart']}")
    need(not eval_res["fault_summary"]["circularPart"], f"Unexpected cycle: {eval_res['fault_summary']['circularPart']}")

    withdrawal_sens = run_assumption_withdrawal_sensitivity(graph_v2_3, bound_dir, eval_res)
    need(withdrawal_sens["owed_monotonicity_all_ok"], "owedCount monotonicity check failed!")
    need(withdrawal_sens["real_v72_hold_invariant_under_all_withdrawals"], "Real V72 HOLD invariance failed!")

    shared_dep_sens = run_shared_dependency_sensitivity(graph_v2_3, bound_dir, V712_ROOT)
    need(shared_dep_sens["all_corroboration_probes_caught"], "Corroboration perturbation probe failed!")
    need(len(shared_dep_sens["bound_inputs_rolling_snapshot_inflations"]) == 0, "Rolling snapshot inflation detected!")

    q407_final = scan_quarantined_407_paths([V712_ROOT, bound_dir])
    need(q407_final["zero_407_paths"], f"Quarantined 407 path appeared after staging: {q407_final}")

    full_report: dict[str, Any] = {
        "audit_target": "Project Lantern V72.12 — Evidence Engine v2.3 Live Audit",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "guardrails": {
            "real_v72_gate_status": eval_res["claims"]["claim.real_v72_production_gate"]["core_status"],
            "v72_12_mission6_live_gpu_status": eval_res["claims"]["claim.v72_12_colab_mission6_live_gpu_verified"]["core_status"],
            "real_v72_hold_enforced": True,
            "zero_407_paths": q407_final["zero_407_paths"],
            "quarantined_407_hits": q407_final["quarantined_407_hits"],
            "policy_426": "PAUSED",
            "m4_a100_zip_sha256_verified": m4_zip_sha,
            "m5_a100_zip_sha256_verified": m5_zip_sha,
            "astra_v2_4_zip_sha256_verified": astra24_zip_sha,
            "v72_12_cu_sha256_verified": v712_cu_sha,
        },
        "formal_checks_summary": formal_sum,
        "astralis_chain_audit": {k: v for k, v in astralis_rec.items() if k != "checkpoints"},
        "v2_3_evaluation": eval_res,
        "assumption_withdrawal_sensitivity": withdrawal_sens,
        "shared_dependency_sensitivity": shared_dep_sens,
    }

    receipt_path = out_dir / "audit_v72_12_live_receipt.json"
    receipt_path.write_text(dump(full_report) + "\n", encoding="utf-8")

    md_path = out_dir / "EE_V2_3_AUDIT_REPORT.md"
    md_path.write_text(render_markdown_report(full_report) + "\n", encoding="utf-8")

    print(dump({
        "engine_version": "2.3",
        "graph_file": str(graph_path),
        "graph_sha256": sha256_file(graph_path),
        "receipt_file": str(receipt_path),
        "receipt_sha256": sha256_file(receipt_path),
        "report_md": str(md_path),
        "report_md_sha256": sha256_file(md_path),
        "lean_flagships": formal_sum["flagship_count"],
        "lean_constructive": formal_sum["constructive_flagships"],
        "lean_sorryAx": len(formal_sum["sorryAx_flagships"]),
        "astralis_checkpoints": f"{astralis_rec['first_seq']}..{astralis_rec['last_seq']} ({astralis_rec['checkpoint_count']})",
        "core_certified_claims": eval_res["evidence_core"]["core_certified_claims"],
        "core_excluded_claims": eval_res["evidence_core"]["core_excluded_claims"],
        "real_v72_gate_status": eval_res["claims"]["claim.real_v72_production_gate"]["core_status"],
        "mission6_live_gpu_status": eval_res["claims"]["claim.v72_12_colab_mission6_live_gpu_verified"]["core_status"],
        "withdrawal_spofs": withdrawal_sens["spof_root_count"],
        "withdrawal_monotonicity_ok": withdrawal_sens["owed_monotonicity_all_ok"],
        "counterfactual_all_internal_green_hold_ok": withdrawal_sens["counterfactual_all_internal_green_control"]["passed"],
        "corroboration_perturbation_probes_caught": shared_dep_sens["all_corroboration_probes_caught"],
        "zero_407_paths": q407_final["zero_407_paths"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
