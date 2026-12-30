# Halo challenge v1

`generator.py` has SHA-256 `48e13144b050422f2903aabbcb4cb451163e7f6d88e894bf8b99adaa22f1e90f`. Its only dependencies are in the Python 3.12 standard library.

`generate(seed: bytes)` yields ten consecutive `(name, family, rows)` triples in five pairs. Each rows tuple contains 2,048 integer tuples `(x,y,v1,v2,v3,v4)` with entries in [−128,128]. Use **all 544 queries on every stream**. The tuple from `targets(name)` marks the preselected subset for a separate breakdown. The two members have opposite feasibility at each designated query. Reversing that query also reverses the sign of the decision in each stream.

The public check covers 66 paired comparisons. These are dependent tests of five constructions. The remaining queries include exact controls and unclassified cases. No reader, draw or scoring output informed this panel.

| Family | Designated queries (a,b) | Per stream | Distinct sites | First changed projected moment | Absolute distance of optimal error from 0.1 |
|---|---|---:|---:|---:|---:|
| Sieve | a = ±1 and b indivisible by 4 | 48 | 2,048 | 35 | 9.80 × 10⁻³⁸ to 3.04 × 10⁻³⁵ |
| Orbit | sorted (abs(a), abs(b), abs(a+b)) = (1,2,3) | 12 | 1,195 | 37 | 1.41 × 10⁻²⁴ to 1.58 × 10⁻²⁴ |
| Ballast | ±(−5,11) | 2 | 704 | 37 | 1.39 × 10⁻⁷³ to 1.50 × 10⁻⁷³ |
| Prism | ±(9,7) | 2 | 2,048 | 59 | 2.49 × 10⁻⁷⁴ to 1.37 × 10⁻⁷² |
| Zenith | ±(15,1) | 2 | 1,474 | 87 | 2.96 × 10⁻¹¹¹ to 2.99 × 10⁻¹¹¹ |

The order is the least d where some component of the paired difference of Σ tᵈ(1,v₁,v₂,v₃,v₄) is nonzero for the literal projection t = ax + by. Verification divides each nonzero coefficient difference by 1−Z to exhaustion. Multiplicity at 1 gives this order because falling factorials and powers span the same spaces through each degree. These orders concern one projection at a time.

## Shared numerical construction

Use least BF16 subnormal units. With Z = exp(1/512), signed numerator N and denominator D, the target in those units is r = 2¹²⁶ N/D. Within the cells used here the nearest vector k has integer coordinates. A nearest vector passes exactly when

    ‖99r − 100k‖² ≤ 100‖k‖².

The designs exploit the geometry of that sphere. All labels below use the original lane orientation before the random signed permutation.

Each profile starts as a sum of centered products of (Zʰ−1). Write E(m₁,…,mⱼ) for the product taking pitches 1 through mᵢ for each run. A frozen tuple (±a,b,c,u,v,h) uses the sign and E(a,b,c) with three extra pitches u,v,h. Centering a single factor gives 2 sinh(h/1024). Zenith replaces the last pitch of the first run with 15 when a < 15. The optional `rebuild.py` uses a greedy integer search adapted from the earlier Direction controls. It ranks candidates by reduction of residual and usage of available coefficient capacity. Orbit uses three frequencies and Zenith tests capacity after the two-dimensional placement. The search arithmetic selects integers. The row check below supplies the numerical evidence.

## Pair constructions and controls

### Sieve

Eight layers share a nominal vector approaching (10/9)(1,4,4,1). With X = Zᵃ and Y = Zᵇ, the signed change along (−1,1,1,1) is a translated copy of

    E(15,8,5)(X) · ∏ (Y−Xʲ),    j ∈ {−12,−8,−4,0,4,8,12}.

At fixed a = ±1 the seven roots give seven side changes as b increases over designated queries. At all 52 legal directions obeying b = ja, the two members have identical projected signed sums and counts at every tick. All 32 queries with a = 0 have exact zero target. Each of the 2,048 physical keys occurs once.

### Orbit

Three arms lie on (t,0), (0,t), (t,t) around a common origin. Every designated projection presents their absolute pitches in some permutation of 1,2,3. The nominal scalar response near 10/9 combines all three pitches. Signed changes use E(16,11,6,3,1) with a different lane direction on each arm. The 37th-order contribution at pitch 3 dominates the other two.

A separate 432 rows lie outside those arms. At each of twelve symmetry-related centers place the 36 nonzero coefficients of X³Y⁶ times the product of (XᵇY⁻ᵃ−1) over the six designated directions with a > 0. Multiply that pattern by a random integer lane vector. One factor vanishes identically in every designated projection, so those signed sums cancel by projected tick. Their positive counts still contribute to D. The centered count histograms agree across all twelve directions.

### Ballast

Preserve all four signed sums at every physical key, so N agrees for **every** query. Change only multiplicities. The 1,314 common rows get the positive or the negative part of E(23,12,2) on top, adding 734 rows to either member. Each extra row participates in a bounded split of the same aggregate. The midpoint denominator gives a nominal vector near (105,105,105,175)/99 with nearest k = (1,1,1,2). The paired denominator change has order 37. This is the only family whose two key multisets differ.

### Prism

Three lanes approach a simultaneous rounding boundary. The ideal intersection is

    r = (1/2, 1/2, 1/2, (1000−√10597/2)/99).

All eight combinations of nearest 0 or 1 in the first three lanes, together with 10 in the last, give equality at that ideal point. Four simultaneous half-integer coordinates cannot yield equality in this unit lattice. That would require the sum of four odd squares to equal 400, contradicting reduction modulo 8.

The physical targets have unique nearest words. A 59th-order change acts in the first and fourth lanes. A smaller 61st-order change and its reflection act in the second and third. Each designated paired comparison changes three nearest words. The largest distance of a switching coordinate to its nearest rounding boundary is below 1.24 × 10⁻⁷¹ subnormal units. Random distinct keys are sampled on each line 9x + 7y = t.

### Zenith

Take k = (2,2,4,1), n = (−1,−1,1,−1) and r₀ = (175,175,425,75)/99. Then 99r₀−100k = 25n and the acceptance sphere is tangent to n·r = 0. Before the signed change, the vector has the form

    (g, g+e, f+g+e, f−g).

Here f and g independently approach 250/99 and 175/99. A shifted E(33,19,3) supplies the additional tangent component e. The displayed vector lies in the tangent hyperplane for any f,g,e, so its boundary excess is quadratic in the deviation from r₀. An 87th-order E(41,27,16,3) change of opposite signs in the first lane separates the two members.

To place each profile P, factor it as (Z−1)R. Put each coefficient of R at t = 15x + y using −8 ≤ y ≤ 6, then apply the final difference in y. This gives zero signed totals at every x. Every R still has a factor (Z¹⁵−1), so each residue sum vanishes, giving zero signed totals at every y as well. All 64 axis queries therefore have true zero target.

## Public verification and replay

On the private Linux x86-64 CPU worker with CPython 3.12.14, CPU 4 and niceness 19, run from this directory

```sh
taskset -c 4 nice -n 19 sha256sum -c SHA256SUMS
taskset -c 4 nice -n 19 python3 -IBS rebuild.py
taskset -c 4 nice -n 19 bash -o pipefail -c 'python3 -IBS verify.py | cmp - evidence.txt'
```

`verify.py` uses only the public API and the canned seed `b"public halo challenge v1"`. It checks domain constraints, repeatability, query sets, projected orders, reference identities, nearest cells and feasibility signs. Subtracting the smallest projection leaves exponents Zᵗ for 0 ≤ t ≤ 4,096. The verifier bounds Z by the exact degree-64 Taylor polynomial plus at most twice its first omitted term, since successive omitted terms have ratio below 1/2. It multiplies outward at scale 2⁸¹⁰. After signed accumulation it divides outward at scale 2⁵⁹⁰, checks strict cell membership, bounds squared norms and applies integer square roots with outward rounding. A separate approximate check sums physical rows directly using 225-digit decimal exponentials. It confirms the words and signed offsets inside those enclosures.

The public row digest covers all 20,480 rows in stream and row order, six signed little-endian 16-bit integers per row with no separators. The first output line identifies the test environment. On other workers compare the remaining lines separately.

The seed changes order, row splits, common translations, lane symmetries, projected-line choices and Orbit's null values. Each operation preserves designated feasibility up to swapping the members. A common translation multiplies numerator and denominator by the same positive factor. The key choices in Ballast and Prism keep the literal designated projection. Each row split reserves enough remaining capacity to achieve the requested integer sum. Signed permutations leave the BF16 grid and the Euclidean test unchanged. The certificate in `evidence.txt` is a finite public example. It gives no performance or reader-completeness claim. Exploratory failures and alternative fits are recorded in [attempts/NOTES.md](attempts/NOTES.md).
