#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 fast/make.py
sed -e 's/"native.cpp"/"fused.cpp"/' -e '/^int main()/i #include "fast/extra.inc"' -e '/^int main()/a\ limbcheck();' stress.cpp > stress_f.cpp
for mode in simple san opt;do
 case "$mode" in
 simple) flags=(-O0);;
 san) flags=(-O1 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie);;
 opt) flags=(-O3);;
 esac
 g++ -std=c++17 -Wall -Wextra -Werror -march=haswell -ffp-contract=off "${flags[@]}" stress_f.cpp rans.cpp palette3.cpp -lgmpxx -lgmp -lz -o fastcheck
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./fastcheck > fcheck.log
 cmp debug.txt fcheck.log
done
python3 -B -O fast/sweep.py
sed 's!\./native.so!./fused.so!' native_test.py > fast_test.py
sed 's/from native_test import/from fast_test import/' transport.py > fast_transport.py
sed 's/from transport import/from fast_transport import/' compare.py > fast_compare.py
# timer.py otherwise imports the reference ABI. Bind both file and memory paths to fused.so.
sed -i '/^from timer import/a filecall=libn.filegate66;filecall.argtypes=[c.c_int,c.c_long,num,*test.argtypes[3:]]' fast_compare.py
if test -f wall.csv;then cp wall.csv main_saved.csv;fi
python3 -B -O fast_compare.py "$@"
mv wall.csv wall_fused.csv
if test -f main_saved.csv;then mv main_saved.csv wall.csv;fi
