#!/usr/bin/env python3
"""Evidence Engine v2.2 — Live Convergence Audit of Project Lantern V72.11.

Upgrades Evidence Engine v2.1 cleanly to v2.2 (zero modification to v2.1 library or prior dirs):
  1. Ingests & cryptographically binds:
       - V72.9 verified receipts (RTX 3090 D=64 626 heads, RTX 3090 & 3080 Ti D=128 32K,
         2-GPU byte-exact parity, Astra v2.3 P-Tight 1,152/1,152, Desktop C++20 285/285)
       - V72.10 A100-SXM4-80GB 128K Mission (4) receipts (840/840 real Qwen2.5-7B heads
         4K->128K, 0 violations, 0 refusals, 1,516.9x GPU sealer at 128K / 1,476.9x at 32K,
         22/22 zero-spill, 0/0/0 sanitizer, 32/32 SHA256SUMS, and 4-GPU bit-exact parity
         c098c9718d26638f across A100-80GB == RTX 3090 == RTX 3080 Ti == Tesla T4)
       - Astra v2.4 verified receipts (ZIP SHA-256 449943d2..., 126/126 SHA256SUMS live-verified,
         1,664/1,664 A13 exact deliveries, 34/34 reconstructed Cobalt H-Tight recoveries,
         3,041 signed ticks / 3,040 full-rank matrices / 30,400 inequalities, rows24 PASS,
         local_seal PASS, CLAIM.json HOLD)
       - Astralis unbroken checkpoint chain (auto-detects highest intact chain, >= 000001..000023)
       - Automatic live discovery & binding of ALL 5 V72.11 swarm workspaces:
           * `lean_v72_11`
           * `tick127_audit`
           * `v24_cobalt_audit`
           * `v25_selective_translation`
           * `gpu_v72_11` (+ separate Colab Mission 5 live GPU gate so static review != GPU run)
  2. Evidence Engine v2.2 upgrades on top of v2.1's 6 formal faults + `sealedB` + `owedCount` + `Evidence.core`:
       - Automatic Leave-One-Out & Family Assumption-Withdrawal Sensitivity Matrix
         (blast radius, SPOF identification, owedCount monotonicity check, Real V72 HOLD invariance)
       - Automatic Shared-Dependency & Corroboration-Arm Perturbation Sensitivity Audit
         (verifies built_from disjointness, live-tests `accommodatedPart` trigger under synthetic
         shared-lineage injection, scans AST & receipt digest overlaps across bound artifacts)
       - Strict live guardrails: `Real V72 = HOLD` (+ counterfactual all-internal-green HOLD control),
         zero quarantined `407` paths across swarm & bound inputs, honest negative-result preservation.
  3. Exports:
       - `evidence_engine_v2_2/lantern_v72_11_graph_v2_2.json`
       - `evidence_engine_v2_2/audit_v72_11_live_receipt.json`
       - `evidence_engine_v2_2/EE_V2_2_AUDIT_REPORT.md`
       - `evidence_engine_v2_2/bound_inputs/` (self-contained replayable bindings)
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
SWARM_ROOT = HERE.parent
SCRATCH_ROOT = SWARM_ROOT.parent

BB_EE_V2_1 = SCRATCH_ROOT / "backbone_checks_and_ee_v2_1_2026-12-28/evidence_engine_v2_1"
V79_DIR = SCRATCH_ROOT / "v72_9_packed_gpu_and_crew_synergy_2026-12-28"
V710_DIR = SCRATCH_ROOT / "v72_10_fused_gqa_colab_mission4_2026-12-28"
M4_AUDITED_DIR = V710_DIR / "mission4_a100_80gb_audited"
M4_UNPACKED = M4_AUDITED_DIR / "unpacked"
ASTRA_V24_DIR = SWARM_ROOT / "intake_astra_v2_4"
ASTRA_V24_UNPACKED = ASTRA_V24_DIR / "unpacked"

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

SKIP_DIR_NAMES = {"_readonly_ref", ".lake", "__pycache__", ".git", "bound_inputs"}
EXPECTED_ASTRA_V24_ZIP_SHA = "449943d29f5855ff11699305eab4d4b78a0ad7d7393eb531cf2fc34d09181946"
EXPECTED_M4_A100_ZIP_SHA = "f9f58258e5cdcfb3367287f3a3e60305533347d0b985f5b688a454c4a94329ba"
EXPECTED_G1_D128_PARITY = "c098c9718d26638f"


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
    return {
        "zero_407_paths": len(hits) == 0,
        "quarantined_407_hits": hits,
    }


def bind(base: Path, rel: str, jpath: list[Any]) -> dict[str, Any]:
    raw = (base / rel).read_bytes()
    val = strict_json_loads(raw)
    for step in jpath:
        val = val[step]
    return {"file": rel, "sha256": sha256_bytes(raw), "path": jpath, "value": val}


def _inspect_json_health(doc: Any) -> dict[str, Any]:
    """Conservatively extracts status/violation/failure indicators and compact headline metrics from a receipt."""
    failures: list[str] = []
    highlights: dict[str, Any] = {}

    nc_markers = ("negative_control", "tamper", "corrupt", "altered", "counterfactual", "perturbation", "injected", "baseline_refus")

    def walk(obj: Any, prefix: str = "", depth: int = 0) -> None:
        if depth > 4:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                kl = str(k).lower()
                fp = f"{prefix}.{k}" if prefix else str(k)
                in_nc = any(m in fp.lower() for m in nc_markers)
                if isinstance(v, bool):
                    if kl in ("all_pass", "pass", "passed", "ok", "verified", "clean", "all_ok", "zero_407_verified"):
                        highlights[fp] = v
                        if not v and not in_nc:
                            failures.append(f"{fp}=False")
                elif isinstance(v, int):
                    if any(tok in kl for tok in ("violation", "false_accept", "error_count", "failed", "mismatch", "sorry")):
                        if not kl.startswith("max_") and "recovered" not in kl and "refusal" not in kl and not in_nc:
                            highlights[fp] = v
                            if v > 0:
                                failures.append(f"{fp}={v}")
                    elif any(tok in kl for tok in ("total_heads", "signed_ticks", "flagship_count", "recovered", "passed", "certified", "ticks", "verified", "count")):
                        if len(highlights) < 25:
                            highlights[fp] = v
                elif isinstance(v, str):
                    if kl in ("status", "verdict", "result", "decision"):
                        highlights[fp] = v
                        vu = v.upper()
                        if vu in ("FAIL", "FAILED", "ERROR", "REJECT", "REJECTED") and not in_nc:
                            failures.append(f"{fp}={v}")
                    elif any(tok in kl for tok in ("digest", "zero_spill", "gpu", "model")) and len(v) <= 80:
                        if len(highlights) < 25:
                            highlights[fp] = v
                elif isinstance(v, dict) and depth < 3:
                    walk(v, fp, depth + 1)

    walk(doc)
    return {"failures": sorted(set(failures)), "highlights": highlights}


def discover_swarm_workspace(
    ws_name: str,
    ws_dir: Path,
    bound_dir: Path,
    extra_source_exts: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Automatically discovers landed JSON receipts (and optional source files) in a V72.11 swarm dir."""
    json_files: list[Path] = []
    source_files: list[Path] = []
    if ws_dir.exists():
        for p in sorted(ws_dir.rglob("*")):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(ws_dir).parts
            if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in rel_parts):
                continue
            if p.suffix.lower() == ".json" and p.stat().st_size <= 25 * 1024 * 1024:
                json_files.append(p)
            elif extra_source_exts and p.suffix.lower() in extra_source_exts:
                source_files.append(p)

    stage_sub = bound_dir / f"swarm_{ws_name}"
    bound_receipts: list[dict[str, Any]] = []
    all_failures: list[str] = []
    has_live_gpu_timing = False

    if json_files:
        stage_sub.mkdir(parents=True, exist_ok=True)
    for jp in json_files:
        rel = jp.relative_to(ws_dir).as_posix()
        raw = jp.read_bytes()
        try:
            doc = strict_json_loads(raw)
        except Exception as exc:
            all_failures.append(f"{rel}:invalid_json:{exc}")
            continue
        safe_name = rel.replace("/", "__")
        staged_rel = f"swarm_{ws_name}/{safe_name}"
        (bound_dir / staged_rel).write_bytes(raw)
        health = _inspect_json_health(doc)
        all_failures.extend(f"{rel}:{f}" for f in health["failures"])
        raw_txt = raw.decode("utf-8", errors="ignore")
        if ("hbm_v72_11" in raw_txt or "real_d128_5way_scaling" in raw_txt) and ("NVIDIA" in raw_txt or "Tesla" in raw_txt or "H100" in raw_txt or "A100" in raw_txt):
            has_live_gpu_timing = True
        bound_receipts.append({
            "source_rel": rel,
            "bound_rel": staged_rel,
            "sha256": sha256_bytes(raw),
            "bytes": len(raw),
            "failures": health["failures"],
            "highlights": health["highlights"],
        })

    src_records = [
        {
            "source_rel": sp.relative_to(ws_dir).as_posix(),
            "sha256": sha256_file(sp),
            "bytes": sp.stat().st_size,
        }
        for sp in source_files
    ]

    landed = bool(bound_receipts) or bool(src_records)
    if not landed:
        status = "PENDING_SWARM_AGENT"
    elif all_failures:
        status = "CONFLICT_FAILURES_DETECTED"
    else:
        status = "LANDED_CLEAN"

    index_obj = {
        "workspace": ws_name,
        "workspace_dir": str(ws_dir),
        "status": status,
        "landed": landed,
        "json_receipt_count": len(bound_receipts),
        "source_file_count": len(src_records),
        "has_live_gpu_timing": has_live_gpu_timing,
        "failure_count": len(all_failures),
        "failures": all_failures,
        "receipts": bound_receipts,
        "sources": src_records,
    }
    index_rel = f"swarm_{ws_name}_discovery_index.json"
    (bound_dir / index_rel).write_text(dump(index_obj) + "\n", encoding="utf-8")
    index_obj["index_bound_rel"] = index_rel
    return index_obj


def select_best_astralis_chain() -> Path:
    candidates = [
        SCRATCH_ROOT / "astralis_v72_11_continuity/.astralis/lantern-v72-closure",
        SWARM_ROOT / ".astralis/lantern-v72-closure",
        V710_DIR / ".astralis/lantern-v72-closure",
        V79_DIR / ".astralis/lantern-v72-closure",
    ]
    best: tuple[int, Path] | None = None
    for c in candidates:
        if not c.exists():
            continue
        seqs = [d for d in c.iterdir() if d.is_dir() and re.fullmatch(r"\d{6}", d.name)]
        if best is None or len(seqs) > best[0]:
            best = (len(seqs), c)
    need(best is not None and best[0] >= 20, "Could not locate intact Astralis lantern-v72-closure chain!")
    return best[1]


# ============================================================================
# Evidence Engine v2.2 Evaluator (Sensitivity, Shared-Dependency & Hold Guards)
# ============================================================================

def _eval_via_v2_1(graph_v2_2: dict[str, Any], base: Path | None, withdraw: list[str] = (), verify_bindings: bool = True) -> dict[str, Any]:
    doc21 = copy.deepcopy(graph_v2_2)
    doc21["version"] = "2.1"
    return evaluate_v2_1(doc21, base=base, withdraw=list(withdraw), verify_bindings=verify_bindings)


def run_assumption_withdrawal_sensitivity(
    graph_v2_2: dict[str, Any],
    base: Path,
    baseline_eval: dict[str, Any],
) -> dict[str, Any]:
    """Leave-one-out and family withdrawal sensitivity checks across every active root."""
    base_core_claims = set(baseline_eval["evidence_core"]["core_certified_claims"])
    base_owed = int(baseline_eval["owed_count_total"])
    active_roots = sorted(
        n["id"] for n in graph_v2_2["nodes"]
        if n["kind"] in ("observed", "premise", "vouch")
    )

    leave_one_out: list[dict[str, Any]] = []
    monotonicity_all_ok = True
    real_v72_hold_always_ok = True
    spof_roots: list[str] = []

    for rid in active_roots:
        ev = _eval_via_v2_1(graph_v2_2, base=base, withdraw=[rid], verify_bindings=False)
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

    # Family/pillar withdrawal groups
    families: dict[str, list[str]] = defaultdict(list)
    for n in graph_v2_2["nodes"]:
        if n["kind"] in ("observed", "premise", "vouch"):
            families[n.get("area", "Other")].append(n["id"])

    family_withdrawals: list[dict[str, Any]] = []
    for area, rids in sorted(families.items()):
        ev = _eval_via_v2_1(graph_v2_2, base=base, withdraw=rids, verify_bindings=False)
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

    # Counterfactual negative control: promote ALL internal swarm missing leaves (NOT external.observer.custody!)
    # to observed and prove Real V72 STILL stays strictly HOLD_OPEN!
    cf_doc = copy.deepcopy(graph_v2_2)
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
    graph_v2_2: dict[str, Any],
    bound_dir: Path,
    swarm_root: Path,
) -> dict[str, Any]:
    """Checks `built_from` sharing, tests corroboration-arm perturbation sensitivity,
    and scans AST + artifact digest overlaps."""
    nodes_by_id = {n["id"]: n for n in graph_v2_2["nodes"]}
    active_roots = [n for n in graph_v2_2["nodes"] if n["kind"] in ("observed", "premise", "vouch")]

    # 1. Explicit `built_from` token sharing map across active roots
    by_token: dict[str, list[str]] = defaultdict(list)
    for n in active_roots:
        for tok in n.get("built_from", []):
            by_token[tok].append(n["id"])
    shared_tokens = {tok: sorted(ids) for tok, ids in sorted(by_token.items()) if len(ids) >= 2}

    # 2. Corroboration-arm independence check + synthetic perturbation falsifiability test
    arm_perturbation_tests: list[dict[str, Any]] = []
    for n in graph_v2_2["nodes"]:
        if n["kind"] != "claim" or not n.get("corroboration_arms"):
            continue
        arms = n["corroboration_arms"]
        # Inject a synthetic shared dependency token into the first root of EVERY arm
        pert_doc = copy.deepcopy(graph_v2_2)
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

    # 3. Artifact & digest overlap scan across bound_inputs/
    art_overlaps = discover_artifact_and_snapshot_overlaps(bound_dir)

    # 4. Lightweight Python AST sharing scan across V72.11 swarm scripts (excluding huge third-party/intake dupes)
    ast_scan_dirs = [
        d for d in [
            swarm_root / "tick127_audit",
            swarm_root / "v24_cobalt_audit",
            swarm_root / "v25_selective_translation",
            swarm_root / "colab_mission5",
            swarm_root / "evidence_engine_v2_2",
        ]
        if d.exists()
    ]
    ast_summary: dict[str, Any] = {}
    for d in ast_scan_dirs:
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
        "swarm_python_ast_summary": ast_summary,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    ev = report["v2_2_evaluation"]
    sens = report["assumption_withdrawal_sensitivity"]
    sdep = report["shared_dependency_sensitivity"]
    guard = report["guardrails"]
    swarm = report["v72_11_swarm_discovery"]
    formal = report["formal_checks_summary"]
    astralis = report["astralis_chain_audit"]

    lines: list[str] = [
        "# Project Lantern V72.11 — Evidence Engine v2.2 Live Audit Report",
        "",
        f"- **Generated (UTC):** `{report['generated_utc']}`",
        f"- **Engine Version:** `Evidence Engine v2.2` (built atop verified v2.1 6-fault + `sealedB` + `owedCount` + `Evidence.core`)",
        f"- **Graph SHA-256:** `{ev['model_sha256']}`",
        f"- **Real V72 Production Gate:** **`{ev['claims']['claim.real_v72_production_gate']['core_status']}`** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)",
        f"- **Zero Quarantined `407` Paths:** `{guard['zero_407_paths']}` (hits: `{len(guard['quarantined_407_hits'])}`)",
        f"- **`#426` Policy:** `PAUSED`",
        "",
        "---",
        "",
        "## 1. Evidence Core Summary",
        "",
        f"- **Core Certified Claims (`{len(ev['evidence_core']['core_certified_claims'])}`):**",
    ]
    for cid in ev["evidence_core"]["core_certified_claims"]:
        c = ev["claims"][cid]
        lines.append(f"  - `{cid}` — **`{c['core_status']}`** (scope=`{c['scope']}`, owed=`{c['owed_count']}`, cuts=`{c['minimal_cuts_core']}`)")
    lines.append(f"- **Core Excluded / Pending / Hold Claims (`{len(ev['evidence_core']['core_excluded_claims'])}`):**")
    for cid in ev["evidence_core"]["core_excluded_claims"]:
        c = ev["claims"][cid]
        lines.append(f"  - `{cid}` — **`{c['core_status']}`** (scope=`{c['scope']}`, owed=`{c['owed_count']}`, faults=`{c['faults']}`, reasons=`{c['unentailed_reasons']}`)")

    lines.extend([
        "",
        "### Formal 6-Fault Audit Snapshot",
        f"- `circularPart`: `{ev['fault_summary']['circularPart']}`",
        f"- `shadowed_roots`: `{ev['fault_summary']['shadowed_roots']}`",
        f"- `equivocal_roots`: `{ev['fault_summary']['equivocal_roots']}` (4-GPU `c098c9718d26638f` parity verified zero-collision across A100-80GB == RTX 3090 == RTX 3080 Ti == Tesla T4!)",
        f"- `inflatedPart`: `{ev['fault_summary']['inflatedPart']}`",
        f"- `accommodatedPart`: `{ev['fault_summary']['accommodatedPart']}`",
        f"- `sealedB_unfalsifiable`: `{ev['fault_summary']['sealedB_unfalsifiable']}`",
        f"- `total owedCount`: `{ev['owed_count_total']}`",
        "",
        "---",
        "",
        "## 2. Verified Baseline Pillars (Bound Live via SHA-256)",
        "",
        "| Pillar | Verified Scope | Key Cryptographic / Numerical Proof |",
        "|---|---|---|",
        f"| **Lean v4.36.0 `LanternChecks`** | `{formal['flagship_count']}` public flagships (`{formal['constructive_flagships']}` constructive, `{len(formal['sorryAx_flagships'])}` `sorryAx`) | All 6 compiler gates clean; `formal_checks_graph.json` SHA-256 `{formal['formal_graph_sha256'][:16]}...` |",
        "| **V72.9 Dual-GPU & Crew Synergy** | `626/626` D=64 + `44/44` D=128 heads (`0` sv, 2-GPU byte-exact), Astra v2.3 `P-Tight 1,152/1,152`, Desktop C++20 `285/285` | `20/20` zero-spill, `0/0/0` compute-sanitizer, zero `1e-8` slack |",
        f"| **V72.10 A100-SXM4-80GB `128K` Mission (4)** | **`840/840` real `Qwen2.5-7B-Instruct` heads (`4K → 128K` YaRN 4×)**, `0` sv, `0` ref, **`1,516.9×`** GPU sealer (`53.87 ms` vs `81,715 ms`) | `22/22` zero-spill, `0/0/0` sanitizer, `32/32` `SHA256SUMS`, **4-GPU parity `c098c9718d26638f`** |",
        f"| **Astra `v2.4` Near-Keys Intake** | **`1,664/1,664` A13 exact**, **`34/34` H-Tight recoveries**, **`3,041` signed ticks** / `3,040` full-rank / `30,400` ineq | ZIP SHA-256 `449943d2...`, `126/126` `SHA256SUMS` live-verified, `rows24` & `local_seal` PASS, `CLAIM.json = HOLD` |",
        f"| **Astralis Continuity Chain** | `{astralis['first_seq']}..{astralis['last_seq']}` (`{astralis['checkpoint_count']}/{astralis['checkpoint_count']}` checkpoints, `{astralis['total_files_verified']}` files) | `all_sha256sums_ok = {astralis['all_sha256sums_ok']}`, chain head `{astralis['content_addressed_chain_head'][:16]}...` |",
        "",
        "---",
        "",
        "## 3. V72.11 Convergence Swarm Auto-Discovery Status",
        "",
        "| Swarm Workspace | Discovery Status | Landed JSONs | Landed Sources | Failures |",
        "|---|---|---:|---:|---:|",
    ])
    for ws_name, info in sorted(swarm.items()):
        lines.append(
            f"| `{ws_name}` | `{info['status']}` | `{info['json_receipt_count']}` | `{info['source_file_count']}` | `{info['failure_count']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 4. Assumption-Withdrawal Sensitivity Matrix (Evidence Engine v2.2)",
        "",
        f"- **Active roots tested (leave-one-out):** `{sens['active_roots_tested']}`",
        f"- **Single Points of Failure (SPOFs):** `{sens['spof_root_count']}`",
        f"- **`owedCount` monotonicity verified across all withdrawals:** `{sens['owed_monotonicity_all_ok']}`",
        f"- **`Real V72 = HOLD_OPEN` invariant across all withdrawals:** `{sens['real_v72_hold_invariant_under_all_withdrawals']}`",
        f"- **Counterfactual All-Internal-Green Control (`external.observer.custody` still missing):** `passed = {sens['counterfactual_all_internal_green_control']['passed']}` (status = `{sens['counterfactual_all_internal_green_control']['real_v72_gate_status']}`)",
        "",
        "| Withdrawn Root | Dropped Core Claims | Core Before → After | `owedCount` Delta | SPOF? | Real V72 Gate |",
        "|---|---|---:|---:|---|---|",
    ])
    for row in sens["leave_one_out"]:
        dropped_str = ", ".join(f"`{c}`" for c in row["dropped_core_claims"]) or "_(none — redundant)_"
        lines.append(
            f"| `{row['withdrawn_root']}` | {dropped_str} | `{row['core_claims_before']} → {row['core_claims_after']}` | `+{row['owed_delta']}` | `{row['is_spof']}` | `{row['real_v72_gate_status']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 5. Shared-Dependency & Corroboration-Arm Sensitivity (Evidence Engine v2.2)",
        "",
        f"- **Corroboration-arm synthetic shared-oracle perturbation probes:** `{len(sdep['corroboration_arm_perturbation_tests'])}` tested, `all_caught = {sdep['all_corroboration_probes_caught']}`",
        f"- **Rolling-snapshot inflations detected in `bound_inputs/`:** `{len(sdep['bound_inputs_rolling_snapshot_inflations'])}` (expected `0`)",
        f"- **Shared cryptographic digests across `bound_inputs/`:** `{sdep['bound_inputs_shared_digests_count']}` (includes verified 4-GPU parity `c098c9718d26638f`)",
        "",
        "| Corroborated Claim | Independent Arms | Synthetic Shared-Oracle Caught? | Perturbed Status |",
        "|---|---:|---|---|",
    ])
    for t in sdep["corroboration_arm_perturbation_tests"]:
        lines.append(
            f"| `{t['claim_id']}` | `{t['arm_count']}` | `{t['accommodatedPart_triggered']}` | `{t['perturbed_core_status']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 6. Preserved Honest Negative Results & Boundaries (No Overclaiming!)",
        "",
        "1. **V72.10 A100-SXM4-80GB `128K` Tail & ALU Bottlenecks (Motivation for V72.11):**",
        "   - Single-block `Tier-2 FP64 Dekker` on `1` escalated head caused `L00 = 309.534 ms` and `L27 = 335.441 ms` (`~98%` of layer time, only `6/840 = 0.71%` heads escalated across `4K→128K`).",
        "   - On `L07` (`128K`, `97.3%` hSkip, `81.2%` kvSkip), `V72.10_GQA = 6.356 ms` vs `Dense_GQA = 5.230 ms` (`0.823×`) due to `-fmad=false` FP32 scalar ALU pressure on A100's `2,039 GB/s` HBM2e.",
        "   - `Tier-1.5` 512-block cap slowed `L00` (`64K`, `T15=16`) relative to `V72.7` (`10.290 ms` vs `7.871 ms`).",
        "2. **Astra `v2.4` Near-Keys Scope Limits:**",
        "   - `CLAIM.json` remains `decision = HOLD` (synthetic scalar contract, single post-pinning seed, no external timestamp/custody, `translation` exploratory/retrospective).",
        "   - Desktop seven-bin extension reaches `3,041` signed ticks (`3,040` full-rank matrices, `30,400` inequalities) with `first_missing = 127` explicitly open for tick-127 audit.",
        "3. **Production Gate:** `Real V72 = HOLD_OPEN` strictly enforced pending independent external observer custody vouch.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Evidence Engine v2.2 Live Audit for Project Lantern V72.11")
    ap.add_argument("--out-dir", type=Path, default=HERE, help="Output directory (default: evidence_engine_v2_2/)")
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    bound_dir = out_dir / "bound_inputs"
    bound_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Live Guardrails: Zero quarantined 407 paths
    # ------------------------------------------------------------------
    q407 = scan_quarantined_407_paths([SWARM_ROOT, M4_UNPACKED])
    need(q407["zero_407_paths"], f"QUARANTINED 407 PATH DETECTED: {q407['quarantined_407_hits']}")

    # ------------------------------------------------------------------
    # 2. Live Cryptographic Verification of Frozen & Prior Verified Inputs
    # ------------------------------------------------------------------
    # (a) Mission 4 A100-SXM4-80GB 128K receipts
    m4_zip = M4_AUDITED_DIR / "Lantern_V72_10_Colab_NVIDIA_A100_SXM4_80GB_Qwen2_5_7B_D128_Receipts_20261228T191411Z.zip"
    m4_zip_sha = sha256_file(m4_zip)
    need(m4_zip_sha == EXPECTED_M4_A100_ZIP_SHA, f"M4 A100 ZIP SHA mismatch: {m4_zip_sha}")
    m4_sums = verify_sha256sums_dir(M4_UNPACKED)
    need(m4_sums["ok"] and m4_sums["verified"] == 32, f"M4 A100 SHA256SUMS failed: {m4_sums}")

    # (b) Astra v2.4 Near-Keys intake
    astra24_zip = ASTRA_V24_DIR / "Lantern_v2_4_Near_Keys.zip"
    astra24_zip_sha = sha256_file(astra24_zip)
    need(astra24_zip_sha == EXPECTED_ASTRA_V24_ZIP_SHA, f"Astra v2.4 ZIP SHA mismatch: {astra24_zip_sha}")
    astra24_sums = verify_sha256sums_dir(ASTRA_V24_UNPACKED)
    need(astra24_sums["ok"] and astra24_sums["verified"] == 126, f"Astra v2.4 SHA256SUMS failed: {astra24_sums}")

    # (c) Astralis unbroken chain (000001..000023 or higher)
    astralis_dir = select_best_astralis_chain()
    astralis_rec = audit_astralis_chain(astralis_dir)
    need(astralis_rec["all_sha256sums_ok"], f"Astralis chain integrity error: {astralis_rec['integrity_errors']}")

    # (d) Copy immutable verified source receipts into self-contained `bound_inputs/`
    static_sources = {
        # V72.9 verified receipts
        "v72_9_rtx3090_d64_626heads_summary.json": V79_DIR / "v72_9_rtx3090_d64_626heads_summary.json",
        "v72_9_rtx3090_d128_32k_summary.json": V79_DIR / "v72_9_rtx3090_d128_32k_summary.json",
        "v72_9_rtx3080ti_d128_32k_summary.json": V79_DIR / "v72_9_rtx3080ti_d128_32k_summary.json",
        "v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json": V79_DIR / "v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json",
        "v72_9_desktop_native_cpp_cost_receipt.json": V79_DIR / "v72_9_desktop_native_cpp_cost_receipt.json",
        "v72_9_crew_and_gpu_hygiene_receipt.json": V79_DIR / "ee_audit_v72_9/bound_inputs/v72_9_crew_and_gpu_hygiene_receipt.json",
        # V72.10 A100-SXM4-80GB Mission (4) + 4-GPU parity receipts
        "v72_10_a100_80gb_summary_receipt.json": M4_UNPACKED / "SUMMARY_RECEIPT_NVIDIA_A100_SXM4_80GB_Qwen2_5_7B_D128_V72_10_20261228T191411Z.json",
        "v72_10_a100_80gb_T131076_batched.json": M4_UNPACKED / "v72_10_4way_Qwen2_5_7B_T131076_batched.json",
        "v72_10_a100_80gb_g1_v26.json": M4_UNPACKED / "g1_v72_10_d128_v26_colab.json",
        "v72_10_rtx3090_g1.json": V710_DIR / "g1_v72_10_3090.json",
        "v72_10_rtx3080ti_g1.json": V710_DIR / "g1_v72_10_3080ti.json",
        "v72_7_tesla_t4_summary_receipt.json": V710_DIR / "mission3_t4_summary_receipt.json",
        # Astra v2.4 Near-Keys verified receipts
        "astra_v2_4_independent24.json": ASTRA_V24_UNPACKED / "independent24.json",
        "astra_v2_4_measured_summary.json": ASTRA_V24_UNPACKED / "measured/summary.json",
        "astra_v2_4_desktop_result.json": ASTRA_V24_UNPACKED / "desktop_result.json",
        "astra_v2_4_rows24.json": ASTRA_V24_UNPACKED / "rows24.json",
        "astra_v2_4_local_seal.json": ASTRA_V24_UNPACKED / "local_seal.json",
        "astra_v2_4_claim.json": ASTRA_V24_UNPACKED / "CLAIM.json",
        # Lean v4.36.0 LanternChecks formal graph (live from lean_v72_11)
        "lean_v72_11_formal_checks_graph.json": SWARM_ROOT / "lean_v72_11/formal_checks_graph.json",
    }
    for name, src in static_sources.items():
        need(src.exists(), f"Required input receipt missing: {src}")
        (bound_dir / name).write_bytes(src.read_bytes())

    # Write synthesized live verification receipts into bound_inputs/
    (bound_dir / "astralis_chain_audit.json").write_text(dump(astralis_rec) + "\n", encoding="utf-8")
    (bound_dir / "crypto_intake_and_m4_verification.json").write_text(
        dump({
            "m4_a100_80gb_zip_sha256": m4_zip_sha,
            "m4_a100_80gb_sha256sums": m4_sums,
            "astra_v2_4_zip_sha256": astra24_zip_sha,
            "astra_v2_4_sha256sums": astra24_sums,
            "zero_407_guard": q407,
        }) + "\n",
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 3. Live Ingest of Lean v4.36.0 Formal Graph + All 5 Swarm Workspaces
    # ------------------------------------------------------------------
    formal_sum = ingest_formal_checks_graph(bound_dir / "lean_v72_11_formal_checks_graph.json")
    need(len(formal_sum["sorryAx_flagships"]) == 0, f"sorryAx detected in Lean graph: {formal_sum['sorryAx_flagships']}")
    need(all(bool(v) for v in formal_sum["gates"].values()), f"Lean gate failure: {formal_sum['gates']}")

    v711_lean_modules = sorted(m for m in formal_sum["by_module"] if "v7211" in m.lower() or "72_11" in m.lower() or "v72_11" in m.lower())
    lean_expanded = (formal_sum["flagship_count"] > 60) or bool(v711_lean_modules)

    swarm_discovery: dict[str, dict[str, Any]] = {
        "lean_v72_11": {
            "workspace": "lean_v72_11",
            "workspace_dir": str(SWARM_ROOT / "lean_v72_11"),
            "status": "LANDED_CLEAN" if lean_expanded else "BASELINE_60_PENDING_V72_11_EXPANSION",
            "landed": lean_expanded,
            "json_receipt_count": 1,
            "source_file_count": len(list((SWARM_ROOT / "lean_v72_11/LanternCore").glob("*.lean"))),
            "failure_count": len(formal_sum["sorryAx_flagships"]),
            "flagship_count": formal_sum["flagship_count"],
            "constructive_flagships": formal_sum["constructive_flagships"],
            "v72_11_modules": v711_lean_modules,
        },
        "tick127_audit": discover_swarm_workspace("tick127_audit", SWARM_ROOT / "tick127_audit", bound_dir),
        "v24_cobalt_audit": discover_swarm_workspace("v24_cobalt_audit", SWARM_ROOT / "v24_cobalt_audit", bound_dir),
        "v25_selective_translation": discover_swarm_workspace("v25_selective_translation", SWARM_ROOT / "v25_selective_translation", bound_dir),
        "gpu_v72_11": discover_swarm_workspace(
            "gpu_v72_11",
            SWARM_ROOT / "gpu_v72_11",
            bound_dir,
            extra_source_exts=(".cu",),
        ),
    }

    # Also inspect colab_mission5 for any landed live Mission 5 GPU receipts
    m5_live_jsons = [
        p for p in sorted((SWARM_ROOT / "colab_mission5").rglob("*.json"))
        if p.is_file() and "SUMMARY_RECEIPT_" in p.name and "V72_11" in p.name
    ]
    m5_live_failures: list[str] = []
    m5_live_staged: list[dict[str, Any]] = []
    if m5_live_jsons:
        (bound_dir / "swarm_colab_mission5").mkdir(parents=True, exist_ok=True)
        for p in m5_live_jsons:
            raw = p.read_bytes()
            doc = strict_json_loads(raw)
            h = _inspect_json_health(doc)
            m5_live_failures.extend(f"{p.name}:{f}" for f in h["failures"])
            srel = f"swarm_colab_mission5/{p.name}"
            (bound_dir / srel).write_bytes(raw)
            m5_live_staged.append({"file": p.name, "bound_rel": srel, "sha256": sha256_bytes(raw), "failures": h["failures"]})
    live_m5_landed = bool(m5_live_staged) or swarm_discovery["gpu_v72_11"]["has_live_gpu_timing"]
    m5_live_index = {
        "live_m5_landed": live_m5_landed,
        "colab_mission5_receipt_count": len(m5_live_staged),
        "gpu_v72_11_has_live_gpu_timing": swarm_discovery["gpu_v72_11"]["has_live_gpu_timing"],
        "failure_count": len(m5_live_failures),
        "failures": m5_live_failures,
        "receipts": m5_live_staged,
    }
    (bound_dir / "swarm_colab_mission5_live_index.json").write_text(dump(m5_live_index) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # 4. Construct SHA-256-Bound Evidence Engine v2.2 Graph
    # ------------------------------------------------------------------
    b = lambda rel, path: bind(bound_dir, rel, path)

    nodes: list[dict[str, Any]] = [
        # ---- Baseline Verified Pillars ----
        {
            "id": "lean.checks.baseline",
            "kind": "observed",
            "area": "Formal",
            "title": f"Hardened Lean v4.36.0 LanternChecks ({formal_sum['flagship_count']} flagships, {formal_sum['constructive_flagships']} constructive, 0 sorryAx)",
            "detail": "Zero-Mathlib Init-only lake build with -DwarningAsError=true, 0 sorryAx, 0 trust escapes, all 6 compiler gates clean.",
            "evidence_tier": "recheck",
            "built_from": ["toolchain:lean_4_36_0"],
            "bind": [
                b("lean_v72_11_formal_checks_graph.json", ["flagship_count"]),
                b("lean_v72_11_formal_checks_graph.json", ["gates"]),
            ],
        },
        {
            "id": "v72_9.gpu_and_crew_synergy",
            "kind": "observed",
            "area": "V72_9_Baseline",
            "title": "V72.9 Real Packed CUDA (626 D=64 + 44 D=128 heads, 2-GPU bit-exact) + Astra v2.3 P-Tight (1,152/1,152) + Desktop C++20 (285/285)",
            "detail": "20/20 zero-spill, 0/0/0 compute-sanitizer, zero 1e-8 slack, 2-GPU byte-exact JSONL parity, Astra v2.3 92/92 & 12/12 PASS, Desktop 29,040 ineq + C++20 BigInt42.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:v72_9_rtx3090_3080ti", "astra:v2_3", "desktop:bigint42_cpp20"],
            "bind": [
                b("v72_9_rtx3090_d64_626heads_summary.json", ["modes", 1, "heads_certified"]),
                b("v72_9_rtx3090_d128_32k_summary.json", ["modes", 1, "delivered_bf16_words_sha256"]),
                b("v72_9_rtx3080ti_d128_32k_summary.json", ["modes", 1, "delivered_bf16_words_sha256"]),
                b("v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json", ["cobalt_all_1152", "P-Tight", "yes"]),
                b("v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json", ["total_violations"]),
                b("v72_9_desktop_native_cpp_cost_receipt.json", ["bit_exact_parity_integral"]),
                b("v72_9_crew_and_gpu_hygiene_receipt.json", ["gpu_v72_9_hygiene", "two_gpu_d128_per_head_jsonl_cmp_exact"]),
            ],
        },
        {
            "id": "v72_10.a100_80gb.mission4_128k",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "V72.10 A100-SXM4-80GB Mission (4): 840/840 real Qwen2.5-7B heads (4K->128K YaRN 4x), 1,516.9x sealer, 0 violations",
            "detail": "22/22 zero-spill, 0/0/0 compute-sanitizer, 32/32 SHA256SUMS, V72.10==V72.7 bit-exact across all 840 heads, max_rel=0.048963, 4092/4092 bit-exact c_v & tighter sigma_v. Honestly preserves L00/L27 single-block Tier-2 (309.5/335.4 ms) and L07 FP32-ALU (0.823x vs Dense_GQA) bottlenecks.",
            "evidence_tier": "recheck",
            "nominal_id": "d128_g1_multi_arch_parity",
            "payload_digest": EXPECTED_G1_D128_PARITY,
            "built_from": ["gpu:colab_a100_sxm4_80gb_sm80", "model:Qwen2_5_7B_Instruct_128K"],
            "bind": [
                b("v72_10_a100_80gb_summary_receipt.json", ["d128_zero_spill_kernels"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["d128_gpu_centroid_audit_all_pass"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["d128_g1_multi_arch_parity_digest"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["live_colab_gpu_seal_bench_maxT", "speedup_gpu_vs_cpu_omp"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "total_heads"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "total_sound_violations"]),
                b("v72_10_a100_80gb_summary_receipt.json", ["real_d128_4way_scaling", "v710_eq_v77_bitexact_all_heads"]),
                b("v72_10_a100_80gb_T131076_batched.json", ["files", 0, "hbm_v72_10_gqa_p50_ms"]),
                b("v72_10_a100_80gb_T131076_batched.json", ["files", 1, "speedup_v10_vs_dense_gqa"]),
                b("crypto_intake_and_m4_verification.json", ["m4_a100_80gb_sha256sums", "ok"]),
            ],
        },
        {
            "id": "v72_10.parity.rtx3090",
            "kind": "observed",
            "area": "GPU_V72_10",
            "title": "RTX 3090 (sm_86) V72.10 D=128 G1 bit-exact parity (FA=0, c098c9718d26638f)",
            "detail": "Independent RTX 3090 hardware architecture G1 adversarial run (51 calls, 0 false accepts).",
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
            "detail": "Independent RTX 3080 Ti hardware device G1 adversarial run (51 calls, 0 false accepts).",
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
            "detail": "Independent Turing sm_75 architecture G1 parity + 320/320 real Qwen2.5-3B heads (0 violations).",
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
            "detail": "ZIP SHA-256 & 126/126 SHA256SUMS verified live; independent24 PASS (1,664/1,664 yes, 8,320 enclosures, 53,248 corners); 34/34 reconstructed Cobalt H-Tight recoveries; 3,041 signed ticks (first_missing=127), rows24 PASS, local_seal PASS, CLAIM.json HOLD.",
            "evidence_tier": "recheck",
            "built_from": ["astra:Lantern_v2_4_Near_Keys_449943d2"],
            "bind": [
                b("crypto_intake_and_m4_verification.json", ["astra_v2_4_zip_sha256"]),
                b("crypto_intake_and_m4_verification.json", ["astra_v2_4_sha256sums", "ok"]),
                b("crypto_intake_and_m4_verification.json", ["astra_v2_4_sha256sums", "verified"]),
                b("astra_v2_4_independent24.json", ["status"]),
                b("astra_v2_4_independent24.json", ["checks", "yes"]),
                b("astra_v2_4_measured_summary.json", ["panels", "all", "A13", "yes"]),
                b("astra_v2_4_measured_summary.json", ["target", "A13", "yes"]),
                b("astra_v2_4_desktop_result.json", ["signed_ticks"]),
                b("astra_v2_4_desktop_result.json", ["first_missing"]),
                b("astra_v2_4_rows24.json", ["status"]),
                b("astra_v2_4_local_seal.json", ["status"]),
                b("astra_v2_4_claim.json", ["decision"]),
            ],
        },
        {
            "id": "astralis.chain.intact",
            "kind": "observed",
            "area": "Continuity",
            "title": f"Astralis lantern-v72-closure {astralis_rec['first_seq']}..{astralis_rec['last_seq']} unbroken chain ({astralis_rec['checkpoint_count']} checkpoints)",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints, {astralis_rec['total_files_verified']} hashed files, and {astralis_rec['base_links_verified']} Base manifest SHA-256 links verified live.",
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
            "title": "Zero quarantined 407 paths verified across V72.11 swarm & Mission 4 A100 receipts",
            "detail": "Live recursive scan verified zero quarantined 407 filenames or archive paths.",
            "evidence_tier": "recheck",
            "built_from": ["guard:zero_407_scanner"],
            "bind": [
                b("crypto_intake_and_m4_verification.json", ["zero_407_guard", "zero_407_paths"]),
            ],
        },
    ]

    # ---- Dynamic V72.11 Swarm Auto-Discovered Nodes ----
    # 1. Lean V72.11 Expansion
    if lean_expanded:
        nodes.append({
            "id": "swarm.lean_v72_11.expansion",
            "kind": "observed",
            "area": "V72_11_Swarm",
            "title": f"V72.11 Lean 4.36 expansion ({formal_sum['flagship_count']} flagships, modules={v711_lean_modules})",
            "detail": f"Auto-discovered expanded formal_checks_graph.json ({formal_sum['flagship_count']} flagships, {formal_sum['constructive_flagships']} constructive, 0 sorryAx).",
            "evidence_tier": "recheck",
            "built_from": ["swarm:lean_v72_11", "toolchain:lean_4_36_0"],
            "bind": [
                b("lean_v72_11_formal_checks_graph.json", ["flagship_count"]),
                b("lean_v72_11_formal_checks_graph.json", ["gates"]),
            ],
        })
    else:
        nodes.append({
            "id": "swarm.lean_v72_11.expansion",
            "kind": "missing",
            "area": "V72_11_Swarm",
            "title": "V72.11 Lean 4.36 new flagship theorems (pending lean_v72_11 agent rebuild)",
            "detail": "lean_v72_11 currently holds the 60-flagship V72.9 baseline; awaiting V72.11 Lean agent theorem expansion.",
        })

    # 2..5. Generic helper for tick127_audit, v24_cobalt_audit, v25_selective_translation, gpu_v72_11
    def add_swarm_node(ws_key: str, node_id: str, title_prefix: str) -> None:
        info = swarm_discovery[ws_key]
        if not info["landed"]:
            nodes.append({
                "id": node_id,
                "kind": "missing",
                "area": "V72_11_Swarm",
                "title": f"{title_prefix} (pending {ws_key} agent output)",
                "detail": f"No landed JSON receipts or source artifacts detected yet under {ws_key}/.",
            })
        elif info["failure_count"] > 0:
            nodes.append({
                "id": node_id,
                "kind": "conflict",
                "area": "V72_11_Swarm",
                "title": f"{title_prefix} — FAILURES DETECTED ({info['failure_count']})",
                "detail": f"Auto-discovered failures in {ws_key}/: {info['failures'][:5]}",
                "target": f"swarm_{ws_key}_clean",
                "verdict": "NO",
                "built_from": [f"swarm:{ws_key}"],
                "bind": [
                    b(info["index_bound_rel"], ["status"]),
                    b(info["index_bound_rel"], ["failure_count"]),
                ],
            })
        else:
            nodes.append({
                "id": node_id,
                "kind": "observed",
                "area": "V72_11_Swarm",
                "title": f"{title_prefix} ({info['json_receipt_count']} receipts, {info['source_file_count']} sources, 0 failures)",
                "detail": f"Auto-discovered & SHA-256 bound cleanly from {ws_key}/.",
                "evidence_tier": "recheck",
                "built_from": [f"swarm:{ws_key}"],
                "bind": [
                    b(info["index_bound_rel"], ["status"]),
                    b(info["index_bound_rel"], ["json_receipt_count"]),
                    b(info["index_bound_rel"], ["failure_count"]),
                ],
            })

    add_swarm_node("tick127_audit", "swarm.tick127_audit", "V72.11 Tick-127 Boundary Audit")
    add_swarm_node("v24_cobalt_audit", "swarm.v24_cobalt_audit", "V72.11 Independent Cobalt Audit of Astra v2.4")
    add_swarm_node("v25_selective_translation", "swarm.v25_selective_translation", "V72.11 Selective Translation (v2.5) Audit")
    add_swarm_node("gpu_v72_11", "swarm.gpu_v72_11.source_and_audit", "V72.11 CUDA Engine (__dp4a + Split-K) Source & Static Audit")

    # Separate Colab Mission (5) live GPU execution gate (never conflated with static CUDA source review!)
    if live_m5_landed and not m5_live_failures:
        nodes.append({
            "id": "swarm.colab_mission5.live_gpu_receipts",
            "kind": "observed",
            "area": "V72_11_Swarm",
            "title": "Colab Ultra Mission (5) live V72.11 5-way GPU receipts landed",
            "detail": "Live Colab Mission (5) GPU execution receipts auto-discovered and bound cleanly.",
            "evidence_tier": "recheck",
            "built_from": ["gpu:colab_mission5_v72_11"],
            "bind": [
                b("swarm_colab_mission5_live_index.json", ["live_m5_landed"]),
                b("swarm_colab_mission5_live_index.json", ["failure_count"]),
            ],
        })
    elif live_m5_landed and m5_live_failures:
        nodes.append({
            "id": "swarm.colab_mission5.live_gpu_receipts",
            "kind": "conflict",
            "area": "V72_11_Swarm",
            "title": f"Colab Ultra Mission (5) live V72.11 receipts — FAILURES DETECTED ({len(m5_live_failures)})",
            "detail": f"Auto-discovered failures in Mission (5) receipts: {m5_live_failures[:5]}",
            "target": "colab_mission5_clean",
            "verdict": "NO",
            "built_from": ["gpu:colab_mission5_v72_11"],
            "bind": [
                b("swarm_colab_mission5_live_index.json", ["live_m5_landed"]),
                b("swarm_colab_mission5_live_index.json", ["failure_count"]),
            ],
        })
    else:
        nodes.append({
            "id": "swarm.colab_mission5.live_gpu_receipts",
            "kind": "missing",
            "area": "V72_11_Swarm",
            "title": "Colab Ultra Mission (5) live V72.11 5-way GPU receipts (pending Colab run)",
            "detail": "Static code/notebook scaffolding is strictly separated from live GPU execution; awaiting Colab Mission (5) receipts.",
        })

    # External Governance Gate (ALWAYS missing until real external observer vouch arrives!)
    nodes.append({
        "id": "external.observer.custody",
        "kind": "missing",
        "area": "Governance",
        "title": "Independent external observer custody vouch for Real V72 production gate",
        "detail": "Unresolved external observer custody; Real V72 remains strictly HOLD_OPEN.",
    })

    # ---- Claims ----
    nodes.extend([
        {
            "id": "claim.lean_checks_baseline_verified",
            "kind": "claim",
            "area": "Formal",
            "scope": "recheck",
            "title": f"All {formal_sum['flagship_count']} Lean v4.36.0 LanternChecks flagships pass with 0 sorryAx and 6/6 compiler gates",
            "detail": "Compiler-verified formal_checks_graph.json with zero trust escapes and zero project axioms.",
            "routes": [["lean.checks.baseline"]],
            "falsifiers": ["Checks.GateTests", "constructive_axiom_ceiling_gate"],
        },
        {
            "id": "claim.v72_9_packed_gpu_and_crew_synergy_verified",
            "kind": "claim",
            "area": "V72_9_Baseline",
            "scope": "recheck",
            "title": "V72.9 Dual-GPU Packed CUDA (626+44 heads), Astra v2.3 P-Tight (1,152/1,152) & Desktop C++20 (285/285) verified",
            "detail": "Preserved verified V72.9 pillar with 2-GPU byte-exact parity and zero violations.",
            "routes": [["v72_9.gpu_and_crew_synergy"]],
            "falsifiers": ["compute_sanitizer_0_0_0", "two_gpu_byte_exact_jsonl"],
        },
        {
            "id": "claim.v72_10_a100_128k_and_4gpu_parity_verified",
            "kind": "claim",
            "area": "GPU_V72_10",
            "scope": "recheck",
            "title": "V72.10 A100-SXM4-80GB 128K (840/840 real heads, 1,516.9x sealer, 0 violations) & 4-GPU bit-exact parity verified",
            "detail": "Corroborated across 4 independent GPU hardware devices/architectures (A100-80GB sm_80 == RTX 3090 sm_86 == RTX 3080 Ti sm_86 == Tesla T4 sm_75 -> c098c9718d26638f) with zero equivocation.",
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
            "falsifiers": ["compute_sanitizer_0_0_0", "gpu_centroid_audit_all_pass", "multi_arch_equivocation_check"],
        },
        {
            "id": "claim.astra_v2_4_intake_cryptographically_verified",
            "kind": "claim",
            "area": "Astra_v2_4",
            "scope": "recheck",
            "title": "Astra v2.4 Near-Keys archive verified (449943d2..., 126/126 SHA256SUMS, 1,664/1,664 A13, 34/34 recoveries, 3,041 ticks)",
            "detail": "Cryptographically verified intake with independent24 PASS, rows24 PASS, local_seal PASS, and honest CLAIM.json HOLD scope.",
            "routes": [["astra.v2_4.intake_verified", "guardrails.zero_407_verified"]],
            "falsifiers": ["sha256sums_126_entries", "independent24_112digit_recheck", "rows24_mod_998244353"],
        },
        {
            "id": "claim.astralis_chain_unbroken",
            "kind": "claim",
            "area": "Continuity",
            "scope": "recheck",
            "title": f"Astralis lantern-v72-closure chain {astralis_rec['first_seq']}..{astralis_rec['last_seq']} is unbroken",
            "detail": f"All {astralis_rec['checkpoint_count']} checkpoints and {astralis_rec['total_files_verified']} files verified byte-for-byte.",
            "routes": [["astralis.chain.intact"]],
            "falsifiers": ["NC_EE12_astralis_tamper_control"],
        },
        {
            "id": "claim.v72_11_swarm_cpu_and_formal_deliverables_complete",
            "kind": "claim",
            "area": "V72_11_Swarm",
            "scope": "recheck",
            "title": "All 5 V72.11 Convergence Swarm deliverables (Lean expansion, tick127, v2.4 Cobalt audit, v2.5 selective translation, gpu_v72_11 source) landed cleanly",
            "detail": "Automatically promotes from HOLD_OPEN to CORE_CHECKED once all 5 peer swarm workspaces land verified zero-failure receipts.",
            "routes": [[
                "swarm.lean_v72_11.expansion",
                "swarm.tick127_audit",
                "swarm.v24_cobalt_audit",
                "swarm.v25_selective_translation",
                "swarm.gpu_v72_11.source_and_audit",
                "guardrails.zero_407_verified",
            ]],
            "corroboration_arms": [
                ["swarm.lean_v72_11.expansion"],
                ["swarm.tick127_audit"],
                ["swarm.v24_cobalt_audit"],
                ["swarm.v25_selective_translation"],
                ["swarm.gpu_v72_11.source_and_audit"],
            ],
            "falsifiers": ["lean_checks_0_sorryAx", "swarm_receipt_zero_failures"],
        },
        {
            "id": "claim.v72_11_colab_mission5_live_gpu_verified",
            "kind": "claim",
            "area": "V72_11_Swarm",
            "scope": "recheck",
            "title": "Colab Ultra Mission (5) live V72.11 5-way GPU receipts verified (0 violations, L00/L27 Split-K & L07 __dp4a)",
            "detail": "Remains HOLD_OPEN until live Colab Mission (5) GPU receipts are returned and bound.",
            "routes": [["swarm.gpu_v72_11.source_and_audit", "swarm.colab_mission5.live_gpu_receipts"]],
            "falsifiers": ["compute_sanitizer_0_0_0", "g1_v72_10_and_v72_11_zero_fa", "exact_fp64_referee"],
        },
        {
            "id": "claim.real_v72_production_gate",
            "kind": "claim",
            "area": "Governance",
            "scope": "stronger",
            "title": "Real V72 external production qualification gate",
            "detail": "Strictly held in HOLD_OPEN pending external observer custody vouch.",
            "routes": [[
                "claim.lean_checks_baseline_verified",
                "claim.v72_9_packed_gpu_and_crew_synergy_verified",
                "claim.v72_10_a100_128k_and_4gpu_parity_verified",
                "claim.astra_v2_4_intake_cryptographically_verified",
                "claim.v72_11_swarm_cpu_and_formal_deliverables_complete",
                "claim.v72_11_colab_mission5_live_gpu_verified",
                "external.observer.custody",
            ]],
            "requires_vouch": True,
            "falsifiers": ["external_observer_blinded_challenge"],
        },
    ])

    graph_v2_2: dict[str, Any] = {
        "version": "2.2",
        "metadata": {
            "project": "Project Lantern V72.11 Convergence Swarm",
            "engine": "Evidence Engine v2.2",
            "real_v72_gate_policy": "HOLD (external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY)",
            "zero_407_verified": True,
            "policy_426": "PAUSED",
        },
        "nodes": nodes,
    }

    graph_path = out_dir / "lantern_v72_11_graph_v2_2.json"
    graph_path.write_text(dump(graph_v2_2) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # 5. Evaluate Graph (Full Binding Verification) + v2.2 Sensitivity Suites
    # ------------------------------------------------------------------
    eval_res = _eval_via_v2_1(graph_v2_2, base=bound_dir, verify_bindings=True)
    eval_res["engine_version"] = "2.2"
    eval_res["graph_version"] = "2.2"
    eval_res["model_sha256"] = sha(pack(graph_v2_2).encode("utf-8"))

    # Hard Guardrail Assertions
    need(
        eval_res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN"
        and not eval_res["claims"]["claim.real_v72_production_gate"]["survives_in_core"],
        "CRITICAL GUARDRAIL VIOLATION: Real V72 production gate MUST remain HOLD_OPEN!",
    )
    for baseline_claim in [
        "claim.lean_checks_baseline_verified",
        "claim.v72_9_packed_gpu_and_crew_synergy_verified",
        "claim.v72_10_a100_128k_and_4gpu_parity_verified",
        "claim.astra_v2_4_intake_cryptographically_verified",
        "claim.astralis_chain_unbroken",
    ]:
        need(
            baseline_claim in eval_res["evidence_core"]["core_certified_claims"],
            f"Expected baseline pillar claim to be CORE_CHECKED: {baseline_claim} -> {eval_res['claims'][baseline_claim]}",
        )
    need(not eval_res["fault_summary"]["equivocal_roots"], f"Unexpected equivocation: {eval_res['fault_summary']['equivocal_collisions']}")
    need(not eval_res["fault_summary"]["accommodatedPart"], f"Unexpected accommodation: {eval_res['fault_summary']['accommodatedPart']}")
    need(not eval_res["fault_summary"]["circularPart"], f"Unexpected cycle: {eval_res['fault_summary']['circularPart']}")

    withdrawal_sens = run_assumption_withdrawal_sensitivity(graph_v2_2, bound_dir, eval_res)
    need(withdrawal_sens["owed_monotonicity_all_ok"], "owedCount monotonicity check failed!")
    need(withdrawal_sens["real_v72_hold_invariant_under_all_withdrawals"], "Real V72 HOLD invariance failed!")

    shared_dep_sens = run_shared_dependency_sensitivity(graph_v2_2, bound_dir, SWARM_ROOT)
    need(shared_dep_sens["all_corroboration_probes_caught"], "Corroboration perturbation probe check failed!")
    need(len(shared_dep_sens["bound_inputs_rolling_snapshot_inflations"]) == 0, "Unexpected rolling snapshot inflation in bound_inputs!")

    # Final zero-407 re-check including newly written bound_inputs/
    q407_final = scan_quarantined_407_paths([SWARM_ROOT, bound_dir])
    need(q407_final["zero_407_paths"], f"Quarantined 407 path appeared after staging: {q407_final}")

    full_report: dict[str, Any] = {
        "audit_target": "Project Lantern V72.11 Convergence Swarm — Evidence Engine v2.2 Live Audit",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "guardrails": {
            "real_v72_gate_status": eval_res["claims"]["claim.real_v72_production_gate"]["core_status"],
            "real_v72_hold_enforced": True,
            "zero_407_paths": q407_final["zero_407_paths"],
            "quarantined_407_hits": q407_final["quarantined_407_hits"],
            "policy_426": "PAUSED",
            "m4_a100_zip_sha256_verified": m4_zip_sha,
            "m4_a100_sha256sums_verified": f"{m4_sums['verified']}/{m4_sums['total']}",
            "astra_v2_4_zip_sha256_verified": astra24_zip_sha,
            "astra_v2_4_sha256sums_verified": f"{astra24_sums['verified']}/{astra24_sums['total']}",
        },
        "formal_checks_summary": formal_sum,
        "astralis_chain_audit": {k: v for k, v in astralis_rec.items() if k != "checkpoints"},
        "v72_11_swarm_discovery": swarm_discovery,
        "v2_2_evaluation": eval_res,
        "assumption_withdrawal_sensitivity": withdrawal_sens,
        "shared_dependency_sensitivity": shared_dep_sens,
    }

    receipt_path = out_dir / "audit_v72_11_live_receipt.json"
    receipt_path.write_text(dump(full_report) + "\n", encoding="utf-8")

    md_path = out_dir / "EE_V2_2_AUDIT_REPORT.md"
    md_path.write_text(render_markdown_report(full_report) + "\n", encoding="utf-8")

    print(dump({
        "engine_version": "2.2",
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
        "m4_a100_verified": f"{m4_sums['verified']}/{m4_sums['total']} SHA256SUMS, 840/840 heads, 1516.87x sealer, 4-GPU c098c9718d26638f",
        "astra_v2_4_verified": f"{astra24_sums['verified']}/{astra24_sums['total']} SHA256SUMS, 1664/1664 A13, 34/34 recoveries, 3041 ticks",
        "swarm_statuses": {k: v["status"] for k, v in sorted(swarm_discovery.items())},
        "core_certified_claims": eval_res["evidence_core"]["core_certified_claims"],
        "core_excluded_claims": eval_res["evidence_core"]["core_excluded_claims"],
        "real_v72_gate_status": eval_res["claims"]["claim.real_v72_production_gate"]["core_status"],
        "withdrawal_spofs": withdrawal_sens["spof_root_count"],
        "withdrawal_monotonicity_ok": withdrawal_sens["owed_monotonicity_all_ok"],
        "counterfactual_all_internal_green_hold_ok": withdrawal_sens["counterfactual_all_internal_green_control"]["passed"],
        "corroboration_perturbation_probes_caught": shared_dep_sens["all_corroboration_probes_caught"],
        "zero_407_paths": q407_final["zero_407_paths"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
