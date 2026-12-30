#!/bin/bash
set -eu
sha256sum -c SHA256SUMS
mkdir run
cp *.hpp *.cpp *.py *.json run/
cd run
ln -s 382.hpp "$(sed -n '19s/#include "\(.*\)"/\1/p' 383.cpp)"
python3 patch.py
cmp fixed.hpp ../fixed.hpp
for variant in '' _fixed;do
 g++ -std=c++17 -O0 "383${variant}.cpp" -o test
 ./test --selftest --json-out actual.json
 cmp actual.json self.json
 python3 live.py test
 g++ -std=c++23 -march=haswell -O3 "probe${variant}.cpp" -o witness
 ./witness > actual.txt
 if test -z "$variant";then head -5 ../result |cmp - actual.txt;else cmp actual.txt ../fixed.log;fi
done
g++ -std=c++23 -O3 -march=haswell differential.cpp -o differential
./differential > test.log
cmp test.log ../diff.log
echo PASS
