#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
sha256sum -c SOURCE_SHA256SUMS
if [[ $# != 0 ]]; then echo 'Run bash run.sh without arguments' >&2; exit 2; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/lantern70.XXXXXXXX")
echo "Isolated results directory $work"
bash build.sh "$work"
for tier in O3 O0; do
    opts=(--inputs source/inputs.npz --palette "$work/palette3.so" --v68 "$work/reader_$tier.so")
    python3 -IB replay_prefix.py "${opts[@]}" > "$work/prefix_$tier.json"
    cmp "$work/prefix_$tier.json" observed/v68_prefix_trace.json
    python3 -IB reuse.py "${opts[@]}" --trial "$work/trial_$tier.so" > "$work/reuse_$tier.json"
    cmp "$work/reuse_$tier.json" observed/reuse.json
    echo "PASS $tier"
done
python3 -IB summarize.py "$work/prefix_O3.json" "$work/reuse_O3.json"
