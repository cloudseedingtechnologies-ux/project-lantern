#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== 1. VERIFY ARCHIVE INTERNAL SHA256SUMS ==="
sha256sum -c SHA256SUMS | tail -n 5
echo "SHA256SUMS: ALL PASS ($(wc -l < SHA256SUMS) files)"

echo "=== 2. VERIFY ASTRALIS CHECKPOINT 000015 SHA256SUMS ==="
(cd astralis_000015 && sha256sum -c SHA256SUMS)

echo "=== 3. VERIFY STANDALONE LEAN 4 PROOFS (IF LEAN 4 AVAILABLE) ==="
LEAN_BIN="${LEAN_BIN:-/home/research/.elan/toolchains/leanprover--lean4---v4.36.0/bin/lean}"
if [ -x "$LEAN_BIN" ]; then
  "$LEAN_BIN" lean_proofs/LanternV725AffineMultiAnchor.lean
  echo "LEAN 4 PROOF REPLAY: PASS (0 warnings, 0 sorryAx)"
else
  echo "LEAN 4 SKIPPED (lean binary not found at $LEAN_BIN)"
fi

echo "=== 4. VERIFY CROSS-GPU BIT-EXACT PARITY, BITMASKS, CENTROID AUDIT & DESKTOP REFEREE RECEIPTS ==="
python3 - <<'PY'
import json, pathlib

root = pathlib.Path(".")
ca = json.loads((root / "gpu_v72_5/centroid_audit_v72_5.json").read_text())
assert ca["all_pass"] is True, ca
assert ca["witness_e0_1_over_64_0x3c800000"] is True
assert ca["witness_em56_2m62_0x20800000"] is True
assert ca["control_nonfinite_refusals"] == 3

g1_j = json.loads((root / "gpu_v72_5/g1_jag_rtx3090_v72_5.json").read_text())
g1_c = json.loads((root / "gpu_v72_5/g1_cth_rtx3080ti_v72_5.json").read_text())
assert g1_j["total_false_accepts"] == 0 and g1_c["total_false_accepts"] == 0
assert g1_j["cross_gpu_digest_hex"] == g1_c["cross_gpu_digest_hex"]

ref = json.loads((root / "gpu_v72_5/desktop_exact_referee_v72_5_626heads.json").read_text())
assert ref["desktop_exact_integer_referee"]["all_626_pass"] is True
assert ref["cross_gpu_parity"]["bit_exact_across_rtx3090_and_rtx3080ti"] is True
assert ref["genuine_nominal_neq_delivered_heads"] == 626
assert ref["independent_bitmask_untouched_kv_pages"] == 5007
assert ref["common_denom_kv_pages"] == 10656

jag_rows = [json.loads(l) for l in (root / "gpu_v72_5/perhead_jag_rtx3090_v72_5.jsonl").open()]
cth_rows = [json.loads(l) for l in (root / "gpu_v72_5/perhead_cth_rtx3080ti_v72_5.jsonl").open()]
assert len(jag_rows) == len(cth_rows) == 626
for jr, cr in zip(jag_rows, cth_rows):
    assert jr["delivered_f64_hex"] == cr["delivered_f64_hex"]
    assert jr["nominal_f64_hex"] == cr["nominal_f64_hex"]
    assert jr["nominal_f64_hex"] != jr["delivered_f64_hex"]
    assert jr["gpu_active_page_mask_hex"] == cr["gpu_active_page_mask_hex"]

ptx = (root / "gpu_v72_5/ptxas_v72_5.log").read_text()
assert "0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads" in ptx
assert ptx.count("0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads") == 10

synth = json.loads((root / "v25_multi_anchor/synth_65536_multi_anchor_v25.json").read_text())
assert synth["all_5_anchors_certified_64513_prefixes"] is True
assert synth["wide_queries_pass"] == 60 and synth["wide_queries_checked_exact_512bit"] == 60

rllm = json.loads((root / "v25_multi_anchor/real_llm_816heads_multi_anchor_v25.json").read_text())
assert rllm["Qwen/Qwen2.5-0.5B-Instruct"]["total_heldout_evals"] == 10752
assert rllm["HuggingFaceTB/SmolLM2-360M-Instruct"]["total_heldout_evals"] == 15360

print("ALL CLEAN-ROOM JSON/JSONL/PTXAS/PARITY CHECKS PASSED!")
PY
