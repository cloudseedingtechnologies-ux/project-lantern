#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum --check --strict --quiet SHA256SUMS
d="$(mktemp -d "$PWD/replay.XXXXXXXX")"
echo "Work directory $d"
bash compile.sh "$d"
python3 -B experiment.py "$d" "$d/results" > "$d/log.txt"
for f in archive.csv shift.csv frontier.csv shift_frontier.csv misses.json results.json storage.csv;do
    cmp "observed/$f" "$d/results/$f"
done
echo 'PASS  All seven deterministic files reproduced'
python3 -B report.py "$d/results"
python3 -B witnesses.py "$d" "$d/results"
if [[ "${1:-}" = "--full" ]]; then
    bash stress.sh "$d" |tee "$d/check.log"
    python3 -B timing.py "$d" "$d/results" |tee "$d/timing.log"
fi
