# Lantern V72 • Can opposing pages cancel safely?

**Conditional result.** The inequality Cobalt supplied has a sound interpretation in real Euclidean space. There is a tighter alternative if the actual page centers are available. On a designed 64-dimensional grid it accepts 5,454 extra cases. Whether those decisions save time on node-b is open.

I read the campaign transcript (SHA-256 `bb64351bf255c43b79136cb5f44b9c16a87e6aef7ce8d01797a3d3d34e72fb33`). The local source ZIP and Lean file were linked with workstation paths. The following is an independent derivation from the displayed formula. It does not assert that any implementation uses these definitions or meets these hypotheses.

## 1. One mathematical target

Let y be the exact attention output, z the **delivered** output vector and 0 ≤ τ < 1. In the Euclidean norm put d = 1 − τ² and R = τ‖z‖. Then

    ‖d y − z‖² − R² = d (‖y − z‖² − τ²‖y‖²).

Thus ‖d y − z‖ ≤ R is exactly the desired test. At 10%, an equivalent form is ‖99 y − 100 z‖ ≤ 10‖z‖. If y=0 the rule forces z=0. The identity requires an inner-product norm. A generic triangle bound does not require this restriction.

Use disjoint, exhaustive active and omitted sets on the same nonnegative unnormalized weight scale. Include masks, hot rows, tails and any mandatory tokens. Write

    y = (A a + Σ mᵢ bᵢ) / (A + Σ mᵢ).

A > 0 is exact active mass and a is the exact active conditional average. Each omitted page has mass mᵢ ∈ [Lᵢ,Uᵢ], Lᵢ ≥ 0, and conditional value bᵢ in a ball centered at cᵢ of radius rᵢ. A zero-mass page contributes zero. Per-token value balls give page balls by convexity if all relevant values are covered. A lower mass may be zero. Let δ ≥ ‖d a − z‖ and Cᵢ ≥ ‖d cᵢ − z‖ + d rᵢ. By the triangle inequality,

    (A + Σ mᵢ)(‖d y − z‖ − R) ≤ A(δ − R) + Σ mᵢ(Cᵢ − R).

With δ ≤ R, A ≥ A_lo ≥ 0 and mᵢ ≤ Uᵢ, Cobalt's sufficient test follows. A first improvement is to use Lᵢ(Cᵢ − R) on pages where Cᵢ < R. Missing lower bounds can safely default to zero.

**Connection to Desktop.** If E_A bounds ‖a−z‖ after all active arithmetic and output rounding, choose δ = d E_A + τ²‖z‖. Then δ ≤ R is precisely (1+τ) E_A ≤ τ‖z‖. Apply the logit-spread and value-perturbation rule to the exact same active subset, and handle the omitted subset in the mass inequality. A final output cast or any candidate shift must enter the bound. An independent proof of the final z against the target can also subsume intermediate errors. A path that uses approximate logits solely to choose pages need only justify its mass enclosures and the final active result. Charging a perturbation twice would waste budget.

## 2. A stronger second pass using the same page balls

This proposal uses an interval [Lᵢ,Uᵢ] for every page or group. Include the active group if its center and error radius are known. One choice is c_active=z and r_active=E_A. Alternatively keep the earlier scalar A_lo(δ−R) term when it is nonpositive and apply the following only to the omitted pages. That alternative gives up cancellation with the active vector.

Define xᵢ = d cᵢ − z, sᵢ = ‖xᵢ‖, tᵢ = d rᵢ − R. Choose a scalar qᵢ for each group. Any choices certify the answer if

    B(q) = ‖Σ qᵢ xᵢ‖ + Σ max over m in {Lᵢ,Uᵢ} (|m−qᵢ| sᵢ + m tᵢ) ≤ 0.

To prove this, split each mᵢ xᵢ into qᵢ xᵢ + (mᵢ−qᵢ)xᵢ. Combine the first parts as a vector before taking a norm. Bound the remaining parts and the page-ball errors by triangle inequalities. Each interval term is convex in m, so the maximum is at an endpoint. The result bounds the positive denominator times ‖d y−z‖−R even when masses are correlated.

The choice q=0 gives the signed scalar test. A midpoint is division-free in binary arithmetic apart from scaling by ½. A minimizing choice in exact arithmetic is

    qᵢ* = clip((Lᵢ+Uᵢ)/2 + (Uᵢ−Lᵢ) tᵢ / (2 sᵢ), Lᵢ, Uᵢ)     for sᵢ > 0.

Set qᵢ=0 when sᵢ=0. To see optimality, each scalar maximum is the maximum of two families of lines with slopes +sᵢ and −sᵢ. Their crossing gives the formula above. Equivalently the scalar penalty is a constant plus sᵢ|qᵢ−qᵢ*|. Moving qᵢ to this crossing reduces its penalty by at least the possible increase in the combined norm. Applying this coordinate by coordinate proves that q* minimizes this particular bound. The result claims no global optimality over all certificates.

When the xᵢ are collinear and the only information is independent masses and full Euclidean balls, this optimized test is exact. Project the center residual onto either orientation of their common axis. For each page the two maximal signed contributions are maxₘ m(tᵢ+sᵢ) and maxₘ m(tᵢ−sᵢ). Their half-sum is the minimum scalar penalty, and their half-difference is qᵢ*sᵢ. Sum them with the correct signs and take the larger of the two orientation totals. This gives B(q*). Error vectors of the stated radii can all align with the combined residual. For noncollinear pages or tighter information the test can be conservative.

**A concrete BF16 case.** All vectors have 64 coordinates. Write h for the all-ones vector. Five active unit-weight tokens have value h. Two omitted singleton pages have values 1.5h and 0.5h, with each mass anywhere in [0,1]. Return z=h at 10%. The posted rule compares 6.32 of omitted debt with 3.60 of active slack and declines. The split rule gives B(q*)=−9/25. The exact scalar range per coordinate is [11/12,13/12]. Its worst relative error at z is 1/11. This example uses no lower mass information beyond zero.

## 3. Independent synthetic test

From this directory run the following offline command using standard Python.

    python3 -IBS check_gate.py | cmp - results.json

Each of two geometries contains 32,805 cases. The output z has all coordinates 99/128. The active group has exact center z, mass A ∈ {1,2,4,8,16} and radius zero. The two omitted centers have form (100·1 + k e)/128 where e is all ones or alternating ±1, and k ∈ {0, ±8, ±16, ±32, ±64}. All centers are BF16-representable. The uncertainty balls are continuous, with Euclidean radii 8j/128 for j ∈ {0,4,12}. The mass intervals are [L,1] for L ∈ {0,1/2,1}. These are synthetic summaries, not measurements of shadow keys. Counting ordered grid points gives no prior on real workload frequencies.

The script uses exact rational comparisons. In the scaled test, division by 8·99/128 normalizes the active residual to −1 on its axis and the return radius to 10. Each omitted residual center has coordinate k along a unit axis in these units and the error radius becomes j. The oracle independently maximizes the true residual norm plus ball error minus the acceptance radius times total mass. This function is convex in the masses. All four vertices suffice. At fixed masses the page errors can align with the center residual. No random sampling of hidden vectors is needed.

| Geometry | Posted rule | Signed | Midpoint | Optimized | Oracle-safe | Unsafe optimized |
|---|---:|---:|---:|---:|---:|---:|
| Same axis | 17,289 | 17,541 | 19,512 | 20,518 | 20,518 | 0 |
| Orthogonal omitted axes | 17,289 | 17,541 | 18,514 | 19,514 | 20,046 | 0 |
| Total | 34,578 | 35,082 | 38,026 | 40,032 | 40,564 | 0 |

The optimized bound held 532 safe cases. Its exact collinear behavior need not persist in ordinary attention. Run this as a second pass only when the scalar test fails. For a cheap first experiment, combine only a few high-debt pages and keep other qᵢ at zero. Compare center reads, saved promotions, end-to-end latency and number of groups that pass across every required head. No speedup was measured.

## 4. Falsification controls and the numerical boundary

1. **Understated mass.** Take A=1, z=a=99/128 on each coordinate and one page with value 81/128. At omitted mass 1 the exact relative error is 10%. At mass 1+2⁻⁵⁴ it is strictly larger. Nearest binary64 rounds this mass to 1. Using this rounded value as an upper bound would falsely pass the example.
2. **Wrong output precision.** Average 99/128 and 163/256 with equal weights. The candidate 6353/8192 has relative error 577/5776 < 10%. After nearest BF16 rounding it is 199/256 and the error becomes 37/361 > 10%. Certify the final bytes.
3. **Needle and downstream decision.** Sixteen unit-weight values are all ones. One unit-weight omitted value alternates 1±1/8. Returning ones passes even the posted rule with a conservative C bound. Squared relative error is 1/18497, under 1% relative error. The exact first-minus-second coordinate contrast is 1/68, the returned contrast is zero, and a threshold of 1/128 flips. This is a separate analytic witness. It does not reproduce Cobalt's particular needle detector. For a linear decision w·y>b a sufficient positive test is w·z−d b > R‖w‖. For a negative test reverse the inequality with −R‖w‖ on the right. Compare to the decision on z. For top-k *logit* recall require a strict gap between the kth selected lower logit and every unselected upper logit, or resolve ties under an explicit rule. Physical page retrieval requires separate page-ID coverage.
4. **Numerical obligations.** Use outward bounds for shadow reconstruction, exponentiation including range reduction, score scale and bias, value radii, active mass, page mass sums and the final norm. All masses require a common softmax shift. Account for mask changes, conversions, reductions, subnormals, overflow, underflow, contraction and reordering. A computed q only chooses a split. Its exact optimality is unnecessary. After choosing it, re-evaluate B with rigorous upper bounds on the norm of the vector sum, sᵢ and tᵢ, and outward products and sums at both endpoints. R must be lower-bounded when subtracted. Evaluate the positive part conservatively. Require a lower bound on total mass strictly above zero. Missing coverage, nonfinite inputs or unresolved arithmetic require refinement or abstention. Dense fallback needs its own numerical check.

The boundary examples deliberately violate a stated precondition. None refutes the theorem under its hypotheses. Cobalt's reported Lean real theorem and empirical compiler checks should remain separate from an implementation proof.
