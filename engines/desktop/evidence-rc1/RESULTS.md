# Project Lantern · A1 numerical referee

**Evidence Auditor v1.3.0-rc1 · one private CPU capture · 27 December 2026**

**Real V72 stays on HOLD.** Carbon’s original 407 research simulator delivered 1,116 results outside the A1 tolerance. Another **36 accurate returns had a false pre-output error bound**. The independent reader agreed with all 3,708 decisions about delivery and proxy containment. A separate Cobalt/Neon Feature E comparison is pending.

[Browse every request offline](Lantern-results.html) · [Exact rows](results/rows.csv) · [Accurate returns with false bounds](results/accurate-false-bound.csv) · [Proof and scope](METHOD.md)

## Decisions by requested return format

Each line has 618 requests. The first line uses the original default call. Accurate and wrong partition deliveries. Refusals have no returned answer. False bounds overlap both classes of delivery.

| Format | Selective fallback | Delivered | Within 10% | Outside 10% | Refused | False proxy bound | Accurate with false bound | Fixture evidence passes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| FP64 | On, default | 546 | 318 | 228 | 72 | 240 | 12 | 102 |
| FP64 | Off | 354 | 210 | 144 | 264 | 144 | 0 | 6 |
| FP32 | On | 546 | 318 | 228 | 72 | 240 | 12 | 102 |
| FP32 | Off | 354 | 210 | 144 | 264 | 144 | 0 | 6 |
| BF16 | On | 546 | 318 | 228 | 72 | 240 | 12 | 102 |
| BF16 | Off | 354 | 210 | 144 | 264 | 144 | 0 | 6 |
| **All** | **3,708 requests** | **2,700** | **1,584** | **1,116** | **1,008** | **1,152** | **36** | **324** |

The fixtures deliberately repeat some tensors. There are 570 distinct stored inputs and 3,420 distinct input/setting pairs. Counting each pair once gives 1,368 accurate, 1,116 wrong and 936 refused. The same 36 accurate deliveries retain their false bounds. Counts are conditional on this stress grid. They do not estimate population rates.

## A correct-enough answer with an incorrect certificate

**Fixture 28 · original order · default FP64.** Two maxima, one near-boundary row, common shift S = 2²⁶, d = 2⁻⁵⁷, v = +1. All 132 stored value rows equal e₀. The exact target is e₀ regardless of softmax weights. The other 63 delivered coordinates are zero.

| Quantity | Exact value |
|---|---|
| Returned coordinate and nominal proxy | 4878899596318037 / 4503599627370496 |
| Absolute and relative error | 375299968947541 / 4503599627370496 |
| Claimed pre-output radius E | 562949953421321 / 5070602400912917605986812821504 |
| FP32 return on the same fixture | 9087659 / 8388608 |
| BF16 return on the same fixture | 139 / 128 |

The FP64 error is about 8.3333%. It passes 10%, yet exceeds the claimed radius by more than 750 trillion times. All three output formats meet the delivery tolerance while sharing the false proxy bound. This repeats for d = 2⁻⁶⁴, across all six layouts and coordinate maps. Those two d values × six forms × three formats account for the 36. All corresponding fallback-off requests refused.

The reconstructed Q112 ceiling requires the integer 2¹²⁸. It wraps to zero in the unsigned 128-bit representation. The exponential endpoints reverse, then the two maximum weight intervals and the near-row interval reverse. Both endpoint-evaluation orders agree on this case. The independent verdict above uses only the returned bits, the reported radius and an exact constant-value target.

## Shift and sign tests

Default FP64, original order, S = 2²⁶, d = 2⁻⁵⁷ or 2⁻⁶⁴. The target is exactly 1 when v = +1. It is strictly below 1 by less than 2⁻⁶⁵⁵²⁶ when v = −1. Values below are displays. [Exact denominators and all 64 base patterns](results/maxima.csv) are included.

| m | b | v = +1 return | v = −1 return | Reversed weight intervals per request |
|---:|---:|---:|---:|---:|
| 2 | 2 | 1.25 | 0.25 | 4 |
| 2 | 1 | 1.0833333333333333 | 0.5833333333333334 | 3 |
| 1 | 3 | 2.125 | −0.875 | 4 |
| 1 | 131 | 66.00378787878788 | −64.99621212121212 | 132 |

With S = 0 all 192 default maxima requests take the fast path and meet the accuracy target. Adding the same S² to every logit leaves exact attention unchanged. With S = 2²⁶ all 192 default requests use Tier 1B. Of these, 84 are wrong, 12 are accurate with a false bound, and 96 meet the fixture checks. The d = 0 and 2⁻⁵⁶ controls avoid the ceiling carry.

Across 3,090 comparisons with the original layout, both row permutations and the signed coordinate map preserved every routing outcome and accuracy decision. In all 2,250 pairs with deliveries, inverse transformation recovers the same numerical return and proxy on all 64 coordinates. The final page level changed in 1,152 pairs. Reported budgets sometimes changed too. The raw observations preserve signed zero bits.

## Tail transition

Here A = 2²⁰ in the original order unless otherwise specified. The true first coordinate is A exp(−g) / (131 + exp(−g)). It is nonzero whenever A is nonzero. Zero then has relative error 1.

| Gap g | Exact source branch for midpoint | Approximate true value | Default FP64 | All nonzero requests at this gap |
|---|---|---:|---|---|
| 708 + 190/256 | k = −1022 | 1.26039739 × 10⁻³⁰⁴ | Refusal | 432 refused |
| 708 + 191/256 | k = −1023 | 1.25548356 × 10⁻³⁰⁴ | Zero, E = 0 | 432 wrong |
| 712 | Direct cutoff | 4.84905938 × 10⁻³⁰⁶ | Zero, E = 0 | 432 wrong |

The transition in the helper is between adjacent tested dyadics. The comparison also covers negative amplitudes and moved rows. All 108 all-zero controls returned zero correctly. The 72 controls at the two larger gaps still had an invalid token enclosure. A correct output alone cannot establish a correct weight proof.

At the lower transition there are 120 refused requests with a representable answer inside tolerance and 312 without one. In the full experiment, 468 wrong deliveries occurred despite an attainable answer and 648 were in formats where the tolerance was unattainable. The latter required refusal. Across all 1,008 refusals, 696 had some feasible format value. Feasibility does not show the router could prove a particular value safe.

### Separate finding in refused requests

After the main capture, a source-based reconstruction reproduced all 432 lower-transition arithmetic budgets. For 36 requests with physical amplitude −2⁻⁸⁰, the reconstructed negative-zero product has nonzero error but the reported arithmetic component is zero. The combined diagnostic ceiling still covers the inferred fast proxy. **No vector was delivered in these 36 requests.** This set is disjoint from the 36 accurate deliveries with false bounds. [Derivation](METHOD.md#refusal-diagnostics) · [Every diagnostic](results/refusal-diagnostics.csv)

## What disabling fallback traded away

| Outcome over 1,854 paired requests | Count |
|---|---:|
| Remained accurate | 630 |
| Accurate answer became refusal | 324 |
| Wrong answer became refusal | 252 |
| Remained wrong | 432 |
| Both refused | 216 |

This is **576 new refusals**. Of the 324 lost accurate answers, 288 passed the full fixture evidence checks and 36 had a false pre-output bound. No paired request became newly accurate. The 432 remaining wrong answers all come from nonzero tails. This toggle comparison concerns Carbon 407 only.

## Claim-by-claim accounting

- All 2,700 deliveries had a valid return format, and all passed the mathematical Box-03 inequality if their supplied radii were taken as true. Direct checking of those radii against the target disproved 1,152 of them. The same rows fail the 411 weight-error contribution check under both endpoint orders.
- Of the 1,548 deliveries whose proxy bound held, 1,224 still had a false per-token weight enclosure. The remaining 324 passed the independent fixture evidence tests. No standalone native proof object is exported by this API.
- Weight enclosures failed on 2,376 deliveries. Of those, 288 had reversed intervals and an unrepresentable upward-rounded Q112 gap. The other 2,088 had ordered intervals that could contain some normalized distribution, while excluding at least one true weight.
- The center mass was exactly one in 1,152 deliveries, provably nonunit across the modeled endpoint orders in 1,404 and conservatively left undecided in 144. A center sum of one is neither required for approximate centers with valid radii nor sufficient to prove containment.
- The two readers agreed on every accuracy and proxy verdict. All 42 comparable v1.2.0 settings matched. The 48 repeated inputs produced identical observations after excluding the fixture number. No successful result here qualifies real V72, production workloads or throughput.

