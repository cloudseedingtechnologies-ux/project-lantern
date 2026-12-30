# Scalar v2.6 • Shifted distribution panel

This second design uses a separate seed after freezing the protocol, generator and candidates. It deliberately removes both the all-zero family and the subnormal-only controls, spreads contact magnitudes over the whole query range and changes the physical denominator profile. Do not pool scores with the first panel or use this design for a population-frequency claim.

A 256-bit hex seed drives a private Python Random instance. CPython 3.12 generates 64 streams for each of five families. Every 2,048-row stream receives four distinct signed queries. Within a family each signed query tick occurs exactly eight times, four at each tree degree and four each on two-axis and four-axis streams. Queries on a stream share the same physical data. Use the stream as the resampling unit. Keep all 1,280 requests, with every attempt and failure charged. No family, index, stream palette, target query or reference decision may be provided to the reader as side information. The first query is a designed contact in bridge and threeway, so also distinguish it from the other three in any interpretation.

Let X denote exp(q/512). Reflect the key signs for negative designated queries. The rows express the integer coefficients below in each of two or four independent coordinates, with randomized signs, translation and axis permutation.

| Family | Cancellation mechanism |
|---|---|
| product | Multiply four to eight distinct factors of the form 1 − X^s using varied steps from 2 to 24. This cancels low moments while spreading signed mass over many keys. |
| bridge | A near-root polynomial u − v X^δ is repeated with alternating signs at displacements s, t and s+t. Here 1 ≤ δ ≤ 20, 24 ≤ s ≤ 39 and 134 ≤ t ≤ 189. This couples local cancellation to remote copies. |
| threeway | Two positive terms with equal integer weight and a negative third term across asymmetric long gaps. The weight ratio approximates (1 + X^−u)/X^v at the designated query. |
| walk | Four to twelve signed transfers between disjoint random pairs of nonlocal keys. Total signed mass vanishes. |
| paired | Three to ten disjoint random triples x < y < z with scaled signed weights (z−y, x−z, y−x). Each triple cancels constant and linear moments exactly. |

A rational Taylor sum of degree 52 and a denominator limit set the two contact patterns. This defines integer inputs only. Every verdict requires an independent physical reference. Padding consists of zero values on either two edge keys or 4–13 random keys. Every padding row contributes to the denominator. A random permutation precedes occasional sorting by key block. No family is designed as an exact-zero or tiny-only control.

## Size and public checks

At most 257 occupied keys and total absolute coefficient mass M require at most 257 + M/128 rows after splitting signed columns in parallel. The product, walk and paired bounds are 24,576, 144,000 and 61,440 ticks respectively. For bridge the shaping argument is ≤ 5/8, so the ratio is below 2 and M ≤ 4 × 4 × 3,000 × 3 = 144,000. For threeway, bound the negative-argument Taylor sum by one. For 0 ≤ x ≤ 3 the sum exceeds exp(−x) by at most x^53 / 53!, smaller than x/4 for x > 0, while 1 − exp(−x) ≥ x/(1+x) ≥ x/4. Thus the numerator is at most two and denominator at least one. Consequently M ≤ 4 × 11,000 × 4 = 176,000.

Two public development seeds, 64 zeros and 64 lowercase f characters, each passed 320 unique physical wire round trips and complete parent tree construction with four requests per family, signed tick and degree combination. No reader scoring was used to construct this panel.
