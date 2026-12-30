# Direction controls v1

`generator.py` SHA-256 is `a8e7451c889afce8a3781a6792fa83725f33a7fb464758dc5d36a7b23a09ba52`.

`generate(seed: bytes)` yields ten consecutive `(name, family, rows)` triples, two per family. Every stream gets all 544 queries. `targets(name)` identifies the designated subset. Paired streams have identical physical key multisets, hence identical denominators at **every** query. All 162 designated paired comparisons have opposite feasibility with the same nearest vector. They are dependent tests of five constructions. A lattice line in this box contains at most 257 distinct sites, leaving at least 151 rows outside any line here.

| Family | Designated queries (a,b) | Per stream | Sites | Order of signed perturbation | Upper bound on absolute offset from 0.1 |
|---|---|---:|---:|---:|---:|
| Arc | a = ±1 | 62 | 1,280 | 34 | 6.31 × 10⁻³³ |
| Echo | b = ±1 | 62 | 2,048 | 35 | 3.15 × 10⁻³⁴ |
| Twin | ±(2,1), ±(−1,2) | 4 | 1,018 | 48 | 5.50 × 10⁻⁵⁷ |
| Slant | a−b = ±1 | 32 | 408 | 40 | 2.94 × 10⁻⁵³ |
| Tangent | ±(3,−2) | 2 | 2,048 | 52 | 2.05 × 10⁻⁷⁰ |

The order counts factors in a univariate stencil before placement. In particular it need not be the first differing bivariate moment.

## Construction

Put z = exp(1/512). Local profiles are centered products of (zʰ−1) on a half-integer grid, summed with integer signs. A recipe (±m,u,v,h) takes pitches 1 through each of m−1, j−1, m−j−1, then u,v,h, with j = floor(0.618m+0.5). Centering replaces each factor by 2 sinh(h/1024). The optional `calibrate.py` greedily reduces the signed residual while limiting peak coefficients. Its approximate arithmetic only chooses integers. Generation uses frozen recipes and exact integer operations. A separate, smaller perturbation determines the side.

Write r = 2¹²⁶ N/D in least BF16 subnormal units. At nearest vector k the boundary is ‖99r−100k‖² = 100‖k‖².

* **Arc** spreads counts in proportions (1,2,2,2,1) over five planes. With Y = exp(b × spacing/512), k = (1,0,1,1) and l = (1,1,0,−1), the nominal vector is (100k + 10[(1−Y²)k + 2Yl]/(1+Y²))/99. Orthogonality and equal lengths put this curve on the sphere. Expansion against (1+Y)²(1+Y²) gives the plane coefficients. The middle plane moves along l.
* **Echo** has proportional lanes near 10/11. Two outer planes oppose six inner ones. The odd perturbation reverses with b, and its weighted sum changes sign with transverse distance.
* **Twin** uses p = 2x+y and q = −x+2y before translation. For one arm let u = 2p−1 run through the 512 odd ticks from −511 to 511. Choose v = 2q+3 congruent to 2u modulo five, odd and within ±5. The other arm reverses roles with multiplier −2. Every stencil contains (z⁵−1), giving zero coefficient sum in each residue. Reflection splits the zero residue equally. Thus each arm vanishes in the other projection. The active arm is near 10/9 times its signed direction.
* **Slant and Tangent** use V = (1,2,2,4) and k = (1,3,3,5). For r = αV the excess 0.99‖r‖²−2k·r+‖k‖² equals 24.75(α−4/3)². Slant changes the second lane oppositely on two oblique lines. Tangent scatters keys preserving 3x−2y. One member stays exactly proportional and misses by approximately 3.26844 × 10⁻⁹⁵. The other moves inward in the second lane.

## Public verification

From this directory on the private Linux CPU worker with CPython 3.12.14, run

```sh
sha256sum -c SHA256SUMS
taskset -c 4 nice -n 19 python3 -IBS calibrate.py
taskset -c 4 nice -n 19 python3 -IBS verify.py | cmp - evidence.txt
```

The verifier uses physical rows from `b"public direction controls v1"`, independent query sets and integer bounds. After minimum-projection subtraction, Taylor arguments lie in [0,8]. Flooring each recurrence step at scale 2⁵⁹⁰ costs at most e⁸ < 3⁸ accumulated units per term. The tail after 256 terms costs under one unit. Outward division, nearest-cell checks, squared norms and integer square roots certify the optimal relative errors. The verifier also recombines decoded planes over every allowed Arc and Slant spacing. Other seed choices preserve designated errors up to swapping pair members through translations, lane symmetries, projection-preserving splits and shuffling.

No reader, private draw or scored result was consulted. Other queries remain outside this certificate. Earlier attempts and their limits are recorded in [attempts/NOTES.md](attempts/NOTES.md).
