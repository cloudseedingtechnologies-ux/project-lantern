# Precision v1 — targeted BF16 boundary controls

The SHA-256 of `generator.py` is `29313029decbc1d469cc93cc7eaecf108a38061d26c69c7cfb19d8f3cf683a41`.

The intended evaluator sweeps all 544 nonzero integer queries of 1-norm at most 16 on all eight streams. The generator returns triples of unique name, family and 2,048 physical rows. Each family contains one input on either side of the ten percent relative Euclidean error threshold at a prespecified set of queries. Only these queries are claimed to be near the threshold. The two streams per family differ in their physical mass distributions and have separate seeded payload decompositions. They are dependent controls.

I used the supplied historical construction sources and review for context. No candidate code, private seeds, new evaluations or emulator were consulted. Directional differences and positive mass exchanges are inherited ideas. The specific lattice targets, right-endpoint refinement and two-dimensional perturbations here were designed independently of candidate results. All specifications are fixed. A caller-provided seed shuffles the two threshold sides within each family and varies integer translations, signed lane permutations, physical splits and shuffling, and plane perturbation amplitudes. It does not resample cases based on observed performance. This tests handling of known mathematical edge cases and makes no prevalence estimate.

## Prespecified queries

Write a physical query as (a,b). In the following table, v is the four-lane direction and k is the intended nearest signed vector in units of the least BF16 subnormal, before a common signed lane permutation. The final pitch h follows twelve unit differences.

| Family | Query condition | Per stream | h | v | k |
|---|---|---:|---:|---|---|
| ascent | a+b=1 | 16 | 2 | (2,−4,5,6) | (1,−2,2,3) |
| descent | a−b=1 | 16 | 1 | (1,4,−8,12) | (0,1,−2,3) |
| fan | (1,j), j=−3 through 3 | 7 | 1 | (1,−1,−1,1) | (2,−2,−2,2) |
| tilt | (6,1), (1,1), (−5,1) | 3 | 1 | (1,2,−2,1) | (1,2,−2,1) |

## Why the designated queries work

Write z = exp(1/512). One horizontal layer uses the signed coefficients of

    P(z) = z^(−7) (z−1)^12 (z^h−1).

The layer's positive count polynomial has value D. Along each designated query, the four real outputs in units of 2^−133 equal αv with α = 2^126 P(z)/D, up to the lane permutation. The 2^126 factor includes division by 128. To tune the optimal relative Euclidean error to one tenth, solve

    0.99 ||v||² α² − 2(k·v) α + ||k||² = 0.

The generator chooses the smaller root. The two affine cases use noncollinear target and nearest vectors. Descent includes a small, nonzero component nearest to zero. The signs of the offsets and nearest-word claims are independently checked on physical rows below.

Ascent maps x to (x,x) and descent to (x,−x). Translating a complete input multiplies its numerator and denominator by a common positive scalar. The fan and tilt controls have respectively eight and four identical mass layers. In local coordinates each designated query is (1,j) for j in a set J. Add a seeded vector times the signed coefficients of

    product over j in J of (X^(−j) Y − 1).

At (X,Y) = (z,z^j) one factor vanishes. The unchanged numerator and denominator both contain the same layer sum, so the ratio is again the one-layer result. For fan, J contains the integers from −3 through 3. For tilt, J is {−6,−1,5} and the key map (x,y) to (−y,x) rotates those queries to (−j,1). The layer-specific perturbation changes the signed field away from the designated set. Its nonzero vector has a positive first lane before permutation. Both the key support and signed payloads have genuine layer variation.

## Integer mass refinement

A fixed right edge e allows a positive exchange of order d and last spacing m with weight

    z^e (1−z^−1)^(d−1) (1−z^−m).

Each exchange has zero total row count. Reserve all its negative multiplicities in advance. Split remaining mass over adjacent keys below the edge, then greedily use orders 2 up to the specified maximum and spacings m = 128, 64, …, 1 within each order. Halving m reduces the increment by a factor strictly below two because 1−z^−m is concave in m. On increasing the order, the ratio of the preceding unit-spacing increment to the new first increment is 1/(1−z^−128), less than five. The same bound applies to the initial adjacent-key residual. Thus four copies at spacing 128 followed by single copies suffice. The last exchange has an additional copy for upward rounding. The low and high target masses are displaced by 1/50 of the last increment in their respective directions before rounding outward. All Decimal calculations use 120 digits solely to select integer counts.

| Family | Layers × rows | Maximum d | e | Primary rows per layer | Central reserve | Refinement reserve | Adjacent-key rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| ascent | 1 × 2048 | 7 | 64 | 170 | 0 | 1450 | 428 |
| descent | 1 × 2048 | 6 | 74 | 776 | 0 | 714 | 558 |
| fan | 8 × 256 | 4 | 98 | 74 | 13 | 162 | 7 |
| tilt | 4 × 512 | 5 | 94 | 138 | 15 | 346 | 13 |

The primary count at each key is the ceiling of the largest absolute lane sum divided by 128. In the two plane families one additional row per central x and layer covers the perturbation, whose largest single lane contribution is at most 5 × 7 = 35 ticks. The local primary and exchange coordinates lie between −70 and 98. Layer indices are between 0 and 7. Reflection, rotation as specified and translation by at most 20 ticks on either axis stay inside the box. At a site with t signed ticks left and m later rows in the lane, drawing in [−128,128] intersected with [t−128m,t+128m] preserves the ability to finish exactly. All rows are shuffled after packing.

## Public certificate

The Linux worker ran CPython 3.12.14 on CPU 0 using the standard library. The literal public seed is `public precision structural v1`. From this directory run

```sh
umask 077
sha256sum -c SHA256SUMS
taskset -c 0 python3 -IBS structural.py | cmp - evidence.txt
```

The verifier imports only the generator entry point from the implementation and computes enclosures from physical rows, without using allocation helpers or nominal target values. It confirms bounds, replay, unique names, both affine orientations and different signed sums across layers at identical horizontal count profiles. At each designated query it shifts all dot products by their minimum and verifies that the resulting exponent lies between zero and one half. Taylor terms 0 through 80 are floored in units of 2^−352. Term zero is exact and the omitted tail is bounded by 2 × (1/2)^81 / 81!, below one unit. Adding 81 units to the lower sum therefore gives a valid upper endpoint. Numerator and denominator intervals are accumulated directly over all physical rows with signed bounds.

Divide with outward rounding in units of 2^−200 of a least subnormal. Each coordinate interval lies strictly inside the nearest-integer cell of one signed subnormal value or zero. Independent minimization in the four coordinates minimizes Euclidean error. Enclose both squared norms by interval arithmetic, divide outward and use integer square roots for the offset from 0.1. The endpoints in `evidence.txt` are scaled by 10^34. Each interval is strictly on one side and inside the requested 10^−13 band. There are 42 feasible and 42 infeasible designated requests. The maximum absolute offset is below 5.31 × 10^−14. These are certificates of the mathematical optimum for the specified public checks. No implementation under test was evaluated.

For fixed family and denominator side, changing the seed preserves every designated optimal error. The layer weights cancel, the perturbation vanishes there, translations cancel globally, signed permutations preserve both Euclidean distance and the BF16 lattice, and splitting and shuffling preserve the exact counts and sums. The seed may exchange the two sides' stream indices. Off-design queries need separate evaluation.
