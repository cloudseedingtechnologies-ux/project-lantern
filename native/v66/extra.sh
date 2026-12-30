#!/usr/bin/env bash
# Optional AVX2 extension. Run after replay.sh. Pass the new working directory as argument 1.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c --quiet SHA256SUMS
dest=$(realpath "${1:?Give path to replay.XXXXXXXX directory}");shift
[[ "$dest" == "$PWD"/replay.* && -s "$dest/debug.txt" && -s "$dest/test.dat" ]] || exit 1
extra=$(mktemp -d "$dest/extension.XXXXXXXX")
cp *.py *.cpp *.sh inputs.npz "$extra/"
cp -r fast "$extra/"
cp "$dest/test.dat" "$dest/debug.txt" "$extra/"
cd "$extra"
echo "Profiling in $extra"
bash build.sh
python3 -B -O phases.py | tee phases.log
bash fast/replay_fast.sh "$@" 2>&1 | tee native_fast.log
echo 'V66 fused replay passed'
