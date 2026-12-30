# Quartz arithmetic check

`audit.py` exports `weights = verify_rom(buf)` and `verify(rows, q, weights, tree, event)`. The second function returns True or raises ValueError on disagreement. Supply a native full-budget event and a tuple or list of 2,048 integer six-tuples. The lookup is a 4,097-element tuple indexed by t+2048. Unattainable values are None.

The ROM checker rebuilds all 69,649 bytes, including the query map, schedule, 4,097 indices, 1,913 ascending axis values and zero fill. The independent Padé bounds at 384 bits must give the same floor at 234 bits. The arithmetic checker performs 2,048 direct products and signed sums, then makes one 124-bit right shift per sum. It compares all 28 addressed bytes and all slot padding. An exact signed sum at each projected tick determines the zero mask. The plane referee checks the resulting enclosure and any delivered or excluded answer. The separate BF16 grid and corner checker verifies the proposal, inclusive gate and tariff. The exclusion test uses a single rational floor for the residual lower bound and checks the negative certificate both in the trace and at the top level.

The harness uses a private Atlas mock with the Quartz address base and two error constants, preserving the original files. Its ROM uses the Atlas Taylor evaluator, and the centers use two separate contractions. Nine synthetic cases exercised all three outcomes, both negative branches, the first and last slots, partial cancellation and an intentionally tuned threshold. Forty altered ROM, record and event inputs were rejected. Results list outcome, credits, physical slot and zero mask. This is a compatibility check against the stated format. No Quartz producer or scored data was read.

Run from the project root. The original test used isolated CPython 3.12.14 on Linux CPU 0.

```sh
umask 077
export TMPDIR="$PWD/quartz_review"
taskset -c 0 python3 -IBS quartz_review/checks.py > "$TMPDIR/replay.json"
cmp quartz_review/results.json "$TMPDIR/replay.json"
(cd quartz_review && sha256sum -c SHA256SUMS)
```
