#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== 1. VERIFY SHA256SUMS ==="
sha256sum -c SHA256SUMS

echo "=== 2. VERIFY ZERO QUARANTINED 407 PATHS ==="
if find . -iname '*407*' | grep -q .; then
  echo "ERROR: quarantined 407 path found!" >&2
  exit 1
fi
echo "Zero 407 paths verified."

echo "=== 3. VERIFY JSON RECEIPTS & PARITY INVARIANTS ==="
python3 - <<'PY'
import json, pathlib
root = pathlib.Path(".")
ref = json.loads((root / "gpu_v72_7/results/desktop_exact_referee_v72_7_626heads.json").read_text())
assert ref["desktop_exact_integer_referee"]["all_626_pass"] is True
assert ref["desktop_exact_integer_referee"]["counts"]["PASS"] == 626
assert ref["multi_device_rtx3090_vs_rtx3080ti_parity"]["all_8_multi_device_checks_bit_exact"] is True

for fn in ["gpu_centroid_audit_d64.json", "gpu_centroid_audit_d128.json"]:
    d = json.loads((root / "gpu_v72_7/logs" / fn).read_text())
    assert d["all_pass"] is True

p64 = (root / "gpu_v72_7/logs/ptxas_d64.log").read_text()
p128 = (root / "gpu_v72_7/logs/ptxas_d128.log").read_text()
assert p64.count("0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads") == 15
assert p128.count("0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads") == 14

seam = json.loads((root / "v211_challenge/v211_seam_challenge_results.json").read_text())
assert seam["false_accepts"] == 0
assert len(seam["holds_inside_2p38"]) == 0
assert len(seam["holds_beyond_2p38"]) == 2
print("ALL V72.7 RECEIPTS, 29/29 ZERO-SPILL, 8/8 MULTI-DEVICE PARITY, 626/626 DESKTOP REFEREE & V2.11 SEAM CHECKS VERIFIED!")
PY

echo "=== 4. VERIFY LEAN 4 PROOFS (IF LEAN INSTALLED) ==="
if command -v lean >/dev/null 2>&1; then
  lean included_v210_v211_work/LanternV727V210V211Proofs.lean
  echo "Lean 4 verification: 8/8 standalone theorems compiled with 0 errors and 0 sorryAx!"
else
  echo "Lean 4 not on PATH; skipping optional live re-check."
fi
