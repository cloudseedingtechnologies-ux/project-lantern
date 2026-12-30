# Lantern V67 · Why the tests are sound

The fixed-shape replay uses positive attention weights, four 128-token cold pages, 64 channels, and 1 or 3 query heads. It checks a **single attention output** per head against the mathematical attention value for the same supplied BF16 keys and values and scaled query. Network quality, metadata provenance and hardware throughput require separate tests.

## 1. Approximation residuals on different pages

For a given page and depth, let the rows of F be true value minus reconstructed value. Write G = F − 1 μᵀ with μ the exact row mean. Here each column sum of the integer Q45 residual is divisible by 128. Reject otherwise. Seal three outward upper bounds

    σ ≥ ‖G‖₂→₂,   R ≥ maxᵢ ‖Gᵢ‖₂,   ℓ ≥ ‖Fᵀ1‖₂.

For lower weights p, pick any center c and split p−c1 = u+v. Then

    Fᵀp = Gᵀu + Gᵀv + mean(p) Fᵀ1,
    A = σ ‖u‖₂,     B = R ‖v‖₁,      J = mean(p) ℓ.

The first two vector terms have norms at most A and B. J covers imperfect centering. The implementation pays J separately. The V66-header-only control keeps the old spectral cap since projection is contractive and increases the old row cap by ceil(ℓ/128) before using the centered proof.

**Clipping.** For a fixed c let x = p−c1 and sort dᵢ = |xᵢ| descending. For a chosen threshold τ use uᵢ = sign(xᵢ) min(dᵢ,τ). With k clipped, the primal cost is

    σ sqrt(k τ² + T) + R (P − k τ),
    T = sum of squares below the cut,   P = sum of magnitudes above the cut.

Differentiation in a nonempty interior region gives τ² = R²T / (σ²−kR²). Equivalently the dual constraints are ‖h‖₂≤σ and ‖h‖∞≤R. The primal clips because large coordinates saturate the second constraint. The implementation tests mean and upper median centers, both limiting splits, and an integer threshold from a valid active interval. It re-evaluates the actual rounded split with ceiling roots. There is no need to trust the stationary value or assume the best center was found. With free c the dual also requires Σhᵢ=0. A later implementation can exploit this through a balanced clip.

**Pair certificate.** For distinct pages i,j let K = Gᵢ Gⱼᵀ. Store four coefficients bounding these norms divided by their independent caps.

| Split terms | Numerator | Divisor |
|---|---|---|
| u,u | operator norm of K | σᵢ σⱼ |
| u,v | maximum column 2-norm of K | σᵢ Rⱼ |
| v,u | maximum row 2-norm of K | Rᵢ σⱼ |
| v,v | maximum absolute entry of K | Rᵢ Rⱼ |

For instance |uᵢᵀ K vⱼ| ≤ ‖uᵢ‖₂ ‖vⱼ‖₁ max column norm. All four ratios admit 1 as an upper bound by Cauchy–Schwarz on the two output vectors. Round each certified upper bound upward in units of 1/255 and take the minimum with 1. If a divisor is zero the corresponding term vanishes. A single byte may replace four coefficients by their maximum. For xᵢ=(Aᵢ,Bᵢ) and matrix K̄ᵢⱼ of coefficients, expansion of the squared norm gives

    ‖Σ Fᵢᵀpᵢ‖₂ ≤ Σ Jᵢ + sqrt( Σ (Aᵢ+Bᵢ)² + 2 Σᵢ<ⱼ xᵢᵀ K̄ᵢⱼ xⱼ ).

This deliberately bounds absolute correlations. It needs no assumption of random signs or favorable cancellation. No simultaneous realization of the worst pair directions is required. Setting all coefficients to 1 recovers the triangle bound for these splits. A tighter cap at a fixed state need not reduce the final read count of an adaptive planner.

**Wire contract.** Exact depth 3 has zero residual. There are 6 unordered page pairs × 3 × 3 nonexact depth pairs. Header codes 0, 1, 2, 3, 4 mean 0, 54, 6, 24, 216 extra bytes. Codes 2 and 3 encode only depth (1,1), with implicit coefficients of 1 elsewhere. Order is lexicographic page pairs, then depth pairs, then row-major coefficients. Pair bytes use previously unused header padding after the compressed key. CRC covers that header. No payload bytes change. V67 uses a different magic, so use its reader. Do not let a V66 reader interpret the new caps. The sealer needs full trusted data and must invalidate pair entries that touch a replaced page.

## 2. Spectral proof without trusting a floating eigenvalue

For a signed integer matrix A, shift right by s to bound each integer entry of B by 2²². With b=2ˢ, each entry of A−bB has magnitude at most b−1. Then ‖A‖₂ ≤ b‖B‖₂ + ceil(sqrt(nm (b−1)²)). Form P=BᵀB exactly. The code proposes a shift d with an eigenvalue estimate and an integer factor L via a Cholesky attempt. Let W=dI−P−LLᵀ and ρ=max absolute row sum of W. Symmetry gives

    P = dI − LLᵀ − W  ⪯  (d+ρ) I.

Take the better of this and the absolute row sum of P. A failed factor proposal falls back to the latter. The bound remains valid even when L is poor. Dimensions are ≤128. The products for P and BᵢBⱼᵀ are bounded by 128·2⁴⁴. The factor has checked row squared norms ≤2⁶⁰, so every partial dot product fits signed 64 bits by Cauchy–Schwarz. Residual subtraction stays within signed 64 bits given d≤2⁵⁸ and |Pᵢⱼ|≤2⁵¹. Row sums and final inequalities use Python integers.

For pair coefficients the product bᵢbⱼ BᵢBⱼᵀ is approximate. Let δᵢ bound the corresponding induced error for Gᵢ−bᵢBᵢ, using a Frobenius bound for u and max row norm for v. If sᵢ and sⱼ are the certified true caps, expand the difference of the products around the true G matrices. Charge δᵢ sⱼ + sᵢ δⱼ + δᵢ δⱼ. The same argument covers mixed coefficients. A separate downward shift used for computing row and column norms is charged again.

A single positive-pivot LDLᵀ test certifies a proposed shift with rigorous arithmetic. It does not return an exact largest singular value. Forming the Gram matrix, finding the shift, handling near-zero pivots and doing verified arithmetic all cost work. An int8 singular vector likewise requires a residual certified **after** quantization. A 16-bit dyadic target does not by itself make its square exact in FP32.

## 3. End-to-end acceptance

The archived route retains V66’s complete keys. It uses V66’s Q70 score gaps with directed Q96 alternating series and squaring, then Q60 weights. The final numerator error E adds (U−L)·256 in value units to the page residual cap. The same weight gap also affects the denominator. This is a conservative relaxation of joint uncertainty. For each rounded Q45 proposal z, at D=L,U require

    X=‖aM−Dz‖², Y=a²E², H=t²D²‖z‖²−X−Y,
    H≥0 and H²≥4XY,    a=1−t²,   z≠0.

The code clears all denominators with integers. This checks ‖aM−Dz‖+aE ≤ tD‖z‖. Convexity covers the mass interval. Completing the square gives the desired ‖y−z‖≤t‖y‖. Recheck after any new cast. The first proposal uses 2M/(L+U), then V66’s rational adjustment. The first has no built-in shrinkage at an exact center. Statistical unbiasedness and cross-layer drift do not follow. V66 already tried a nominal return first and its geometry module already searches the two-ray problem. Only the stage planner uses float comparisons here. A failed final check triggers refinement or a refusal.

## 4. Separate experiment for uncertain keys

Let the baseline errors have norm cap E₀. For each page let its added mass be sᵢΔᵢ, 0≤sᵢ≤1, with value center cᵢ and radius Rᵢ valid for **all uncertain true values**. Define

    ρ=t‖z‖,   B=aM−Lz,   h=ρL−aE₀,
    vᵢ=Δᵢ(acᵢ−z),        gᵢ=Δᵢ(ρ−aRᵢ).

We need ‖B+Σsᵢvᵢ‖ ≤ h+Σsᵢgᵢ. For independently attainable isotropic residual balls this is exact, otherwise it is sufficient. The excess of the left over the right is convex. It suffices to check all binary vertices. Monotonicity fixes sᵢ=0 in the worst case when gᵢ≥‖vᵢ‖ and fixes sᵢ=1 when gᵢ≤−‖vᵢ‖.

**A correction and a strengthening of Neon's anchor.** In the separable triangle bound each anchor θ contributes max(θd,(1−θ)d−g) with d=‖v‖, alongside ‖B+Σθᵢvᵢ‖. Use clamp((d−g)/(2d),0,1) when d>0. Use zero for d=0 and retain max(0,−g). This choice minimizes the entire separable bound. Moving away increases the scalar penalty by d times the distance, while the vector norm can decrease by at most that much. This also works with a certified upper bound on d. The anchor bound may still be loose.

**No square roots in the binary test once B,h,v,g are exact.** First reject if h+Σ min(0,gᵢ)<0. For binary x maximize

    q₀ = ‖B‖²−h²
    lᵢ = 2(B·vᵢ−hgᵢ)+‖vᵢ‖²−gᵢ²
    qᵢⱼ = 2(vᵢ·vⱼ−gᵢgⱼ)
    q(x) = q₀ + Σ lᵢ xᵢ + Σᵢ<ⱼ qᵢⱼ xᵢ xⱼ.

Accept iff max q≤0. Summing positive coefficients gives a cheap sufficient check. For four pages there are at most 16 masks. For a general rounded z, ρ may be irrational. Use certified lower bounds on h and g, or apply the unsquared sign-preserving corner check from section 3 with the appropriate per-mask mass and radius. For larger groups, enumerate only k pages and apply the separable anchor to the remainder. Replacing one anchor by two endpoints can only tighten the certificate.

The synthetic stress sets z=(1,0,0), t=0.1, L=1, Δ=0.1 per page. B,h,v,g are in integer millionths. Each draw defines a valid relaxed problem via M=(B+Lz)/a, E₀=(ρL−h)/a, cᵢ=(vᵢ/Δᵢ+z)/a, Rᵢ=(ρ−gᵢ/Δᵢ)/a. This is a stress distribution, not a frequency estimate for real attention. The anchor uses upward 32-fractional-bit distance bounds and rational arithmetic.

## 5. Two traps for scheduling and sampling

With t=.1, z=1, a=.99, L=1, M=115/99, c=100/99, Δ=1 and E₀=R=0, B=.15, h=.10, v=0 and g=.10. The worst-case page penalty is zero. Revealing mass 1 still raises the right side to .20 and certifies the answer. So skipping every zero-penalty page can miss a useful read. Even with known gains, two heads with deficits (1,1) and equal-cost choices (100,0) or (1,1) disprove optimality of summed raw gains. Only the latter completes both in one read. Use marginal gains for ranking, then measure actual post-read feasibility for each head.

For m≥3 the one-draw geometric Horvitz–Thompson peak result over independent balls is valid. A global peak bound does not rule out certification of a particular realized draw. For deterministic k-plane observation over these balls the minimax peak is exactly the sum of the omitted radii after reading the k largest. On the all-zero observation path, aligned positive and negative omitted extremes are indistinguishable, proving the lower bound even for an adaptive deterministic reader. The partial sum attains it.

For the two-read unbiased hybrid, first read the top plane. On the remaining radii r with R₀=1, S=Σr, worst peak is S+max(rᵢ/πᵢ−2rᵢ) and worst MSE is Σrᵢ²/πᵢ−1. These two optima generally need different laws. At m=6, peak-optimal gives (44.1652, 1089.1206), MSE-optimal gives (60, 960). The pair (44.17, 960) cannot be attributed to one such hybrid. These claims concern independent residual balls. The main 4/8/exact reader uses a separate layout.
