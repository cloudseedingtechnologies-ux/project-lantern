# Lantern V69 • Exact CPU pilot for Cobalt / Neon

**Test two arithmetic changes on a copy of V68.** This kit is a working experiment against the archived V66 reader. Cobalt's V68 source and 17-file manifest were referenced by machine-local links in the update. Its independent replay is pending. No V68 or #426 files are included. See NEON_NEXT.txt for the order of operations.

## Results on the archived reader

The combined code preserved every tested result in ordinary, optimized and sanitized builds. Median speed factors below are the middle of three runs. Each run uses the ratio of the control median to the pilot median. Higher is faster.

| Warm test | One head | Three heads |
|---|---:|---:|
| Scores only | 1.564× | 2.455× |
| Exponential intervals only | 2.032× | 2.041× |
| Whole rANS reader, scores changed | 0.984× | 1.081× |
| Whole Palette reader, scores changed | 1.002× | 1.103× |
| Whole rANS reader, both changed | 1.075× | 1.168× |
| Whole Palette reader, both changed | 1.143× | 1.162× |

**Do not change defaults on these measurements.** One-head rANS became slightly slower with the score change alone. Combined one-head Palette p95 was worse in all three runs. The shared cloud CPU had large timing tails. No V68, node-b, SSD or fresh model measurements are implied.

- 65,536 possible BF16 words tested, 7,424 accepted including signed zero. Another 124,416 exact edge and seeded comparisons cover 1–3 heads and up to 576 rows. The independent stress reference decodes via binary32 bits and accumulates as signed 128-bit integers.
- 349,384 exponential comparisons cover boundaries, adjacent digit patterns and seeded full and aligned gaps. Both endpoints match the original. Another 39,192 archived intervals match, including two fallback cases.
- 18 archive groups × 2 encodings give 36 frames with 39,192 score comparisons. Encoding repeats are the same underlying inputs. At thresholds 5%, 10% and 15%, all 108 cases and 216 head outputs returned the same Q45 integers and seven counters as untouched V66. Totals were 831 rANS and 885 Palette blocks. This is an equivalence test against a reference implementation, with no new claim of model quality.
- Test host reported AMD EPYC 9V74, Linux x86-64, GCC 14.2.0. Three consecutive optimized passes used taskset CPU 2. Each frame had a warmup and 21 paired measurements, alternating order. Scores use contiguous hot and cold rows. The integrated reader uses separate spans. The timed reader uses the 10% threshold, hot memory and already loaded bytes. Each head count has nine distinct groups. The score and exponential timings pool both encodings. Timing calls include output observation to inhibit dead-code elimination.
- Check observed/checks.txt, observed/summary1.txt through summary3.txt and the matching raw CSVs. Codec 1 is rANS, 2 is Palette. The CSV columns lut_us and vec_us mean reference and candidate, including when measuring exponential intervals. p95 uses nearest rank. Repeated samples are correlated. Treat small differences as provisional.

## Reproduce

Use a fresh writable extraction on little-endian, Haswell-compatible x86-64 Linux with GCC, Python 3, GMP C++ and zlib development files. Review sources and verify the outer digest independently. There is no network or installation step. From the folder containing this README run

```bash
bash replay.sh
```

The script checks the manifest, builds in a new directory, compares all three receipts and leaves the raw measurements there. Sanitized mode runs address and undefined behavior checks with leak detection disabled. The standalone score check needs neither GMP nor zlib.

```bash
sha256sum --check --strict SHA256SUMS &&
d="$(mktemp -d "$PWD/score-test-XXXXXXXX")" &&
g++ -O3 -std=c++17 -march=haswell -ffp-contract=off stress.cpp -o "$d/stress" &&
"$d/stress"
```

The pinned V66 archive embedded in V67 has SHA-256 b9d43638666cd7d045ca54c787598764c4aea0e6424663d1a649f5d839c5f98f. The base folder carries the trusted reference sources and generated replay fixture, plus native.csv for context. The fixture SHA-256 is b27f785d1ffb66c924bae5d06d1720a01d8380ce2a4d93c39141934d4c9f1483. The fixture reader is for these verified inputs only. adapt.py builds temporary variants and refuses a changed native.cpp. Both tuned readers use the same 65,536-entry value lookup. The timed scalar score control uses a guarded integer key lookup and four independent accumulators. The original reader also runs as the correctness control.

## Why the AVX2 score is exact

Use score69.hpp with strict IEEE operations and no fast math or reassociation. The caller supplies disjoint, correctly sized arrays of validated lengths. On false discard all results. Keys have exactly the original Q30 grid and magnitude under 32. The header checks BF16 words before floating conversion. Inputs with exponent 97 through 103 must have the trailing zeros needed for Q30. The common exponent range 104 through 131 needs no extra grid test. Either signed zero is valid.

Write K for an integer Q30 key and Q for a signed Q40 query integer with magnitude below 2^45. K has at most eight significant bits. The product of the exact BF16 value and Q scaled by 2^-8 is KQ × 2^-38. It needs at most 8 + 45 = 53 significant bits and its absolute value is below 2^42. Binary64 represents it exactly.

Round that product to its nearest integer A. The subtraction leaving B is exact by the factor-of-two subtraction property when A is nonzero, and immediate when A is zero. B lies on the 2^-38 grid and has magnitude at most one half. Over 64 terms any partial integer sum has magnitude at most 2^48. Any partial sum of residuals multiplied by 2^38 has magnitude at most 2^43. Hence both SIMD and horizontal sums are exact. Reconstruct the signed Q70 integer as sum(A) × 2^38 + sum(B) × 2^38, with integer multiplication for the high part. The implementation never shifts a negative signed integer.

## Why the exponential shortcut preserves the reference

exp69.inc replaces the specific V66 13-digit base-64 Q70 gap loop using the same Q48 table. It retains the saturation rule for gaps at least 64 in real units. For other gaps, use the shortcut only when the lowest 18 bits vanish and the live table passes all startup checks. Otherwise take the original loop. Check V68 conventions before reusing it.

Let U = 2^48. Digits 0–2 are zero, hence multiply by the unit. Digit 3 becomes the initial pair. For digits 4–7, let running endpoint H = U + a and table endpoint X = U + b. The exact product divided by U is H + X − U + ab/U. Table69 bounds the accumulated absolute deviation by the previous bound plus the largest table deviation at this digit plus one. It checks that the product of the previous bound with the next deviation is strictly below U. It also verifies lower endpoints at most U, upper endpoints from digit 4 at most U, and enough headroom to prevent underflow.

The lower product has 0 ≤ ab/U < 1. Its floor is H + X − U. The upper product has −1 < ab/U < 1, so add one exactly when both endpoints are below U. This covers a running upper endpoint slightly above U from digit 3. Digits 8–12 take the original wide multiply and directed rounding in order, followed by the same upper clamp. No regrouping of rounded products is assumed. A changed radix, order, table format or gap scale requires a new proof.

## Reading Cobalt's V68 update

These are deductions from the pasted numbers. The local V68 package has yet to be received here.

1. At fixed 24 bytes, original planning gives 819 → 818 blocks when switching to hybrid. Changing the planner on hybrid then gives 818 → 800. Reversing the order gives 819 → 804 → 800. The interaction is three blocks beyond the two isolated savings. The staged planner deserves its own control. The offline 799 figure uses 216 bytes and the full-information 730 has a different information budget. Neither establishes the best possible online 24-byte result.
2. At the reported page-major prices, staged saves 19 blocks for 27 extra calls. Against pf4, pf5 adds 39 blocks for six fewer calls. At 4096 bytes per block the latter trades 26,624 bytes per call. In a simple serial model, pf5 wins if fixed per-call time exceeds 26,624 divided by bytes per second, or 6.656 µs at 4 GB/s. Queueing and overlap require measurement.
3. Dense led the reported local NVMe medians and p95 at both head counts. Full23 used 23 versus 32 blocks per example. The 1-head striped result was 243.3 µs versus 100.1 µs dense, so reaching a warm compute goal alone cannot establish an end-to-end win. The four new families were synthetic. Treat them as regression inputs and reserve new real prompts for independent evaluation.
