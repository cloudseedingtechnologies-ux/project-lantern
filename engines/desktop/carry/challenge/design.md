# Blind scalar-key cross-page panel, version 1

The fixed generator is `blind.py`, SHA-256 `c5de4a132c564425012b03323afcd790755cd28b28ddba1f4106ca2e89c7801d`. It takes a nonempty byte seed from the caller. The scoring operator should commit to the plan and code before drawing the scoring seed once. Direct execution only uses a literal public disposable seed.

## Contract and counting

`generate(seed_bytes)` yields `(name, family, m, raw, queries)` in block order, then in the order of `FAMILIES`. A name is `bNN_<family>`, with two decimal digits NN. Each raw stream contains 2,048 little-endian `<5h` records, each storing one key and four signed values in [−128,128]. A query tuple contains four distinct signed integer ticks. For x = q/512 and z = exp(x), set D = Σ z^k and N = Σ v z^k over all raw rows. The target is N/(128 D).

Eight blocks contain 24 streams each. The full panel has 192 streams and 768 requests. Taking `queries[:reuse(name)]` yields 480 requests. Both counts include the prespecified controls. No request is dropped by the generator.

Let b = 4s + j, with s in {0,1} and j from 0 through 3. Set m = 6 + ((j mod 2) XOR s). Multiply the base ticks below by (−1)^s and rotate left j positions. Mirror blocks use independent random draws. The common schedule coordinates their query signs and degrees.

| j | Base ticks | Local gap t | Extreme order p | Permutation support | Split distance in pages |
|---|---|---|---|---|---|
| 0 | 1, −2, 8, −16 | 5 | 14 | 36 | 1 |
| 1 | 1, −3, 11, −16 | 9 | 15 | 64 | 2 |
| 2 | 1, −3, 13, −16 | 17 | 16 | 128 | 4 |
| 3 | 1, −2, 9, −16 | 37 | 17 | 257 | 8 |

The table below gives the eight matched triples, indexed by g in `GROUPS`. Use (b, g) to join variants within a triple. For the two cluster triples, additionally pair sparse and dense versions by (b, stencil). The reuse count is 1 + ((b + phase) mod 4). Each family has exactly one stream for every (m, reuse) combination. There are 48 streams at each reuse count. In the prefix workload both |q| = 1 and |q| = 16 occur 120 times each.

| g | Family IDs | Phase | Shared design |
|---|---|---|---|
| 0 | edge22, edge23, edge24 | 0 | Nested active support around 23 |
| 1 | edge30, edge31, edge32 | 1 | Nested active support around 31 |
| 2 | shoulder_low, shoulder_mid, shoulder_high | 2 | Nested active support across the surrounding range |
| 3 | adj_sparse, irregular_sparse, mixed_sparse | 3 | Same 16 occupied keys in identical row slots |
| 4 | adj_dense, irregular_dense, mixed_dense | 3 | All 257 keys in identical row slots |
| 5 | diff_normal, diff_sub, diff_extreme | 2 | Symmetric key histogram and identical key sequence |
| 6 | perm_sorted, perm_local, perm_split | 1 | Exact row multiset, different page orders |
| 7 | ctl_zero, ctl_noise, ctl_bias | 0 | Same 257 keys and positions, varied signed signal |

## Construction and exact identities

**Active supports.** Shoulder sizes are 18 + (b mod 4), 25 + (b mod 5), and 33 + (b mod 2). The three support triples together cover every size from 18 to 34. A single key per successive grid cell gives a nested sequence k₀, …, kₙ₋₁. Cell widths cycle through 1, 2, 4, 7 ticks as (b + g) mod 4 changes. For each link choose a signed vector uᵢ whose first-coordinate magnitude alternates between 1 and 2. The numerator is Σ uᵢ(z^kᵢ − z^kᵢ₊₁). Every occupied key has a nonzero first-coordinate coefficient. Extending a support preserves earlier interior coefficients while adding links. The background uses the same signed pair draws and shuffle within each triple. Slots reserved for inactive keys fold onto earlier keys. Thus support changes can affect both the numerator and the mass.

**Local, irregular and far differences.** Choose bases a near −128 and d near 128 − t − 3, with d − a at least 194. Sparse keys are the four consecutive ticks at each of a, a+t, d, d+t. Dense rows add background on every omitted key. For nonzero signed vectors u and v the numerators are

- `adj` gives (z − 1)³ (u z^a + v z^d).
- `irregular` gives (z − 1)(z² − 1)(z^t − 1)(u z^a + v z^d).
- `mixed` gives (z − 1)(z² − 1)(z^d − z^a)u.

The occupied and active supports differ. The active counts are 8, 16, 8 respectively. Sparse and dense versions preserve the entire numerator polynomial. Their denominators can differ. Within one occupancy setting, all three variants have the same denominator for every tick.

**Realizable high orders.** For p = 12, 13, 14, 15, 16, 17 use amplitudes A = 1, 4, 8, 4, 2, 1 respectively. The first two families use p = 12 and 13. The third uses p = 14 + j. All axes share the magnitude and have separately drawn signs. On each axis

    N = ± A z^(−floor(p/2)) (z − 1)^p.

At key k, the integer coefficient c is a signed scaled binomial coefficient. Reserve 2 ceil(|c|/256) rows for it. Divide |c| as evenly as possible across those rows, using −1 and 2 for a unit coefficient before applying signs. Each row coordinate has magnitude at most 128. The common histogram takes the maximum reservation over all six orders and both reflected keys, with at least two rows per key. This occupies 1,772 rows before padding. Remaining space is filled symmetrically, and unused capacity at each key has opposite signed pairs. This gives D/2048 between 1 and cosh(128|x|) by symmetry.

**BF16 floor controls.** Write B = 2^(−133), one positive subnormal step. The mean value theorem places the absolute coordinate magnitude in units of B at

    A · 2^(115−9p) · |q|^p · exp(x ξ) / (D/2048),

where ξ lies between −floor(p/2) and ceil(p/2). At |q| = 1 the two low orders are within 5% of the smallest positive normal (p = 12) and one subnormal step (p = 13), since exp(−7/512)/cosh(1/4) > 0.95 and exp(7/512) < 1.05.

For `diff_extreme` at |q| = 1, the first three factors multiply to at most 2^(−8). For (p, |q|) = (16, 3) and (17, 2), those products are 3^16/2^28 and 2^(−21). Even multiplying by exp(27/512) gives less than 0.17 in every case. Each target is nonzero and each coordinate is closer to zero than to any nonzero BF16 number. The nearest vector therefore has relative error 1, so no BF16 vector can pass a 10% relative norm gate. These 12 requests (six in prefixes) form the explicit `BELOW_FLOOR` set of (name, q) pairs. Keep their outcomes visible and distinguish them from feasible requests. These labels use construction identities only. No other family has been numerically screened.

**Page order.** The three permutations use a common signed-link signal. The sorted layout keeps pairs together in ascending key order. The local layout shuffles pairs and places each first member at offset i in [0,63] and its mate at offset i+64 on the same page. The split layout leaves first members fixed and moves the second halves from page h to h XOR 2^j. This is an exact multiset match preserving the complete target. Support size and separation both vary with j, so separation alone cannot be inferred from between-block comparisons.

**Controls.** Every equal-key pair in `ctl_zero` cancels exactly. The noise control shares first members with it and uses independent signed nonzero ticks for second members. The bias control preserves noise coordinates 1 through 3 and gives coordinate 0 a common sign and magnitude of 64 through 128 ticks. They test exact zero, random cancellation and a guaranteed large signal.

## Reproduction and limits

Randomness uses SHAKE-256 with a fixed version tag, length-prefixed seed, block byte, NUL-terminated ASCII domain and an eight-byte big-endian counter starting at zero. Each 4,096-byte block provides little-endian 16-bit words drawn in reverse order. Integer draws reject only the incomplete modulus tail. Fisher–Yates permutes lists. Repeated domains within a block deliberately couple the matched layouts. There is no solver, outcome-based rejection, filter by apparent difficulty, retry of a stream, or independent entropy draw.

All requests on a stream are correlated. Closely matched groups share rows, key placements, masses or numerators as documented. The schedule also couples scales, order, degree, signs and reuse. Treat differences within matched groups as paired contrasts and report block results. The panel is a synthetic stress test and supplies no deployment frequencies or independent population sample.

On the local Linux CPU worker pinned to core 3, both commands below passed before freezing. Tests replay the disposable draw, decode every physical record, verify legal ticks, support nesting and signed sums, check stencils, exact vanishing integer moments through p−1 and the p-th moment magnitude A p!, compare permutation multisets and split offsets, and check control and workload counts. The tests do not run any reader or assess scores.

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 3 python3 -IBS blind.py
taskset -c 3 python3 -IBS -O blind.py
```
