# Independent scalar audit for Lantern v2.6

Use `python3 -IBS ref26.py` for standalone controls. The paired experiment calls `Ref(rows).check(q,z)` on each reader trace. The module imports only the Python standard library. It never consumes a candidate exponential table, packed summary, polynomial evaluator or BF16 gate. This is an offline check with unbounded integer arithmetic, outside the query budget. It verifies the supplied physical row values and numerical traces. Pairing with the correct row hash and enforcing budgets and seal integrity remain separate checks in the driver.

## Targets from physical rows

Each of the 2,048 rows contains a scalar key tick and four value ticks. For query tick q, let w(k) = exp(kq/512), D = Σw(k), and N = Σw(k)v, where v is the vector **in integer ticks**. The target is y = N/(128D). Group the physical inputs by key with exact signed sums, including zero-sum groups in D. All five saved endpoint pairs are compared to D and the four unnormalized N entries after accounting for the supplied positive integer scale.

For t = kq, the reduced argument t/65,536 has magnitude at most 1/32. Compute the degree-96 exponential polynomial exactly with denominator 96! × 2¹⁵³⁶. The absolute tail is bounded by 2/(97! × 32⁹⁷), smaller than 2⁻⁷⁶⁸. Round outwards on the 768-bit fractional grid, add one unit of safety to each endpoint and square seven times with outward rounding to recover w(k). The zero argument is exact. Interval summation first cancels physical coefficients sharing the same key. This preserves exact zeros that would otherwise be lost by independent rounding.

## Proposal and verdict

Decode each word as an integer Z in units 2⁻¹³³. Enumerate the nonnegative unit BF16 lattice independently by significand and shift. Check the candidate against its immediate neighbors at the ratio of the two box midpoints clipped to the unit range. At equality the even word wins. Signed zeros stand for the same real number. This condition tests rounding of the proposed midpoint, without claiming nearest rounding of the real target.

A box whose lower denominator is nonpositive must produce an empty, rejected proposal. Otherwise every one of its 32 corners (d,n) is tested by the inclusive integer rule

    100 Σ (2¹²⁶ nᵢ − d Zᵢ)² ≤ 2²⁵² Σ nᵢ² .

For fixed d the difference of the two sides is convex in each numerator. For fixed numerators it is convex in d. Successive one-dimensional interpolation justifies corner testing. The verdict must match exactly, including unsuccessful attempts. The delivered vector must be the accepted proposal and later attempts are disallowed.

Independently regroup the physical residual coefficients 2¹²⁶ vᵢ − Zᵢ by key. Sum componentwise upper bounds on squared residual, divide by a lower bound on 2²⁵²‖N‖², then take the square root rounded up to units of 10⁻¹⁵. If this conservative bound straddles 1/10, maximize the squared ratio at the corners of the independently computed physical enclosure. For a candidate maximum no larger than 1/100, the same separate convexity argument applies to that comparison. The final check always uses integer cross-products. The field `upper_ppq` holds the integer ceiling. The field `upper` is for decimal display. For provable zero signal only exact zero is admissible and the reported bound is zero by convention.

## Refusals

Enclose each coordinate of 2¹³³ y with a common denominator DₗDₕ in the integer reference scale. Measure each coordinate interval's distance to the BF16 lattice. Restricting to [−1,1] suffices because the true answer is a weighted average of values there and projecting a larger BF16 magnitude to one cannot increase the error. If 100 times the sum of squared minimum distances strictly exceeds the upper bound on squared signal, every BF16 answer fails. This includes tiny off-axis and mixed-axis values. A false `impossible` flag alone establishes nothing about feasibility. The check aborts on a signal indistinguishable from zero unless all per-key numerator coefficients are exactly zero.

## Checks before the fresh draw

The standalone controls include exact equality and a failing wider box, ties to signed zero, six positive/negative reciprocal brackets, four subnormal directions and nine invalid records or proposals. A historical smoke check used all 3,472 v2.5 weighted-reader requests. It verified 3,411 root successes, 45 detail successes and 16 impossible holds, including 272 exact-zero targets among the successes. Those historical requests are outside the fresh score.
