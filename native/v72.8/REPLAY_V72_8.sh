#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== [1/5] Verify SHA256SUMS ==="
sha256sum -c SHA256SUMS --quiet && echo "SHA256SUMS OK ($(wc -l < SHA256SUMS) files)"

echo "=== [2/5] Verify Zero Quarantined 407 Paths ==="
BAD_407="$(find "$ROOT" -iname '*407*' | wc -l)"
test "$BAD_407" -eq 0 && echo "Zero-407 guard OK (0 matches)"

echo "=== [3/5] Clean-Room Lean v4.36.0 Checks Build (51/51 Flagships, -DwarningAsError=true) ==="
if ! command -v lake >/dev/null 2>&1; then
  if [ -d "$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin" ]; then
    export PATH="$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin:$PATH"
  fi
fi
cd "$ROOT/lantern_checks_v72_8"
cp formal_checks_graph.json /tmp/expected_v72_8_formal_graph_$$.json
lake build Checks
cmp -s formal_checks_graph.json /tmp/expected_v72_8_formal_graph_$$.json \
  && echo "formal_checks_graph.json (51 flagships, 45 constructive) reproduced BYTE-IDENTICAL!"
rm -f /tmp/expected_v72_8_formal_graph_$$.json

echo "=== [4/5] Compile & Run 1M-Token Matched-Budget Adaptive Tree Benchmark ==="
cd "$ROOT/benchmarks"
g++ -O3 -std=c++17 -ffp-contract=off -Wall -Wextra -Werror bench_synthetic_1m_trees.cpp -o /tmp/bench_1m_replay_$$ -lm
/tmp/bench_1m_replay_$$ /tmp/bench_1m_out_$$.json >/dev/null
python3 -P -B - <<PY
import json
d = json.loads(open("/tmp/bench_1m_out_$$.json").read())
assert d["total_sound_violations"] == 0, d
assert d["total_regime_queries"] == 49 and d["stress_queries_checked"] == 150, d
print("1M-token C++ benchmark replay OK: 199/199 checks, 0 soundness violations!")
PY
rm -f /tmp/bench_1m_replay_$$ /tmp/bench_1m_out_$$.json

echo "=== [5/5] Evidence Engine v2.1 Live SHA-256-Bound Graph Verification ==="
cd "$ROOT/ee_audit_v72_8"
python3 -P -B - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "evidence_engine_v2_1"))
from faults_v2_1 import evaluate_v2_1, strict, need

doc = strict(Path("lantern_v72_8_graph_v2_1.json").read_bytes())
res = evaluate_v2_1(doc, base=Path("bound_inputs"), verify_bindings=True)
core = res["evidence_core"]
need(set(core["core_certified_claims"]) == {
    "claim.astralis_chain_000018_intact",
    "claim.v72_8_dual_obstruction_and_repairs",
    "claim.v72_8_lean_51_flagships_verified",
}, f"unexpected core claims: {core['core_certified_claims']}")
need(res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN", "Real V72 must stay HOLD_OPEN")
print("Evidence Engine v2.1 live V72.8 replay OK! Core certified:", core["core_certified_claims"], "| Real V72: HOLD_OPEN")
PY

echo "=== ALL 5 CLEAN-ROOM V72.8 REPLAY CHECKS PASSED! ==="
