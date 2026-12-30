#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
o=$(mktemp -d)
echo "Fresh evidence $o"
test ! -e SHA256SUMS || sha256sum --strict --quiet -c SHA256SUMS
sha256sum --strict --quiet -c PRECOMMIT
py(){ python3 -IBS "$@"; }
samefiles(){ for f in "$1"/*;do cmp "$f" "$2/$(basename "$f")";done; }
case "${1:-all}" in
all|cells)
py checks/verify_scans.py blocks "$o/a"
cmp "$o/a" checks/verified.json
py checks/verify_live.py live "$o/b"
cmp "$o/b" checks/live_verified.json
py checks/verify_shared.py shared "$o/c"
cmp "$o/c" checks/shared_verified.json
py checks/common_gate.py "$o/b" "$o/c" > "$o/d"
cmp "$o/d" checks/common.json
echo "CELL PROOFS PASS";;
words|rebuild|math) ;;
*) echo 'choose all, cells, words, math, rebuild';exit 1;;
esac
case "${1:-all}" in
all|words)
py bank.py "$o/frozen"
samefiles "$o/frozen" frozen
py warm.py "$o/early"
samefiles "$o/early" early
py verify_early.py "$o/early" "$o/check.json"
cmp "$o/check.json" early_checked.json
py reader.py "$o/result"
samefiles "$o/result" result
py dense/dense25.py "$o/frozen/requests.jsonl" "$o/dense"
samefiles "$o/dense" dense
py dense/retain25.py "$o/frozen/requests.jsonl" "$o/retain"
samefiles "$o/retain" dense
py dense/compressed25.py "$o/frozen/requests.jsonl" "$o/result/delivered.jsonl" "$o/delivery"
samefiles "$o/delivery" dense
echo "WORD PROOFS PASS";;
esac
case "${1:-all}" in
all|math)
py sign.py "$o/sign.json"
cmp "$o/sign.json" sign.json
py state/barrier.py > "$o/barrier"
cmp "$o/barrier" state/receipt.json
(cd cancellation && python3 -IBS run.py "$o/rescue" && python3 -IBS shifted_blocks.py "$o/shifted_blocks.json")
samefiles "$o/rescue" cancellation/evidence
cmp "$o/shifted_blocks.json" cancellation/evidence/shifted_blocks.json
(cd prior && python3 -IBS -c 'import sys,json;sys.path.insert(0,".");from envelope import joint;print(joint(json.load(open("broad/joint55_slabs.json"))))')
echo "MATH PROOFS PASS";;
esac
case "${1:-all}" in
all|rebuild)
for seed in 2412036 2512211 2512212;do
 for l in -2 -1 0 1 2;do
  name=$seed.$l.json
  py scan.py "$seed" "$l" 24 "$o/x$name"
  cmp "$o/x$name" "blocks/$name"
  py online.py "$seed" "$l" "$o/y$name"
  cmp "$o/y$name" "live/$name"
  py strata.py "$seed" "$l" "$o/z$name"
  cmp "$o/z$name" "shared/$name"
 done
done
echo "BLOCK REBUILD PASS";;
esac
