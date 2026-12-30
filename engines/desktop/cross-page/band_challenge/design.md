# Band v1 — paired, two-plane BF16 controls

`generator.py` SHA-256 is `bacfa45ce8fcf148275bedf21d2f2f0887e255b7b1a7b942e52adbe5ed8ff92d`.

The generator yields four streams in two consecutive pairs. Each contains exactly 2,048 physical rows. Use the full 544-query grid of nonzero integer points with 1-norm at most 16. The prespecified subset for each stream has 62 queries. On that subset, the goal is a minimum BF16 relative Euclidean error strictly within 10^−13 of 0.1, with opposite answers across each pair at the same query.

The design follows an earlier boundary study and was informed by the suggestion to repeat a layer on separated planes. No candidate, scored evaluation, private seed or emulator was used. The construction changes mass distributions across planes while retaining a common projected payload. This makes a whole band sensitive to the count distribution. It also means the queries are strongly dependent. There are two designed pairs and 124 designated paired comparisons, not 124 independent samples.

## Construction

Write z = exp(1/512) and use local positions x+1/2 before applying a final global half-tick translation to return to integer keys. The payload on both planes has centered polynomial

    P(z) = z^(−13/2) (z−1)^13.

P is odd under z ↦ 1/z. Each plane contains 1,024 rows. A signed permutation of the four lanes is shared across both planes and both members of a pair. The following directions are given before permutation. The intended nearest signed vector k is measured in units of 2^−133 at positive unit local query. At negative unit local query its sign reverses.

| Family | Prespecified query | v | k | Mass construction |
|---|---|---|---|---|
| cross | (±1,j), −15 ≤ j ≤ 15 | (7,−4,4,4) | (3,−2,2,2) | Center each plane then perturb with opposite odd exchanges |
| parallel | (j,±1), −15 ≤ j ≤ 15 | (5,−8,2,2) | (2,−4,1,1) | Bracket the target on two independently anchored symmetric planes |

At a designated query let w₀,w₁ be the positive exponential factors from each plane's translation. If their centered masses are D₀,D₁, the effective mass is

    D = (w₀ D₀ + w₁ D₁)/(w₀+w₁).

The target in least-subnormal units is ±αv with α = 2^126 P(z)/D. Set D* by using the **larger** root of

    0.99 ||v||² α² − 2(k·v) α + ||k||² = 0.

Both roots correspond to equality only when the chosen k is a nearest lattice vector. The physical-row certificate below independently checks every nearest cell on the public subset.

To tune the even mass, reserve positive counts for the primary signed payload. Each centered product of factors (z^h−1) with odd sum of pitches uses the same half-step grid. Even numbers of factors give symmetric exchanges with positive value at z. Reserve the negative coefficients of each planned exchange, place the remaining pairs at two adjacent radii, then greedily use quadratic and quartic exchanges in descending size. All nominal mass calculations use 115 significant decimal digits solely for choosing integer counts.

**Cross.** Two sextic steps center the even mass to the nearest final increment. The lower plane gets a centered order-five exchange with pitches (1,2,4,8,32). The upper plane gets the opposite orientation with pitches (1,2,4,8,16). Both signs reverse in the other member. The odd exchanges reverse on changing the local query sign. Their approximately 2:1 ratio competes with the exponential weighting of the planes, whose heights lie in [−119,−115] and [115,119]. Thus changing the transverse query coordinate can change the outcome on a single physical stream. The centered profiles are different on the two planes. The local support lies in [−114,113] before a horizontal shift of at most three ticks.

**Parallel.** One plane reserves a pair at radius 16.5 and the other at 41.5. Each layer rounds outward after a signed shift of one tenth of the last quartic increment. The entire construction is transposed. Both layer masses are on the same side of D*, so all positive weighted means remain on that side. The two planes have different counts even after removing their translations. Local support lies in [−97,96] before a shift of at most ten ticks, with transverse coordinates between −124 and 124.

Both procedures reserve at least ceiling(maximum absolute lane sum / 128) rows at every payload site before mass adjustments. In cross, the two orientations of each odd exchange use a common reserve equal to its absolute coefficients. Signed splits into bounded rows are drawn lane by lane. With t ticks left and m later rows, the allowed integer interval is [−128,128] intersected with [t−128m,t+128m]. Every draw retains enough capacity for the residual. The supplied seed controls plane translations, lane permutations and signs, pair order, bounded splitting and the final shuffle. It does not filter by outcome.

## Public verification

The Linux worker ran CPython 3.12.14 pinned to CPU 3. The standard-library verifier uses the literal seed `public band structural v1`. From this directory run

```sh
umask 077
sha256sum -c SHA256SUMS
taskset -c 3 python3 -IBS structural.py | cmp - evidence.txt
```

The verifier checks the digest and replay, legal rows, two layers of equal length, and unequal translated mass profiles. It aggregates physical rows exactly at each key. No nominal roots, exchange stencils or generator-side arithmetic are used for the certificate. Subtract the minimum dot product at each query. The resulting exponent is in [0,8]. Evaluate terms zero through 220 of the positive Taylor series at scale 2^352, flooring separately. Term zero is exact and the omitted tail is at most 2 × 8^221 / 221!, below one scaled unit. Adding 221 units gives an upper bound. Accumulate signed numerator and positive denominator intervals, then divide outward in units of 2^−200 of the least BF16 subnormal.

Each resulting coordinate interval lies strictly inside a unique nearest cell in the subnormal lattice, including the cell of zero where applicable. Independent nearest-coordinate choices minimize the Euclidean distance. Squared interval norms and integer square roots enclose the minimum relative error minus 0.1. The public evidence gives minimum and maximum absolute offset bounds in multiples of 10^−32.

| Stream | Designated feasible | Designated infeasible |
|---|---:|---:|
| b00_cross | 31 | 31 |
| b01_cross | 31 | 31 |
| b02_parallel | 62 | 0 |
| b03_parallel | 0 | 62 |

All 248 designated public requests are strictly within 3.47 × 10^−14 of the threshold. The two answers differ at every designated paired comparison. These are public-seed certificates of BF16 feasibility. No reader implementation was invoked. The rest of the full query grid and the separately committed private seed are outside the public check.
