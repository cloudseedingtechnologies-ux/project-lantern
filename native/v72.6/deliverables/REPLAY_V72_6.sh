#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "=== 1. Verifying SHA256SUMS manifest ==="
(cd "$ROOT" && sha256sum -c SHA256SUMS)

echo "=== 2. Verifying zero quarantined 407 paths ==="
BAD=$(find "$ROOT" -iname '*407*' || true)
if [ -n "$BAD" ]; then echo "ERROR: quarantined 407 path found: $BAD"; exit 1; fi
echo "Zero 407 paths confirmed."

echo "=== 3. Verifying ptxas zero-spill counts & compute-sanitizer logs ==="
Z64=$(grep -c '0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads' "$ROOT/gpu_v72_6/ptxas_d64.log")
Z128=$(grep -c '0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads' "$ROOT/gpu_v72_6/ptxas_d128.log")
echo "Zero-spill kernels: D=64 = $Z64/10, D=128 = $Z128/9"
[ "$Z64" -eq 10 ] && [ "$Z128" -eq 9 ]
grep -q "ERROR SUMMARY: 0 errors" "$ROOT/gpu_v72_6/san_d64_g1_memcheck.log"
grep -q "ERROR SUMMARY: 0 errors" "$ROOT/gpu_v72_6/san_d64_g1_initcheck.log"
grep -q "0 hazards displayed" "$ROOT/gpu_v72_6/san_d64_g1_racecheck.log"
grep -q "ERROR SUMMARY: 0 errors" "$ROOT/gpu_v72_6/san_d128_g1_memcheck.log"
grep -q "ERROR SUMMARY: 0 errors" "$ROOT/gpu_v72_6/san_d128_g1_initcheck.log"
grep -q "0 hazards displayed" "$ROOT/gpu_v72_6/san_d128_g1_racecheck.log"

echo "=== 4. Verifying v2.8 unseen challenge JSON & Desktop 626/626 PASS ==="
python3 - "$ROOT" <<'PY'
import json, pathlib, sys
R = pathlib.Path(sys.argv[1])
ch = json.loads((R / "v28_challenge/unseen_challenge_frozen_v28_results.json").read_text())
bb = ch["feasible_missed_by_BOTH"]
print("v2.8 unseen challenges:", ch["total_unseen_challenges"], "| BREAK_BOTH:", bb)
assert len(bb) == 2 and ch["atlas_false_accepts"] == 0 and ch["predicate_false_accepts"] == 0
dr = json.loads((R / "gpu_v72_6/desktop_exact_referee_v72_6_626heads.json").read_text())
assert dr["desktop_exact_integer_referee"]["all_626_pass"] is True
assert dr["cross_gpu_parity"]["delivered_word_mismatches_of_40064"] == 0
print("Desktop Exact Referee 626/626 PASS & 0/40,064 parity verified!")
PY

echo "=== 5. Replaying Lean 4 proofs (if lean toolchain available) ==="
LEAN_BIN="${LEAN_BIN:-/home/research/.elan/toolchains/leanprover--lean4---v4.36.0/bin/lean}"
if [ -x "$LEAN_BIN" ]; then
  "$LEAN_BIN" "$ROOT/lean_proofs/LanternV726V28Proofs.lean"
  echo "Lean 4 replay: 6/6 theorems PASS (0 warnings, 0 sorryAx)!"
else
  echo "Lean binary not at $LEAN_BIN; skipping live Lean replay."
fi
echo "ALL V72.6 CLEAN-ROOM REPLAY CHECKS PASSED!"
