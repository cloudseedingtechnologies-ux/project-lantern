# Blind two-dimensional scalar-projection panel

The frozen generator is `generator.py`, SHA-256 `166d7d501d69f960c68d8cf3424abf75d2515db51b1927634e379902b3213843`. The caller supplies a nonempty byte seed. There is no internal entropy draw, method input, trial result, reference oracle or outcome-based selection.

`generate(seed_bytes)` yields `(name, family, rows, queries)`. Names have form `pNN_<family>`, with NN a two-digit block index. Each immutable tuple of 2,048 rows holds six integer ticks (x, y, v₀, v₁, v₂, v₃) in [−128,128]. Four distinct signed integer query pairs satisfy 1 ≤ |a|+|b| ≤ 16. Write z = exp(1/512), q = (a,b), and h = ax+by. Then D = Σ z^h, N = Σ v z^h over the original rows, and the physical target is N/(128 D).

Eight blocks of 16 families give **128 ordered streams and 512 requests**. Three frozensets of (name, q) pairs give analytic labels. `ZERO_REQUESTS` contains 48 requests. Its subset `PROJECTION_ZEROS` contains the 16 zeros that occur only after projection. The disjoint `BELOW_FLOOR` contains 16 nonzero targets for which every BF16 vector fails the relative gate. All controls stay in the panel. Labels beyond these identities have not been inferred from numerical outcomes.

## Query schedule and pairing

Let block number be 4s + j. Work first in the coordinates in the table. Apply the listed transform to both key and query, then negate both if s = 1. These are square symmetries and preserve each dot product. Before this transform the directions in order are q₀ = (1,0), q₁ = (1,1), q₂ = (A,B), q₃ as listed. Rotate query order left by j. Sign reversal across blocks balances every query with its negative. Each block has its own random draws.

| j | Transform | q₂ | q₃ | Sparse keys | Split distance |
|---|---|---|---|---:|---:|
| 0 | (x,y) | (5,8) | (−12,4) | 9 | 1 page |
| 1 | (y,x) | (7,9) | (−13,3) | 23 | 2 pages |
| 2 | (x,−y) | (4,11) | (−10,6) | 37 | 4 pages |
| 3 | (−y,x) | (5,11) | (−9,7) | 61 | 8 pages |

Pair by block and actual query. The matched family sets below share keys, values, projected rows, or full row multisets as indicated. Queries on one stream and the matched variants are correlated. Query geometry, support sizes, page distances and difference order co-vary. The sample tests specified cases and cannot estimate their deployment frequencies.

## Construction and exact identities

**Ordinary signals.** `ordinary_dense` samples 2,048 distinct sites without replacement. `ordinary_sparse` uses the same value sequence on a balanced shuffled assignment of the first few sites. All ticks are signed uniform draws except that the final first-coordinate tick is uniform over the parity making the global first-coordinate sum odd. The projected numerator polynomial cannot be identically zero.

**Adjacent and transported weak signals.** The next four families reuse the same anchors K, vectors w with w₀ positive, and physical row shuffle. Each quartet places w, −w, −w, w at K, K+h, K+g, K+h+g respectively. Its numerator is

    w z^(q·K) (1−z^(q·h)) (1−z^(q·g)).

Choose u in [1,B−1] with Au ≡ 1 modulo B and v = (1−Au)/B. Set g = (u+B,v−A). The displacement h is (1,0) in `near_axis`, (1,1) in `near_both`, (u,v) in `transport_near`, and (u+tB,v−tA) with t from 2 through 11 in `transport_far`. The adjacent variants have identical projected rows at q₀. Both transported variants have identical projected rows at q₂, where each of the two dot-product steps is exactly one tick even for a large two-dimensional translation. For every prescribed query the two steps have the same nonzero sign, so the first-coordinate contributions reinforce.

**Projection-only cancellation.** Each pair carries w and −w, with w₀ positive. In `project_local` the displacement is 1 to 4 copies of (1,−1), which cancels at q₁. In `project_far` it is 1 to 12 copies of the primitive direction (B,−A), which cancels at q₂. For other queries the first-coordinate differences all have the same nonzero sign. Their full two-dimensional signed arrays are nonzero. Two variants of the far case change only one row and retain the shuffle. `project_tick` adds one signed tick in a coordinate other than the first. `project_leak` advances the second key in one pair by one x tick. At q₂ this leaves two opposite projected coefficients separated by A ticks.

**Page layouts.** There are 1,024 opposite equal-key pairs. Alongside the two designated signal sites, 512 keys are sampled without replacement, 16 sites repeat 16 times, and 254 keys are sampled in an 11 by 11 central square. Groups can overlap. `page_zero` cancels at every two-dimensional key. For `page_local`, `page_split` and `page_shuffle` adjust two second members by opposite single ticks on axis j at (0,0) and (1,1). This gives N = (z^(a+b) − 1) eⱼ. All three layouts have the exact same row multiset. Local pairs sit at offsets i and i+64 on one page. The split and zero layouts move second halves from page p to p XOR 2^j. The shuffled layout permutes all rows.

**Mixed high-order differences.** Put u = i − floor(r/2), v = j′ − floor(t/2) for i from 0 to r and j′ from 0 to t. At site (u+v,v), use signed coefficients A′ (−1)^(r+t−i−j′) binom(r,i) binom(t,j′), with a common random sign per axis. The boundary case uses (r,t,A′) = (7,5,1) for even blocks and (7,6,4) for odd blocks. The extreme case uses (8,7,4). The coordinate numerator up to sign is

    A′ z^(−a floor(r/2)−(a+b) floor(t/2)) (z^a−1)^r (z^(a+b)−1)^t.

At each site reserve the larger of the two even row counts 2 ceil(|coefficient|/256), sharing exactly the same key positions across `diff_boundary` and `diff_extreme`. Split each coefficient evenly into its own reservation using quotient and remainder. Every tick has magnitude at most 128. Fill unused capacity and additional sites with cancelling pairs. All keys lie inside [−15,15]².

## Zero and BF16 labels

For a fixed query, group signed vectors by the integer h. The numerator vanishes exactly when all grouped coefficients vanish. Multiplying by a power of z removes negative exponents, and z is transcendental since z^512 = e. This gives exact zero labels even when many distinct two-dimensional sites share a projection.

Write B₀ = 2^(−133), the smallest positive BF16 number. For a mixed difference the absolute coordinate in B₀ units equals

    A′ 2^(115−9(r+t)) |a|^r |a+b|^t exp(ξ/512) / (D/2048).

By the mean value theorem ξ lies between the extreme projected coefficient sites. Every key has |h| ≤ 15(|a|+|b|). Thus the last exponential factor including normalized mass lies between exp(±30(|a|+|b|)/512). At q₀ the boundary family sits within a factor exp(30/512) of 128 B₀ or B₀ respectively, near the normal or subnormal boundary. In the extreme family the leading product is 2^(−18) for q₀ and 2^(−11) for q₁. Even the larger value times exp(60/512) is below 1/2. All four coordinates are nonzero and closer to zero than to any nonzero BF16 number. The best vector has relative error 1, so a 10% relative gate is impossible.

## Structural checks only

The deterministic SHAKE-256 stream uses version tag `Lantern/plane/1`, NUL, big-endian eight-byte seed length, seed, block byte, ASCII domain, NUL and an eight-byte big-endian counter starting at zero. Reverse-order little-endian unsigned 32-bit words from 4,096-byte blocks feed uniform integer draws with rejection of only the incomplete modulus tail. Fisher–Yates ordering and indexed sampling without replacement use those draws. No stream or query is rejected.

Both commands passed on a single local Linux worker pinned to CPU 3 with the literal public disposable seed. The tests replay every draw, check all row domains, compare projected rows and page multisets, count grouped zeros, check one-row perturbations and verify vanishing integer moments below each difference order and its first nonzero moment on all four queries. No attention solver or numerical reference is used.

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 3 python3 -IBS generator.py
taskset -c 3 python3 -IBS -O generator.py
```
