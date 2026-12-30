#!/bin/bash
set -euo pipefail
# Pass a path to the archived V65 inputs.npz. Run anywhere.
here="$(cd "$(dirname "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir replay_samples
cp "${1:-inputs.npz}" replay_samples/inputs.npz
cd replay_samples
echo 'd287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647  inputs.npz' | sha256sum -c -
for prog in sampler planes prefix corners; do
 python3 -P -B -O "$here/$prog.py" | tee "$prog.txt"
 cmp "$prog.txt" "$here/$prog.txt"
done
for out in sampling planes prefix;do cmp "$out.csv" "$here/$out.csv";done
echo 'Sampling replay passed'
