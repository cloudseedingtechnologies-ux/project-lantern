#!/usr/bin/env bash
# Solo reproducible build, 4-tier verification, zero-libm/GMP/assert audit & NVMe benchmark for Project Lantern V70 (Wave 141).
# Runs strictly on local CPU + local NVMe with zero GPU, zero network, zero sudo, zero swarm.
set -euo pipefail
umask 077

V70_DIR="$(cd "$(dirname "$0")" && pwd)"
PY="/opt/lantern/scratch/lantern_v67_solo/local_env/venv312/bin/python3"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1

cd "$V70_DIR"
echo "[1/5] Compiling all 4 C++23 compiler tiers (-O0, ASan+UBSan, -O3 Haswell, portable generic -O3)..."
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O0 -march=haswell -mpclmul lantern_v70.cpp -o bin_v70_O0
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O1 -g -march=haswell -mpclmul -fsanitize=address,undefined -fno-sanitize-recover=all lantern_v70.cpp -o bin_v70_asan
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O3 -march=haswell -mpclmul lantern_v70.cpp -o bin_v70_O3
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O3 lantern_v70.cpp -o bin_v70_generic
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O3 -march=haswell -mpclmul -shared -fPIC lantern_v70.cpp -o libv70_O3.so
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O3 -shared -fPIC lantern_v70.cpp -o libv70_generic.so
g++ -std=c++23 -Wall -Wextra -Werror -ffp-contract=off -O0 -march=haswell -mpclmul -shared -fPIC lantern_v70.cpp -o libv70_O0.so

echo "[2/5] Running 4-tier --selftest parity & zero-libm/GMP/assert ELF audit..."
./bin_v70_O0 --selftest > st_O0.json
ASAN_OPTIONS=detect_leaks=0 ./bin_v70_asan --selftest > st_asan.json
./bin_v70_O3 --selftest > st_O3.json
./bin_v70_generic --selftest > st_gen.json
cmp -s st_O0.json st_asan.json && cmp -s st_O0.json st_O3.json && cmp -s st_O0.json st_gen.json
for b in bin_v70_O0 bin_v70_O3 bin_v70_generic libv70_O3.so libv70_generic.so; do
  if readelf -d "$b" | grep -qE "libm\.so|libgmp"; then echo "LINK_FAIL:$b"; exit 1; fi
  if nm -u "$b" | grep -qE "\b(exp|expf|exp2|log|logf|sqrt|sqrtf|pow|sin|cos|fabs|floor|ceil|round|fma|__gmp|mpz_)\b"; then echo "SYM_FAIL:$b"; exit 1; fi
  if nm -D -u "$b" | grep -qE "\b(exp|expf|exp2|log|logf|sqrt|sqrtf|pow|sin|cos|fabs|floor|ceil|round|fma|__gmp|mpz_)\b"; then echo "DSYM_FAIL:$b"; exit 1; fi
done
if grep -qEn "<cmath>|<math\.h>|<cfenv>|<cassert>|\bassert\s*\(" lantern_v70.hpp lantern_v70.cpp; then echo "SRC_FAIL"; exit 1; fi
rm -f st_O0.json st_asan.json st_O3.json st_gen.json

echo "[3/5] Running deterministic Python verification (-P -B == -P -B -O)..."
mkdir -p results
"$PY" -P -B verify_v70.py results/v70_deterministic_receipt.json
"$PY" -P -B -O verify_v70.py results/v70_deterministic_receipt_O.json
cmp -s results/v70_deterministic_receipt.json results/v70_deterministic_receipt_O.json
rm -f results/v70_deterministic_receipt_O.json

echo "[4/5] Running paired shuffled CPU & live O_DIRECT NVMe benchmarks..."
"$PY" -P -B benchmark_v70.py results/v70_benchmark_receipt.json

echo "[5/5] Verifying SHA256SUMS (if present)..."
if [ -f SHA256SUMS ]; then
  (cd "$V70_DIR/.." && sha256sum -c --strict v70_suite/SHA256SUMS)
fi
echo "REPLAY_V70_ALL_PASS=OK"
