# A directional sweep for many pages

**Result.** When the relevant center vectors lie in a plane, at most 2n + 2 endpoint assignments suffice for an exact decision with n uncertain masses. The ball errors themselves can live in all 64 dimensions. With a certified charge for projection error, a pass also works for full-rank data. An inconclusive projection should trigger another test.

## Why only a few assignments matter

For each row (xᵢ, tᵢ, Lᵢ, Uᵢ) let the unknown mass mᵢ vary independently in [Lᵢ, Uᵢ], with Lᵢ ≥ 0 and Σ Lᵢ > 0. Fold the fixed lower contributions into b = Σ Lᵢ xᵢ and c = Σ Lᵢ tᵢ. Let (vᵢ, sᵢ) = (Uᵢ−Lᵢ)(xᵢ, tᵢ) for each of the n uncertain rows. Include all active contributions. Assume the span of b and the vᵢ has rank at most two. The target maximum is

    M = max_{0 ≤ pᵢ ≤ 1}  ‖b + Σ pᵢvᵢ‖ + c + Σ pᵢsᵢ.

Safety requires M ≤ 0. In rank two, write the norm as the largest dot product against a unit direction u in that plane. Exchanging two maxima over compact sets yields

    M = max_u [u·b + c + Σ max(0, u·vᵢ + sᵢ)].

The expression u·vᵢ + sᵢ is constant or has at most two zeros around the circle. On each open arc between sign changes, choose pᵢ = 1 for positive coefficients and zero otherwise. **Evaluate that assignment's full norm plus offset**, not just its projection at the direction sampled. No assignment can exceed M. At a maximizing direction, one adjacent arc's assignment attains M because tied coefficients there contribute zero either way. This argument also covers isolated tangencies, simultaneous crossings and the seams of two semicircles. Identically zero terms can always choose zero.

Each semicircle starts with one assignment. Each switch event flips only the corresponding page or tied set. At most 2n + 2 evaluations suffice, counting possible duplicate patterns. Sorting costs O(n log n) algebraic comparisons, with O(Dn) vector work in dimension D. This counts arithmetic operations, not bit complexity or measured serving latency. Rank one only needs the two orientations. Rank zero only needs a scalar maximum.

## Exact implementation

The integer reference clears no denominators implicitly. Scale every (x,t) by a common positive factor and every (L,U) by a common positive factor to encode rational inputs. The score scales by their product and the sign is preserved. Return values represent M = sqrt(norm2) + offset in these scaled units. Comparisons check offset ≤ 0 before comparing norm2 with offset².

Use integer orthogonal vectors A, B spanning the plane. The code constructs them by exact orthogonalization and rejects higher rank. Each open semicircle uses u = ±(A+rB)/‖A+rB‖, for real r. Write a = ±A·vᵢ and b′ = ±B·vᵢ, with the same sign. A switch occurs where

    a + b′r + sᵢ sqrt(‖A‖²+‖B‖²r²) = 0.

For sᵢ = 0, solve the linear equation. Otherwise square, retain simple roots with the original sign, and ignore tangencies. The squared polynomial cannot vanish identically for nonzero sᵢ because a squared linear function cannot equal a positive definite quadratic on the entire line. To sort two roots, compare a rational plus two signed square roots by squaring only quantities with known signs. Group exactly equal events before scoring. No floating-point angle, tolerance, or nearest-rounded root enters the decision.

## Full-rank transfer

Choose planar surrogates wᵢ and valid upper bounds εᵢ ≥ ‖xᵢ−wᵢ‖. For every mass assignment,

    ‖Σ mᵢ xᵢ‖ + Σ mᵢ tᵢ ≤ ‖Σ mᵢ wᵢ‖ + Σ mᵢ(tᵢ + εᵢ).

Run the sweep on the right. The plane may be selected heuristically provided every bound is checked, including active contributions. A tighter option for fixed parts is to project the aggregate b once and charge its single residual. Truncating directions without a charge can fail even in three coordinates. Take a fixed scalar −10 and three unit-interval vectors (6,0,1), (0,8,0) and (0,0,1), with zero offsets. A projection onto the first two coordinates passes at equality. The true all-upper vector has norm √104 > 10. Charging the discarded components blocks that pass.

## Synthetic checks

Run from this directory with standard Python.

    python3 -IBS check_planar.py | cmp - planar.json

- The full original grid had 65,610 ordered cases. The sweep recovered all 532 previously held safe cases, matched the direct corner gate on every row, and accepted 40,564 total.
- Eight degenerate or near-tied examples and 800 seeded cases compared the maximum itself against exhaustive vertices using a separate integer-root interval comparison. Six invalid or unsupported inputs were rejected.
- For 256 uncertain pages in 64D, seed 531, the planar case uses 504 evaluations at each tested boundary mass. Active mass 396 gives √1267773568 − 35536 > 0. Mass 397 gives √1267882304 − 35616 < 0. The boundary was found by bisection, as each extra unit of active mass increases the vector norm by at most 8 and decreases the offset by 80. The prior split gate declines at 397. For [0,1] each scalar penalty is at least (‖xᵢ‖ + tᵢ)/2 by averaging its endpoint expressions and applying the triangle inequality. Even rounding every norm down to an integer gives a summed lower bound of 46,272, above the active credit of 31,760.
- For a full-rank perturbation, scale all vectors and offsets by 16. On zero-based pages i = 0 through 61 add eᵢ − e_{62+(i mod 2)}. These 62 independent errors are orthogonal to both original axes, the constant and alternating vectors. The last two pages still span the plane, so the new centers span 64 dimensions. Each affected norm increases or stays unchanged. The old gate still declines. Charge 2 ≥ √2 to each of those 62 offsets for the surrogate calculation. The resulting upper bound √324577869824 − 569792 is negative after 506 evaluations at mass 397.

The large examples use the proved sweep logic and are not independently enumerated. They are synthetic constructions, not empirical estimates of useful rank, real trace coverage or speed. The reference assumes sound scaled inputs and a positive denominator. Production must also certify centers, mass intervals and scalar charges against the actual returned bytes.
