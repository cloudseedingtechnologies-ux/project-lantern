# Atlas finite-query comparator

Atlas uses all 544 permitted integer queries with 1 ≤ |a|+|b| ≤ 16 at seal time. For each query it stores five compressed, unnormalized sum centers and four zero witnesses. An online request reads one record, computes directed intervals, proposes a BF16 vector and checks the gate. No BF16 words or gate decisions are stored. This comparator depends on a known finite query alphabet. Its sealing cost is substantial.

## Interface

`bench.make()` returns a 69,649-byte ROM. `bench.build(rows, buf)` accepts a list or tuple of 2,048 six-tuples `(x,y,v0,v1,v2,v3)`, each tick an integer from −128 to 128. It returns a 15,872-byte store and a deterministic accounting dictionary. `bench.read(tree, buf, (a,b), cap=24576)` returns an event with the gate trace, actual delivery, operation counts, visits and optional negative certificate. The status is YES only for a delivery. The outcome distinguishes YES, HOLD and IMPOSSIBLE. The reader assumes correct sealed data and the matching ROM.

The original arithmetic sources are pinned in `bench.py`. A private module loads the original meter, its numerical kernels, the common wide gate and `kernel.py`. This leaves the import path untouched. Every metered minimum and maximum has two arguments. The original correction for ternary extrema is therefore immaterial.

## Layout and sealed arithmetic

The shared high/low Q344 ROM prefix occupies 5,676 bytes. A 33×33 table of two-byte addresses follows, then 544 two-byte setup schedule entries. Unused addresses and remaining space are zero. The 31 slots hold up to 18 entries of 28 bytes each. The final slot contains four entries. Across all slots there are 15,232 payload bytes and 640 padding bytes.

| Offsets in an entry | Interpretation |
| --- | --- |
| [0,5) | Unsigned 40-bit mass quotient |
| [5,25) | Four signed two's-complement 40-bit numerator quotients |
| [25,27) | Common numerator shift |
| [27,28) | High nibble gives mass shift minus 310. Low nibble marks identically zero projected columns |

Let S = 2³⁴⁴ and M = 2¹²⁶. D and N below include the scale S. The physical target is N/(128D). In units of the smallest positive BF16 value it is Y = MN/D. Each one-dimensional split center c(t) approximates S·exp(t/512) within 29 units. The controls independently check every t in [−2048,2048] using integer Padé bounds. The public ROM itself uses exact rational Taylor sums and agrees with the shared split construction.

For a fixed a, the first pass groups c(ax) times (1,v₀,v₁,v₂,v₃) by y. The second contracts these sums against c(by) for every admissible b. A single floor division by S follows the complete Q688 sum. For each product its error before this last truncation is at most

    29·(exp(|a|/4)+exp(|b|/4)) + 29²/S < 1,625.

Indeed the two exponentials sum to at most 1 + exp(4) < 56. The directed errors after flooring are bounded by E_D = 3,328,001 and E_N = 425,984,001 per numerator. The largest seal multiplier needs at most 368 magnitude bits and the largest accumulation at most 718.

A signed shift of b means floor division by 2ᵇ. The decoded interval for quotient j is

    [j·2ᵇ − E, (j+1)·2ᵇ − 1 + E].

For mass the shift is bit_length(center)−40. For the numerators it is max(0, bit_length(max absolute center)−39). These shifts are in [310,321] and [0,329] respectively. A marked numerator is decoded to [0,0].

The zero test first checks cancellations at equal key pairs. A center farther than E_N from zero cannot vanish. Remaining candidates use exact grouped sums at equal projected integers ax+by, reused along an unoriented primitive ray. Vanishing grouped coefficients suffice for an exact zero. Conversely a nonzero Laurent polynomial in exp(1/512) cannot vanish because the 512th power of that base is the transcendental number e. Consequently the mask is exact, including for nonzero columns too small to resolve by the fixed-point centers alone.

## Independent negative certificate

Write the mass interval as [dₗ,dₕ] and each numerator interval as [Lᵢ,Hᵢ]. Define

    d = dₗ+dₕ                     t = dₕ−dₗ
    Aᵢ = M(Lᵢ+Hᵢ)                Eᵢ = M(Hᵢ−Lᵢ)
    pᵢ = |Aᵢ−d zᵢ|               Uᵢ = 2M max(|Lᵢ|,|Hᵢ|).

Here z is the gate's nearest-even midpoint proposal in minimum-subnormal units. Because every true physical target coordinate lies in [−1,1], clipping any competing word to that interval can only improve its error. For every clipped competitor w, |Aᵢ−d wᵢ| ≥ pᵢ. Scaling by 2D/d and applying the triangle inequality gives

    |2M Nᵢ−2D wᵢ| ≥ ℓᵢ
    ℓᵢ = max(0, pᵢ−Eᵢ−ceil((pᵢ+|Aᵢ|)t/d)).

Thus 100‖ℓ‖² > ‖U‖² excludes every word vector. The strict inequality protects inclusive 10% equality. Independently, when every Uᵢ ≤ dₗ, all target coordinates have magnitude at most half a minimum subnormal. Zero is then a nearest vector. If the target is known nonzero, zero fails with relative error one. The exact mask protects the true zero case.

## Coverage away from 10%

Assume valid inputs, the full online budget, correctly sealed data and a nonzero target. Let m = ‖Y‖ and let η be the minimum Euclidean BF16 relative error. The following argument gives a sufficient absolute separation **|η−0.1| ≥ 10⁻¹⁰**, which includes separation by 10⁻⁶. `bounds.py` checks the numerical inequalities with exact fractions. This is a mathematical argument under the stated assumptions, without machine-checked program verification.

1. The mass width is bounded by 2⁻³⁹D + 3E_D < αD for α = 2⁻³⁸, since D > 2048S/55. Each numerator width is bounded by 2⁻³⁸‖N‖ + 3E_N. For m ≥ 1/4 this is at most β‖N‖, where β = 2⁻³⁷, since ‖N‖ ≥ D/(4M). For smaller m substitute D/(4M) for ‖N‖ in that bound. Then Uᵢ ≤ (1+β)D/2 < dₗ and the subnormal exclusion decides.
2. For m ≥ 1/4, set e₀ = 2β, r = 2⁻³⁵ and Ŷ = A/d. Then t/d ≤ α and ‖E‖/d ≤ e₀m. Consequently ‖Ŷ−Y‖ ≤ (α+e₀)m. Every target Y′ anywhere in the rectangle satisfies ‖Y′−Ŷ‖ ≤ (α(1+α+e₀)+e₀)m/(1−α) < rm.
3. Comparing the midpoint proposal with a best vector for Y gives ‖Y′−z‖ ≤ (η+2r)m and ‖Y′‖ ≥ (1−2r)m. The wide rectangle gate therefore accepts whenever η ≤ 0.1−2.2r. The required positive margin is at most 6.403×10⁻¹¹.
4. For exclusion, ηm−rm ≤ ‖p‖/d ≤ ‖Ŷ‖ ≤ (1+r)m, using zero as an admissible proposal. The componentwise ceilings cost at most 2/d in norm. Hence ‖ℓ‖/d ≥ (η−r−e₀−2α(1+r))m−2/d and ‖U‖/d ≤ (1+r+e₀)m. A negative margin strictly larger than 1.1(r+e₀)+2α(1+r)+8/floor(2048S/55) suffices. This expression is below 5.530×10⁻¹¹.

The exact-zero target gets an all-zero delivery. No unconditional coverage claim is made closer to the threshold. The independent rational certificates include HOLD at η−0.1 about −1.052×10⁻¹³ and +9.329×10⁻¹⁴. One is feasible and the other impossible.

## Accounting

The query charges one two-byte ROM address, one 512-byte read, no raw opens and one rectangle attempt. The gate includes the directed decode. The conservative bounds are 472 numerical credits through the gate and 726 including exclusion. The widest multiplication operand fits 502 magnitude bits and the gate sum fits 1,006. The wide surcharge also applies to the relative-denominator penalty product and its ceiling. These bounds are below 511 and 1,023 magnitude bits respectively for multiplication inputs and total arithmetic outputs.

The build returns a deterministic setup **estimate**, separately from exact online credits. The schedule uses the common integer operation tariff, excludes dispatch, validation, serialization, physical addressing and Python object management, and charges numerical offsets used for the key features. It counts 8,481 first-axis and 139,808 second-axis split weights. Every weight charges two 44-byte ROM accesses, the high-by-low product and Q344 shift with wide allowances. The setup plan consumes another 544 two-byte accesses. It counts 67,584 first-pass row operations, four signed products and five additions each. The 699,040 second-pass products and their additions all receive the wide surcharge, even for a zero term. Power-of-two field shifts are explicit. Column screening and witness checks receive fixed allowances even when a predicate short-circuits.

The result is 9,010,910 base credits plus 26,632 per distinct exceptional witness pass and one per eligible query. There are at most 160 distinct witness passes and 544 eligible queries. Only the online arithmetic receives an exact AST trace. Logical raw traffic is reported as 35 full 14,336-byte payload traversals plus one per exceptional pass. It does not model cache misses. The separately timed direct baseline charges 37 units per query/row pair using the same tariff, two reads and two wide charges. Its 41,222,144 credits cover only the direct centers. It does not perform compression or witness construction.

For a 65,536-byte logical scratch model, an index chain needs 12 bits per row and head, or 55 64-byte slots. One possible layout uses 257 first-axis weight slots, 64×5 band entries, at most 32×5 double-word output accumulators, two slots for ray flags, one for the current schedule and 55 for indexing. These total 955 of 1,024 slots, leaving 69 for scalar arithmetic and temporaries. Band row coordinates are implicit. Witness checks run after releasing band storage. A packed dictionary of at most 2,048 entries, each using 13 projected-key bits and four 20-bit sums, fits in 384 slots. A full-key witness needs at most 416 and precedes the contractions. The ROM, raw store and 31 output slots are reserved separately. Python objects are host instrumentation. No physical 64 KiB Python footprint is asserted.

## Replay

From this directory on the tested Linux host, sequentially run

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS bounds.py
taskset -c 1 python3 -IBS certify_boundary.py
taskset -c 1 python3 -IBS -O controls.py
taskset -c 1 python3 -IBS controls.py --full
```

The full replay passed 13,756 checks in 17.99 wall seconds. It compares all 544 queries on a synthetic dense store plus 107 targeted cases. It independently contracts the Q688 products by direct rows, checks the projected witness mask and unnormalized enclosure against the two-dimensional referee, verifies all gate corners, and checks the complete tariff by formula. Of 651 test events, 637 delivered, 11 excluded every BF16 vector and three remained unresolved. The deliberately difficult cases preclude interpreting these counts as a population rate. The optimized replay sampled every sixteenth dense query plus the same targeted cases and passed 8,112 checks.

The fixed ROM was built in 0.009 CPU seconds. The median dense seal took 0.587 CPU seconds over the original, repeated and reversed rows. The direct center-only baseline on the same rows took 2.108 CPU seconds. The three sealed stores and accounting dictionaries agreed. These are separate host measurements, with no claim about native speedup. No scored challenge inputs or outputs were accessed.

`boundary.py` uses decimal arithmetic to choose synthetic rows near the threshold. `certify_boundary.py` independently encloses their true offsets with directed integer Padé bounds. `boundary_certificates.json` gives outward endpoints in units of 10⁻²⁰. The requested zero offset remained slightly below zero, so it does not test exact equality.

### Development record

An initial prototype used a literal schedule in memory and decoded the mass exponent bias outside the numerical kernel. It sealed a constant input in 0.18 CPU seconds and a first dense example in 0.47. The frozen version stores the plan in the public ROM, meters the exponent addition and counts the additional preprocessing. Only the final receipts are used above. All three near-boundary HOLDs and all 119 deliberately underfunded read attempts remain in the test accounting.

