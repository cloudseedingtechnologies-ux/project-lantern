# An independent audit of the public Q250 pairs

**All 8,224 signed addresses reproduce the requested floors.** Sorting by the positive product magnitude leaves 956 pairs. Even changing the order of multiplication is safe on this grid for the specified same-sign construction. Lowering precision too far or using extra addresses can change a floor by one. These are scalar arithmetic results. They do not establish throughput, final BF16 accuracy, or behavior on model data.

Run from this directory on a CPU with Python 3.12 or 3.13 and the standard library.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

The receipt was identical on Cloud Debian 13, CPython 3.12.14 and 3.13.5, using one low-priority CPU. The verifier uses arbitrary-precision integers offline. Its inputs are the scalar grid and the public definitions. It imports no reader or query generator, opens no research data and uses no random numbers. A prior design review informed the specification. No challenge cases, results or query orders were consulted.

## Byte contract

Let m range from 1 to 16 and k from 1 to 128. Define A as the sorted set of all m k products. Let W(x) be floor(2^250 exp(x/512)). Each row of the table is the two unsigned little-endian 32-byte values W(x), W(−x), positive argument first. Store rows in increasing x order. A signed request uses the first value for like signs and the second for opposite signs. Key zero has value 2^250 and needs no table slot.

The directory has one row per m. Each row packs the zero-based ranks of m k in A for k increasing from 1 to 128. Ten-bit fields run from least to most significant bit, low byte first. The independent encoder packs consecutive groups of four in five bytes. The decoder uses a two-byte window. Each Q656 step is an unsigned little-endian 83-byte integer.

| Component | Bytes | SHA-256 |
|---|---:|---|
| Pairs | 61,184 | 782c01e3fc2998aafb2bae692847d80b9b342cda7e49ce9e0b03f05c94699924 |
| Directory | 2,560 | e664a9aee6bda0fd662615fa09b946e20037e4db18e87a464f94ff7f7d7308d2 |
| Steps | 1,328 | 9dc08e7d4dbb22f3e23b2cb232256c31da883f81028fb7f7caaffb85f02f5332 |
| Combined | 65,072 | See receipt for two possible concatenation orders |

This leaves 4,577 bytes of the 69,649-byte public allowance. The most positive floor fits 256 bits. A changed step, a damaged pair, reversed orientation, a changed directory and truncation are included among eight negative controls. The verifier checks every address even when the changed value would have no effect on a final vector. This comparison requires a trusted specification and authenticated reference data.

## Exact reference

For integer x in [0,2048] and L = 184, evaluate the Taylor polynomial of exp(x/512) with a single exact integer numerator and denominator. Start n = d = 1. For j from L down to 1, set d to 512 j d and then n to d + x n. The resulting denominator is 512^L L!. After multiplying both by 512(L+1), add 2 x^(L+1) only to the upper numerator. The first omitted term is x^(L+1) over the new denominator. Further term ratios are at most 4/(L+2) < 1/2. This proves the closed positive enclosure. For the negative exponential invert the endpoints and exchange them. Floor the lower and upper scaled rational endpoints separately and require equality.

This calculation gives the public Q250 floors directly. It also verifies all sixteen Q656 positive step floors against an implementation of the inherited Q668 ladder with unrestricted reference products. For the low readers use K = 2^274. The positive root at m is a = floor(K exp(m/512)). The negative root is floor(K²/(a+1)). A multiplication of two powers takes the floor after division by K. Test two independent schedules for each root, one with a single additional root per step and one with floor and ceiling halves. The underlying Q274 integers differ at 3,758 of 4,096 nonzero positions before sign reversal. All differences disappear after discarding 24 bits. Reindex the decoded bytes and compare to the rational floors for all signed addresses including zero.

## Any same-sign addition tree

A leaf has exponent magnitude m in 1 through 16. Every internal node sums its positive integer child magnitudes. The sign of every leaf in a tree is the same. An internal product is divided by K and rounded down. A shared graph can be expanded as a tree for this proof. Let x be its final magnitude. In unscaled real units all nodes are positive lower estimates.

For a positive tree each leaf has relative loss less than 1/K. Combining two estimates adds at most the sum of their relative losses. Downward rounding contributes less than 1/K more because the true product is at least one. A tree of at most x leaves therefore loses less than (2x−1) exp(x/512) in Q274 integer units.

For a negative leaf, writing y = K exp(m/512), the distance from K²/y to K²/(a+1) is at most K²/[y(a+1)] < 1. One more integer unit covers the floor. For two factors in [0,1] the absolute product error is at most the sum of the absolute factor errors. A negative tree loses less than 3x−1 in Q274 integer units.

Subtract these loss bounds and the scaled Q250 floor boundary from the lower enclosure. In the positive case the algebraic factor is K−(2x−1), so the lower endpoint is valid throughout. For the 956 legal final magnitudes the smallest remaining integer margins are 17,940 at +520 and 5,234 at −1,133. Thus every such tree recovers W at these final magnitudes. This holds even if an intermediate magnitude is outside A. It does not permit combining positive and negative leaves in one tree or replacing the high-precision walk.

### Tight guard count for this family

For a chosen internal fraction width g define M(1) by the corresponding root. For t increasing from 2 through 2,048, take the smallest of the direct root when t ≤16 and every floor(M(i) M(t−i) / 2^g) for 1 ≤ i ≤ floor(t/2). Integer multiplication and downward rounding are monotone on nonnegative inputs. Independent minimizing subtrees attain this bound, so this recurrence gives the exact minimum over the permitted trees. Every tree is a lower estimate. If even that minimum gives the desired Q250 floor, every tree does.

* At **273 fraction bits** all supported products pass for both signs. At 272, **+1,736 = 14 × 124** can come out one Q250 unit low. The increasing-product first-factorization schedule below itself exhibits the error. That positive tree uses only the unit leaf. Reducing the precision of that same positive tree cannot improve any positive normalized node, by nested dyadic floors and monotonicity. This proves 273 is the minimum common precision for correctness of every tree in this family, without asserting that every individual method needs 273.
* For negative trees alone, 270 passes and 269 admits errors at −946 and −1,133. Negative root floors are also monotone under precision increase because (a+1)/2^g is a nonincreasing upper estimate, then inversion and a finer downward floor cannot reduce the result.
* At 274, extending the requested grid to all magnitudes through 2,048 permits one-unit errors at +1,346, +1,765, +1,844 and +1,892. For +1,346 repeated multiplication by the unit positive root already fails. These magnitudes are excluded by the original input domain. Smaller guard counts and extended grids are separate probes.

## Startup accounting

For each x in increasing order use its first representation x = m k with m increasing. For x > 1 split into m floor(k/2) and m ceil(k/2). A representation with k = 1 can be first only for x = 1. The last-representation comparison splits m instead when k = 1 and x > 1. Each parent is itself a product and is at most 1,024. Both orderings give identical final bytes. The first ordering has 470 distinct parent magnitudes. The other has 442. Caching all 687 available magnitudes at or below 1,024 is sufficient for both.

| Arithmetic | Credits |
|---|---:|
| Inherited steps and fixed scales | 1,316 |
| First step lookup | 4 |
| Wide shift, increment and wide floor division | 14 |
| Two signs × 955 products followed by fixed-point shifts | 13,370 |
| Two extractions × 956 | 1,912 |
| **Numerical startup with fixed schedule** | **16,616** |
| Optional complete arithmetic construction of that first schedule | 18,020 |
| **Including recomputing the schedule** | **34,636** |

All powers lie below 2^280. Products are below 2^560. Each child exceeds 2^268, so the combined input bit length exceeds 511. The product itself exceeds 2^536. Hence each multiply costs 2+2 and each result shift 1+2. Each final extraction costs one. The raw step floor and the fixed 2^548 numerator both require wide operations. These counts assume the named Q656 constants and fixed scales, fixed bit-field wiring, structural indexing, sequential stores and loop traversal under the Demand tariff.

The alternate planning charge in schedule_cost multiplies q and k to mark the first representation, builds both child magnitudes, scans the magnitude array once to assign sorted ranks and emits directory ranks in a second pass over q and k. It charges 5,051 multiplies, 5,052 comparisons, 955 shifts, 955 subtractions and 956 increments. The no-parent entry at x = 1 is structural. No hidden numerical sort is required. If a producer uses another construction or charges lookups for its control schedule, it must state its own charges.

A packed planning phase can hold a byte mark, four bytes of links and two bytes of rank for each of 2,049 addresses, 955 pairs of two-byte rank references and 64 working slots of 128 bytes. That gives 26,355 bytes. After releasing the planning arrays, the same schedule, 687 pairs of 35-byte powers, 64 working slots and 147 input/output bytes total 60,249 bytes. Packed constants are emitted in place into the public region. The two-phase peak fits 65,536 working bytes. These are logical layouts. CPython objects and the unrestricted audit cache are outside that packed budget.

## Query accounting sensitivities

Let M count occupied nonzero magnitudes ignoring key sign and J count signed keys including zero when present. One design reads the complete 160-byte directory row as two 80-byte chunks and fetches M signed pairs, one 64-byte ROM item each. The incremental cost at four credits per public item is 8+4M with 160+64M bytes read. At full occupancy this is 520 credits and 8,352 bytes. A more pessimistic model charges a directory lookup and a signed weight fetch for every nonzero key even when the magnitude repeats. It costs up to 2,048 credits at full occupancy. Separately charge any 83-byte step and all addressing operations deemed numerical. The original dense low generation after obtaining its step costs 14+7·254+257 = 2,049. Comparing partial bills alone does not give a complete reader comparison.

A simple packed low workspace needs 257×32 bytes for powers, 160 bytes of directory and a 64-byte pair. Those 8,448 bytes may be retired before building a high walk. Neither lookup charging convention measures the cost of moving data on hardware. The pair verifier does not assume zero-price memory traffic or check the complete packet decoder.

## Separate exploratory options

**Remove the directory by exact inversion.** Let S = 2^250 and p = W(x) for x positive. The true negative scaled weight lies between S²/(p+1) and S²/p. Their separation S²/[p(p+1)] is below one. Therefore floor(S²/p) − W(−x) is a single bit. It equals one on 96 of 956 products. Store p and that correction in 33 bytes. Filling all x addresses 1 through 2,048 with zero for unsupported slots needs 68,912 bytes including steps and no directory. Retaining a directory and storing only 956 records needs 35,436 bytes. Reconstructing a needed negative costs an eight-credit divide and a one-credit subtraction, with a 501-bit numerator. Generating the flags from completed pairs costs another 8,604 once if streamed during initialization. A changed flag demonstrably changes the decoded value. Never address an unsupported zero-filled record.

**Keep both signs with a smaller directory.** Write x−1 = 128j+t. In block zero rank equals t. For the other 15 blocks the verifier gives explicit 17-bit bases and 7-bit slopes. Predict floor((base+slope·t)/128). The exact rank exceeds this by 0, 1, 2 or 3 on 249, 342, 304 or 61 products, respectively. A 45-byte header and sixteen rows of 128 two-bit corrections give 557 bytes. Replicating the header per row allows a contiguous 77-byte read at 1,232 bytes total. Rebuilding a rank then costs up to five arithmetic credits per magnitude for multiply, add, shift and adjustment, before any extra charge for address arithmetic. The constants were selected by inspection and a small integer search. The verifier checks all entries without charging an implementation for that offline search. This is a storage trade, with no speed or cold-cost claim.

## Development history

The pilots folder preserves the first verifier, the exploratory extension and the version before adding the explicit planner. An exploratory guard expression initially had a mismatched parenthesis and stopped before evaluation. It was corrected and replaced with the independent integer checks above. Only the top-level check.py and receipt.json define the final replay. No software or personal definitions were changed outside this private review.
