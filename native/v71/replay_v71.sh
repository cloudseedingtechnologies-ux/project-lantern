#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PY="/opt/lantern/scratch/lantern_v67_solo/local_env/venv312/bin/python3"
if [[ ! -x "$PY" ]]; then
  PY="$(command -v python3)"
fi

FLAGS="-std=c++23 -ffp-contract=off -Wall -Wextra -Werror -pthread"
echo "[1/5] Compiling Project Lantern V71 across 4 strict C++23 tiers..."
g++ $FLAGS -O0 lantern_v71.cpp -o bin_v71_O0
g++ $FLAGS -O1 -fsanitize=address,undefined -fno-omit-frame-pointer lantern_v71.cpp -o bin_v71_asan
g++ $FLAGS -O3 -march=haswell -mpclmul lantern_v71.cpp -o bin_v71_O3
g++ $FLAGS -O3 -march=x86-64 lantern_v71.cpp -o bin_v71_generic
g++ $FLAGS -O3 -march=haswell -mpclmul -shared -fPIC -DV71_SHARED_LIB_ONLY lantern_v71.cpp -o libv71_O3.so
g++ $FLAGS -O3 -march=x86-64 -shared -fPIC -DV71_SHARED_LIB_ONLY lantern_v71.cpp -o libv71_generic.so
g++ $FLAGS -O0 -shared -fPIC -DV71_SHARED_LIB_ONLY lantern_v71.cpp -o libv71_O0.so

echo "[2/5] Checking ELF zero-libm and zero-GMP compliance..."
if readelf -d bin_v71_O3 libv71_O3.so | grep -Eq "libm|libgmp"; then
  echo "FAIL: forbidden libm/libgmp dependency" >&2; exit 1
fi
if nm -u bin_v71_O3 | grep -Eq " (exp|log|sqrt|pow|sin|cos|tan|fabs|floor|ceil|rint|round|fma|__gmp)"; then
  echo "FAIL: forbidden math/GMP symbol" >&2; exit 1
fi

echo "[3/5] Running 4-tier C++23 20-NC selftest parity (0xFFFFF)..."
./bin_v71_O3 --selftest > /dev/shm/v71_st_O3.json
./bin_v71_generic --selftest > /dev/shm/v71_st_gen.json
./bin_v71_O0 --selftest > /dev/shm/v71_st_O0.json
ASAN_OPTIONS=detect_leaks=0 ./bin_v71_asan --selftest > /dev/shm/v71_st_asan.json
cmp -s /dev/shm/v71_st_O3.json /dev/shm/v71_st_gen.json
cmp -s /dev/shm/v71_st_O3.json /dev/shm/v71_st_O0.json
cmp -s /dev/shm/v71_st_O3.json /dev/shm/v71_st_asan.json
rm -f /dev/shm/v71_st_O3.json /dev/shm/v71_st_gen.json /dev/shm/v71_st_O0.json /dev/shm/v71_st_asan.json

echo "[4/5] Running deterministic cleanroom verify_v71.py (-P -B == -P -B -O)..."
"$PY" -P -B verify_v71.py /dev/shm/v71_replay_pb.json
"$PY" -P -B -O verify_v71.py /dev/shm/v71_replay_pbo.json
cmp -s /dev/shm/v71_replay_pb.json /dev/shm/v71_replay_pbo.json
if [[ -f results/v71_deterministic_receipt.json ]]; then
  cmp -s results/v71_deterministic_receipt.json /dev/shm/v71_replay_pb.json
fi
rm -f /dev/shm/v71_replay_pb.json /dev/shm/v71_replay_pbo.json

echo "[5/5] Verifying SHA256SUMS (if present)..."
if [[ -f SHA256SUMS ]]; then
  (cd .. && sha256sum -c --strict v71_suite/SHA256SUMS)
fi
echo "REPLAY_V71_ALL_PASS=OK"
