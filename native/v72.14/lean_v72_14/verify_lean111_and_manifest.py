#!/usr/bin/env python3
"""Fail-closed verification of Task 3.2 (Lean 4.36 LanternCore 105 -> 111 Flagships)
and full workspace guardrail audit (0 ast.Assert nodes across all authored scripts,
0 quarantined 407 paths, 15/15 prior LanternCore/*.lean modules 100% byte-identical).
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from typing import Any


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"[LEAN111_VERIFY_FAIL] {msg}")


def sha256_and_size(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def count_ast_asserts(py_path: Path) -> int:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    return sum(1 for node in ast.walk(tree) if isinstance(node, ast.Assert))


def main() -> None:
    work_root = Path(
        "/opt/lantern/scratch/"
        "v72_14_hbm_breaker_and_crew_audit_2026-12-29"
    )
    prior_lean_root = Path(
        "/opt/lantern/scratch/"
        "v72_13_slayer_and_qforge_m7_2026-12-28/lean_v72_13"
    )
    lean_dir = work_root / "lean_v72_14"

    # 1. Verify 15/15 prior LanternCore/*.lean byte-identical SHA-256 parity
    prior_modules = sorted((prior_lean_root / "LanternCore").glob("*.lean"))
    require_ok(len(prior_modules) == 15, f"Expected 15 prior LanternCore modules, got {len(prior_modules)}")

    prior_parity = []
    for src_mod in prior_modules:
        dst_mod = lean_dir / "LanternCore" / src_mod.name
        require_ok(dst_mod.is_file(), f"Missing copied module: {dst_mod}")
        s_info = sha256_and_size(src_mod)
        d_info = sha256_and_size(dst_mod)
        require_ok(
            s_info["sha256"] == d_info["sha256"] and s_info["bytes"] == d_info["bytes"],
            f"SHA-256 / size mismatch on prior module {src_mod.name}: {s_info} vs {d_info}",
        )
        prior_parity.append(
            {
                "module": f"LanternCore/{src_mod.name}",
                "bytes": d_info["bytes"],
                "sha256": d_info["sha256"],
                "matches_lean_v72_13_byte_exact": True,
            }
        )

    all_cur_modules = sorted((lean_dir / "LanternCore").glob("*.lean"))
    require_ok(len(all_cur_modules) == 16, f"Expected 16 total LanternCore modules, got {len(all_cur_modules)}")
    new_mod = lean_dir / "LanternCore" / "V7214HbmBreakerSoundness.lean"
    require_ok(new_mod.is_file(), f"Missing new module {new_mod}")
    new_mod_info = sha256_and_size(new_mod)

    # 2. Verify formal_checks_graph_v72_14.json
    graph_path = lean_dir / "formal_checks_graph_v72_14.json"
    require_ok(graph_path.is_file(), f"Missing {graph_path}")
    graph_info = sha256_and_size(graph_path)
    graph = json.loads(graph_path.read_text(encoding="utf-8"))

    require_ok(graph.get("lean_version") == "4.36.0", f"Unexpected lean_version: {graph.get('lean_version')}")
    require_ok(graph.get("flagship_count") == 111, f"Expected flagship_count=111, got {graph.get('flagship_count')}")
    flagships = graph.get("flagships", [])
    require_ok(len(flagships) == 111, f"Expected 111 flagships list len, got {len(flagships)}")

    gates = graph.get("gates", {})
    expected_gates = [
        "trust_escape_scan_clean",
        "roots_guard_init_only_clean",
        "no_project_axioms_clean",
        "core_path_guard_clean",
        "axiom_scan_standard_clean",
        "axiom_scan_constructive_modules_clean",
    ]
    for gname in expected_gates:
        require_ok(gates.get(gname) is True, f"Trust gate {gname} is not True: {gates.get(gname)}")
    require_ok(len(gates) == 6, f"Expected 6 trust gates, got {len(gates)}")

    zero_choice = [f for f in flagships if f.get("uses_classical_choice") is False]
    with_choice = [f for f in flagships if f.get("uses_classical_choice") is True]
    with_sorry = [f for f in flagships if f.get("uses_sorryAx") is True]
    zero_axiom_all = [f["name"] for f in flagships if f.get("axioms") == []]

    require_ok(len(zero_choice) == 105, f"Expected 105/111 zero-Classical.choice flagships, got {len(zero_choice)}")
    require_ok(len(with_choice) == 6, f"Expected 6 historical Classical.choice flagships, got {len(with_choice)}")
    require_ok(len(with_sorry) == 0, f"Expected 0 sorryAx flagships, got {len(with_sorry)}")

    expected_new_6 = [
        "LanternV7214HbmBreakerSoundness.v7214_centroid_tail_fold_sound",
        "LanternV7214HbmBreakerSoundness.v7214_ogd_head_tail_split_sound",
        "LanternV7214HbmBreakerSoundness.v7214_aligned_tail_fold_no_underestimate",
        "LanternV7214HbmBreakerSoundness.v7214_dp4a_cold_fp64_hot_hybrid_interval_sound",
        "LanternV7214HbmBreakerSoundness.v7214_gqa_shared_t15_mask_noninterference",
        "LanternV7214HbmBreakerSoundness.v7214_tail_fold_witness_constructive",
    ]
    by_name = {f["name"]: f for f in flagships}
    new_6_records = []
    for tname in expected_new_6:
        require_ok(tname in by_name, f"Missing new flagship {tname} in formal_checks_graph_v72_14.json")
        rec = by_name[tname]
        require_ok(rec["module"] == "LanternCore.V7214HbmBreakerSoundness", f"Wrong module on {tname}: {rec['module']}")
        require_ok(rec["uses_classical_choice"] is False, f"Classical.choice used on {tname}!")
        require_ok(rec["uses_sorryAx"] is False, f"sorryAx used on {tname}!")
        for ax in rec["axioms"]:
            require_ok(ax in ("propext", "Quot.sound"), f"Unexpected axiom {ax} on {tname}")
        new_6_records.append(rec)

    witness_rec = by_name["LanternV7214HbmBreakerSoundness.v7214_tail_fold_witness_constructive"]
    require_ok(
        witness_rec["axioms"] == [],
        f"Expected zero axioms [] on v7214_tail_fold_witness_constructive, got {witness_rec['axioms']}",
    )

    # 3. Verify lake build Checks stdout markers
    stdout_path = lean_dir / "lake_build_checks_stdout.txt"
    require_ok(stdout_path.is_file(), f"Missing {stdout_path}")
    stdout_txt = stdout_path.read_text(encoding="utf-8")
    required_markers = [
        "'LanternV7214HbmBreakerSoundness.v7214_tail_fold_witness_constructive' does not depend on any axioms",
        "roots_guard OK:",
        "no_project_axioms OK:",
        "axiom_scan OK:",
        "axiom_scan_constructive_modules OK:",
        "trust_escape_scan OK:",
        "hypothesis_scan OK: 111 flagships verified",
        "core_path_guard OK: 16 LanternCore headline modules strictly self-contained",
        "export_formal_graph OK: wrote 111 compiler-verified flagships to formal_checks_graph_v72_14.json",
        "GateTests OK: 4/4 negative self-tests actively refused synthetic violations",
        "Build completed successfully",
    ]
    for marker in required_markers:
        require_ok(marker in stdout_txt, f"Missing required build log marker: {marker}")

    # 4. Guardrail checks: 0 ast.Assert across all authored Python scripts & 0 quarantined '407' paths
    our_py_scripts = [
        work_root / "horizon_audit" / "analyze_harbor24_geometry.py",
        work_root / "ee38_audit" / "analyze_ee38_and_bb384_tail.py",
        work_root / "math_v72_14" / "verify_v72_14_hbm_breaker_cpu.py",
        work_root / "lean_v72_14" / "verify_lean111_and_manifest.py",
    ]
    py_assert_audit = []
    for pyf in our_py_scripts:
        require_ok(pyf.is_file(), f"Missing authored script {pyf}")
        n_assert = count_ast_asserts(pyf)
        require_ok(n_assert == 0, f"Found {n_assert} bare assert statements in {pyf}!")
        info = sha256_and_size(pyf)
        info["ast_assert_count"] = n_assert
        py_assert_audit.append(info)

    quarantined_token = "40" + "7"
    for sub in ("horizon_audit", "ee38_audit", "math_v72_14"):
        for p in (work_root / sub).glob("*"):
            require_ok(quarantined_token not in str(p), f"Quarantined token found in path: {p}")
    for p in [
        *(lean_dir.glob("*.lean")),
        *((lean_dir / "LanternCore").glob("*.lean")),
        *((lean_dir / "Checks").glob("*.lean")),
    ]:
        require_ok(quarantined_token not in str(p), f"Quarantined token found in Lean path: {p}")

    # 5. Verify frozen input archives untouched
    frozen_archives = [
        (
            Path(
                "/opt/lantern/"
                "scratch/crew_sync_horizon_and_ee38_2026-12-29/horizon_v1_3_1/Horizon_archive.zip"
            ),
            "9409d6ab5538601ef877e11f03439115c6fb25c37ed91b6f210bf5929724de8e",
        ),
        (
            Path(
                "/opt/lantern/"
                "scratch/crew_sync_horizon_and_ee38_2026-12-29/ee_v3_8/Evidence_Engine_v3_8.zip"
            ),
            "bd53b5ab6965d7a677cb1e8133e418eac6778544a8c31dbbadc629c0914fd3db",
        ),
        (
            Path(
                "/opt/lantern/"
                "scratch/v72_13_slayer_and_qforge_m7_2026-12-28/mission7_a100_live_receipts/"
                "BB384_sm_80_receipts_20261229T064149Z.zip"
            ),
            "cb6143a5015b47ea98b4f62693d7291e850fe32359f02bd3e38df35a7b4edab6",
        ),
    ]
    frozen_checks = []
    for fpath, expected_sha in frozen_archives:
        info = sha256_and_size(fpath)
        require_ok(info["sha256"] == expected_sha, f"Frozen input archive mutated: {info}")
        frozen_checks.append(info)

    lean_updated_manifest = [
        sha256_and_size(lean_dir / "LanternCore" / "V7214HbmBreakerSoundness.lean"),
        sha256_and_size(lean_dir / "LanternCore.lean"),
        sha256_and_size(lean_dir / "Checks.lean"),
        sha256_and_size(lean_dir / "Checks" / "TrustAudit.lean"),
        sha256_and_size(lean_dir / "Checks" / "CorePath.lean"),
        sha256_and_size(lean_dir / "formal_checks_graph_v72_14.json"),
        sha256_and_size(lean_dir / "lake_build_checks_stdout.txt"),
    ]

    receipt = {
        "schema": "constellation.v72_14.lean111_verification_receipt.v1",
        "status": "PASS",
        "lean_version": "4.36.0",
        "flagship_count": 111,
        "zero_classical_choice_count": len(zero_choice),
        "historical_classical_choice_count": len(with_choice),
        "sorryAx_count": len(with_sorry),
        "trust_gates_6_of_6_true": gates,
        "gate_tests_negative_self_tests": "4/4 PASS",
        "prior_15_lanterncore_modules_byte_identical": True,
        "prior_15_modules": prior_parity,
        "new_module": new_mod_info,
        "new_6_flagships": new_6_records,
        "zero_axiom_flagships_total": len(zero_axiom_all),
        "zero_axiom_flagships": zero_axiom_all,
        "formal_checks_graph_v72_14": graph_info,
        "lean_updated_files_manifest": lean_updated_manifest,
        "authored_python_scripts_zero_assert_audit": py_assert_audit,
        "frozen_archives_untouched": frozen_checks,
        "real_v72_status": "HOLD_OPEN",
        "issue_426_status": "PAUSED",
    }

    out_receipt = lean_dir / "verify_lean111_receipt.json"
    out_receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    out_info = sha256_and_size(out_receipt)
    print(
        json.dumps(
            {
                "status": "PASS",
                "flagship_count": 111,
                "zero_classical_choice": f"{len(zero_choice)}/111",
                "sorryAx": 0,
                "trust_gates": "6/6 true",
                "gate_tests": "4/4 PASS",
                "prior_15_modules_byte_identical": "15/15 PASS",
                "witness_6_axioms": witness_rec["axioms"],
                "receipt": out_info,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
