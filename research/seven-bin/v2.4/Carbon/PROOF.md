# Correlated quadratic certificate for the original buckets

## Model and exact 10% test

Use the archived bucket means, widths and signed vectors. Allow independent shifts and a full Euclidean numerator ball, exactly the uncertainty model checked by 441. Define

\[
D=\sum_i(\mu_i+h_i x_i)+E_D e,\quad
m=\sum_i(\mu_i+h_i x_i)v_i,\quad
r=E_N+\sum_i r_i,\quad
y=(m+f)/D.
\]

Here \(|x_i|,|e|\le1\), \(\|f\|\le r\), and we require \(D_{\min}=\sum_i(\mu_i-h_i)-E_D>0\). The reference test is \(100\|z-y\|^2\le\|y\|^2\), including the true-zero case. Completing the square and maximizing over the ball gives

\[
\|99m-100Dz\|+99r\le10D\|z\|. \tag{1}
\]

The left side minus the right side is convex in the shifts. If it passes on all corners it passes throughout the box. This argument applies **before squaring**. For the exhaustive check, set \(X=\|99m-100Dz\|^2, Y=(99r)^2, W=100D^2\|z\|^2\). Require \(H=W-X-Y\ge0\) and \(H^2\ge4XY\). Every arithmetic operation uses scaled integers.

## Polynomial test

Unlike the grouped tube, retain each original bucket direction. After checking \(10D_{\min}\|z\|\ge99r\) by nonnegative squared comparison, it suffices at every sign corner to upper-bound

\[
Q=\|99m-100Dz\|^2-100D^2\|z\|^2-(99r)^2+20\,(99r)\|z\|D
\]

by zero. Only the positive last term needs a square root. The code rounds that root **up** on a 32-fractional-bit grid after exact dyadic scaling, using integer square root and a remainder test. With sign 0 fixed at +1 to encode linear terms, the resulting upper polynomial has form

\[
C+\sum_{i<j} J_{ij}s_i s_j.
\]

Off-diagonal coefficients include both the residual Gram entry and its matching negative denominator product. Assign diagonal terms to the constant using \(s_i^2=1\). Taking \(C+\sum|J_{ij}|\) gives a valid first bound.

**Recovering cancellation.** If a triangle has an odd number of negative edges, its preferred edge signs cannot all hold. The product of the three sign products is +1. Peel the smallest remaining absolute edge weight \(w\) from each of the three edges. Their peeled contribution is at most \(w\) in total, improving the absolute bound by \(2w\). Charge no edge twice for the same weight. The verifier tries lexicographic order and, separately, the reverse order starting from fresh capacities. On a remaining refusal it fixes one sign, or one sign and the last sign, and verifies **every** assignment of the fixed signs. A successful branch selection must cover all its assignments.

For \(B\) buckets in dimension \(d\), the Gram construction takes \(O(B^2d)\) arithmetic operations. A triangle scan takes \(O(B^3)\). A specified pair of fixed signs costs at most four such scans. Searching the implemented linear list of candidate pivots takes \(O(B^4)\) worst case after Gram construction. The stored graph and bucket vectors cost \(O(B^2+Bd)\). These counts ignore integer bit costs. The algorithm retains bucket data, so memory differs from a verifier keeping only group summaries. The two trial pivots were found on this sample. Exhaustive checks and the boundary proposal search have separate exponential costs.

## Boundary feasibility and impossibility

A single allowed numerator ball already rules out every answer when \(10r>\|m\|\). Indeed, from (1) and \(100D\|z\|\le\|99m-100Dz\|+99\|m\|\), one obtains \(9\|99m-100Dz\|+990r\le99\|m\|\). The witness uses either the nominal center or an explicit bucket-sign corner.

For the remaining cases the search considers admissible targets \(p_i\) from different corners and ball perturbations. For positive integer weights \(a_i\), \(A=\sum a_i\), if

\[
99A\sum a_i\|p_i\|^2>100\Big\|\sum a_i p_i\Big\|^2
\]

then no common real \(z\) meets the 10% requirement. To see this, average \(100\|z-p_i\|^2-\|p_i\|^2\) with these weights and minimize over \(z\). Its minimum occurs at the weighted mean and is strictly positive. This proves infeasibility even before quantization.

Search uses a floating-point conditional-gradient proposal. Each successful rounded vector is checked on its requested lattice, by the polynomial bound and by exact corner enumeration for small cases. Each negative mixture has a separate rational proof in the ledger. The verifier reconstructs each permitted target from its corner ordinal and a signed direction with denominator \(2^{52}\) and norm at most one. Ordinal −1 denotes the unperturbed nominal target. Search convergence, tolerances and floating arithmetic have no authority over the final verdict.

These impossibility results require robustness to the **entire** stated uncertainty set. Correlated physical inputs may occupy a smaller set. They do not imply model-wide nonrepresentability or a general flat-inference theorem.
