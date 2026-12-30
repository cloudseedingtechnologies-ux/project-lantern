#!/bin/bash
# Run from a freshly extracted, trusted copy of the kit.
set -euo pipefail
cd "$(dirname "$0")"
sha256sum --check --strict SHA256SUMS
work=$(mktemp -d "$PWD/replay.XXXXXXXX")
echo "Fresh replay directory $work"
g++ -std=c++23 -O3 -march=x86-64 -ffp-contract=off -Wall -Wextra -Werror carbon/403*.cpp -o "$work/carbon-test"
python3 -IBS check_carbon.py "$work/carbon-test" > "$work/carbon.csv"
cmp observed/carbon.csv "$work/carbon.csv"
python3 -IBS check_cobalt.py cobalt > "$work/cobalt.csv"
cmp observed/cobalt.csv "$work/cobalt.csv"
echo 'Reproduced the frozen cancellation discrepancy and the order controls. This is a regression reproduction, not a correctness pass.'
