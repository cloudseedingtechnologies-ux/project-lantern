#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --check --strict --quiet SHA256SUMS
work=$(mktemp -d "${TMPDIR:-/tmp}/lantern64.XXXXXXXX")
echo "Fresh output directory $work"
for test in ball finite geometry intersection joint
do
    python3 -BS "$test.py"
done > "$work/tests.txt"
cmp "$work/tests.txt" observed/tests.txt
python3 -BS boundary.py > "$work/boundary.txt"
cmp "$work/boundary.txt" observed/boundary.txt
python3 -B dense_decimal.py inputs > "$work/decimal.txt"
cmp "$work/decimal.txt" observed/decimal.txt
cat "$work/decimal.txt"
for pair in study:box hybrid:joint precision:precision
do
    code=${pair%:*}
    dir=${pair#*:}
    echo "Replaying $code"
    python3 -B "$code.py" inputs "$work/$dir" > "$work/$code.log"
    for name in observed/"$dir"/*
    do
        cmp "$name" "$work/$dir/$(basename "$name")"
    done
done
python3 -B audit.py "$work" > "$work/audit.txt"
cmp "$work/audit.txt" observed/audit.txt
cat "$work/audit.txt"
sha256sum --check --strict --quiet SHA256SUMS
echo 'PASS exact regressions and byte-identical experimental outputs'
