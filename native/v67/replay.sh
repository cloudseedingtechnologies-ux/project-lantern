#!/usr/bin/env bash
# Rebuild in a new private folder. No networking or prior generated binaries.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --check --quiet SHA256SUMS
work=$(mktemp -d "$PWD/replay.XXXXXXXX")
printf 'New output %s\n' "$work"
cp v67.py io67.py replay67.py mass67.py summarize.py thin.py "$work/"
cd "$work"
python3 -I - <<'PY'
import zipfile,hashlib,pathlib
z=pathlib.Path('../Lantern_V66.zip')
if hashlib.sha256(z.read_bytes()).hexdigest()!='b9d43638666cd7d045ca54c787598764c4aea0e6424663d1a649f5d839c5f98f':raise RuntimeError('base release differs')
with zipfile.ZipFile(z) as f:
    for name in 'gate.py keys66.py exercise.py rc.py packet.py wire.py inputs.py inputs.npz gram.cpp rans.cpp reference.py exp9.cpp native.csv'.split():
        pathlib.Path(name).write_bytes(f.read('Lantern_V66/'+name))
PY
for x in gram rans exp9; do
    g++ -std=c++17 -O3 -fPIC -shared "$x.cpp" -o "$x.so" -lgmpxx -lgmp
done
python3 -B -O mass67.py
python3 -B -O replay67.py | tee replay.log
python3 -B -O summarize.py
python3 -B -O thin.py | tee thin.log
for file in mass.json panel.csv stress.csv receipt.json io.csv transfers.csv seal.csv masses.csv thin.csv; do
  cmp "$file" "../observed/$file"
done
printf 'PASS   All nine deterministic outputs reproduced. Host timing is excluded.\n'
