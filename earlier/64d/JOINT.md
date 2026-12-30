# Lantern · Finding one representable head output

## The object being optimized

For fixed 0 ≤ t < 1 put d = 1 − t². Let Y contain every true head output consistent with information actually read. Return a **single** finite vector z, cast to the promised format. Require

    F(z) = max over y in Y of [‖z−y‖² − t²‖y‖²] ≤ 0.

This condition includes zero safely. If both zero and a nonzero output are possible, no z can pass. The minimum of this margin answers feasibility at a fixed t. It can be used in bisection on t. It need not minimize the relative error ratio itself. If Y overestimates the uncertainty, a rejection only diagnoses that enclosure. Source data or tighter summaries may admit a solution.

For finite nonzero alternatives the underlying minimax ratio is a weighted Euclidean one-center problem with weights 1/‖y‖. See Kumar and Yıldırım, https://optimization-online.org/2008/02/1902/ for that established setting. The finite-support, grid and enclosure derivations here are separate. No priority claim.

For two nonzero possibilities a,b, t* = ‖a−b‖/(‖a‖+‖b‖). At equality z* = (‖b‖a+‖a‖b)/(‖a‖+‖b‖). This follows by intersection of two closed balls of radii t‖a‖ and t‖b‖. This is already in Lantern V66. In one positive dimension it is the harmonic mean. The pairwise test fails for general sets. FINITE.md proves that up to 65 active points suffice for the continuous optimum in 64D and gives a three-point counterexample to pairwise testing. That support result alone does not solve the rounded problem.

## A box in 64 coordinates

For Y = ∏[lᵢ,hᵢ] take cᵢ = (lᵢ+hᵢ)/2. Maximizing a convex quadratic over each interval independently gives

    F(z) = Σ max{ (zᵢ−lᵢ)²−t²lᵢ², (zᵢ−hᵢ)²−t²hᵢ² }.

For each coordinate the two quadratics meet at d cᵢ if the endpoints differ. The upper-endpoint quadratic dominates to its left and the lower-endpoint quadratic to its right. The continuous minimizer is clip(d cᵢ, lᵢ, hᵢ), including point intervals. Convexity means the best finite BF16 code is one of the two codes bracketing this answer, or the nearest finite extreme at overflow. Compare their actual terms. Sum the 64 chosen terms before testing the sign. The formula needs at most 128 scalar code checks, with no enumeration of the 2⁶⁴ possible corners. See geometry.py.

A two-token attention example uses equal logits and values (27,13) and (27,x), repeated 32 times with independent x ∈ [7,19]. The output box is (27,[10,16]) repeated. For actual BF16 inputs the compatible set can be discrete, but the endpoints suffice. At t = 0.1 the midpoint output fails. The choice (27,12.875) repeated passes, even on the continuous box. See BALL.md for the impossibility of any real scalar times the midpoint and the exact margins.

**Even scaling then rounding cannot reproduce this success.** Deterministic nearest-even rounding yields the same pair in each repetition. At the two ends any passing second coordinate must lie between 16−√9.85 and 10+√8.29. The only BF16 code there is 12.875. The first coordinate must then be within √0.024375 of 27, hence at least 26.875 on the BF16 grid. Scaling (27,13) before casting would require a factor at least 26.8125/27 for the first coordinate and at most 12.90625/13 for the second. The lower limit exceeds the upper one.

## Box and Euclidean ball about the same center

Let y = c+e with |eᵢ| ≤ rᵢ and ‖e‖ ≤ R. Replace R² by min(R², Σrᵢ²). INTERSECTION.md gives the quick continuous feasibility test, its proof and the exact evaluation of a returned z. If the box and ball centers differ, either translate conservatively or use a different solver. Enlarging the smaller side per coordinate loses information.

Here is a finite-grid optimizer for this same intersection. If R=0 minimize ‖z−c‖² directly by nearest rounding. The sweep in joint.py includes this solution. In the remaining proof let R>0. Put u=dc−z and h(u)=max u·e over the error set. An optimizer can attain norm R by filling zero-coefficient directions if needed. Thus

    F(z) = ‖z−c‖² − t²‖c‖² + dR² + 2 h(u).
    2 h(u) = min over v≥0 of [vR² + Σ φᵥ(|uᵢ|,rᵢ)].
    φᵥ(s,r) = max over 0≤b≤r of (2sb − v b²)
            = s²/v                when v>0 and s≤vr
            = 2sr − vr²           otherwise.

The right side bounds the support by adding v(R²−‖e‖²) to the linear objective. Choose bᵢ = min(rᵢ,|uᵢ|/v) to reach norm R with matching signs. If the nonzero coefficients saturate too early take v=0 and fill unused directions. This attains equality. At R=0 a limiting v→∞ may be necessary, hence the separate treatment.

The minima over z and v commute. For a fixed v the choice of a finite output separates by coordinate. Reflect signs to work with c≥0 locally. Minimize

    gᵥ(x) = (x−c)² + φᵥ(|x−dc|,r).

A nonnegative minimizer exists. Values beyond a nearest code to either end of [dc,c] are dominated by a nearer code. Consider adjacent codes x<y with midpoint strictly inside the interval. Write a=|x−dc|, b=|y−dc| and C=(y−x)(2c−x−y). Thus 0≤a<b and C>0. Then

    gᵥ(y) − gᵥ(x) = φᵥ(b,r) − φᵥ(a,r) − C.

For v>0 its derivative is −min(r,b/v)² + min(r,a/v)² ≤ 0. If 2r(b−a)≤C the higher code already wins or ties at zero. Otherwise it takes over once. Solving the two pieces yields the breakpoint

    v = (b²−a²)/C                                if (b²−a²) r ≥ C b,
    v = (p+√(p²−4r²a²))/(2r²),   p=2rb−C        otherwise.

At r=0 use a nearest code to c. At endpoint ties choose the inward code. Strict convexity in x orders the adjacent switches. Sort the breakpoints across coordinates, grouping equal ones. Each is rational plus the square root of a rational, so comparison uses exact sign tests (ball.smaller). Evaluate F of the starting vector and each new vector after a simultaneous switch, by the independent support formula in INTERSECTION.md. If the optimum is attained at a tied v, either neighboring vector minimizes the same touching upper bound. Its actual F cannot be larger than that upper bound or smaller than the global minimum. This explains why no combinations of ties are required.

At 10%, d=.99. For positive consecutive finite BF16 codes the ratio is at least 256/255, including exponent transitions and subnormals. The consecutive midpoint ratios have the same lower bound, also for the first pair starting at zero. Since (256/255)³ > 100/99, four distinct midpoints cannot fit between .99c and c. There are at most three switches per coordinate, hence at most **193 whole vectors** in 64 dimensions. This count is specific to the tolerance and grid. It does not bound elapsed time. A fresh sorted support calculation per candidate costs O(64 log 64) arithmetic operations. Rational bit costs are extra.

The independent ball and intersection controls in observed/tests.txt include strict synthetic wins, zeros, ties, exact oracle comparisons, and negative results. No GPU, model quality or end-to-end timing claim follows from these tests.
