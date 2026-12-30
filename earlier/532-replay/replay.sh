#!/bin/sh
# Offline standard-library replay. mktemp gives an empty private output area.
set -eu
umask 077
cd "$(dirname "$0")"
py=${PYTHON:-python3}
"$py" -IBS -V
if [ -f SHA256SUMS ]; then sha256sum --check --strict --quiet SHA256SUMS; fi
w=$(mktemp -d)
printf 'Replay directory %s\n' "$w"
check() {
    casefile=$1
    expected=$2
    shift 2
    "$py" -IBS "$casefile" "$@" > "$w/$(basename "$expected")"
    cmp "$expected" "$w/$(basename "$expected")"
    printf 'PASS  %s\n' "$expected"
}
"$py" -IBS independent/audit.py > "$w/held.csv" 2> "$w/counts.json"
cmp independent/counts.json "$w/counts.json"
cmp independent/held.csv "$w/held.csv"
echo 'PASS  independent census and every held row'
check core/grid.py results/grid.json
if [ "${1:-full}" = quick ]; then exit 0; fi
check baseline/check_gate.py baseline/results.json
check stream/stream.py stream/stream.json
check plane/check_planar.py plane/planar.json
check core/controls.py results/controls.json
check core/boundary.py results/boundary.json
check core/center.py results/center.json
check core/many.py results/many.json "$w/many.csv"
cmp results/many.csv "$w/many.csv"
echo 'PASS  2,087 rows'
check core/structure.py results/structure.json
check core/subset.py results/subset.json
check core/stress.py results/stress.json
check core/check_exact.py results/exact.json
