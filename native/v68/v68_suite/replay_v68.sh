#!/usr/bin/env bash
# Solo reproducible build & qualification replay for Project Lantern V68.
# Runs strictly on local CPU with zero GPU, zero network, zero sudo, zero GMP in V68.
set -euo pipefail
umask 077

SUITE_DIR="$(cd "$(dirname "$0")" && pwd)"
WORKDIR="$(cd "$SUITE_DIR/.." && pwd)"
V66_DIR="$WORKDIR/v66_bench/Lantern_V66"
SYSROOT="$WORKDIR/local_env/sysroot"
PY="$WORKDIR/local_env/venv312/bin/python3"

export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export LD_LIBRARY_PATH="$SYSROOT/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd "$SUITE_DIR"
echo "[1/4] Triple-compiling lantern_v68 (-O3, -O0, ASan+UBSan; zero GMP)..."
g++ -Wall -Wextra -Werror -std=c++17 -ffp-contract=off -O3 -march=haswell -fPIC -shared \
    lantern_v68.cpp "$V66_DIR/rans.cpp" "$V66_DIR/palette3.cpp" -lz -o liblantern_v68_O3.so
g++ -Wall -Wextra -Werror -std=c++17 -ffp-contract=off -O0 -march=haswell -fPIC -shared \
    lantern_v68.cpp "$V66_DIR/rans.cpp" "$V66_DIR/palette3.cpp" -lz -o liblantern_v68_O0.so
g++ -Wall -Wextra -Werror -std=c++17 -ffp-contract=off -O1 -march=haswell -fsanitize=address,undefined -fno-omit-frame-pointer \
    test_v68_asan.cpp lantern_v68.cpp "$V66_DIR/rans.cpp" "$V66_DIR/palette3.cpp" -lz -o test_v68_asan

echo "[2/4] Verifying zero GMP/MPZ symbols and zero bare asserts..."
if nm -u liblantern_v68_O3.so | grep -qiE 'gmp|mpz'; then
    echo "FAIL: GMP symbol detected!" >&2; exit 1
fi
if grep -E '\bassert\s*\(' lantern_v68.hpp lantern_v68.cpp; then
    echo "FAIL: bare assert detected!" >&2; exit 1
fi

echo "[3/4] Running strict ASan + UBSan suite (halt_on_error=1)..."
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
    ./test_v68_asan "$SUITE_DIR/asan_fixture.bin"

echo "[4/4] Running full V68 qualification under python3 -P -B and -P -B -O..."
"$PY" -P -B "$SUITE_DIR/qualify_v68.py"
cp "$SUITE_DIR/results/v68_deterministic_receipt.json" "$SUITE_DIR/results/v68_det_PB.json"
"$PY" -P -B -O "$SUITE_DIR/qualify_v68.py" > "$SUITE_DIR/results/qualify_PBO.log"
cmp "$SUITE_DIR/results/v68_det_PB.json" "$SUITE_DIR/results/v68_deterministic_receipt.json"
echo "PASS: Project Lantern V68 triple-compile, ASan+UBSan, and -P -B == -P -B -O verified!"
