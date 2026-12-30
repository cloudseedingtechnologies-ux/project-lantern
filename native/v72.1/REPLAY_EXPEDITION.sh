#!/bin/sh
set -eu
echo "=== 1. Verify bundle SHA256SUMS ==="
sha256sum --strict --quiet -c SHA256SUMS
echo "BUNDLE_SHA256SUMS=OK"

echo "=== 2. Verify Astralis checkpoints 000001, 000002, 000003 ==="
for seq in 000001 000002 000003; do
  (cd ".astralis/lantern-v72-closure/$seq" && sha256sum --strict --quiet -c SHA256SUMS)
  echo "ASTRALIS_${seq}=OK"
done

echo "=== 3. Re-run exact rational oracle (5,000 instances + sharpness witnesses) ==="
TMPW=$(mktemp -d)
trap 'rm -rf "$TMPW"' EXIT
cp src/exact_rational_oracle.py "$TMPW/"
python3 -IBS "$TMPW/exact_rational_oracle.py" > /dev/null
diff -u receipts/exact_rational_oracle_results.json "$TMPW/exact_rational_oracle_results.json"
echo "EXACT_RATIONAL_ORACLE_BYTE_EXACT=OK"

echo "=== 4. Recompile & replay C++23 outward CPU 20-case suite (-O0 == -O3) ==="
for opt in O0 O3; do
  g++ -std=c++23 "-$opt" -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror \
    -Isrc src/test_c2_correctness_cpu.cpp -o "$TMPW/bin_cpu_$opt"
  "$TMPW/bin_cpu_$opt" > "$TMPW/cpu_$opt.json"
done
diff -u "$TMPW/cpu_O0.json" "$TMPW/cpu_O3.json"
diff -u receipts/c2_cpu_correctness_O3.json "$TMPW/cpu_O3.json"
echo "CPU_20CASE_O0_EQ_O3_BYTE_EXACT=OK"

echo "=== 5. Verify dual-GPU parity & receipt invariants ==="
python3 -IBS - << 'EOF'
import json
def req(ok, msg):
    if not ok: raise SystemExit(f"FAIL: {msg}")
cg = json.load(open("receipts/cross_gpu_comparison.json"))
p = cg["cross_gpu_parity"]
req(p["verify_orig_176_plus_10k"]["bit_exact_match"] is True, "orig parity")
req(p["verify_trueQ_shadow4_176"]["bit_exact_match"] is True, "shadow4 parity")
req(p["verify_trueQ_exactk_176"]["bit_exact_match"] is True, "exactk parity")
req(p["track_c_17_suites_exact_match"] is True, "track_c parity")
req(p["track_c_suite_mismatches"] == 0, "track_c mismatches")
req(p["track_a_shared_seed_debt_mismatches"] == 0, "track_a parity")
req(p["cth_f32_below_f64_opt_total"] == 0, "f32 soundness")
req(cg["node-a_track_b_avx2_mismatches"] == 0, "cth avx2 summary")
for path in [
    "receipts/jag_rtx3090/track_b_v2_avx2_crossover.json",
    "receipts/cth_rtx3080ti/track_b_v2_avx2_crossover.json",
]:
    req(json.load(open(path))["avx2_ref_mismatches"] == 0, f"avx2 mismatch in {path}")
w142 = json.load(open("receipts/carbon_w142_postseal_replay.json"))
req(w142["line_876_kUnderflowTail"]["underflows_to_exact_zero"] is True, "407 line 876")
print("DUAL_GPU_RECEIPTS_AND_PARITY=OK")
EOF
echo "REPLAY_EXPEDITION=PASS"
