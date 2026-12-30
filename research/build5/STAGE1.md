# Build 5 numerical controls

From this folder, substitute the folder containing the two original pinned ZIPs for INPUTS. Use a fresh output directory.

```bash
python3 -IBS control.py --inputs INPUTS --out new-check
cmp results/certificates/summary.json new-check/summary.json
cmp results/certificates/controls.csv new-check/controls.csv
```

The script uses only the standard library and reads builders.zip and rc1.zip as data. All new numerical proofs use the original BF16 bytes. Archived result fields are compared only after the offline decisions. No Cobalt execution, native proof or measured timing is implied. Both CPython 3.12 and 3.13 produced identical outputs.

## First test the denominator of the performance claim

The 408 reported fallback-OFF declines occur in **each** format. The stated fixture ranges match the original inputs across all 192 shifted cases, 216 nonzero tails and 18 zero controls. Only 96 of the 192 shifted cases have an upper Q112 carry into bit 129. A count alone cannot identify them.

| Per switch | Shifted easy to separate | Nonzero tails attainable | Nonzero tails impossible | Other attainable |
|---|---:|---:|---:|---:|
| FP64 | 192 | 168 | 48 | 210 |
| FP32 | 192 | 0 | 216 | 210 |
| BF16 | 192 | 0 | 216 | 210 |
| Total | 576 | 168 | 480 | 630 |

On the reported Build 4 route split, **744** calls per switch could pass an improved first stage. The projected OFF gain keys match all 744 archived OFF attainable misses, with both set differences empty. This compares the reported index ranges and original stored inputs. It does not bind native Build 4 output bytes or proof IDs. The full offline format ceiling remains 2,748 of 3,708 settings. Duplicates in the grid leave 2,460 distinct successful stored-input, format and switch combinations.

If every ON fast miss invokes refinement, the starting denominator is 1,224. Moving all 744 successful refinements to the fast stage would eliminate at most **31/51, or 60.78%**, of those attempts. At least 358 additional failed attempts must be avoided to reach 90%. An exact early exclusion below eliminates 468 more in this model, leaving **12** attempts. The combined potential is **101/102, or 99.02%**. This is conditional on the reported input mapping, early guards and all proposed witnesses fitting the fast path. Measure actual refined successes, attempts, early exclusions and end-to-end time separately. Do not count an early refusal as coverage.

## How the certificates work

1. In the 384 maximum-dominated fixtures, exact invariance of a term across every key allows subtracting it before summation. This removes the common 2^52 offset where present. The integer floor and ceiling of every remaining product prove the winning score 65,536 and bound all losers by 1. The winning values agree. If m is the winner count, returning that common unit vector costs at most 2(132−m)·2^-128/m because every losing exponential is smaller than 2^-128 and the unnormalized sum is at least m. The reader uses the sharper actual distances to the winner. This certificate requires all relevant coordinates or equally rigorous bounds on the skipped pages. A compensated sum rounded into one binary64 can still lose small residuals. The script detects such losses on 144 shifted fixtures.
2. For 131 zero-logit, zero-value positions and a single nonzero tail, let A be its absolute amplitude and g its exact gap. The target magnitude is A·exp(−g)/(131+exp(−g)). Its value is strictly positive for A>0. The first four positive series terms give exp(7/10)>2. Thus the magnitude is below B = A·2^-floor(10g/7)/131. If 11B < 10 times the format’s smallest positive unit, zero is too small and even the smallest positive output is too large. This excludes all 432 lower-format calls and 36 FP64 calls per switch before any detailed exponential. An identically zero input takes the separate exact-zero path. A general vector with cancellation needs an independent proof of nonzero truth.
3. For a tighter bound the alternating series for exp(−g/1024) is enclosed by degrees 33 and 32 using exact rational arithmetic. Ten outward squarings use 53-bit mantissas and separate exponents, retained through normalization and amplitude multiplication. Only the final value and outward radius are rounded to their required formats. This calculation is an offline mathematical reference. It is neither a proof of a specific native polynomial implementation nor a speed measurement.
4. Each output is a single-axis vector z. Its nonnegative radius E bounds the distance to every target in the enclosure. The exact check 11E ≤ ‖z‖ implies ‖truth‖ ≥ ‖z‖−E ≥ 10E. If the truth is exactly zero the only allowed certified output has z=E=0. For exclusions, the full admissible magnitude band [0.9L,1.1U] contains no integer multiple of the format’s smallest output step. Off-axis coordinates can only worsen error. This is a direct final-vector certificate with one aggregate radius. It does not grant credit for absent engine components or tagged budget units.

## Regression cases for implementation

- With magnitude 2^-38 the gaps 708 + 190/256 and 708 + 191/256 give valid FP64 witnesses at 89 and 88 minimum positive units respectively. At 712 there are approximately 3.405 units and no admissible FP64 value.
- On the new synthetic gap 744 with amplitude 2^20, rounding the normalized weight first produces zero, yet the final vector can deliver 12,429 minimum FP64 units with a one-unit radius. At gap 768 with amplitude 2^100 even the exponential is below the first positive step, while the final value is representable within tolerance. Retain the scaled exponent until after the amplitude and denominator are applied.
- Nominal h=259/256 with E_pre=h/11 and truth 10h/11 passes at equality. Nearest-even BF16 delivers z=65/64 and has relative error 27/259, above 1/10. Charge the actual output transformation, including any shrink and rounding. For vectors, z=(11,0) and truth=(10,1) pass a first-axis-only comparison and fail the full Euclidean test.

The output table has one row per fixture and format. The mathematical test is independent of the switch. Its hypothesis column flags OFF recoveries only under the reported route model. No silent refinement, F5 extension, or real-world release decision follows.
