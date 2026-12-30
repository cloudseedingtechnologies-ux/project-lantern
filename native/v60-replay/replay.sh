#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
mkdir work
cp *.py *.hpp *.cpp work/
cd work
python3 setup.py
cmp fixed.hpp ../fixed.hpp
cmp fix.cpp ../fix.cpp
for pair in "378*.cpp orig" "log.cpp log" "fix.cpp fix";do
 read -r src dest <<< "$pair"
 g++ -std=c++23 -O3 -march=haswell $src -o "$dest"
 ./"$dest" --selftest --json-out self.json
 cmp self.json ../fix.json
done
python3 guard.py
python3 audit.py > fresh
cmp fresh ../summary
cmp pages.json ../pages.json
python3 rigorous.py > expanded.log
cmp expanded.log ../expanded.log
python3 table.py
cmp table.csv ../table.csv
echo PASS
