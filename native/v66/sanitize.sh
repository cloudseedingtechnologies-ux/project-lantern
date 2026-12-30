#!/bin/bash
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
for mode in debug opt san; do
 case $mode in
 debug) flags=(-O0);;
 opt) flags=(-O3);;
 san) flags=(-O1 -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined);;
 esac
 g++ -std=c++17 -Wall -Wextra -Werror -march=haswell -ffp-contract=off "${flags[@]}" stress.cpp rans.cpp palette3.cpp -lgmpxx -lgmp -lz -o "$mode"
 ./"$mode" > "$mode.txt"
 cmp debug.txt "$mode.txt"
done
tail -1 debug.txt
sha256sum debug.txt
