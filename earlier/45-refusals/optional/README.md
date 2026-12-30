# Optional experiment with one shared exponent

**These 30 results require a different output contract. They add zero recoveries to the original count.** The experiment uses the independent target intervals already in the bundle. It demonstrates what the revised representation can encode. It neither implements a model runtime nor measures throughput.

Each 64-coordinate result begins with a little-endian signed 16-bit integer e. The following 64 little-endian words have the requested mantissa format. The mathematical consumer reads each finite value m and forms m × 2^e exactly. The mode and row order come from the reference. The receipt provides offsets and identities. A scale-aware consumer must retain the scale or widen enough to preserve it. Casting the decoded result back to the unscaled requested dtype loses it. Even ordinary FP64 cannot store the gap-768 target to the requested accuracy.

| Observations | Result |
|---|---:|
| Exact 10% test on scaled vectors | 30/30 |
| Calls by mantissa format | 14 BF16, 14 FP32, 2 FP64 |
| Largest relative error upper bound | 0.2057191% |
| Ordinary mantissa bytes | 6,400 |
| Extra scale bytes | 60 |
| Packed bytes | 6,460 |

The worst bound occurs on BF16 at gap 708.75. The extra payload is 0.9375% for this mix, excluding metadata, alignment and any service overhead. These are seven distinct positive one-axis targets, repeated over output modes and fallback flags. A shared exponent may lose small coordinates when values span a wider range.

## Verify from this folder

Run with CPython 3.12 or 3.13. The first command rereads and verifies the supplied stream and receipt. The second writes a fresh repeat. If this folder is nested deeper, give the path to the independent reference via `--reference`.

```bash
python3 -IBS scaled.py
python3 -IBS scaled.py --out repeat
cmp vectors.bin repeat/vectors.bin
cmp receipt.json repeat/receipt.json
```

The encoder uses exact rational arithmetic to round each normalized endpoint to nearest with ties to even. Both endpoints must select the same scale and words. The decoder reads the actual binary bytes. For target t along axis zero and decoded vector z, the test checks both ends of the independent interval with exact rationals.

    100 × ((z[0] − t)² + sum(z[i]² for i = 1…63)) ≤ t²

The left side minus the right side is convex in t, so passing both endpoints covers the whole interval. Error bounds in the receipt are rounded up to whole parts per billion. Each of the 30 frames also failed four deliberately incorrect controls as expected. Dropping the exponent violated the frame length. Ignoring the exponent, increasing it by one, and copying the first word into a second coordinate each failed the numerical test.

## Separate native reconstruction from the stored inputs

The additional from_inputs.py reads the frozen queries, keys and values for the selected calls, derives their exact score gaps and sends only gap, count, amplitude exponent and format to from_inputs.cpp. No oracle results are supplied to the native encoder. Both C++ builds reproduced vectors.bin byte-for-byte. The main verification command uses scaled.py to validate those bytes independently. To rerun the native comparison from the payload directory, supply the same two private source archives as for the main build.

```bash
python3 -IBS optional/from_inputs.py "$CARBON" "$AUDITOR" > "$FRESH/scaled-native.json"
cmp optional/native.json "$FRESH/scaled-native.json"
```
