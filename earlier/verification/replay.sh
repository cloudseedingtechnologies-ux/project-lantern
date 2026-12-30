#!/bin/sh
# CPU-only. Run after checking the kit and reviewing the source.
set -eu
umask 077
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py=${PYTHON:-python3}
mode=${1:-quick}
case "$mode" in quick|controls|full) ;; *) echo "usage: sh replay.sh [quick|controls|full]" >&2; exit 2;; esac
sha256sum --check --strict --quiet SHA256SUMS
w=$(mktemp -d "${TMPDIR:-/tmp}/lantern-verify.XXXXXXXX")
w=$(cd "$w" && pwd)
printf 'Fresh research files retained in %s\n' "$w"
"$py" -IBS verify.py original "$w/source"
src="$w/source/lantern-audit"
(cd "$src" && sha256sum --check --strict --quiet SHA256SUMS)
for history in "$src/.astralis/lantern-audit" .astralis/lantern-audit-review; do
    (cd "$history/000001" && sha256sum --check --strict --quiet SHA256SUMS)
    (cd "$history/000002" && sha256sum --check --strict --quiet SHA256SUMS)
    parent=$(sha256sum "$history/000001/SHA256SUMS" | cut -d ' ' -f 1)
    grep -Fq "$parent" "$history/000002/CHECKPOINT.md"
done
echo 'PASS source and review snapshots with parent links'
"$py" -IBS receiver.py capsule > "$w/results.json"
cmp "$w/results.json" receiver-results.json
"$py" -IBS cli/check_cli.py > "$w/cli.json"
cmp "$w/cli.json" cli/results.json
"$py" -IBS cli/one_bit.py > "$w/flag.json"
cmp "$w/flag.json" cli/one_bit.json
"$py" -IBS statistics/calibration.py > "$w/tail.txt"
cmp "$w/tail.txt" statistics/observed.txt
"$py" -IBS performance/batch.py "$src" "$w/cells.csv" > "$w/batch.txt"
cmp "$w/cells.csv" performance/cells.csv
cmp "$w/batch.txt" performance/results.txt
echo 'PASS independent numerical, CLI, queue and frozen batch reconstructions'
"$py" -IBS contract_tests.py "$src" > "$w/contract.json"
cmp "$w/contract.json" contract-results.json
"$py" -IBS statistics/score_models.py "$src" > "$w/queue.json"
cmp "$w/queue.json" statistics/queue-replay.json
echo 'PASS semantic contract tests and deterministic queue model replay'
if [ "$mode" != quick ]; then
    "$py" -IBS observer.py "$src" "$w/cases" "$w/verdicts" > "$w/observer.log"
    diff -rq observer-results "$w/verdicts"
    echo 'PASS four fixture checks and thirteen fixed-observer controls'
fi
if [ "$mode" = full ]; then
    "$py" -IBS "$src/replay.py" --arithmetic --ledger --out "$w/ledger"
    "$py" -IBS capture.py "$src" "$w/captured" "$w/build" > "$w/capture.log"
    diff -rq capsule "$w/captured"
    echo 'PASS original combined replay, ledger and recapture'
fi
(cd "$src" && sha256sum --check --strict --quiet SHA256SUMS)
sha256sum --check --strict --quiet SHA256SUMS
echo 'PASS reproduction only. This does not qualify any serving claim.'
