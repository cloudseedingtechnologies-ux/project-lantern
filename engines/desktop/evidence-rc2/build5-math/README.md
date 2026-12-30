# Build 5 • independent CPU arithmetic checks

The saved synthetic unit records pass their arithmetic checks. Three proposed regression tests expose differences at very small magnitudes in the reviewed source. **No native failure, full candidate pass or observer custody is established.** Real V72 stays on HOLD.

## Replay

Set B5 to the original Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip, SHA-256 8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b. From this directory use fresh private output.

~~~sh
umask 077
tmp="$(mktemp -d)"
python3 -IBS check.py "$B5" "$tmp/audit"
diff -r expected "$tmp/audit"
~~~

CPython 3.12.14 and 3.13.5 on the Cloud CPU produced four byte-identical files. Only Python standard libraries are required. The reader verifies the archive and the seven specific input digests, then interprets records as data. No producer code is run, compiled or imported.

## What the records establish

| Record | Result | Limit |
|---|---|---|
| PROD | 2,324 rounded products and error inequalities passed. 2,204 exact splits include 35 zero operands. 120 outside-band products carried budgets. | The source comment says 10,000. The loop and transcript give 18² + 2,000. |
| EXP | 144 rigorous interval checks passed through gap 95,000,000. 36 upper bounds are smaller than the least positive binary64. One lower endpoint is zero. | The 44 named inputs and 100 seeded inputs agree with the loop. The larger count in a comment is unsupported. |
| Astra short and wide | 24 reconstructed output payload digests and all 40 recorded vector digests match. Of 45 heads, 44 returned vectors and one refused. | Reconstructed from summaries. Inputs, nominal vectors, original packet traces and proof objects were unavailable for this check. |
| Disk omission | Skipping pages 0–5 satisfies the exact synthetic omission bound. Every other six-page mask removes more than 26% of the full norm in the ideal model. | One logged count omits the mask and both 64-word vectors. Require those before native credit. |

The input schedule matches the driver’s MT19937-64 seed 2026122705. Exact dyadic products were compared with both the rounded product and the full error claim. Twenty nonzero exact products rounded to zero. Each was covered.

For the scaled exponential, compare the sign of log(m) + e log(2) + gap separately for the two reported endpoints. Extract a power of two to reduce the logarithm to t in [1,2]. For z = (t−1)/(t+1), sum 76 positive terms 2z^(2j+1)/(2j+1). Round each outward in units of 2^−240, and bound the remaining sum by its first term divided by 1−z². No huge exponent is materialized. In exp-proof.csv the lower endpoint's log upper bound must be ≤0, and the upper endpoint's log lower bound ≥0. An exact zero lower endpoint needs no logarithm. The same calculation verifies the pinned binary64 split of log(2) and the conservative reciprocal with normal-product rounding slack. Both deliberately wrong intervals around gap zero were rejected.

The independent output reconstruction fills all other coordinates with positive zero and uses the declared little-endian CLI layout, status counters, page fields and five reported binary64 charges. This hypothesis reproduces each digest. Flipping a bit of the final coordinate breaks the match in all 24 cases. All 44 returned records satisfy the necessary inequality 11 times the exact sum of the five decoded charges ≤ the delivered norm. All 44 also agree within 1/10 of the supplied approximate first-coordinate reference. These tests cannot establish the true reference, provenance, weight enclosure or rounding history. The short summaries lack requested-format metadata. The wide summaries include 4 FP32 and 4 BF16 returns, all on the stated grids.

## Three source controls for Cobalt

All line numbers refer to the pinned feature_e_build5_engine.hpp. These are static arithmetic deductions under binary64 nearest-even evaluation with gradual underflow. No new engine observation is implied.

1. **Subnormal lower norm, lines 344–381.** Let u = 2^−1074. For three coordinates equal to u, the exact norm squared is 3u². The lower estimate just before restoration has binary64 word 3ffbb67ae8584ca9. The nearest-rounded restoration gives 2u, whose square exceeds 3u². Of 64 supports with equal u entries, 28 lower estimates are too high. Directed downward restoration gives valid lower endpoints in all 64 tests. The default 1/10 gate cannot accept a positive budget on any of these supports. Its smallest positive left side at line 1112 is 12u after the upward step, while every modeled lower estimate is ≤8u. The intermediate bound deserves correction independently of the gate.
2. **BF16 sign of zero, lines 394 and 412.** A proposed helper fixture has 256 equal logits, all first values one and 64, 128 or 129 negative BF16 minimum subnormals in the second column, all else zero. The mean of that column is −count × 2^−141. For 64 and 128 entries, sign-preserving BF16 nearest-even gives word 8000. Both branches explicitly return positive zero 0000. For 129 entries the reference and modeled branch both give 8001. Preserve the zero sign for bitwise agreement. The numerical error norm is insensitive to the sign.
3. **Charged tiny product, lines 1636–1646.** With w_m = 3/2, w_exp = −1076 and v = 3/2, the exact product is (9/16)u. Direct nearest-even rounds to u. The source branch sets zero and charges u. The charge covers the difference. The accompanying claim of necessary rounding to zero needs a narrower statement. This is a helper-domain example, with no claim that a specific archived softmax supplied those inputs.

Two independent BF16 controls show why the charge must follow the delivered vector. Choose h = 259/256 and pre-radius h/11. The scalar target h−h/11 and BF16 rounded value 65/64 give relative error 27/259. An entirely dyadic example uses h = 275/256 and pre-radius 199/2048. The nominal check passes strictly. The target is 2001/2048 and the delivered value 69/64 gives error 3/29. Each requires at least 1/256 of output charge. Including it rejects both controls. The reviewed default gate explicitly compares to the delivered norm and recomputes a difference charge. These synthetic failures apply to a nominal-only rule.

## Disk fixture arithmetic

Set t = exp(−2), C = 256t², N = 128 times the sum of t^j over j = 14…19 and R = 4t^6. Subtracting the maximum logit gives denominator Z = 4+C+N+R and numerator A = (4+C+N/2, 2, (N−C)/4). Omitting pages 0–5 while keeping the denominator costs sqrt(5)N/(4Z) in absolute norm, and sqrt(5)N/(4‖A‖) in relative error. The exact intervals, scaled by 10^26, are in math-review.json. The ideal relative interval is [6.36278241751469, 6.36278241751470] × 10^−12. The reported 6.363031 × 10^−12 compares two rounded implementations, a separate quantity. Any other six-page selection omits at least C/2 on coordinate zero before division. The verifier encloses exp(2) through term 80 with a geometric tail and uses rational square comparisons. No general page-bound theorem or performance claim follows from this fixture.

The initial draft failed to parse because an embedded newline was written incorrectly. The corrected reader passed the two fresh replays. The private scratch directory preserves the draft.
