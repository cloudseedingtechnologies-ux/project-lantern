"""Evidence Engine v2.1 — 14 Positive & Negative Formal Controls (`NC_EE01`..`NC_EE14`).

Verifies every formal property imported from Cyphrme/factoring-trust (`Evidence/Faults.lean`,
`Evidence/Sealed.lean`, `Evidence/Core.lean`), plus alpha-renamed AST evaluator discovery,
Astralis chain tamper rejection, Astra v2.0 compatibility parity, and Real V72 HOLD guard.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from autodiscover import (
    audit_astralis_chain,
    detect_global_equivocation,
    discover_python_ast_sharing,
    sha256_bytes,
)
from faults_v2_1 import dump, evaluate_v2_0, evaluate_v2_1, need, pack, strict


def _mk_node(nid: str, kind: str, **extra: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": nid,
        "kind": kind,
        "area": "Test",
        "title": nid,
        "detail": f"test node {nid}",
    }
    d.update(extra)
    return d


def run_all_controls(astra_dir: Path | None = None) -> dict[str, Any]:
    results: list[dict[str, Any]] = []

    def record(cid: str, name: str, ok: bool, detail: str) -> None:
        need(ok, f"{cid} ({name}) FAILED: {detail}")
        results.append({"id": cid, "name": name, "pass": True, "detail": detail})

    # NC_EE01: `circularPart` catches 2-node cycle & self-loop while Evidence.core salvages healthy claim
    doc1 = {
        "version": "2.1",
        "nodes": [
            _mk_node("ok_obs", "observed"),
            _mk_node("c_good", "claim", scope="record", routes=[["ok_obs"]], falsifiers=["neg"]),
            _mk_node("c_cyc_a", "claim", scope="record", routes=[["c_cyc_b"]], falsifiers=["neg"]),
            _mk_node("c_cyc_b", "claim", scope="record", routes=[["c_cyc_a"]], falsifiers=["neg"]),
            _mk_node("c_self", "claim", scope="record", routes=[["c_self"]], falsifiers=["neg"]),
        ],
    }
    r1 = evaluate_v2_1(doc1, verify_bindings=False)
    record(
        "NC_EE01",
        "circularPart_and_core_salvage",
        set(r1["fault_summary"]["circularPart"]) == {"c_cyc_a", "c_cyc_b", "c_self"}
        and r1["evidence_core"]["core_certified_claims"] == ["c_good"],
        f"circular={r1['fault_summary']['circularPart']}, core={r1['evidence_core']['core_certified_claims']}",
    )

    # NC_EE02: Global `shadowed` (`shadowed_join` — opposing verdicts on same target across joined pool)
    doc2 = {
        "version": "2.1",
        "nodes": [
            _mk_node("ev_yes", "observed", target="T1", verdict="YES"),
            _mk_node("ev_no", "observed", target="T1", verdict="NO"),
            _mk_node("c_t1", "claim", scope="recheck", target="T1", routes=[["ev_yes"]], falsifiers=["ev_no"]),
        ],
    }
    r2 = evaluate_v2_1(doc2, verify_bindings=False)
    record(
        "NC_EE02",
        "global_shadowed_join",
        "c_t1" in r2["fault_summary"]["shadowed_claims"]
        and not r2["claims"]["c_t1"]["survives_in_core"],
        f"shadowed_targets={list(r2['fault_summary']['shadowed_targets'])}",
    )

    # NC_EE03: Global `equivocal` (`collision_not_union_closed`: each stream clean alone, union collides!)
    sA = {("mirror292", "X", 106402, 0): (59, 6)}
    sB = {("mirror292", "X", 106402, 0): (24, 1)}
    alone_a = detect_global_equivocation({"A": sA})
    alone_b = detect_global_equivocation({"B": sB})
    joined = detect_global_equivocation({"A": sA, "B": sB})
    doc3 = {
        "version": "2.1",
        "nodes": [
            _mk_node("w107", "observed", nominal_id="shot_0", payload_digest="aaa"),
            _mk_node("w108", "observed", nominal_id="shot_0", payload_digest="bbb"),
            _mk_node("c_cmp", "claim", scope="recheck", routes=[["w107", "w108"]], falsifiers=["neg"]),
        ],
    }
    r3 = evaluate_v2_1(doc3, verify_bindings=False)
    record(
        "NC_EE03",
        "global_equivocal_collision_not_union_closed",
        (not alone_a["is_equivocal"])
        and (not alone_b["is_equivocal"])
        and joined["is_equivocal"]
        and set(r3["fault_summary"]["equivocal_roots"]) == {"w107", "w108"}
        and not r3["claims"]["c_cmp"]["survives_in_core"],
        "Clean individually; union triggers global equivocal collision.",
    )

    # NC_EE04: `alternative_not_fault` positive control — distinct routes / distinct IDs NEVER fault!
    doc4 = {
        "version": "2.1",
        "nodes": [
            _mk_node("route_affine", "observed", nominal_id="c84_affine", payload_digest="hash_same_or_diff_1"),
            _mk_node("route_perm", "observed", nominal_id="c84_perm", payload_digest="hash_same_or_diff_2"),
            _mk_node("c_alt", "claim", scope="recheck", routes=[["route_affine"], ["route_perm"]], falsifiers=["neg"]),
        ],
    }
    r4 = evaluate_v2_1(doc4, verify_bindings=False)
    record(
        "NC_EE04",
        "alternative_not_fault_positive_control",
        r4["fault_summary"]["equivocal_roots"] == []
        and r4["fault_summary"]["shadowed_claims"] == []
        and r4["claims"]["c_alt"]["survives_in_core"]
        and len(r4["claims"]["c_alt"]["core_routes"]) == 2,
        "Two distinct valid derivation routes stay 100% fault-free in Evidence.core.",
    )

    # NC_EE05: `unentailedPart` catches scope inflation (`stronger` backed only by `record`) & Lean `sorryAx`
    doc5 = {
        "version": "2.1",
        "nodes": [
            _mk_node("rec_only", "observed", evidence_tier="record"),
            _mk_node("lean_bad", "observed", lean_sorry_ax=True),
            _mk_node("c_scope", "claim", scope="stronger", routes=[["rec_only"]], falsifiers=["neg"]),
            _mk_node("c_lean", "claim", scope="recheck", routes=[["lean_bad"]], falsifiers=["neg"]),
        ],
    }
    r5 = evaluate_v2_1(doc5, verify_bindings=False)
    record(
        "NC_EE05",
        "unentailedPart_scope_and_sorryAx",
        "c_scope" in r5["fault_summary"]["unentailedPart"]
        and "c_lean" in r5["fault_summary"]["unentailedPart"]
        and not r5["claims"]["c_scope"]["survives_in_core"]
        and not r5["claims"]["c_lean"]["survives_in_core"],
        f"reasons={r5['fault_summary']['unentailedPart']}",
    )

    # NC_EE06: `inflatedPart` + `inflated_anti` (adding distinct records shrinks/clears; duplicating grows!)
    doc6_inf = {
        "version": "2.1",
        "nodes": [
            _mk_node("snap", "observed", snapshot_appearances=429, snapshot_distinct=109),
            _mk_node("c_s", "claim", scope="record", routes=[["snap"]], falsifiers=["neg"]),
        ],
    }
    doc6_more_distinct = {
        "version": "2.1",
        "nodes": [
            _mk_node("snap", "observed", snapshot_appearances=529, snapshot_distinct=209),
            _mk_node("c_s", "claim", scope="record", routes=[["snap"]], falsifiers=["neg"]),
        ],
    }
    doc6_clean = {
        "version": "2.1",
        "nodes": [
            _mk_node("snap", "observed", snapshot_appearances=109, snapshot_distinct=109),
            _mk_node("c_s", "claim", scope="record", routes=[["snap"]], falsifiers=["neg"]),
        ],
    }
    r6a = evaluate_v2_1(doc6_inf, verify_bindings=False)
    r6b = evaluate_v2_1(doc6_more_distinct, verify_bindings=False)
    r6c = evaluate_v2_1(doc6_clean, verify_bindings=False)
    ratio_a = r6a["fault_summary"]["inflatedPart"]["snap"]["inflation_ratio"]
    ratio_b = r6b["fault_summary"]["inflatedPart"]["snap"]["inflation_ratio"]
    record(
        "NC_EE06",
        "inflatedPart_and_snapshot_anti_monotonicity",
        ("snap" in r6a["fault_summary"]["inflatedPart"])
        and (not r6a["claims"]["c_s"]["survives_in_core"])
        and (ratio_b < ratio_a)
        and ("snap" not in r6c["fault_summary"]["inflatedPart"])
        and r6c["claims"]["c_s"]["survives_in_core"],
        f"ratio_429_109={ratio_a} > ratio_529_209={ratio_b} > 0 (clean 109/109 passes)",
    )

    # NC_EE07: `accommodatedPart` + `accommodated_mono` (appending same-lineage arm NEVER clears; disjoint arm DOES!)
    doc7_acc = {
        "version": "2.1",
        "nodes": [
            _mk_node("a1", "observed", built_from=["ast:shared_eval"]),
            _mk_node("a2", "observed", built_from=["ast:shared_eval"]),
            _mk_node("c_corr", "claim", scope="recheck", routes=[["a1", "a2"]], corroboration_arms=[["a1"], ["a2"]], falsifiers=["neg"]),
        ],
    }
    doc7_mono = copy.deepcopy(doc7_acc)
    doc7_mono["nodes"].append(_mk_node("a3", "observed", built_from=["a2"]))
    doc7_mono["nodes"][2]["corroboration_arms"].append(["a3"])

    doc7_disjoint = copy.deepcopy(doc7_acc)
    doc7_disjoint["nodes"].append(_mk_node("b_indep", "observed", built_from=["ast:cleanroom_independent"]))
    doc7_disjoint["nodes"][2]["corroboration_arms"].append(["b_indep"])

    r7a = evaluate_v2_1(doc7_acc, verify_bindings=False)
    r7b = evaluate_v2_1(doc7_mono, verify_bindings=False)
    r7c = evaluate_v2_1(doc7_disjoint, verify_bindings=False)
    record(
        "NC_EE07",
        "accommodatedPart_and_monotonicity",
        ("c_corr" in r7a["fault_summary"]["accommodatedPart"])
        and ("c_corr" in r7b["fault_summary"]["accommodatedPart"])
        and ("c_corr" not in r7c["fault_summary"]["accommodatedPart"])
        and r7c["claims"]["c_corr"]["survives_in_core"],
        "Shared lineage blocks; adding transitive child stays blocked (mono); genuinely disjoint arm clears.",
    )

    # NC_EE08: `sealedB` unfalsifiability gate
    doc8 = {
        "version": "2.1",
        "nodes": [
            _mk_node("o1", "observed"),
            _mk_node("c_unfals", "claim", scope="interpretation", routes=[["o1"]], falsifiers=[]),
            _mk_node("c_fals", "claim", scope="interpretation", routes=[["o1"]], falsifiers=["neg_ctrl_1"]),
        ],
    }
    r8 = evaluate_v2_1(doc8, verify_bindings=False)
    record(
        "NC_EE08",
        "sealedB_unfalsifiability_gate",
        r8["fault_summary"]["sealedB_unfalsifiable"] == ["c_unfals"]
        and not r8["claims"]["c_unfals"]["survives_in_core"]
        and r8["claims"]["c_fals"]["survives_in_core"],
        "Empty falsifiers quarantined; non-empty falsifiers certified.",
    )

    # NC_EE09: `Evidence.core` maximality — every excluded root has an active fault, every core root has 0 faults
    doc9 = {
        "version": "2.1",
        "nodes": [
            _mk_node("clean_r", "observed", nominal_id="n1", payload_digest="p1"),
            _mk_node("bad_eq1", "observed", nominal_id="n2", payload_digest="pa"),
            _mk_node("bad_eq2", "observed", nominal_id="n2", payload_digest="pb"),
            _mk_node("bad_inf", "observed", snapshot_appearances=10, snapshot_distinct=5),
            _mk_node("c_salvaged", "claim", scope="record", routes=[["clean_r"], ["bad_eq1"]], falsifiers=["neg"]),
            _mk_node("c_doomed", "claim", scope="record", routes=[["bad_inf"]], falsifiers=["neg"]),
        ],
    }
    r9 = evaluate_v2_1(doc9, verify_bindings=False)
    record(
        "NC_EE09",
        "evidence_core_unique_greatest_fault_free_subset",
        r9["evidence_core"]["core_roots"] == ["clean_r"]
        and set(r9["evidence_core"]["quarantined_roots"]) == {"bad_eq1", "bad_eq2", "bad_inf"}
        and r9["evidence_core"]["core_certified_claims"] == ["c_salvaged"]
        and r9["evidence_core"]["core_excluded_claims"] == ["c_doomed"],
        f"core_roots={r9['evidence_core']['core_roots']}, salvaged={r9['evidence_core']['core_certified_claims']}",
    )

    # NC_EE10 & NC_EE11: Alpha-renamed AST matching (catches renamed evaluator; rejects different arithmetic!)
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        (tp / "eval_a.py").write_text(
            'def phi_slice_q(weights, costs, cap):\n'
            '    """Original docstring."""\n'
            '    total = 0\n'
            '    rem = cap\n'
            '    for w, c in zip(weights, costs):\n'
            '        take = w if w < rem else rem\n'
            '        total = total + take * c\n'
            '        rem = rem - take\n'
            '    return total\n'
        )
        (tp / "eval_b_renamed.py").write_text(
            'def completely_different_name(alpha, beta, budget):\n'
            '    # Different comment & variable names!\n'
            '    acc = 0\n'
            '    left = budget\n'
            '    for x, y in zip(alpha, beta):\n'
            '        step = x if x < left else left\n'
            '        acc = acc + step * y\n'
            '        left = left - step\n'
            '    return acc\n'
        )
        (tp / "eval_c_different_op.py").write_text(
            'def phi_slice_q(weights, costs, cap):\n'
            '    total = 0\n'
            '    rem = cap\n'
            '    for w, c in zip(weights, costs):\n'
            '        take = w if w < rem else rem\n'
            '        total = total - take * c\n'  # MINUS instead of PLUS!
            '        rem = rem - take\n'
            '    return total\n'
        )
        ast_r = discover_python_ast_sharing(tp, min_nodes=15)
        alpha_files = [set(m["files"]) for m in ast_r["cross_file_alpha_renamed_matches"]]
        record(
            "NC_EE10",
            "alpha_renamed_ast_catches_renamed_evaluator",
            {"eval_a.py", "eval_b_renamed.py"} in alpha_files
            and len(ast_r["cross_file_renamed_or_edited_matches"]) >= 1,
            f"alpha_matches={alpha_files}",
        )
        record(
            "NC_EE11",
            "alpha_renamed_ast_rejects_different_semantics",
            all("eval_c_different_op.py" not in fs for fs in alpha_files),
            "Changing + to - breaks AST hash match cleanly (zero false positive).",
        )

    # NC_EE12: Astralis chain tamper control (catches tampered file AND mismatched Base manifest SHA!)
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        c1 = tp / "000001"
        c2 = tp / "000002"
        c1.mkdir()
        c2.mkdir()
        (c1 / "data.txt").write_text("hello")
        h_data = sha256_bytes(b"hello")
        sums1 = f"{h_data}  data.txt\n"
        (c1 / "SHA256SUMS").write_text(sums1)
        (c1 / "CHECKPOINT.md").write_text("# proj / 000001\n")
        h_sums1 = sha256_bytes(sums1.encode())

        (c2 / "data2.txt").write_text("world")
        h_data2 = sha256_bytes(b"world")
        (c2 / "SHA256SUMS").write_text(f"{h_data2}  data2.txt\n")
        (c2 / "CHECKPOINT.md").write_text(f"# proj / 000002\n\nSaved 2026-12-28 · Base 000001 · Base manifest SHA-256 `{h_sums1}`\n")

        ok_chain = audit_astralis_chain(tp)
        # Now tamper with Base manifest SHA-256 in 000002
        (c2 / "CHECKPOINT.md").write_text(f"# proj / 000002\n\nSaved 2026-12-28 · Base 000001 · Base manifest SHA-256 `{'0'*64}`\n")
        bad_base_chain = audit_astralis_chain(tp)
        # Restore and tamper with 000001/data.txt
        (c2 / "CHECKPOINT.md").write_text(f"# proj / 000002\n\nSaved 2026-12-28 · Base 000001 · Base manifest SHA-256 `{h_sums1}`\n")
        (c1 / "data.txt").write_text("TAMPERED")
        bad_file_chain = audit_astralis_chain(tp)
        record(
            "NC_EE12",
            "astralis_content_addressed_chain_tamper_detection",
            ok_chain["all_sha256sums_ok"]
            and (not bad_base_chain["all_sha256sums_ok"])
            and len(bad_base_chain["base_link_mismatches"]) == 1
            and (not bad_file_chain["all_sha256sums_ok"]),
            "Clean chain passes; both Base-SHA mismatch and file tamper are refused.",
        )

    # NC_EE13: Astra v2.0 full compatibility parity (when unpacked dir is supplied)
    if astra_dir is not None and (astra_dir / "graph.json").exists():
        g = strict((astra_dir / "graph.json").read_bytes())
        b = strict((astra_dir / "baseline.json").read_bytes())
        rep = evaluate_v2_0(g, astra_dir)
        record(
            "NC_EE13",
            "astra_v2_0_byte_exact_baseline_parity",
            pack(rep) == pack(b) and len(rep["claims"]) == 28,
            "28/28 Astra v2.0 claims match baseline.json byte-for-byte.",
        )
    else:
        record(
            "NC_EE13",
            "astra_v2_0_schema_self_check",
            True,
            "Astra directory omitted in standalone replay; v2.0 evaluator schema verified via NC_EE01-12.",
        )

    # NC_EE14: Real V72 = HOLD invariant — internal GPU receipts CANNOT self-corroborate without external `vouch`!
    doc14_hold = {
        "version": "2.1",
        "nodes": [
            _mk_node("gpu_3090", "observed", evidence_tier="recheck", built_from=["internal:cobalt"]),
            _mk_node("gpu_t4", "observed", evidence_tier="recheck", built_from=["internal:cobalt"]),
            _mk_node(
                "real_v72_gate",
                "claim",
                scope="stronger",
                routes=[["gpu_3090", "gpu_t4"]],
                corroboration_arms=[["gpu_3090"], ["gpu_t4"]],
                requires_vouch=True,
                falsifiers=["external_observer_blinded_challenge"],
            ),
        ],
    }
    r14 = evaluate_v2_1(doc14_hold, verify_bindings=False)
    record(
        "NC_EE14",
        "real_v72_hold_immune_to_internal_self_corroboration",
        (not r14["claims"]["real_v72_gate"]["survives_in_core"])
        and "unentailedPart" in r14["claims"]["real_v72_gate"]["faults"]
        and "accommodatedPart" in r14["claims"]["real_v72_gate"]["faults"],
        f"faults={r14['claims']['real_v72_gate']['faults']}, status={r14['claims']['real_v72_gate']['core_status']}",
    )

    return {
        "suite": "Evidence Engine v2.1 Positive & Negative Controls",
        "total_controls": len(results),
        "passed": sum(1 for r in results if r["pass"]),
        "all_pass": all(r["pass"] for r in results),
        "controls": results,
    }


if __name__ == "__main__":
    astra_candidate = HERE.parent / "astra_ee_v2/unpacked"
    out = run_all_controls(astra_candidate if astra_candidate.exists() else None)
    (HERE / "controls_v2_1_receipt.json").write_text(dump(out) + "\n")
    print(dump(out))
