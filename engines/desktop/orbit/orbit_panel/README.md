# Orbit panel v1

Private synthetic two-key attention holdout. Lock the inventory before the study draw. The caller owns the seed, its recording and the trial. No OS entropy is drawn by this package. Only the explicit public disposable seeds below were used for the pilot comparisons. This is a constructed sensitivity panel. Related streams and repeated projections make its queries statistically dependent.

## Reproduction

In this directory use CPython 3.12, standard library only. Verify the digest of SHA256SUMS against a separately retained receipt before checking its contents. These commands use the public ascending-byte pilot.

~~~sh
umask 077
export TMPDIR="$PWD"
sha256sum -c SHA256SUMS
pilot=000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
taskset -c 1 nice -n 18 python3 -IBS verify.py --seed "$pilot"
taskset -c 1 nice -n 18 python3 -IBS verify.py --seed "$pilot" --extensions
taskset -c 1 nice -n 18 python3 -IBS controls.py
taskset -c 1 nice -n 18 python3 -IBS build.py
~~~

For the actual trial supply exactly 64 hex digits from the recorded draw to verify.py. No prefixes or separators are accepted. Standard output contains one compact JSON document followed by a newline. A failed certification raises an error and emits no partial document. No comparison against a solver is built in.

The public Python entry points in generate.py are `cases(seed_bytes)` and `extensions(seed_bytes)`. Each takes a length-32 bytes object and yields immutable tuples `(name, family, rows, queries)`. Each of the 2,048 rows contains six integer ticks `(x,y,v0,v1,v2,v3)` in [−128,128]. The 32 ordered queries are distinct signed integer pairs with 1 ≤ |a|+|b| ≤ 16. Main names orb00 through orb31 have at most 257 distinct key pairs. The separate ext00 through ext03 controls contain 258, 513, 1,024 and 2,048 sites. Option `--extensions` selects only those four streams.

### JSON fields

The top level contains `format` equal to `orbit-panel-v1`, `seed` as lowercase hex, `extensions` as a Boolean, `generate_sha256` for the actual source bytes and `rows` with 1,024 primary or 128 extension records in generator order. Each record has these fields.

| Field | Meaning |
|---|---|
| name, family | Stream identity and construction family |
| raw | SHA-256 hex of concatenated little-endian signed `<6h` rows, in physical order |
| j | Distinct 2-D key pairs |
| a, b | Signed query coordinates |
| words | Four unsigned BF16 bit patterns as decimal integers in lane order |
| ties | Integer mask with bit i set for an exact rounding midpoint in lane i |
| zero | Integer mask with bit i set for an exactly zero target in lane i |
| verdict | POSSIBLE if the nearest vector satisfies the inclusive norm gate, IMPOSSIBLE otherwise |

Exact zero is encoded as word 0. A strictly negative value rounding to zero has word 32768 and a clear zero bit. A strictly positive value rounding to zero has word 0 and a clear zero bit. For example, a ties mask of 5 flags lanes 0 and 2. For independent calls, verify.py exposes `reference(rows,query)` returning just words, ties, zero and verdict.

## Independent reference

For query (a,b), collect the count c and four signed sums s at each h = ax+by directly from the physical rows. Let z = exp(1/512). Define D = Σ c z^h and N = Σ s z^h. The physical target N/(128D) expressed in units of 2^−133 is A/D with A = 2^126 N. The mass D is positive.

* Because z^512 = e and e is transcendental, z is transcendental. Clearing negative powers shows a rational component is possible exactly when its ratio s/c is constant across h. The checker handles these lanes by exact rational rounding. This also detects every exact zero and midpoint.
* For h ≥ 0, Taylor expansion at h/512 through degree m−1 uses exact integer Horner arithmetic. Since h/512 ≤ 4 and m ≥ 8, the remaining positive tail is less than 2·4^m/m!. The chosen m makes that smaller than 2^−p. The integer endpoints on the grid 2^−p are the scaled floor of the polynomial and that floor plus two. At zero both endpoints are exact. Negative h uses outward reciprocals. The precision starts at p = 448, with 896, 1792 and 3584 available on ambiguity.
* A nonnegative BF16 magnitude in minimum-subnormal units is its fraction f when the exponent field is zero, or (128+f)·2^(e−1) for exponent field e > 0. Adjacent decoded sums tabulate all doubled midpoints needed for |target| ≤ 1. Binary search with exact integer remainder selects the nearest, ties to an even low bit. For a nonconstant lane both rational interval endpoints must round to the same signed word. Monotonicity certifies this choice throughout the interval.
* For decoded nearest units w, interval arithmetic compares 100 Σ(A−wD)² against Σ A². A tie passes. Ambiguity triggers an exact Laurent coefficient test of the difference for an identity, then precision escalation if needed. The separable squared distance is minimized by rounding each coordinate independently. Failure of the nearest vector therefore excludes all four-word vectors. At a zero target only decoded zero can pass.

The checker uses original rows without construction labels or special treatment for designated directions. The finite precision cap is a failure condition. The pilot success does not guarantee that every possible input resolves below it.

## Generation and dependence

The stream source is SHAKE-256 with domain bytes `Lantern/orbit-panel/1`, a NUL, the 32-byte seed, an ASCII group label, a NUL and a big-endian eight-byte counter starting at zero. Each 4,096-byte output block is consumed as 1,024 little-endian unsigned 32-bit words. Integer sampling rejects only the incomplete high tail. Unique sites and disjoint stencils use occupancy rejection. No attention result or trial metric selects the data.

Each group samples one signed permutation of the two axes and applies it to keys and queries. Among the 272 unsigned query representatives, each group keeps its specified directions and fills the remainder to 16 without replacement. Both signs enter a shuffled schedule. Matched variants share that schedule and the physical row permutation. The directions below are given before the common axis transform.

| Streams | Construction |
|---|---|
| 00–03 | Independent clouds with 17, 113, 251 and 257 sites. Each chosen site occurs at least once. |
| 04–05 | Concentrated mass at one corner, with opposite values at the opposite corner. |
| 06–07 | A single-site midpoint and exact-zero control, then 257 sites carrying cancelling equal-key pairs. |
| 08–09 | Opposite vectors along (5,7), giving projection-only zeros at (7,−5). The second stream adds one value tick in one row. |
| 10–11 | Alternating rectangle corners with edges parallel to (1,−2) and (2,1). The second stream advances one x tick in one row. |
| 12–13 | A crowded 17-by-17 square and a transported version outside it. Every projected row agrees at (8,7). Two unit residues are separated by one projected tick there. |
| 14–15 | Exact projected BF16 midpoints at (7,9) across 128 exponent buckets. One value tick changes in the second stream. |
| 16–19 | Mixed finite differences of orders 13, 13, 14 and 16 in directions (1,−1) and (−6,7), both giving one tick at (8,7). Cancelling filler adds mass. |
| 20–31 | Six matched pairs defined below, with 257 distinct sites and fixed multiplicities. |

### Fixed numerical constructions

At the marked direction choose one random planar site per h in [−128,128], with four rows at each endpoint and eight elsewhere. The diagonal pair instead uses (h,h), repeating the same projection for queries with a+b = 1. Split each requested integer lane sum into balanced floor and ceiling ticks. Check that all ticks fit. Permute lanes once per pair.

A recipe term with sign σ, base b and multiplicities mᵢ denotes σ z^b ∏(z^i−1)^mᵢ. The integer coefficients of its expansion specify sums at each exponent. In the following table A, S, T, E, F, U and V denote the corresponding recipes from generate.py after scaling by 2^126/D. Here d is −1 for the first variant and +1 for the second. The first component of the final pair has a physical baseline of 257/512, the second −259/512.

| Streams | Marked query | Components in minimum-subnormal units |
|---|---|---|
| 20–21 | (7,9) | U, −U, 0, dV |
| 22–23 | (3,13) | S+dF, −S−dF, S+dF, −S−dF |
| 24–25 | (11,−5) | A+dE, −U, U, 0 |
| 26–27 | (13,3) | −S−dF, T+2dF, −U, 0 |
| 28–29 | a+b = 1 | Same as 26–27 |
| 30–31 | (4,11) | 257·2^124+dV, −259·2^124, U, −U |

A approximates 30/11, a scalar gate boundary with nearest 3. S approximates 1/2. T approximates the larger root of 100((t−6)²+1/4) = t²+1/4, chosen to couple a rounding switch and a feasibility switch. The perturbations are fixed independently of the study draw. The optional build.py reproduces their offline design from a deterministic pool of small-coefficient products. It uses floating-point ranking and high-precision Decimal fitting, which may depend on the host math library. Neither the generator nor referee calls that search.

The product check in controls.py uses the degree-64 rational series for z with tail below 2/(512^65·65!), then outward products on a 768-bit grid. Shifting all exponents by 128 cancels between numerator and denominator. This route checks the marked gate signs and midpoint sides independently of coefficient expansion. It also brackets E between 2 and 3 times 10^−52, F between 4 and 5 times 10^−48, U between 2 and 3 times 10^−62 and V between 7 and 8 times 10^−58. These checks concern constructed inputs only.

## Pilot audit and handoff

Controls exercise all adjacent BF16 boundaries from zero to one on both signs, the inclusive gate, exact polynomial equality, malformed inputs, reproducible generation, paired geometry, projected cancellations, signed underflows and opposite decisions. The optional independent Padé comparison requires the existing reviewed plane_truth/oracle.py, pinned by SHA-256 in controls.py. That module pins its own scalar backend. Neither is required for ordinary standalone replay.

~~~sh
taskset -c 1 nice -n 18 python3 -IBS controls.py --oracle ../plane_truth/oracle.py
taskset -c 1 nice -n 18 python3 -IBS -O controls.py --oracle ../plane_truth/oracle.py
~~~

On the local Linux x86_64 CPU 1, CPython 3.12.14 at nice 18, both runs agreed with the prior referee on 2,304 disposable pilot requests and checked overlap at all 4,097 exponent codes. The ordered record digests use the main rows followed by the extension rows as one compact JSON array without a trailing newline.

| Disposable seed | SHA-256 of ordered records |
|---|---|
| Bytes 00 through 1f ascending | `648b790aa2432e59b65681a57ab3f5d36f128dee5a590f3d1ccbca3379c9ec2c` |
| 32 zero bytes | `4afe13dce12cb9a3023fdb89a868f063afd444fdc2c548fe3c4261f9974e2c12` |

No study draw, producer run, outcome selection or score is included. The owner should retain the locked source digest, draw and both input and reference identities with the run records. Keep extension controls separate from the primary panel.
