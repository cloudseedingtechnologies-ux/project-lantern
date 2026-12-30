# Verifier notes and proof boundaries

The producer builds a fixed complete binary tree over final scalar keys. One new 128-token leaf merges with its left neighbor whenever it closes a pair. Children always cover disjoint aligned ranges. The packed tree is an append construction at a known power-of-two length. Arbitrary online eviction and prefix updates have not been tested. A sealed, correctly bound root and physical raw data are premises of an online proof. The separate re-encoders and manifest check these premises on the experiment, outside the online tariff. A malicious sealer model is outside scope.

### Common exact condition

\(k_i,v_i\) are stored integers. With \(x_i=qk_i/512,\ w_i=\exp x_i\), define \(D=\sum w_i,\ N=\sum w_i v_i,\ y=N/(128D)\). Every gate uses the actual four finite BF16 words, decoded as \(Z_h 2^{-133}\). The proposal rounds the joint midpoint quotient to nearest even, clamped to the physical unit range. This is a candidate selection rule. No claim that the word is nearest to the exact target is needed.

Expand the desired inequality \(100\|N-128Dz\|^2\le\|N\|^2\). Multiply the resulting quadratic by 99 and complete the square to obtain the gate on page 5. For fixed \(d>0\), the worst squared left side chooses the larger of two endpoints independently on every coordinate. For fixed \(N\), the unsquared norm minus the affine radius is convex in d. Hence both d endpoints suffice. Equivalently the original quadratic is separately convex. Failure only rejects the box test for that candidate. If the exact target is zero the rule admits only zero. The integer comparison uses no norm floor, floating allowance, or epsilon adjustment.

The online weight table evaluates signed Taylor polynomials to degree 80 by outward Horner in Q160. For \(|x|\le4\) the absolute tail is at most \(55\cdot 4^{81}/81!<2^{-160}\). Subtract and add one last unit, then require both endpoints to have the same Q128 floor. Store the floor in 17 bytes. Add one Q128 unit for the upper endpoint, except at zero. Control tests compare every entry to a different range-reduced enclosure. The physical reader needs no query-time exponent division beyond accessing this signed grid. All other integer divisions, including rounded proposals, are charged.

### Three summaries

A uses a chord through the observed minimum and maximum key and a supporting tangent near the key mean. For chord error \(r=C-f\), bound each error by \(q^2(k-l)(h-k)/(2\cdot512^2)\) times min and max f on the interval. Aggregate the scalar quadratic using second moments. Intersect value extrema times the total error with the centered covariance estimate in widths.md. Equal endpoints give direct weights.

B evaluates the finite Newton expansion on seven or eight fixed knots. The unobserved factor multiplying \(P_{m+1}(k)\) is a divided difference. Its monotonicity and signed endpoint formula are on the equation sheet and in widths.md. The polynomial coefficient intervals are built from outward forward differences. The remainder is bounded at both physical endpoints, with signed coefficients selected for each residual bucket. For a knot, the product is zero. Interval arithmetic may lose dependence between these terms but remains enclosing. B0 only changes the bound to the global derivative envelope.

C assigns each tick to the closest knot, breaking ties upward. In each bin let \(d=k-g\). Taylor's theorem gives
\[
 f(k)=f(g)(1+qd/512)+r,\qquad
 f_{\min}\frac{q^2d^2}{2\cdot512^2}\le r\le
 f_{\max}\frac{q^2d^2}{2\cdot512^2}.
\]
Take both exponential endpoints over the whole bin including extreme tails. Stored first moments integrate the linear part with signed values. Multiply the total residual interval by each coordinate's observed extrema, using both signs. B and C can prove all keys equal from \(n\sum k^2=(\sum k)^2\). Handle that case directly. G adds only same-key grouping while sealing. Page means alone would not justify such grouping.

Every update maintains a disjoint frontier total by subtracting the exact previous endpoint contribution from that endpoint sum. This is bookkeeping, not interval subtraction of two random variables. The current tight box is a separate intersection across all valid frontiers. Only the un-intersected sum is updated by replacement. The data operator must preserve the same query, raw rows, interval, root and end offset.

### Cost and storage limits

All primary queries allocate the same logical 171,665 bytes including a full raw store, table, metadata and scratch. Prescribed packed payloads occupy 188, 440/500 and 448/512 bytes before padding. Padding is charged. A2 uses 376 bytes. There is no claim of optimal bit packing. Scaling up the number of nodes would require charging additional state. The independent width envelope tests up to \(2^{20}\) terms. The scored tree uses 2,048 tokens. The integer widths do not establish a measured RAM or cache bound for CPython. No independent monitor measured intermediate physical allocations. The work credits are stated in RULES.md. Filtering eligible dictionary entries, control logic, serialization, verification of tree construction and transcript generation sit outside those credits.

The source carries 21 or 22 divisions per root decision for B on the primary panel, or 8,256 total. Lookups, attempted gate work, read bytes and raw-open work are tracked individually. Input and tree reads exclude table traffic, which is separate. Dense completion counts fresh reads on each unresolved query. Table generation and builds are reported separately. Host clocks cover serial loops within each run, with possible shared executor contention. The full-run wall record includes auditing and trace compression and ends before writing local timing metadata. No production latency, speedup or externally observed timestamp is inferred.

Sealing performs one raw pass and 15 merges per tree. The full A state has 15 distinct second products per row. B's leaf code uses \(6(m+1)+5\) products per token counting multiplication by one. C uses 6 plus bin selection. Internal merges use 21 sums and 10 extrema for A, \(5(m+3)\) sums for B and \(11(m+1)\) sums plus \(8(m+1)\) extrema for C. G first adds five fields per token, scans 257 possible keys per page and applies B's product count per occupied page-key group. Across the primary, stress and confirmation panels it saw 60,712, 25,606 and 40,401 occupied groups respectively. The shared finite alphabet is crucial. Arbitrary floating keys may have few exact repetitions. No claim of equal setup cost follows from matching the online budgets.
