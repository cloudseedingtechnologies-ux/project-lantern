#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [[ -f SHA256SUMS ]]; then sha256sum --quiet --strict -c SHA256SUMS; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/lantern-v23.XXXXXXXX")
printf 'Private replay scratch %s\n' "$work"
v="$work/v22"
unzip -nq Lantern_v2_2_Portable.zip -d "$v"
(cd "$v" && sha256sum --quiet --strict -c SHA256SUMS)
if [[ -f controls.py ]]; then python3 -IBS controls.py "$v" | cmp - controls.json; fi
if [[ ${1:-} == --static ]];then
    echo '418ae2f04265328a58e050aa89850d7cbf57b5a1833645b0e8c010ecedea593a  Lantern_v2_3_Static_QR.gz' | sha256sum --strict -c -
    python3 -IBS certify.py "$v" Lantern_v2_3_Static_QR.gz "$work/first"
    diff -rq results/first "$work/first"
fi
python3 -IBS contrast.py "$v" contrast.gz "$work/split" > "$work/contrast.log" &
sp=$!
python3 -IBS verify_adaptive.py "$v" adapt.gz "$work/adapt" mixed old > "$work/adaptive.log" &
ap=$!
python3 -IBS independent/check_frozen.py "$v" "$work/independent"
for f in summary.json verdicts.jsonl;do cmp "independent/$f" "$work/independent/$f";done
truth="$work/independent/verdicts.jsonl"
python3 -IBS score.py "$truth" results/first/decisions.jsonl "$work/static" static
wait "$sp"
ck=independent
au="$ck/audit_return"
pr="$ck/split_return"
ct="$work/split/contrast.jsonl"
python3 -IBS "$pr/pair_terminal.py" "$ck" "$au" "$v" contrast.gz "$ct" >"$work/pair_terminal.json" &
pt=$!
wait "$ap"
a="$work/adapt/adaptive.jsonl"
python3 -IBS "$au/terminal.py" "$ck" "$v" adapt.gz "$a" > "$work/terminal.json" &
at=$!
python3 -IBS route.py "$v" "$a" "$work/route.jsonl"
cmp "$work/route.jsonl" results/route.jsonl
python3 -IBS score.py "$truth" "$a" "$work/assay"
python3 -IBS compare.py "$work/route.jsonl" "$ct" "$truth" "$work/combined"
python3 -IBS "$ck/route_return/check_route.py" "$ck" "$au" "$pr" "$work/route.jsonl" "$ct" | cmp - "$ck/route_return/route_check.json"
wait "$pt"; wait "$at"
cmp "$work/pair_terminal.json" "$pr/pair_terminal.json"
cmp "$work/terminal.json" "$au/terminal.json"
for name in adapt split assay combined static;do diff -rq "results/$name" "$work/$name";done
cmp "$work/combined/Lantern_v2_3_385.csv" Lantern_v2_3_385.csv
echo 'PASS. 1,728 calls, 5,184 terminal checks, 1,343 retained, 335 recovered, 50 held.'
python3 -IBS cost.py "$work" "$truth" | cmp - results/cost.csv
python3 -IBS reject.py "$v" >"$work/reject.csv"
cmp "$work/reject.csv" results/reject.csv
python3 -IBS negative_score.py "$work/reject.csv" "$truth" | cmp - results/dual.json
python3 -IBS join_dual.py "$work/combined/Lantern_v2_3_385.csv" "$work/reject.csv" | cmp - Lantern_v2_3_TwoWay.csv
python3 -IBS independent/negative_return/projection.py . "$v" "$work/reject.csv" | cmp - independent/negative_return/projection.json
echo 'PASS. The dual inequalities independently prove 50 strict misses.'
python3 -IBS transfer.py "$v" "$work/sensitivity"
diff -rq "$work/sensitivity" results/sensitivity
echo 'PASS. The separate ordering experiment also matched.'
sha256sum --quiet --strict -c transfer_pin.txt
python3 -IBS extension.py "$v" "$work/expanded"
diff -rq "$work/expanded" results/expanded
echo 'PASS. Post hoc wider cap checked independently of the original protocol.'
