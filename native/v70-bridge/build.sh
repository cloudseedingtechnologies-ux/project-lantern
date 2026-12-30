#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
test "$#" -eq 1
dest=$1
mkdir -p "$dest"
flags=(-Wall -Wextra -Werror -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared -Isource)
g++ "${flags[@]}" -O3 source/exp9.cpp source/fast66.cpp -o "$dest/palette3.so"
for tier in O3 O0; do
   g++ "${flags[@]}" "-$tier" bridge.cpp source/rans.cpp source/palette3.cpp -lz -o "$dest/trial_$tier.so"
   g++ "${flags[@]}" "-$tier" source/lantern_v68.cpp source/rans.cpp source/palette3.cpp -lz -o "$dest/reader_$tier.so"
done
