#!/bin/bash
# Usage from a fresh reconstruction directory: nice -n 16 bash build.sh PATH_TO_SHARDS
set -euC
umask 077
export TMPDIR="$PWD"
ulimit -t 90
printf 'nice = %s\n' "$(nice)"
flags=(-std=c++23 -Wall -Wextra -Wconversion -Werror -pedantic)
time g++ "${flags[@]}" -O3 census.cpp -o census
time ./census >counts.csv
time python3 -IBS compare.py counts.csv "$1" >comparison.json
time g++ "${flags[@]}" -O2 -fsanitize=undefined -fno-sanitize-recover=all census.cpp -o sanitized
time ./sanitized >sanitized.csv
cmp counts.csv sanitized.csv
printf '%s\n' 'UBSan output identical'
