#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
mkdir rerun
cp *.py inputs.npz plan.csv rerun/
cd rerun
python3 -B -O original.py
cmp results.csv ../original.csv
python3 -B -O pilot.py
cmp results.csv ../results.csv
python3 -B -O control.py
cmp control.csv ../control.csv
for pair in 'storage storage' 'stats stats' 'image_tests image' 'residual residual' 'audit offline'; do
 read -r src log <<< "$pair"
 python3 -B -O "$src.py" | tee "$log.txt"
 cmp "$log.txt" "../$log.txt"
done
echo PASS
