#!/bin/bash
set -euo pipefail
d=${1:?provide output directory}
python3 -B instrument.py "$d"
g++ -std=c++23 -O3 -march=haswell -ffp-contract=off -Wall -Wextra -Werror -I. -Ivendor -I"$d" -fPIC -shared bridge.cpp -o "$d"/bridge.so
