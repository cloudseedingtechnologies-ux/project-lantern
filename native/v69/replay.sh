#!/usr/bin/env bash
# Run from this directory on a Haswell-compatible x86-64 Linux CPU.
set -euo pipefail
export LC_ALL=C
sha256sum --check --strict SHA256SUMS
for flag in avx2 bmi2 fma; do
  if ! grep -qw "$flag" /proc/cpuinfo; then echo "CPU lacks required $flag" >&2; exit 1; fi
done
d="$(mktemp -d "$PWD"/build-XXXXXXXX)"
echo "Build and new timings in $d"
python3 -I -B adapt.py "$d"
opts=(-std=c++17 -march=haswell -Wall -Wextra -Werror -ffp-contract=off -I. -I"$d")
for mode in O3 O0 sanitized; do
  flags=("-$mode")
  if [[ $mode == sanitized ]]; then flags=(-O1 -fsanitize=address,undefined -no-pie); fi
  export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
  g++ "${opts[@]}" "${flags[@]}" stress.cpp -o "$d/stress"
  g++ "${opts[@]}" "${flags[@]}" archive.cpp base/rans.cpp base/palette3.cpp -lgmpxx -lgmp -lz -o "$d/archive"
  "$d/stress" >"$d/$mode.txt"
  "$d/archive" > /dev/null 2>>"$d/$mode.txt"
  cat "$d/$mode.txt"
  cmp observed/checks.txt "$d/$mode.txt"
  if [[ $mode == O3 ]];then
    for i in 1 2 3; do
      "$d/archive" bench >"$d/timing$i.csv" 2>"$d/bench$i.log"
      python3 -I -B summarize.py "$d/timing$i.csv" |tee "$d/summary$i.txt"
    done
  fi
done
echo "All three deterministic receipts match."
