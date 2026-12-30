#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
# Working directory must also contain V65 inputs.npz and control.csv.
flags=(-std=c++17 -Wall -Wextra -Werror)
san=(-O1 -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined)
g++ "${flags[@]}" -O3 -fPIC -shared exp9.cpp -o exp9.so
g++ "${flags[@]}" -O3 -march=haswell -fPIC -shared exp9.cpp fast66.cpp -o palette3.so
g++ "${flags[@]}" "${san[@]}" cases66.cpp -o self66
g++ "${flags[@]}" "${san[@]}" -march=haswell exp9.cpp fastcases.cpp -o fastcases66
export ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
./self66
./fastcases66
python3 -B -O replay66.py
python3 -B -O bench66.py
