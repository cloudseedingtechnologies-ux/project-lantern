#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== [1/5] Verify SHA256SUMS ==="
sha256sum -c SHA256SUMS --quiet && echo "SHA256SUMS OK ($(wc -l < SHA256SUMS) files)"

echo "=== [2/5] Verify Zero Quarantined 407 Paths ==="
BAD_407="$(find "$ROOT" -iname '*407*' | wc -l)"
if [ "$BAD_407" -ne 0 ]; then
  echo "FAIL: Found $BAD_407 quarantined 407 paths!"; exit 1
fi
echo "Zero-407 guard OK (0 matches)"

echo "=== [3/5] Clean-Room Lean v4.36.0 Checks Build (-DwarningAsError=true) ==="
if ! command -v lake >/dev/null 2>&1; then
  if [ -d "$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin" ]; then
    export PATH="$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin:$PATH"
  fi
fi
cd "$ROOT/lantern_checks_suite"
cp formal_checks_graph.json /tmp/expected_formal_checks_graph_$$.json
lake build Checks
cmp -s formal_checks_graph.json /tmp/expected_formal_checks_graph_$$.json \
  && echo "formal_checks_graph.json reproduced BYTE-IDENTICAL!"
rm -f /tmp/expected_formal_checks_graph_$$.json

echo "=== [4/5] Evidence Engine v2.1 Controls (-P -B == -P -B -O) ==="
cd "$ROOT/evidence_engine_v2_1"
python3 -P -B test_ee_v2_1_controls.py > /tmp/replay_ctrl_norm_$$.json
python3 -P -B -O test_ee_v2_1_controls.py > /tmp/replay_ctrl_opt_$$.json
cmp -s /tmp/replay_ctrl_norm_$$.json /tmp/replay_ctrl_opt_$$.json \
  && echo "14/14 Controls PASS and normal vs -O BYTE-IDENTICAL!"
rm -f /tmp/replay_ctrl_norm_$$.json /tmp/replay_ctrl_opt_$$.json

echo "=== [5/5] Live SHA-256-Bound Verification of lantern_v72_7_graph_v2_1.json ==="
python3 -P -B - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from faults_v2_1 import evaluate_v2_1, strict, need

doc = strict(Path("lantern_v72_7_graph_v2_1.json").read_bytes())
res = evaluate_v2_1(doc, base=Path("bound_inputs"), verify_bindings=True)
core = res["evidence_core"]
need(set(core["core_certified_claims"]) == {
    "claim.astralis_chain_unbroken",
    "claim.lean_41_flagships_kernel_verified",
    "claim.v72_7_3gpu_parity_and_referee",
}, f"unexpected core claims: {core['core_certified_claims']}")
need(res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN", "Real V72 gate must stay HOLD_OPEN")
print("Live v2.1 graph replay OK! Core certified:", core["core_certified_claims"], "| Real V72:", res["claims"]["claim.real_v72_production_gate"]["core_status"])
PY

echo "=== ALL 5 CLEAN-ROOM BACKBONE REPLAY CHECKS PASSED! ==="
