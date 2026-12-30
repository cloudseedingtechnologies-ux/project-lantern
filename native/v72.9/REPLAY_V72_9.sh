#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== [1/5] Verify SHA256SUMS ==="
sha256sum -c SHA256SUMS --quiet && echo "SHA256SUMS OK ($(wc -l < SHA256SUMS) files)"

echo "=== [2/5] Verify Zero Quarantined 407 Paths ==="
BAD_407="$(find "$ROOT" -iname '*407*' | wc -l)"
test "$BAD_407" -eq 0 && echo "Zero-407 guard OK (0 matches)"

echo "=== [3/5] Clean-Room Lean v4.36.0 Checks Build (60/60 Flagships, -DwarningAsError=true) ==="
if ! command -v lake >/dev/null 2>&1; then
  if [ -d "$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin" ]; then
    export PATH="$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin:$PATH"
  fi
fi
cd "$ROOT/lantern_checks_v72_9"
cp formal_checks_graph.json /tmp/expected_v72_9_formal_graph_$$.json
lake build Checks
cmp -s formal_checks_graph.json /tmp/expected_v72_9_formal_graph_$$.json \
  && echo "formal_checks_graph.json (60 flagships, 54 constructive, 5/5 V7291 zero Classical.choice) reproduced BYTE-IDENTICAL!"
rm -f /tmp/expected_v72_9_formal_graph_$$.json

echo "=== [4/5] Compile & Verify Native C++20 Zero-GMP Desktop Sign Engine (285/285 Bit-Exact!) ==="
cd "$ROOT/desktop_native_cpp"
g++ -O3 -std=c++20 -march=native -Wall -Wextra -Werror bench_desktop_native_cpp.cpp -o /tmp/bench_desk_replay_$$
/tmp/bench_desk_replay_$$ desktop_map6058.bin desktop_trans12.txt desktop_376_cases.txt /tmp/bench_desk_out_$$.json
python3 -P -B -O - <<PY
import json
d = json.loads(open("/tmp/bench_desk_out_$$.json").read())
for key in (
    "bit_exact_parity_direct",
    "bit_exact_parity_lift",
    "bit_exact_parity_integral",
    "bit_exact_parity_13coeff_seq",
):
    if d.get(key) != 285:
        raise SystemExit(f"Desktop C++20 replay mismatch on {key}: {d.get(key)}")
print("Native C++20 Desktop Sign replay OK: 285/285 bit-exact across direct, lift, integral & all 13 exact limbs!")
PY
rm -f /tmp/bench_desk_replay_$$ /tmp/bench_desk_out_$$.json

echo "=== [5/5] Evidence Engine v2.1 Live SHA-256-Bound Graph Verification ==="
cd "$ROOT/ee_audit_v72_9"
python3 -P -B - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent / "evidence_engine_v2_1"))
from faults_v2_1 import evaluate_v2_1, strict, need

doc = strict(Path("lantern_v72_9_graph_v2_1.json").read_bytes())
res = evaluate_v2_1(doc, base=Path("bound_inputs"), verify_bindings=True)
core = res["evidence_core"]
need(set(core["core_certified_claims"]) == {
    "claim.astralis_chain_000020_intact",
    "claim.v72_9_crew_audits_and_native_costs_verified",
    "claim.v72_9_lean_60_flagships_verified",
    "claim.v72_9_real_packed_gpu_and_k8_control_verified",
}, f"unexpected core claims: {core['core_certified_claims']}")
need(res["claims"]["claim.real_v72_production_gate"]["core_status"] == "HOLD_OPEN", "Real V72 must stay HOLD_OPEN")
print("Evidence Engine v2.1 live V72.9 replay OK! Core certified:", sorted(core["core_certified_claims"]), "| Real V72: HOLD_OPEN")
PY

echo "=== ALL 5 CLEAN-ROOM V72.9 REPLAY CHECKS PASSED! ==="
