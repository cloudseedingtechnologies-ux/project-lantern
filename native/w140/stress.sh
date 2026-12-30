#!/bin/bash
set -euo pipefail
d=${1:?provide a new build directory}
mkdir -p "$d"
for tier in debug release sanitizers; do
    case "$tier" in
        debug) flags=(-O0);;
        release) flags=(-O3);;
        sanitizers) flags=(-O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie);;
    esac
    g++ -std=c++23 -ffp-contract=off -Wall -Wextra -Werror "${flags[@]}" stress.cpp -o "$d/test-$tier"
    ASAN_OPTIONS="${ASAN_OPTIONS:-detect_leaks=0}" "$d/test-$tier"
done
