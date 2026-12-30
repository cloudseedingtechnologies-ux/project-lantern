# Project Lantern • Independent replay

**27 December 2026   /   CPU reference   /   Real V72 on HOLD**

The v1.2.0 receiver reproduced its expected results. The original W142 router violated the stored-input A1 guarantee on both reported 132-token calls. Both failures survived the isolated divider change. The following numbers are counts on intentionally selected examples. They do not give a prevalence estimate.

## What was actually rerun

| Check | Result |
|---|---|
| Desktop archive | 32,491,080 bytes, SHA-256 matched the prior conversation and sidecar. All 3,364 hashes matched in 3,365 members. All six checkpoint manifests matched through 000006. |
| Source archive | Carbon 412 ZIP, 139,169 bytes, all 10 hashes matched in 11 members. Only the three verified original headers were needed in builds. |
| Receiver | CPython 3.12.16 and 3.13.5 with -IBS. Each rebuilt 14 identical reports, six example trees and a byte-identical dashboard. |
| Expectations | 607/607 named controls, 4,896/4,896 reference configurations, 880/880 chronology records, 248 original v1.1 controls and both upstream Astra checks. The 21 CLI outcomes matched on 3.13.5. Counts overlap. |
| Native repeat | g++ 14.2.0 on Linux x86-64 with C++23, -ffp-contract=off and -fno-fast-math. All 16 raw transcripts matched, crossing four drivers, two optimization levels and two source variants. |
| Separate arithmetic census | Recompiled 3,145,728 cases in C++ and matched 30,720 aggregate fields in 3,072 batches. The second checked build produced an identical CSV. A separate Python sample matched 48 full records covering 49,152 cases. The complete multi-hour Python run was not repeated. |

The q1 control also reproduced. With an impossible reference interval and missing proof the proof verdict was HOLD. Supplying a valid proof changed it to PASS. The reference and certificate stayed FAIL, and both cases denied acceptance. In the known-wrong example, a valid proof documented failure of the numerical claim. See results/replay/comparison_receipt.json. No actual machine delivery or production trace is inferred.

## Why the two calls fail

One 64-dimensional head, four sink tokens followed by a single 128-token cold page, no trailer, unit scale and default FP64. The independent test uses 1/10 against the **delivered** vector. All remaining coordinates are zero. The caller supplied the nearest binary64 value of 0.1. Neither decision depends on that rounding.

| Case | Original answer | Exact target | Claimed pre-output ceiling | Relative error |
|---|---:|---:|---:|---:|
| constant_shift, Tier 1B | 1.25 | 1 | 1.1102230246251743 × 10⁻¹⁶ | 25% |
| positive_tail, fast | 0 | approximately 4.849059381472257 × 10⁻³⁰⁶ | 0 | 100% |

**Constant rows.** Every value is the first basis vector. A weighted mean with normalized weights must return that vector. The common score shift of 2⁵² changes the numerical route while leaving the exact mean unchanged. With zero shift the original delivered 1. With selective fallback off the shifted call refused.

The decisive gap is 65,536 − 2⁻¹²⁰. Multiplication by 2¹¹² gives 2¹²⁸ − 1/256. The required integer ceiling is 2¹²⁸. In 407 around lines 1090–1152 the 128-bit increment wraps to zero. The exponential endpoints in Q112 units reverse to [2¹¹², 1]. Clipped differences can conceal the reversal in the radius. With two maxima and two affected rows, the midpoints contribute approximately 2 × 3/8 + 2 × 1/4 = 1.25. This denominator is small enough to separate the problem from large-sum and divider effects. The temporary gap-only experiment treats an unrepresentable upper gap as a large gap and brackets its exponential in [0, 2⁻¹¹²]. No deployed source was edited.

**Positive tail.** Only row 0 contributes, with logit −712 and value 2²⁰ times the first basis vector. The exact coordinate is 2²⁰ exp(−712)/(131 + exp(−712)). Strict positivity already rules out a zero answer below 100% relative tolerance. The output is about 218 times the smallest normal binary64 value. Squaring it in binary64 can erase the distinction. The separate page checker bounds a positive exponential series using a geometric remainder, inverts it and applies seven outward-rounded squarings. The stored rational bounds exceed the smallest normal binary64 value.

The exponential in 397 lines 175–183 can return zero. At 407 line 876 the intended allowance is multiplied by 10⁻³⁰⁸, rounding 2⁻¹⁰²² × 10⁻³⁰⁸ to zero. The center and radius both vanished. That combination let the exact-zero check accept. Turning off fallback still fails. Restoring the absolute pad alone led to refusal at gap 712. The router did not recover a nonzero result. On a separate 187-call grid it retained 18 accurate vectors, turned 81 wrong ones into refusals and kept 88 refusals. The all-zero value control delivered a correct zero with an invalid weight interval in the original. See tail/README.md for the measured transition and limits.

## New tests with constant and signed values

The grid varied the number of maxima m, the number b of rows just below the gap threshold, the perturbation, the shift and the sign of the remaining values. These 736 default FP64 configurations include deliberate repeats of identical numerical inputs. A separate Python reader reconstructed every stored key and value from the query and eight packets. Both optimization settings returned identical bytes. The Q112 arithmetic reconstruction matched all 368 fallback results in each variant. It models division before the exactness flag is read. Only delivered bits were observed. The intermediate values are a reconstruction.

| m | b | Value on nonmaxima | Original shifted answer | Target |
|---:|---:|---:|---:|---:|
| 2 | 2 | +1 | 1.25 | 1 |
| 2 | 1 | +1 | 1.0833333333333333 | 1 |
| 1 | 131 | +1 | 66.00378787878788 | 1 |
| 1 | 131 | −1 | −64.99621212121212 | strictly between 1 − 2⁻¹⁰⁰⁰ and 1 |

All four use a shift of 2⁵² and perturbation 2⁻¹²⁰. Without the shift they return 1. The signed target is positive because the total unnormalized mass of nonmaxima is less than 131 × 2⁻⁶⁵⁵³⁵ while at least one maximum contributes 1. Every exact result lies in the convex hull of the values. The last result has the opposite sign. The second result is accurate enough at 10% but still has a false error bound.

In this construction, m maxima and b inverted intervals give an approximate constant-value result of ((m+b)/m + m/(m+b))/2 before tiny Q112 corrections. This explains the rapid growth with b. The independent integer model in experiment/check_mix.py handles the rounding. The original made 160 wrong deliveries with 62 sign reversals and 168 pre-bound misses. Eight misses accompanied numerically acceptable answers. The gap-only variant delivered 736 accurate answers with no pre-bound misses. Eight accurate outputs changed to 1 and none became inaccurate. These observations are specific to this grid.

## One change at a time

| Desktop one-page grid, 108 calls | Accurate | Wrong | Refused |
|---|---:|---:|---:|
| Original or divider only | 30 | 48 | 30 |
| Gap only | 36 | 42 | 30 |
| Tail only | 30 | 6 | 72 |
| Gap and tail | 36 | 0 | 72 |
| Both plus divider and checked sums | 36 | 0 | 72 |

Of the 18 original FP64 default calls alone, nine were wrong, six accurate and three refused. The 108 calls include all three return formats with both fallback settings. Six wrong Tier 1B returns became correct. Forty-two wrong fast returns became refusals. The new independent checker repeats the delivered-vector and proxy decisions directly from the transcripts.

| Desktop paired-value grid, 72 calls | Accurate | Wrong | Refused |
|---|---:|---:|---:|
| Original | 24 | 21 | 27 |
| Divider only | 27 | 18 | 27 |
| Gap and tail | 39 | 6 | 27 |
| Both plus divider | 42 | 3 | 27 |
| All three plus checked sums | 42 | 0 | 30 |

In the third-change build the 65,537-token sum_pair was still certified as 65,537, 65,537 and 65,536 across the three formats, against an exact 1. Already 65,536 unit Q112 terms need 2¹²⁸. The fourth experiment refuses the fallback before either sum would exceed its range. It supplies no wider accumulator. That changed the last three errors to refusals.

**Across these 180 calls**, all 54 earlier accurate deliveries retained identical output bytes, 24 wrong returns became accurate and 45 became refusals. The prior 57 refusals stayed refused. There were 78 accurate deliveries and 102 refusals. The 736- and 187-call studies are separate. Never add those counts to this table. The new cross experiments used -O3. The separate tail grid used -O0. The row-mix experiments used both.

## Handoff

The two original archives remain unchanged. The results concern archived CPU reference code and selected synthetic comparisons only. No new Cobalt build was evaluated. No live model, GPU, speed or sustainability claim follows. Before restoring trusted certification, check the actual proposed candidate against these rows and held-out variations. Preserve delivered accuracy, containment and refusal as separate outcomes.

- Desktop owns independent checks of reordered rows, signed dimensions, precision boundaries and proof status. Use the included prompt.
- Cobalt / Neon owns Feature E and any source changes. The included short note is an addition to its current work.
- CLI keeps the separate Compatible Credit v1.4 study. Leave #426 and Lumina separate.

Read REPLAY.md for exact offline checks. The original private packages are referenced in the prompt and excluded from this archive.
