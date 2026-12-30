# Grouping compatible pages and a matrix witness

Post-selection supplement to Compatible Credit v1.3. These are separate mathematical experiments, with no changes to the 26 methods or their blinded evaluation. The new methods were developed after seeing the primary results. They have **no** blind qualification. Neither has been formalized in Lean. Both use the original unsquared guard.

## 1 · A sufficient condition for exact grouping

A program can sometimes reduce n signs to m shared signs even when the signed increments in each group are **not parallel**. Here is a proof and an explicit price when equality cannot be established. This addresses groups of independent sign variables in the model. Every physical token still needs correct ownership and every member of the box still contributes exactly once.

Put the credit in one extra coordinate and write

    [X,Y] = Xvector · Yvector − Xcredit Ycredit.
    F(X) = [X,X],    V = (v,D),    Xᵢ = (uᵢ,cᵢ).

Check D ≥ Σ|cᵢ| at the **original resolution**. Optionally reverse both parts of any Xᵢ and relabel its sign, preserving the box. Partition the indices into nonempty groups g. Choose positive rational weights αᵢ that sum to one inside each group. Define

    P_g = Σᵢ∈g Xᵢ,     rᵢ = Xᵢ − αᵢ P_g,     κ_g = F(P_g).
    E_g = Σᵢ∈g ‖rᵢ,vector‖² / αᵢ.
    B_g = maxᵢ∈g ( |[V,rᵢ]| + Σ_h |[P_h,rᵢ]| ) / αᵢ.

Only the vector part enters E_g. Signed credit deviations enter the cross terms in B_g. For **any** positive numbers L_g, define

    ρ = Σ_g E_g / L_g,
    Δ = Σ_g max(0, 2 B_g + ρ L_g − κ_g).

Let M be the original maximum of F(V+ΣσᵢXᵢ) and M₀ the maximum with a single shared sign in each group. Then

    M₀ ≤ M ≤ M₀ + Δ.

Consequently any upper on the compressed problem plus Δ is safe. When κ_g > 2 B_g for every group and Σ_g E_g/(κ_g−2 B_g) ≤ 1, take L_g=κ_g−2 B_g. The two maxima agree exactly. A positive Δ may still certify, and it does not demonstrate that the true maxima differ. The implementation uses max(1,κ_g) when the preferred L_g is nonpositive.

### Proof

The lower bound follows from set containment. For arbitrary original signs put x_g=Σᵢ∈g αᵢσᵢ, h_g=1−x_g², Y=V+Σ x_gP_g, and e=Σ(σᵢ−x_g)rᵢ. Because the residuals sum to zero in each group, the original signed vector with credit is Y+e. Independent random signs with means x_g give a weighted average of grouped corner scores equal to

    F(Y) + Σ κ_g h_g ≤ M₀.

This identity follows by expansion, even when some κ_g are negative. It does not require convexity of F. For binary signs their weighted absolute deviation and weighted squared deviation both have mean 1−x_g². This can be checked with the two weights (1±x_g)/2. It follows that

    2[Y,e] ≤ 2Σ_g h_g B_g.

By the vector Cauchy–Schwarz inequality, using weights L_g αᵢ,

    F(e) ≤ ‖e_vector‖²
         ≤ (Σ_g Σᵢ∈g L_g αᵢ(σᵢ−x_g)²) (Σ_g E_g/L_g)
         = ρ Σ_g L_g h_g.

Combining the three estimates gives F(Y+e) ≤ M₀ + Σ h_g(2B_g+ρL_g−κ_g). Each h_g lies in [0,1], proving the claimed upper. No independent choice of inconsistent credit is involved.

For exactly collinear oriented increments with proportional credit, the residual terms vanish. A negative κ_g can still make the **squared maximum** larger in the interior. The unsquared deficit is convex along that line, so its sign decision can also be checked at the endpoints directly. The stronger equality of squared maxima here needs the stated conditions.

### Costs and implementation

pool.py uses positive integer weights wᵢ, W_g=Σwᵢ and scales deviations by W_g. Thus B uses the scaled dot numerators divided by wᵢ, and E uses a square divided by W_g wᵢ. It stores exact reduced rational values. Arbitrary group weights and sums of rational terms can make denominators large. In the κ−2B branch, divide E by the exact positive L with the fraction inverted. A fixed-width implementation must bound all products and least common multiples before use. A direct portable rule is to keep arbitrary precision or fall back if any bit limit is reached. For interval evaluation use upper E,B, lower κ and a fixed positive, exactly represented L. Round ρ and Δ upward. Guard the original minimum credit downward. Any larger certified ρ also works. Never round a positive charge down to zero.

An implementation can stream the original summaries twice. One pass forms each P_g, W_g and the guard. The next evaluates n(m+2)+m dot or square sums, with O(nmp) scalar work for dimension p. The compressed graph adds (m+1)(m+2)/2 dot products and the bounded search. If no second scan is available, these sufficient statistics must be supplied or their construction paid for. The implementation counts the arrays of original profiles as input. It retains m vectors of p+1 scalars, m weights, scalar arrays of length m for group diagnostics, one residual vector, arithmetic temporaries and separate compressed solver storage. For m=8, p=64 that already includes 520 scalar entries for P alone. The work is **not** a claim of 256 scalar words for the large structured tests. There are no per-credit or per-sign tables in this reduction. The offline references use more space.

### Evidence

Ten 64-dimensional fixtures generated from seed 17537 use 32, 64, 128, 256 and 512 signs. The eight groups are part of the construction. All rows are distinct. pool.json records the original generated-input hash per profile, transformed rows, cross terms, energy, curvature, guard, exact upper, and search counts. pool-time.json records process CPU observations per decision. Its oracle time is per profile repeated on three rows. The independent sign references and the validation sweep over the 256 grouped assignments are offline work.

* In the first family, dense mixed-sign vectors with 63 shared coordinates and mixed credits have opposite last-coordinate perturbations. Their amplitudes vary. There are 16 directions. Grouping them into eight has zero charge with ρ=30185/230454. An independent reference merged only identical rays. Each ray has positive curvature, so on the ray the squared gap is convex in its amplitude. Endpoint choices suffice. The independent Gray recurrence examined all 65,536 ray choices per size.
* In the second family, the 48 leading coordinates are at least two and the remaining 16 are distinct balanced perturbations with magnitude one. Every pair has strictly positive inner product in the vector part, at least 48·4−16=176. The midpoint vector is zero, and all credits are positive. The all-minus corner therefore simultaneously maximizes norm and minimizes positive credit. This gives an independent analytic maximum. No two rows are parallel. This family has coherent signs and does not model frustrated dense interactions.
* The grouped maximum matched the reference on all 30 decisions. At most three graph visits and four charged search records were needed. All 20 safe decisions passed and none of ten unsafe decisions passed. At n=512, grouping evaluated 5,128 dot or square sums plus 45 for the compressed graph. Forming the original graph would use 131,841. The arithmetic is different, so this is a work comparison only. In the measured three n=512 calls per family, grouping took about 15.6–17.0 ms of process CPU per case. Compressed graph search took about 0.15–0.23 ms. The reduction is useful only when its construction costs and error charge are justified.
* For 256 small mixed problems from seed 362529, raw enumeration tested 16,320 assignments. Exactly 47 had zero charge, 209 positive charge, and 154 strictly different maxima. All intervals held. The test set includes singletons. audit-pool.py independently computes B_g by exhaustive grouped signs and normalized rational deviations. It checked another 36 decisions at n=4,8,12,16 from seed 89123 with unequal weights, varying credit, nonzero cross effects and three scales. The 24 larger-scale decisions all had zero charge and equal raw and grouped maxima. All 12 low-scale decisions incurred a charge. At n=8, scale one, grouping strictly lowered the maximum on all three decisions.

### Minimal failures

These use two signs and one proposed shared sign. With a single original sign grouping cannot lose any assignment. All have D above the original guard. pool.json contains their exact inputs.

| Omitted check | Grouped maximum | Full maximum | Required by this bound |
|---|---:|---:|---:|
| Residual energy, u=(1,±2), v=0, c=0, D=2 | 0 | +12 | 12 |
| Midpoint cross term, u=(1,±1), v=(0,2), c=0, D=3 | −1 | +7 | 8 |
| Credit curvature, u=(2,1,±2), v=(4,2,0), both c=2, D=5 | −1 | +11 | 12 |

With v=0, both u=0, credits +1 and −1, and D=1, the grouped guard would pass although a mixed assignment has total credit −1. The original guard rejects. These controls preclude unconditional pooling.

## 2 · When a maximizing assignment is insufficient

Use the signed graph notation of REPORT.md. Given candidate signs z, let tᵢ be one for a flip and zero otherwise. Write bᵢ=fᵢzᵢ, Jᵢⱼ=gᵢⱼzᵢzⱼ and M=diag(b)+L(J), with the signed Laplacian having diagonal row sums and off-diagonal entries −Jᵢⱼ. Direct expansion gives

    Q(z)−Q(σ) = 4(Σ bᵢtᵢ + Σᵢ<ⱼ Jᵢⱼ(tᵢ−tⱼ)²) = 4 tᵀMt.

Positive semidefiniteness of M certifies that z maximizes Q. If Q(z)≤0 it also suffices that 4nM−Q(z)I be positive semidefinite. In that case Q(σ) ≤ Q(z)(1−‖t‖²/n) ≤ 0. The second condition can spend the slack at the candidate to prove safety without proving maximality.

laplacian.py uses field signs followed by at most n sweeps of strictly improving individual flips. It checks the candidate directly against the physical model. A positive pivot permits elimination by a Schur complement. A negative pivot refutes positive semidefiniteness. A zero diagonal demands the entire residual row be zero, by the two-coordinate minors. The fraction-free implementation divides by the previous positive scaled pivot and checks exact divisibility. Induction on eliminated rows gives scaled Schur entries equal to bordered minors, using the determinant formula for a one-row extension. Skipping a zero row leaves the previous pivot scale unchanged. All 15,625 symmetric three-by-three matrices with entries −2 through 2 matched an independent principal-minor test.

On the development rows the unshifted condition alone certified 83 of 160, the shifted condition 98. Neither accepted any unsafe row. Intriguingly the flips found a true maximizer for all six former holds, yet neither test certified any of them. The symmetric equality Q=−(Σσ)² at n=4,8,16,32 instead has a balanced maximizing z. Its matrix is zzᵀ, checked in one positive pivot. The 16-sign test used 120 elimination updates. This is a useful complement, though the direct credit-square test is cheaper on that example.

At n=2 choose v=(−1,2,2,1,1), u₁=(1,1,0,0,0), u₂=(−1,0,0,0,0), c=0, D=4. The four scores are −8,0,0,0. At z=(+,+) the matrix has zero diagonal and off-diagonal one. It is indefinite even though the only binary flip scores are safe. A single sign with a true maximum cannot exhibit this failure since M is a nonnegative scalar.

The matrix takes n(n+1)/2 integer slots plus candidate signs and temporaries. At n=16 the algorithms needed at most 680 Schur entries updated per decision. The largest observed stored magnitude needed 210 bits, with a 391-bit predivision numerator. The 64-bit compact implementation does not include this test. With the guarded ARITHMETIC.md ranges, each shifted entry is bounded by 64·25,863+533,312=2,188,544. For n≤16, the Euclidean row norm is below 2²⁴. The determinant volume bound gives magnitude below 2³⁸⁴ for any minor. Reserve at least 385 signed bits for those and 770 for intermediate differences of products, or use checked arbitrary precision. No floating eigensolver is used. The n=32 illustration is outside that guarded range.

The next experiment should isolate whether the grouping condition holds across **independently specified** groups with weaker alignment and variable credit. Use the original sign guard, retain the full charge, and test the cheaper scalar bounds first. No physical-page, GPU or real-model inference follows from the synthetic evidence.

