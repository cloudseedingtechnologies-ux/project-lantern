#!/usr/bin/env bash
# Start in a clean extraction. Timings vary. --no-direct omits O_DIRECT tests.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c --quiet SHA256SUMS
top="$PWD"
work=$(mktemp -d "$PWD/replay.XXXXXXXX")
echo "Replaying into $work"
cp *.py *.cpp *.sh inputs.npz "$work/"
cp -r geometry storage "$work/"
cd "$work"
bash build.sh
python3 -B -O check.py
for pair in 'controls safety' 'independent grid' 'exercise decisions' 'native_test finaln' 'transport tr' 'stresses shifted'; do
 read -r name log <<< "$pair"
 python3 -B -O "$name.py" | tee "$log.log"
 if [[ "$name" != exercise ]];then cmp "$log.log" "$top/$log.log";fi
done
for f in decisions.csv native.csv transport.csv shift.csv;do cmp "$f" "$top/$f";done
python3 -B -O layout.py | tee layout.log
for f in demand.csv layout.csv layout.log;do cmp "$f" "$top/$f";done
bash sanitize.sh | tee san3.log
cmp san3.log "$top/san3.log"
python3 -B -O geometry/test_geometry.py inputs.npz | tee geo.txt
cmp geo.txt geometry/pilot.log
bash "$top/sampling/replay.sh" inputs.npz
cp inputs.npz reference.py wire.py inputs.py storage/
(cd storage && bash replay_storage.sh)
for csv in storage66 fast66; do cmp "storage/$csv.csv" "$top/storage/$csv.csv";done
python3 -B -O verify_results.py > receipt.json
cmp receipt.json "$top/receipt.json"
python3 -B -O compare.py "$@" |tee speed.log
echo 'Lantern V66 replay passed'
