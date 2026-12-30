#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
mkdir replay
cp *.cpp *.py inputs.npz old.csv replay/
cd replay
for unit in lantern plan; do
 g++ -std=c++17 -Wall -Wextra -Werror -march=haswell -O3 -ffp-contract=off -fPIC -shared "$unit.cpp" -o "$unit.so"
done
g++ -std=c++17 -march=haswell -O1 -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined stress.cpp -o stress
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./stress
python3 bench.py
python3 filebench.py
python3 stats.py
python3 transport.py
python3 tabulate.py
python3 routing.py
python3 plancheck.py
python3 plan.py
python3 cplan.py
cmp plan.csv cplan.csv
cmp cplan.csv ../cplan.csv
python3 planstress.py
echo PASS
