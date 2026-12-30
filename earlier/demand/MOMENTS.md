# What can be omitted from the denominator?

At a fixed q, two group arrays with the same per-key signed sums have identical weighted numerators. All nonzero rows can even be kept the same. Moving only zero-valued rows changes the normalization and can change the only correct decision.

## A pair that a count prefix cannot distinguish

In records/contacts, joint39_0 and joint39_1 have the same 257 occupied keys and 266 identical nonzero rows. Their 39 integer count moments Σ d_k kʲ agree for j = 0 through 38. At q = +1, both have the same unique nearest vector of BF16 words 0001 0000 0000 0000. Their true relative errors minus 1/10 lie near −1.63761 × 10⁻⁸³ and +1.11064 × 10⁻⁸³ respectively. Only the first request is feasible. The small reader kit retains both wires. The difference polynomial, exact rational intervals and pure-integer construction are supplied in [bounded](bounded/README.md). A separate interval reader reconstructs the results from raw bytes in contacts.py. Its relative_gap endpoints have denominator 10²³². The independent pair certificate uses its own scale.

Consequently a deterministic reader given only the support, signed sums, absolute sums, nonzero rows, q, the nearest word and those count moments cannot always decide feasibility. It may soundly abstain on both. No claim is made about a different statistic. An exact count histogram breaks this particular obstruction.

An explicit single-active-lane pair at q = +16 matches degrees 0 through 29. Its nearest vector is 0004 0000 0000 0000. Here the order is reversed, with the first request impossible by an excess near 1.02 × 10⁻²⁵ and the second feasible by a margin near 1.74 × 10⁻²⁵. Four independent columns are unnecessary for this effect. The post-reveal probes contain eight pairs and are excluded from both benchmark totals. Every tested full-count reader settled all 16 correctly.

The first construction in mass6/make.py uses a product of 22 differences. Additional recipes keep one active lane. The exploratory searches chose signed integer sums, moved zero-valued rows to center the mass near a 10% contact, then refined the residual with translated integer polynomials. The degree-30 case took a preliminary shift before compensation. Directions were chosen using approximate scores. All final claims use exact checks on concrete physical rows, independent of heuristic search reproducibility. The unsuccessful scans are in controls/linear6*.out. The explicit recipes are sufficient for verification.

## Upper arguments

A difference of two count histograms gives a nonzero integer polynomial of degree at most 256 with coefficient absolute sum at most 4,096. Matching degrees 0 through d−1 forces a zero of order d at 1. The [first argument](mass_peer/README.md) excludes order 46 without an equal-support premise. When both supports agree, Vandermonde independence forces at least 45 shared rows for an order-44 difference. This improves the absolute sum ceiling to 4,006. The [second argument](bounded/README.md) excludes order 44. See also the [shorter prime argument](newton/NEWTON.md). The [third certificate](sharper/README.md) excludes order 43 under equal support. These results place the highest matched degree between 38 and 41 inclusive. Neither endpoint is asserted optimal. Each proof uses mathematical deductions and integer-replayed inequalities. No formal proof assistant was used.

## A diagnostic using actual moments

Instead of judging moment omission from a decimal at the true denominator, moments.py removes the count histogram from the decision procedure. It supplies only a prefix of exact moments and an independently enclosed full signed numerator. This is intentionally a high-precision offline ablation. It gives the numerator an advantage, ignores online charges and uses wider integers than the live receiver. It makes no claim to fit the arithmetic budget.

Set a = |q|/4 ≤ 4 and x = sign(q) k/128. Expand exp(ax) through Taylor degree 200 in first-kind Chebyshev polynomials by

    xʲ = 2⁻ʲ Σᵣ binomial(j,r) T_|j−2r|(x).

All coefficients are nonnegative before the query sign is folded in. The omitted mass from truncating at degree d is at most the sum of the remaining coefficients plus twice the first omitted Taylor term, since |T_j(x)| ≤ 1 and the later term ratios are at most 4/202. Coefficients use the common denominator 8²⁰⁰·200!. The stored moments use 128ʲ T_j(k/128), computed by the integer recurrence B₀=1, B₁=k, Bⱼ=2k Bⱼ₋₁−128² Bⱼ₋₂. These moments span the same polynomials as ordinary count moments through the same degree. The decision receives no higher terms. In a fixed-point sum it floors each retained term and adds one unit per term above. Intersect with [2048/64,2048·64].

For a numerator box T = 2¹²⁶ N and candidate word vector z, test 100 ‖T−zD‖² ≤ ‖T‖². For a positive result take worst coordinate endpoints at each of the two possible mass endpoints. Convexity in the common mass suffices. The norm lower bound uses the nearest point of each signed interval to zero. To exclude every answer, for each coordinate lower-bound its distance to the union of all scaled BF16 grid intervals. The adjacent intervals around the numerator give the minimum. Summing independently relaxes the common mass and remains conservative. Prove the strict reverse only if that lower bound exceeds the upper norm after scaling. Distinguish a valid proposal from a proved nearest one by checking rounding at both ratio endpoints. Ambiguity gives HOLD. Saturation at 1 in the reference search is safe because all true magnitudes are at most 1 and increasing a larger candidate cannot help.

The first diagnostic tried to nest a separate 1,152-bit full-mass interval inside an equally scaled moment interval. On a one-key stream at an extremal argument the independent enclosure was wider. Overlap alone is too weak as an audit. The final comparison uses an independent 1,408-bit direct Taylor calculation through degree 320 with directed reciprocals. It checks containment of its full-mass interval at every tested order. The candidate formula is unchanged. The original attempt is preserved.

| Degree | Signed moment bytes | Fresh HOLD | Prior HOLD | Fresh valid with different signed words |
|---:|---:|---:|---:|---:|
| 8 | 45 | 22 | 306 | 419 |
| 16 | 145 | 0 | 262 | 384 |
| 28 | 401 | 0 | 192 | 384 |
| 38 | 711 | 0 | 100 | 348 |
| 44 | 938 | 0 | 36 | 128 |
| 48 | 1,107 | 0 | 16 | 128 |
| 52 | 1,291 | 0 | 0 | 128 |

The uncompressed signed convention uses 13+7j bits per stored moment, omitting known degree zero. A direct count array needs only 257·12 bits, or 386 bytes. These columns exclude the signed sums in both formats. The byte count is one explicit representation, not an optimal encoding claim. Even when exact moments mathematically determine a histogram, a truncated series may produce an inconclusive interval. The table evaluates the stated test, not all methods that might use the same information.

Each trace character in records/moments/paths.csv or records/momPost/paths.csv corresponds in order to the degree list in evidence.json. Y denotes a valid proposal with signed nearestness proved, w a valid proposal matching the reference without that proof, x a valid but different word vector, N strict impossibility, and ? a HOLD. The order-39 pair first separates in this diagnostic at degree 39. Exact per-key counts provide a compact, direct way to settle these cases.
