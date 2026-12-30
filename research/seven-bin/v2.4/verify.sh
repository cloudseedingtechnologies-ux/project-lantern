#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
o=$(mktemp -d)
echo "Fresh replay in $o"
if test -f SHA256SUMS; then sha256sum --strict --quiet -c SHA256SUMS; fi
p=$o/parent
v=$o/v22
unzip -qn Lantern_v2_3_Portable.zip -d "$p"
unzip -qn "$p/Lantern_v2_2_Portable.zip" -d "$v"
for d in "$p" "$v"; do (cd "$d" && sha256sum --quiet --strict -c SHA256SUMS); done
echo "Parents pass"
case "${1:-all}" in
d64|all)
python3 -IBS study.py "$v" "$o/main"
python3 -IBS compact.py "$v" "$o/small"
for f in main/answers.jsonl main/ladder.jsonl small/cubic.jsonl; do cmp "$o/$f" "$f"; done
python3 -IBS independent/check_v24.py "$v" "$o/main/answers.jsonl" "$o/dense"
python3 -IBS independent/proofs_v24.py "$v" "$o/main/answers.jsonl" coeff.json "$o/proof"
python3 -IBS independent/cubic_v24.py "$v" "$o/small/cubic.jsonl" coeff.json "$o/cubic"
for f in "$o"/dense/* "$o"/proof/* "$o"/cubic/*; do cmp "$f" independent/"$(basename "$f")"; done
python3 -IBS merge.py "$p" "$o/main" "$o/small" independent "$o/tables"
for f in "$o"/tables/*; do cmp "$f" tables/"$(basename "$f")"; done
echo "D64 pass";;
wide|crew|prefix) ;;
*) echo "Use all, d64, wide, prefix or crew";exit 1;;
esac
case "${1:-all}" in
wide|all)
python3 -IBS wide.py "$v" "$o/wide.json"
python3 -IBS linear.py "$o/linear.json"
cmp "$o/wide.json" wide.json
cmp "$o/linear.json" linear.json
python3 -IBS broad/wide_v24.py independent "$o/wide.json" "$o/linear.json" "$o/wide"
python3 -IBS broad/affine_v24.py independent slabs3.json "$o/affine_summary.json"
for f in "$o"/wide/* "$o"/affine_summary.json; do cmp "$f" broad/"$(basename "$f")"; done
python3 -IBS broad/joint55_v24.py independent broad/joint55_slabs.json "$o/joint55_summary.json"
cmp "$o/joint55_summary.json" broad/joint55_summary.json
python3 -IBS envelope.py "$o/envelope.json"
cmp "$o/envelope.json" envelope.json
echo "Continuum and stream pass";;
esac
case "${1:-all}" in
crew|all)
python3 -IBS Cobalt/cobalt_audit.py inbox/cobalt.zip inbox/cobalt.zip.sha256 inbox/v724.zip inbox/desktop.zip > "$o/check.json"
cmp "$o/check.json" Cobalt/cobalt_facts.json
python3 -IBS Cobalt/centroid_check.py > "$o/centroid.json"
cmp "$o/centroid.json" Cobalt/centroid_facts.json
python3 -IBS Carbon/intake.py inbox/carbon.zip "$o/src"
python3 -IBS Carbon/verify.py "$o/src" Carbon/evidence > "$o/readback.json"
cmp "$o/readback.json" Carbon/evidence/readback.json
for t in carry variance; do
 python3 -IBS Carbon/"$t.py" "$o/src" > "$o/$t.json"
 cmp "$o/$t.json" Carbon/evidence/"$t.json"
done
test "$(sha256sum inbox/fix.zip|cut -c1-64)" = "$(cut -c1-64 inbox/fix.zip.sha256)"
unzip -nq inbox/fix.zip -d "$o/fix"
f=$o/fix/Lantern-V72.3-Reporting-Fix.1
(cd "$f" && sha256sum --quiet --strict -c SHA256SUMS)
python3 -IBS "$f/independent/oracle.py" "$f/pinned/Lantern-Desktop-Exact-Referee.1.zip" "$o/oracle"
python3 -IBS "$f/checks/release/controls.py" "$o/controls"
python3 -IBS "$p/crew/fix/check_fix.py" "$f" "$p/crew/referee/check_referee.py" "$o/oracle" "$o/controls" > "$o/desktop.json"
cmp "$o/desktop.json" desktop.json
echo "Offline crew checks pass";;
esac
case "${1:-all}" in
prefix|all)
python3 -IBS prefixes.py "$o/prefix.json"
cmp prefix.json "$o/prefix.json"
python3 -IBS broad/prefix_reader.py independent "$o/prefix.json" "$o/prefix_receipt.json"
cmp broad/prefix_receipt.json "$o/prefix_receipt.json"
echo "Every prefix pass";;
esac
