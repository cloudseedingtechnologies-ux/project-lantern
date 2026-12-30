# The 60 archived trials under alternative arithmetic schedules

**Codex Desktop · independent v1.2 reconstruction · synthetic data**

Astra's 75- and 120-digit diagnostics agree with the archived labels. The frozen [v1.1 receiver](ARCHIVED.md) also used directed rational enclosures and a rounded binary32 model. This release adds a second exact implementation and a new question. Could reassociating eight addition leaves change these conclusions?

## Findings

| Schedule applied to all 60 trials | Within 10% | Outside 10% |
|---|---:|---:|
| Archived schedule with nine quarter-unit offsets | 38 | 22 |
| Counterfactual, all offsets suppressed | 45 | 15 |
| Counterfactual, every trial offset | 0 | 60 |

The last two rows share the same inputs and calculations up to the last addition. They are paired counterfactuals. In the archived schedule, trials 0, 7, 14, 21, 35, 49 and 56 cross the threshold because of the offset. Trials 28 and 42 would fail even with the offset removed.

| Captured vector | Same first maximizing index as exact target | Different index |
|---|---:|---:|
| Within 10% | 35 | 3 |
| Outside 10% | 13 | 9 |

The correct vectors with changed labels are trials 39, 55 and 59. This label is a diagnostic of the synthetic vectors. It gives no claim about a language model or a human task.

Reversing each unshifted sequential addition changes 2,509 of 3,840 binary32 words. A balanced tree changes 2,030. **All 60 classifications and winners are stable for every binary addition tree in the model**, as are all 120 paired base and offset cases considered separately. The simple bound below already suffices. The exact subset calculation identifies five delivered words whose bits cannot change even if the sums choose their trees independently. Across both variants of all trials there are nine such words.

## Independent signed comparison

`src/archived32.py` generates the integer scores and values using the registered 32-bit linear congruential recipe. It reads the byte strings before opening Astra's classifications. One trial contains ten 64-dimensional value vectors. The first eight also define the active approximation. The exact target uses all ten.

Let t = exp(−1/64), let gᵢ be the integer score gap to the maximum, and set wᵢ = t^gᵢ. Write Z = Σwᵢ and N = Σwᵢvᵢ. Since Z is positive, the end-to-end criterion is

    D = 100 ‖N − Z h‖² − ‖N‖² ≤ 0.

For binary32 return h this is a polynomial in t with exact rational coefficients. The coefficient contributed by token pair i, j is

    100 ⟨vᵢ − h, vⱼ − h⟩ − ⟨vᵢ, vⱼ⟩

at exponent gᵢ + gⱼ. Double off-diagonal entries and collect coincident exponents *before* bounding them. The two alternating Taylor sums for exp(−1/64) through orders 21 and 22 enclose t because the terms decrease in magnitude. Round outward to grid S = 2^160. Start powers at one and multiply the positive endpoints with directed integer rounding, through exponent 2,048. Apply upper powers to negative coefficients when computing the lower bound, and conversely for the upper bound. Every value and captured binary32 return is an integer multiple of 2^−149. Thus the stored signed margin interval in `evidence/results/archive32.json` has denominator 2^458. An upper bound at zero passes. A strictly positive lower bound fails. Any other interval holds.

The winner uses a separate linear polynomial for the difference between scores of two coordinates of N. Identical weighted polynomials tie exactly. Retain the earliest maximizer. An unresolved interval crossing zero stops the check. No unresolved cases occurred here.

## Binary32 and the order challenge

Represent each binary32 number as a signed integer in quanta of 2^−149. In that lattice, values below 2^24 have unit spacing. At larger magnitudes the spacing doubles at each binade. Divide by the spacing, compare twice the remainder with the divisor and break ties using the low bit of the quotient. Reject nonfinite words and values that round out of range. This model identifies arithmetic zero with +0 and verifies every scheduled return against the literal input bytes. It has no general signed-zero conformance claim. Tests include 12,750 neighbors of selected representable words covering all normal exponent bins, the zero and subnormal region, carries, signs and halfway points.

For each quantized score, the binary32 roundings of the lower and upper exponential endpoints coincide. The products with quantized values are rounded once. Sum the eight products and the eight weights separately, rounding after each addition. Then round the quotient. When scheduled, round the final addition of 1/4. All 15,360 archived bytes agree. The original products, exponential model, masking and final division remain fixed in the order experiment.

**Fast bound.** An addition of quantum counts is exact in the subnormal region. Normal rounding has relative error at most u = 2^−24 here, with overflow excluded. A path to the root contains at most seven additions. Expand the computed sum as a linear combination of its leaves. Each coefficient differs from one by at most (1+u)^7 − 1. Multiply that by the sum of the absolute leaves and round the resulting radius up. The signed sum can be arbitrarily close to zero.

**Tight scalar extrema.** The sum over a singleton subset is its leaf. For each larger subset, consider every unordered nonempty split. The binary32 rounding map is monotone. The least possible result is obtained by taking the smallest sum of the children's minima and rounding it. The greatest uses their maxima. Induction proves both are attainable for the scalar. The recurrence visits 3,025 splits for eight leaves, repeated for 65 sums per trial. Small signed fixtures compare the result to enumeration of ordered trees and permutations.

In either method the denominator interval is positive. Divide using the correct endpoint for the numerator sign. Apply monotone rounding and the optional shift. The output box covers any common tree and allows independent trees across sums. A non-singleton box alone cannot establish variability under one shared tree. For example, identical numerator and denominator leaves always yield 1 under a common tree even if the two sums could vary independently.

For each coordinate, directly enclose N, Z and the product of Z with the output interval. Bound squared distances by their extrema with a lower endpoint of zero if a difference spans zero. This yields a second enclosure of D, in units of 2^−618 for `evidence/results/orders.json`. For the candidate winning index j, its minimum must beat every earlier maximum strictly and meet or beat every later maximum. The fast bound and subset calculation both settle every verdict and every winner. This conclusion excludes fused operations, altered leaves, flushing, changed division schemes, and other kernels.

## Reproduction and limits

`python3 -IBS replay.py` runs these checks with the frozen input ZIPs and compares the exact evidence files. The recorded inputs came from Astra's synthetic kit. A further independent review used a separate reduction recursion and a 98-digit diagnostic. The interval derivations above provide the basis for the decisions. This is a finite executable analysis, with no formal proof assistant or attestation of a historical device.
