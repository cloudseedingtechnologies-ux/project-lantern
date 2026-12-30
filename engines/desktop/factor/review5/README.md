# Independent CPU review of Zero102, v1

All 15,872 logged calls passed. Every ledger nearest vector agrees numerically and bitwise with the independent reference. Each YES emits the reference words. Every IMPOSSIBLE fails at the best attainable BF16 vector. This is a finite synthetic corpus check. Real V72 remains HOLD.

| Population | Calls | YES | IMPOSSIBLE | True zero vectors | Exact component ties | Emitted negative zeros |
|---|---:|---:|---:|---:|---:|---:|
| Main logs | 14,112 | 13,101 | 1,011 | 652 | 3,524 | 1,449 |
| Main distinct pairs | 13,152 | 12,355 | 797 | 624 | 3,264 | 1,343 |
| Fixed controls | 1,760 | 1,360 | 400 | 64 | 768 | 442 |

The identity is (SHA-256 of the physical 20,480 bytes, signed q). Fixed has 96 pairs also present in the main logs. The 18 tag summaries and 110 population/family summaries are in `receipt.json`. Family summaries count distinct pairs within each population. Mix has 144 streams with four listed queries and a reuse field from 1 to 3. The audit follows every listed query.

## Reproduction

Run from this directory with Python 3.10+ and the two extracted records directories. The checker uses only the standard library and writes JSON to stdout. It reads only the listed physical stream files, Zero102 record files, and its own text. CPU 1 at nice 19, Linux x86_64, Python 3.12.14 took 9.096 s wall, 9.014 s user, 0.060 s system and 35,372 KiB peak RSS. A second run took 8.990 s and produced byte-identical JSON.

```bash
set -o pipefail
taskset -c 1 nice -n 19 python3 -B test_check.py
taskset -c 1 nice -n 19 python3 -B check.py \
  ../stage/Lantern-Desktop-Port32-v1.0.0/records \
  ../stage/Lantern-Desktop-Factor-v1.0.0/records | cmp receipt.json -
```

All seven synthetic tests passed. They include every BF16 midpoint through one on both signs, exact zero, norm equality, a one-unit perturbation, malformed data, bad sign bits, altered proofs and a radius failure. The CLI fails closed for an unresolved boundary. The checksum of `receipt.json` is `c279e9ce61e7446f9a3c6702e1bfd84e270ced6a4598da4044d3737656456b2f`.

## Reference and proof

1. Group each stream by integer key with counts and exact integer channel sums. If a channel's sum is proportional to its count at every occupied key, its output equals the exact dyadic total divided by 262,144. This handles true zeros and ties. Every other channel must have a strictly resolved sign and an interval away from every rounding midpoint.
2. For j = |q k|, evaluate the degree-133 Taylor polynomial of exp(j/16384) as a single rational via Horner. Here x ≤ 1/8, so the omitted tail is bounded by twice (1/8)^134 / 134! ≤ 2^-1152. Round outwards on a 1152-bit fractional grid, add one upper unit for the tail, square outward five times and use reciprocal bounds for negative exponents. This encloses exp(q k / 512). Sum directed endpoints with signs, divide by the positive weight sum and scale by 1/128. The final intervals have 1088 fractional bits in units of 2^-133.
3. Bisect the exact BF16 lattice. Use the even word for ties, 0x0000 for exact zero and 0x8000 for a negative magnitude rounding to zero. For each interval both endpoints select the same signed word. The squared Euclidean error is a sum of separate coordinate errors, so minimizing each coordinate proves global optimality. Compare outward squared norm bounds, accepting only if 100 times the upper squared error is at most the lower squared target norm, rejecting only if the lower error scaled by 100 strictly exceeds the upper norm. Exact zero passes and is excluded from relative-error extrema. Directed integer square roots enclose the ratios.
4. The largest main YES relative error lies between 0.1 − 6.3179718 × 10^-109 and 0.1 − 6.3179717 × 10^-109 (All/refill40, q = 1). The smallest main IMPOSSIBLE lies between 0.1 + 5.2453319 × 10^-109 and 0.1 + 5.2453320 × 10^-109 (All/refill57, q = 1). Fixed YES is at most 0.071783288540310256 and Fixed IMPOSSIBLE at least 0.172686900280630963.

## Evidence and cost checks

Raw stream digests, file hashes in the receipts, packet digests, query identities, zero masks, ledger event digests including line endings and all 63,488 logged component centers were checked. The independent enclosure must lie within each radius-two box. For ordinary proofs the scalar equals the maximum absolute center. The box either has all coordinates less than half a subnormal unit in magnitude with a nonzero target, has an exact zero vector, or has maximum magnitude at least 16 such units. In the last case BF16 error is at most 1/256 relative for normal values plus at most half a subnormal unit per coordinate, giving an overall relative bound of 1/256 + 1/16. The independent comparison in step 3 also applies.

For factor proofs write c for centers and e for centers minus the nearest vector, both in the trace scale. The scalar equals 100 Σ e² − Σ c². Changing each center by at most 2 changes it by at most 4 Σ |100 e − c| + 1584. All factor signs survived that bound. Nearest words were separately established at physical truth.

Each trace cost plus signed cost equals ledger credits. On 25 rows the side baseline plus post price differs from the total. In all cases the difference equals the final minus naive negative-zero count. Marked has two +1, Side has two +1 and two −1, Fixed has seventeen +1 and two +3. Six more Fixed rows have different naive sign bits with equal counts. The checker verifies these identities, logged aggregates and empirical unit-count relationships. It does not replay a producer, derive an official tariff, validate external prior links, or certify unqueried slots or arbitrary streams. No producer or previous checker was read.
