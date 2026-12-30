#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
mkdir run
cp *.py *.hpp *.cpp *.json run
cd run
ln -s 387.hpp "$(sed -n '29s/#include "\(.*\)"/\1/p' 388.cpp)"
g++ -std=c++23 -O3 -march=haswell 388.cpp -o v62
./v62 --selftest --json-out self.json
cmp self.json ../self.json
python3 check.py
python3 shadow.py
g++ -std=c++17 -O0 blank.cpp -o blank
python3 blankrun.py
for x in safe native;do
 g++ -std=c++17 -O3 -march=haswell -fno-fast-math -shared -fPIC "$x.cpp" -o "$x.so"
done
python3 truth.py | tee truth.log
cmp truth.log ../truth.log
python3 controls.py
python3 exact.py
python3 dictcheck.py
python3 trial.py
python3 compare.py
cmp paired.csv ../paired.csv
python3 compare_blank.py
python3 policy.py
cmp policy.csv ../policy.csv
echo PASS
