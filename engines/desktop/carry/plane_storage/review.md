# Exact-zero streaming on the 257 × 257 key grid

**The proposed midpoint lower bound holds for a deterministic reader that must support every legal query after the prefix.** It needs at least **40,407 bits** of total prefix-dependent information after 1,024 unrestricted rows, with 1,024 rows still to come. The proof uses a query that can depend on the pair of prefixes being distinguished. A single fixed query announced in advance is a different problem.

| Rows | Signed arrays, fixed-width minimum | Complete histograms, fixed-width minimum | Best fixed counts, known to decoder |
| ---: | ---: | ---: | ---: |
| 1,024 | 40,407 bits (5,051 bytes) | 40,407 bits (5,051 bytes) | 32,792 bits |
| 2,048 | 78,747 bits (9,844 bytes) | 78,747 bits (9,844 bytes) | 65,583 bits |

The cardinalities for the middle two columns are different. Their binary ceilings happen to coincide. The 78,747-bit entries concern lossless recovery of the indicated arrays. A finished-stream table answering only exact-zero questions can use at most 138 bits under the same physical model. This distinction matters when interpreting the lower bound.

## 1. Projection and exponential evaluation

At key (x,y) in [−128,128]² let S(x,y) be the sum of the four integer payload ticks from all rows at that key. For query q = (a,b) define the vector of line sums

    P_q(S)[k] = sum of S(x,y) over ax + by = k.

The numerator is the finite Laurent polynomial with these vector coefficients evaluated at z = exp(1/512). Since z^512 = e and e is transcendental, z is transcendental. Multiplying by a power of z removes negative exponents. Integer coefficients then give, component by component,

    true vector = 0   iff   every line sum P_q(S)[k] = 0.

The denominator is strictly positive. This argument uses the classical transcendence of e, and applies to the ideal mathematical target. A rounded or underflowed numerical evaluation does not justify a zero certificate. Arbitrary real coefficients still admit the line-sum geometry below, but the inference from a zero exponential evaluation back to zero line sums needs a coefficient hypothesis, such as integer or algebraic coefficients.

Integer multiples and sign reversals of q only relabel buckets for the zero test. Retain one primitive normal (a,b) per unoriented direction, with gcd(|a|,|b|) = 1 and first nonzero coordinate positive.

## 2. Sharp width criterion for arbitrary line-sum coefficients

Given any set D of distinct primitive normals, put

    W_x = sum over D of |b|,   W_y = sum over D of |a|.

All line sums along D determine the coefficients uniquely on this square **if and only if W_x > 256 or W_y > 256**. This criterion allows unrestricted integer aggregate sizes. It also holds over the reals as a line-sum statement.

**Necessity of space for a null array.** Suppose a nonzero scalar array has all specified line sums zero. A nonzero lane suffices for a vector array. Take the convex hull of its support. At the minimum and maximum of a x + b y the occupied supporting lines each contain at least two nonzero sites, since a singleton could not sum to zero. For a two-dimensional hull these are opposite parallel edges. Each edge displacement is a nonzero integer multiple of the primitive tangent (−b,a). Edges associated to distinct unoriented normals are disjoint as edges. The total absolute x displacement along a convex polygon boundary is twice its x width, since both boundary chains between the extremes are monotone in x. Likewise for y. Thus the support spans at least W_x by W_y in coordinate differences. A singleton cannot work for any nonempty D. A collinear support can work for at most one direction, in which case the same bound follows from a pair of sites. The empty set imposes no constraints.

**Construction when both widths fit.** Use the formal Laurent polynomial

    B_D(X,Y) = product over (a,b) in D of (1 − X^(−b) Y^a).

Every factor is nonzero and the Laurent polynomial ring has no zero divisors. Substituting X = t^u and Y = t^v gives a zero polynomial exactly when the direction of (u,v) belongs to D. Its coefficients after substitution are the corresponding line sums. The support fits inside a translated W_x by W_y rectangle, by adding coordinate ranges of the factors. An integer translation places it in the key square when both widths are at most 256. Thus equality at the boundary still admits a counterexample. The construction supplies integer coefficients but does not bound their row cost.

### Radii and smaller test sets

For the complete query ball 1 ≤ |a|+|b| ≤ R there are 2R(R+1) queries. At primitive norm r there are 2φ(r) unoriented directions, with φ(1) = 1. For r > 1, choose the positive first coordinate coprime to r from 1 through r−1, then either sign of the other coordinate. Symmetry gives

    W_x = W_y = sum from r=1 to R of r φ(r).

| R | Queries | Directions | Width per axis |
| ---: | ---: | ---: | ---: |
| 6 | 84 | 24 | 49 |
| 7 | 112 | 36 | 91 |
| 8 | 144 | 44 | 123 |
| 9 | 180 | 56 | 177 |
| 10 | 220 | 64 | 217 |
| 11 | 264 | 84 | 327 |
| 16 | 544 | 160 | 863 |

Thus **11 is the smallest full radius** forcing uniqueness for arbitrary coefficients. All 160 directions at R = 16 are more than sufficient.

* A shell of radius r contains primitive norms dividing r. No single shell through 16 suffices. The maximum shell width is 171 at 16. The two shells 15 and 16 together give width 317. The first sufficient pair of *adjacent* shells is 13 and 14, with width 285. If the maximum radius is fixed at 11, the shortest contiguous sufficient band ending there is 8 through 11, with width 273.
* Among all subsets of the 544 legal queries, **21 is the least number of directions that can force unrestricted uniqueness**. The 20 largest absolute first coordinates of distinct primitive normals sum to 248. Adding a 21st gives 259. The same list of maxima holds for the other coordinate by symmetry. Thus every 20-direction subset admits an unrestricted null array. Choosing the first 21 in descending lexicographic order of canonical normals gives one sufficient subset. The explicit list is in `checks.json`.

## 3. Physical row costs and restricted counterexamples

With four lanes and row ticks in [−128,128], key sum s requires exactly

    m(s) = ceil(max_i |s_i| / 128)

rows. Each lane can be split into that many bounded integers independently and aligned into rows. Define C(S) as the sum of these costs over all keys. Padding with zero payloads permits exactly n rows whenever C(S) ≤ n. A difference of two 1,024-row signed arrays has cost at most 2,048. Conversely, split a realization of any array of cost at most 2,048 into two groups of at most 1,024 rows, negate the second group, and pad each to 1,024. Their difference realizes the array. The symmetric tick range is essential here.

The checked product witnesses for full balls have the following sizes. Only one lane is needed.

| Radius | Occupied sites | Largest absolute coefficient | Minimum rows for this product |
| ---: | ---: | ---: | ---: |
| 5 | 664 | 4 | 664 |
| 6 | 1,240 | 5 | 1,240 |
| 7 | 5,808 | 55 | 5,808 |
| 8 | 11,224 | 193 | 11,592 |
| 9 | 24,000 | 971 | 46,736 |
| 10 | 37,136 | 5,613 | 248,624 |

For radius 6 the script builds a physical collision with 620 nonzero rows per prefix. Their line sums agree for every query through radius 6. It also verifies that a query just beyond the radius separates the product from zero. For radii 7 through 10 these particular products exceed the physical cost. Other null arrays may have smaller cost. **The minimum full radius for separating physical prefix pairs lies between 7 and 11 inclusive.** The unrestricted threshold alone does not resolve those four intermediate cases.

For any *predeclared* batch of at most 11 distinct directions in the allowed ball, the same product has coordinate widths at most 11 × 16 = 176 and sum of absolute coefficients at most 2^11. Its cost is at most 2,048. This proves a physical collision for every such fixed batch, including four queries. For four directions at most 16 nonzero rows before splitting suffice. Giving the reader an unknown future batch that can include any legal query is materially different.

## 4. Midpoint theorem and its scope

Assume a deterministic reader with no reread of the first 1,024 rows. Count all retained prefix-dependent information, including accessible external data, control state and any variable-length metadata. For every legal stream and every admissible future query it must certify every exact-zero target and must never certify a nonzero target as zero. Abstention on nonzeros is allowed.

Choose one prefix per realizable signed array. For distinct arrays S,T append the same suffix to both prefixes, obtained by negating every payload in the chosen prefix for S while retaining the keys. The first total is zero. The other total is T−S ≠ 0. By the width criterion at R = 16, at least one legal q has nonzero line sums for T−S. Section 1 makes its true vector nonzero. Identical saved states would force identical decisions on that suffix and q. This contradicts the requirement. The proof also works when q must be part of a later four-query batch, provided every legal q can occur.

Consequently every feasible signed array needs a distinct state at this cut. Conversely, ranking that array is sufficient **at the cut** for the zero decision under unlimited later computation and storage. All prefixes with the same signed array have the same future zero answers. The exact information minimum there is 40,407 bits, exceeding 4 KiB by 7,639 bits. This is a state-count argument. It does not give an implementation with that peak working space, an efficient decoder or a time bound. For a specific query, a nonzero total array may still have zero projected sums, so pruning solely by the remaining cost needed to cancel the entire array is generally invalid.

Additional distinctions follow directly.

* **One query fixed ahead of time.** Store the signed array of projected levels. For a primitive normal (a,b) there are 257² − (257−|a|)(257−|b|) levels. Each occupied line on the grid is a chain of lattice sites separated by (−b,a), with exactly one starting site lacking a predecessor. Every projected aggregate can be realized by choosing one key per level. The suffix argument on these levels is sharp. The midpoint minima are 10,697 bits for (1,0), 19,013 for (1,1) and 36,109 for (15,1).
* **Static access after all rows.** Store the exact-zero verdict for each of the 160 directions. There is no pending suffix. Even that 160-bit table can be compressed as described below. A translation of all keys inside the grid preserves every normalized softmax response, while typically changing both aggregate arrays. Lossless array storage and static normalized query access therefore have different equivalence classes.
* **Different output guarantees.** The argument also applies to a total relative-error guarantee below 100% if zero must be returned on zero targets and the guarantee is feasible on the full domain. It does not establish BF16 feasibility. Allowing abstention on zeros, probabilistic error, rereads, restricted continuations or side information changes the problem. A bound on total available state cannot be applied to an isolated tree node whose descendants remain accessible.

### Static zero tables

The vanishing-direction set of any nonzero integer array obeys the two width constraints in section 2. Conversely every such subset is the exact vanishing set of its product with unrestricted integer coefficients. The zero array contributes one more pattern. A 257 × 257 integer table starting with one empty subset at (0,0) counts feasible subsets. For each unoriented normal, add a copy shifted by (|a|,|b|), discarding out-of-range entries. Each normal is used at most once. Summing the final table and adding one gives

    176326009938387749600634833195055300163124 patterns, requiring 138 bits.

This is exact for unrestricted integer coefficients and is an upper bound for the physical model. For 2,048 rows all sets of at most 11 directions are attainable via the product, as is the all-zero case. Hence at least 1 + sum from j=0 to 11 of binom(160,j) = 33,443,811,059,646,550 patterns are possible. The physical static minimum for these verdicts alone lies between 55 and 138 bits. This statement concerns storage after preprocessing. It places no comparable limit on the working storage needed to build the table.

## 5. Exact counts without a large state space

There are K = 66,049 labelled keys. A complete histogram stores both the count c and four signed sums per key. Let h_c = (256c+1)^4. This counts all possible sums at a key of count c, by section 3. Its generating function is

    h(z) = sum h_c z^c = P(z)/(1−z)^5
    P(z) = 1 + 4362470396 z + 47445570566 z² + 47042923516 z³ + 4228250625 z⁴.

Taking the fifth finite difference of the quartic gives the numerator. The complete histogram count is [z^n] h(z)^K. For signed arrays, h_c−h_(c−1) counts sums of minimum cost exactly c, taking h_(−1) = 0. Include one global slack variable for unused rows. Both counts therefore have the form

    F(z) = P(z)^K (1−z)^(−D)
    D = 5K for complete histograms, or 4K+1 for signed arrays.

Set B=(1−z)P and A=K(1−z)P′+DP. The identity BF′=AF gives f_0=1 and a recurrence requiring only five preceding coefficients, with negative indices treated as zero.

    n f_n = sum from i=1 to 5 of (A_(i−1) − (n−i) B_i) f_(n−i).

For a separate arithmetic check, use the marked-position argument from [the scalar storage review](../packing_review/review.md). Each present lane chooses a marked position and one of 256 signed remainder tokens. Let w_j count assignments of four lanes to absence or j labelled positions, with every position used. With W(z) = sum w_j z^j and L_j = [z^j] W(z)^K, the assignments are counted by direct enumeration of at most 5^4 lane choices per j. The independent recurrence from W(W^K)′=K W′ W^K is

    j L_j = sum from i=1 to 4 of ((K+1)i−j) w_i L_(j−i).

Using K+j gaps for free positions in a histogram, or j gaps and one shared slack variable in a signed array, gives

    H_n = sum L_j binom(n+K−1,n−j)
    S_n = sum L_j binom(n,j).

Both computations agree as full integers at both requested sizes. `(N−1).bit_length()` gives the exact minimum fixed width for N possibilities. A rank in any fixed enumeration suffices with unrestricted computation. If the counts themselves are known, the number is the product over keys of (256c+1)^4. Balancing counts maximizes it, since transferring one row from a count at least two larger strictly increases the product. Here n ≤ K, giving 257^(4n).

## 6. Reproduction and checks

The local Linux worker ran CPython 3.12.14 on CPU 1, one thread, using only the standard library. No scored input, candidate, network or accelerator was used. The two counting recurrences use short rolling windows. The script also enumerates a small physical model, checks projected null products through radius 10, verifies feasible witness splits and counts the static patterns.

From this directory run

```sh
umask 077
taskset -c 1 python3 -IBS check.py | cmp - checks.json
```

Use `--hex` after `check.py` to include the four complete integer counts in hexadecimal. The default output records their SHA-256 digests using each positive integer's shortest unsigned big-endian representation. On two keys with two rows of four ticks in [−1,1], exhaustive enumeration independently gave 7,811 histograms and 7,649 signed arrays. On a 2 × 2 grid with two scalar rows in [−1,1], 41 distinct signed arrays formed only 35 classes at radius 1 and all 41 at radius 2. These controls are finite checks. The geometry and counting identities provide the general arguments.
