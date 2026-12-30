# Independent integer census · synthetic arithmetic v1

The C++23 program regenerated all 3,145,728 cases from the six families, four variants, two routes and 65,536 codes in the frozen design. The separate Python checker matched ten counters in each of 3,072 shards and all 48 strata. The 30,720 individual count comparisons include zeros omitted from the saved JSON.

| Quantity | Cases |
|---|---:|
| Finite / rejected nonfinite | 3,129,344 / 16,384 |
| Exact pass / fail | 1,482,920 / 1,646,424 |
| Equality / zero target | 71,280 / 131,082 |
| Bit model pass / fail | 1,835,087 / 1,294,257 |
| Matching bits but inaccurate | 671,360 |
| Accurate with changed label | 4,715 |

## Method

The computation reads no checkpoints. It uses the first three signed Q8 rows and omits the masked fourth row. It reconstructs producer rounding on integer grids and checks unshifted producer values against the reduced formulas in ../../ORACLE.md before packing. For completion cases only the evaluated target and bit model use the changed third-row value. Word substitutions and edge perturbations alter the delivered bits. The label is the first signed maximum.

The common denominator is 7 × 2²⁴. In this scale, the target numerator is 65,536(4a + 2b + c) and the delivered numerator is seven times the decoded half in 2⁻²⁴ units. The program compares 100 times squared error with squared target norm, accepting equality. Signed 128-bit products and sums suffice because each difference has magnitude below 2⁴⁴, with only 64 terms and a factor 100. The half codec checks 63,488 finite round trips including zero normalization and both sides of all 63,486 same-sign adjacent midpoints, including the ties.

The checker keys by family, variant, route and starting code. It validates shard names, canonical bytes, experiment and record digests, and the reversed band order. Its receipt in comparison.json includes the stratum totals and the checkpoint root. These local digests provide consistency checks only. Counts can conceal compensating within-shard changes. This test does not replay per-case transcript hashes, reference verdicts, edge debits or decimal diagnostics. Both programs share the stated design. No hardware or production result follows.

## Replay

From this directory, use a fresh output directory and point the commands to the original arithmetic folder. GNU C++23 with 128-bit integers, UBSan and Python 3 are required for the full replay. The Python scripts use only the standard library.

```sh
set -eu
source_dir="$PWD"
shards="$(realpath ../arithmetic)"
out="$(mktemp -d)"
cp census.cpp compare.py build.sh negative.py "$out/"
cd "$out"
nice -n 16 bash build.sh "$shards"
nice -n 16 python3 -IBS negative.py "$shards"
cmp comparison.json "$source_dir/comparison.json"
```

The negative control swaps two label-change counts within one stratum, preserving every stratum total. The expected first mismatch is shard 0769 at code range [2048,3072).

## Run record

Codex Cloud on Linux x86-64 used GCC 14.2.0 and CPython 3.12.14, one worker at nice 16. The optimized and UBSan builds produced identical CSV bytes. UBSan reported no error. The negative control detected the planned change from 0 to 2 at shard 0769. The build and comparison logs record about 31.7 CPU seconds including compilation, both final runs and the negative test. The pilot took another 13.0 CPU seconds and produced identical counts before the explicit algorithm include and replay-script update. The environment lacked /usr/bin/time and clang++, so timings used the Bash time keyword and both builds used GCC. No arithmetic or comparison attempt failed.
