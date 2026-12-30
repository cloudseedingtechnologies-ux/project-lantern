# A common vector for finite scenarios

Let the visible information permit possible exact outputs y₁,…,yₙ in Rᴰ. All must be covered by the same returned vector z. For a relative tolerance 0 ≤ t < 1 write d = 1 − t² and define

    fᵢ(z) = ||z − yᵢ||² − t² ||yᵢ||²
    F(z) = maxᵢ fᵢ(z).

This uses a squared **margin** at a fixed tolerance. Minimizing the margin solves the feasibility question. It need not minimize the worst relative ratio. Bisection on t can bracket the minimum feasible tolerance. The original inequality forces z = 0 when any yᵢ = 0, so a mixed zero and nonzero set is infeasible.

## Exact certificates

For any nonnegative p summing to one, put m = Σ pᵢ yᵢ. Completing the square gives

    F(z) ≥ Σ pᵢ fᵢ(z) = ||z−m||² + L(p),
    L(p) = d Σ pᵢ ||yᵢ||² − ||m||².

A positive L rules out every real output. A nonpositive F certifies the specific z, including any representable z checked after rounding. A gap straddling zero is inconclusive.

In fact min F = max L. The continuous coercive F attains its minimum at a unique z* since all fᵢ share the same strictly convex quadratic term. If z* were outside the convex hull of the active yᵢ, let q be its nearest point in that hull. Moving a small step toward q strictly decreases every active fᵢ by the projection inequality. The finitely many inactive terms remain below the old maximum by continuity. This contradicts optimality. Thus z* is the mean of active points under some p. Averaging the active scores gives F(z*) = L(p). By removing affine dependencies one can retain at most D+1 active points with positive weights, hence at most 65 in D=64.

The reference solver enumerates affinely independent supports. Fix a support anchor y₀ with offsets vⱼ = yⱼ − y₀ and write z = y₀ + Σ βⱼ vⱼ. Equating each score with the anchor's gives

    (VᵀV)β = [d ||vⱼ||²/2 − t²〈vⱼ,y₀〉]ⱼ.

Keep nonnegative weights, including the anchor weight 1−Σ βⱼ. A matching lower and upper bound proves the solution. For large n, generate candidate supports separately and use bounds() for a cheap independent check. Evaluating upper and lower bounds costs O(nD) arithmetic operations. Enumeration can be exponential.

For fixed z, f is convex in y because d ≥ 0. The same upper bound therefore covers the convex hull. A covering test on a larger outer set remains sufficient for the true set. A positive lower bound from impossible outer points only rules out the larger set. For a sound impossibility claim, use points in the true set or its known convex hull.

## Reproducible synthetic fixture

Run `python3 -IBS finite.py` with Python 3.10 or newer. There are two equally weighted tokens with zero logits, one visible vector c·1 and one hidden vector c·1 + 20eᵢ. The visible summary guarantees exactly one high component, with location unknown. Each possible output is c·1 + 10eᵢ. All inputs are BF16 representable. The 64 outputs span a 63-dimensional affine space. There is no claim that existing Lantern headers store this particular summary.

At t = 1/10 and c = 9 all pairs pass by symmetry. Yet three points already give a strictly positive uniform dual witness 902/75. At c = 49/4 each exact output has squared norm 9,949. The retained vector's squared error 100 exceeds the allowance 99.49. The common BF16 output (99/8)·1 has squared error 98.5 for every location and passes. A box forgetting the single-high constraint contains two impossible endpoints c·1 and (c+10)·1 whose dual witness is positive. This demonstrates the value of preserving correlations when the summary supports them.
