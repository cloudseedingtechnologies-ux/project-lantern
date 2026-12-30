#!/bin/sh
# Offline tests. The guide option executes two reviewed scripts from the checked ZIP.
set -eu
umask 077
py=${PYTHON:-python3}
mode=${1:-quick}
case "$mode" in quick|guide) ;; *) echo 'usage: sh replay.sh [quick|guide]' >&2;exit 2;; esac
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum --check --strict --quiet SHA256SUMS
w=$(mktemp -d "${TMPDIR:-/tmp}/budget.XXXXXXXX")
w=$(cd "$w" && pwd)
printf 'Private checks in %s\n' "$w"
base="$PWD"
"$py" -V
"$py" -IBS numerics/grid.py >"$w/grid"
cmp "$w/grid" numerics/grid.json
"$py" -IBS numerics/witness.py >"$w/witness"
cmp "$w/witness" numerics/witness.json
"$py" -IBS gate/check_gate.py >"$w/gate"
cmp "$w/gate" gate/results.json
"$py" -IBS performance/reconcile.py >"$w/ratios"
cmp "$w/ratios" performance/display.json
"$py" -IBS continuity/receiver.py continuity/capsule >"$w/v71"
cmp "$w/v71" continuity/receiver-results.json
printf 'PASS scalar census, 60 permutations, page tests, arithmetic on the displayed rates, V71 capture\n'
"$py" -IBS numerics/receiver.py numerics >"$w/proof"
cmp "$w/proof" numerics/receipt.json
"$py" -BS numerics/compare.py numerics >"$w/decimal"
cmp "$w/decimal" numerics/compare.txt
"$py" -BS numerics/protocol.py numerics >"$w/protocol"
cmp "$w/protocol" numerics/protocol.json
"$py" -BS numerics/producer.py "$w/fresh"
cmp "$w/fresh" numerics/returns.f32le
printf 'PASS 60 generated heads, 300 decimal checks, 11 evidence cases, 7 fallback cases, fresh synthetic return bytes\n'
if [ "$mode" = guide ];then
    "$py" -IBS check_source.py original "$w/extracted" > "$w/source"
    cmp "$w/source" logs/source.txt
    (
        cd "$w/extracted/math-guide"
        sha256sum --check --strict --quiet SHA256SUMS
        "$py" -IBS audit_index.py > "$w/index"
        cmp "$w/index" "$base/logs/python3.12-index.txt"
        "$py" -IBS lantern_probe.py > "$w/probe"
        cmp "$w/probe" probe.json
        cmp "$w/probe" "$base/logs/python3.12-probe.json"
        "$py" -IBS "$base/guide/shelf.py" > "$w/shelf"
        cmp "$w/shelf" "$base/guide/shelf.txt"
        sha256sum --check --strict --quiet SHA256SUMS
    )
    printf 'PASS original release digest, 36/36 payloads, guide navigation, Desktop probes and shelf count\n'
fi
sha256sum --check --strict --quiet SHA256SUMS
echo 'PASS offline replay. No benchmark or production qualification.'
