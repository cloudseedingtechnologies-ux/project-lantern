# Matched mosaic replication v1

The SHA-256 of `generator.py` is `eb8033e2c19c26c0b991bb0cfb7db5be3455bf0c050954d3d332a8089e00274d`. This is a post-hoc stress study. No candidate, scored input, seed or result was consulted. It supplies four designs, each represented twice, for a full sweep of 544 requests per input. There are 4,352 physical requests and 2,176 paired comparisons. Queries sharing an input, twins, and the first two designs are dependent.

Even and following odd indices form a pair. At every key, both its count and all four signed sums are identical. The odd input randomly redistributes each lane's total over the physical rows at that key. Each choice reserves sufficient bounded capacity for the remaining rows. Thus the exact numerator, denominator and target agree across a pair at every query. Distinct valid BF16 outputs are possible. Compare feasibility, decisions and work separately.

Let D_r consist of primitive query normals of 1-norm through r, up to sign. Each direction (a,b) gives a difference along its tangent (−b,a). Convolving these differences gives a product that vanishes on every specified direction. A ray includes its negative and all legal integer multiples.

| Indices | Construction | Common nuisance nulls | Full null |
| --- | --- | --- | --- |
| 00, 01 | Ten translated D_4 products, including eight single-step pitch changes, with widely separated centers | D_4 | (1,1) |
| 02, 03 | Same products, weights, weak carriers and padding indices, with product centers crowded into a 4 × 4 area | D_4 | (1,1) |
| 04, 05 | Four groups with distinct extra directions appended to D_3, mixed by independent nonorthogonal integer vectors | D_3 | (1,0) |
| 06, 07 | Thirty-six overlapping assemblies of three centered, signed pitch variants, summed at shared sites before packing | D_4 | (1,−1) |

All four designs add two weak nonparallel carrier stencils, each using steps 1 through 16 along a local direction and one shared extra difference. The shared step creates one exact-zero ray. At other common nuisance nulls at least one order-17 carrier survives. In the first two designs, moving the nuisance centers changes the overlap and the denominator. The exact targets across those two designs are not required to match.

The last design combines pitches 1, 3, 5 in ratio 10, −5, 1 on one selected tangent. Writing t for its monomial, the centered identity is

    10(1−t) − 5 t^−1(1−t³) + t^−2(1−t⁵) = t^−2(1−t)^5.

Hence the ordinary leading order rises from 12 to 16. Four different tangents receive the perturbation across assemblies. A positive first lane keeps their leading contributions from canceling outside D_4. The identity also bounds the row count. Each assembly has scalar coefficient absolute sum at most 80 × 16. Across 36 assemblies each weighted by at most two ticks, the sum of per-site maximum magnitudes is at most 92,160. Their combined support fits a 28 × 28 square. Splitting into bounded ticks therefore uses at most 784 + 720 rows, leaving room for 388 carrier rows.

## Public checks

The local Linux worker used CPython 3.12.14, CPU 1, one thread and the standard library. From this directory run

```sh
umask 077
taskset -c 1 python3 -IBS structural.py
```

For the literal seed `public replicate structural v1` the test verifies bounds, replay, exact per-key equality, changed payload multisets, the translation control and projected moment orders on all 160 primitive directions. It checks all zero buckets on the designated full nulls. The first two designs had 1,737 and 752 distinct keys respectively. The four pairs changed 597, 1,674, 1,417 and 1,770 physical rows after matching identical tuples. These counts describe the public test only. No query was selected or removed on the basis of a predicted or measured score.
