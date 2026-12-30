# Joint-centroid review for Carbon

**Verdict.** Retain the fixed-weight optimum and the independent interval-box principle. Correct the strict-improvement claim in Wave 142.1 report 417, §3.1, Regime III. The correction affects the claimed amount of tightening. It does not overturn the four-row 11/4 result or establish a router error.

## A two-row exact witness

Take sorted weights (2, 1), r = ρ = 1 and δ = 1/4. This lies strictly inside the proposed wedge. The scalar rows (1, −1/2) have mean 1/4 and deviations ±3/4. For every feasible pair,

    2x₁ + x₂ = x₁ + 2μ ≤ 1 + 2(1/4) = 3/2.

The same upper bound uses only the row and mean caps. The joint optimum and Φ₁ both equal 3/2. Φ₂, with only the mean and deviation caps, equals 7/4. Thus unequal positive weights alone do not guarantee strict improvement. Scaling both weights by 1/3 gives a normalized example.

## Corrected test for strict improvement

Use the report’s notation, with a the upper coordinate bound and b the lower. For nonnegative descending weights w, project along the weighted sum. Scalar feasibility suffices because any scalar solution lifts to collinear vectors. When raising the mean from t₁ to t₂, first lift every coordinate below b(t₂) to that floor. Each lift is at most t₂ − t₁, so the budget suffices. Distribute any surplus up to a(t₂), which is at least t₂. This proves monotonicity and justifies t = min(δ, r).

At that mean the maximum prefix sum for the first j coordinates is

    Hⱼ = min(j a, m t − (m−j)b).
    Φ = m t wₘ + Σⱼ₌₁…ₘ₋₁ (wⱼ − wⱼ₊₁) Hⱼ.

A single greedy fill reaches all prefix maxima simultaneously. The second identity follows by summation by parts and handles zero width directly. For Φ₁ use t = min(δ,r) and [−r,r]. For Φ₂ use t = δ and [δ−ρ,δ+ρ].

For 0 < δ < r and r−δ < ρ < r+δ, the joint prefix is the lesser of j r and j δ + (m−j)ρ. They meet at C = mρ/(r−δ+ρ). For j strictly above C the Φ₁ prefix is larger. For j strictly below C the Φ₂ prefix is larger. At equality all three prefixes coincide. Since every weight drop is nonnegative, the joint optimum is strictly smaller than both separate optima **if and only if there is at least one strict drop on each side of C**. A drop at C contributes no gain. At δ ≥ r the constant vector with all entries r attains Φ₁ for every ρ.

The four-row benchmark sorted as (2,1,1,0) has drops at 1 and 3 bracketing C = 16/7. Its joint value is 11/4, both separate bounds equal 3, and the discrete scalar ternary optimum is 2.

## Interval weights and implementation checks

For independent nonnegative intervals define hᵢ(x) = max(lᵢ x, uᵢ x). This convex objective summed over coordinates has a maximizing vertex of the fixed-mean slice. All but at most one coordinate are endpoints. Sort the gains hᵢ(a) − hᵢ(b) once. For each possible fractional coordinate, take the best k gains excluding its own, substituting the next-best gain when necessary. This gives O(m log m) arithmetic operations. The attached exact rational code compares this construction to every weight corner on small cases.

For weights tied together by an exact sum or another relation, treating the independent box as a relaxation provides an upper bound. Equality needs a separate argument. For example, with r = δ = 1 and two weights in [0,1], the independent box permits total 2 while the normalized pair permits only 1.

- Replace the unconditional phase flag in 415/416 with tests for ties, strict gains, endpoint cases and δ ≥ r. Preserve the archived receipt.
- Align the control labels in 417 §3.2 with 413. Control 16 covers the all-upper trap, 17 the asymmetric box, 18 the ternary lattice, and 19 the 128-row fixed case.
- Check outward containment separately from tightness. In 413 the interval pivot count is estimated in binary64 with nearby candidate counts. Require an enclosed or exact integer count and a conservative fallback when unresolved. Compare the actual outward bound against exact rational inputs without subtracting a tolerance from the reference. Retain tests for nearly coincident endpoints and integer pivot boundaries.
- Keep the arithmetic width statement precise. For unsigned 192-bit sums and terms at most 2¹¹², the largest universally supported number of terms is 2⁸⁰−1. Actual int-sized sequence lengths are far smaller.

## Reproduction

Run `python3 -IBS centroid.py`. The standalone checks cover 4,410 rational fixed-weight cases including 1,114 strict improvements, and 875 interval boxes checked against exhaustive weight corners. These are independent mathematical checks. The Carbon native implementation was reviewed as text only.
