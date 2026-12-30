# Project Lantern · A complete error budget and a receiver for small heads

## The rule is valid, with a sharp boundary

Fix one head and one exact specification, including its mask, score scale, bias, values and output stage. Let y denote the mathematical value and h the vector decoded from the receiving buffer. If ‖y−h‖≤E in the same norm and (1+τ)E≤τ‖h‖ for τ≥0, the reverse triangle inequality gives

    E ≤ τ(‖h‖−E) ≤ τ‖y‖.

At 10% use 11E≤‖h‖, or 121E²≤‖h‖² for nonnegative quantities. Use an upper enclosure for E and a lower enclosure for the norm. A zero reference requires a zero answer. If h=0 and E>0 the rule cannot certify. Failure of this test means refine or hold. It does not prove the answer wrong.

For an arbitrary norm with only a ball centered on h as information, this is also necessary for guaranteeing every point when h≠0. For E<‖h‖ take y=(1−E/‖h‖)h. For E≥‖h‖ the ball contains zero. For h=0 and 0≤τ<1 any nonzero y fails. More information about direction or a different center can improve acceptance.

## Which errors belong here?

For the active positions, define these mathematical intermediate means, all in real arithmetic.

1. a uses the true scores and values after restricting to the active set and renormalizing.
2. a′ uses perturbed scores on exactly that set with the original values.
3. b uses those perturbed scores and the values specified by the decoder.
4. h is the actual final return, after all execution effects and any format conversion.

For full attention y the telescoping terms y−a, a−a′, a′−b, b−h respectively describe omission, score perturbation, value perturbation and remaining computation. A sufficient additive budget is

    E = D_all · O_hi/(A_lo + O_hi) + D_active · tanh(w/4) + η + ρ.

Here the expression on the right is one permissible E. The first term is zero when there are no omissions. Otherwise active mass A≥A_lo>0 and omitted mass O≤O_hi are on the same true unnormalized scale. The omitted contribution is at most O/(A+O) times the distance between two convex combinations, at most D_all. The two diameters must cover their named sets in the same norm. A bound twice a radius about any common center suffices. η bounds the largest per-token value distortion on the active set. It can be replaced by a safe weighted average of token bounds or an established bound on that specific mean error. ρ bounds ‖b−h‖. Decoding error, normalization, weight evaluation, summation, rescaling and the return cast must each be accounted for exactly once or covered by a direct final inequality.

For V72 with valid mass and center bounds, use the omitted-page test in ../gate/GATE.md instead of paying the global D_all term. Choose δ = (1−τ²)E_A+τ²‖h‖, with E_A the active-only budget. Apply upper rounding here and lower rounding on the radius side. A shadow key used only to select pages incurs no active score perturbation of its own. Its uncertainty must reach the omitted mass intervals. If its score is actually used in the returned mean it must be covered there too.

## Deriving the sharper spread term

For finite logit deviations δᵢ on a common support, w=max δᵢ−min δᵢ. The covariance proof in Desktop's note is valid in any finite-dimensional norm by duality. In fact, for p the original normalized weights and q the perturbed weights, let fᵢ=exp(δᵢ), m≤fᵢ≤M, u=Σpᵢfᵢ. Then qᵢ=pᵢ fᵢ/u and

    TV(p,q) = Σ|pᵢ−qᵢ|/2 = Σ pᵢ(fᵢ−u)₊ / u
            ≤ (M−u)(u−m) / ((M−m)u)
            ≤ (√M−√m)/(√M+√m) = tanh(w/4) ≤ w/4.

The first inequality is the chord bound on the positive part over [m,M]. The second follows by minimizing u+Mm/u at √(Mm). At M=m use TV=0. Splitting q−p into equal positive and negative masses shows the mean shift is at most diameter times TV. Two extreme values and a two-point tilt with u=√(Mm) achieve the bound. This matches the known Hilbert distance bound in [Cohen and Fausti, arXiv:2309.02413](https://arxiv.org/pdf/2309.02413), using TV as half the sum of absolute differences. It is an application, with no novelty claim.

When a safe ratio R=M/m is already available, TV≤(R−1)/(R+3) uses just rational operations because (√R+1)²≥R+3. The exact sharp threshold also admits a squared comparison without computing a square root. For 0≤t<D, D tanh(w/4)≤t iff M(D−t)²≤m(D+t)². If t≥D the test is automatic. Never square away a negative allowance. If only w is known, use min(1,w/4) or certify the conversion to R. A common additive shift cancels only in real arithmetic. If normalization drops tiny terms by underflow, use interval masses, treat the terms as omitted, or cover the discrepancy in ρ. Exact zero scores for masked-out positions and absent support are different objects.

## More useful information than a radius about the return

When an independently known center b satisfies ‖b−y‖≤S, the Euclidean test for all possible y in that ball is

    ‖(1−τ²)b−h‖ + (1−τ²)S ≤ τ‖h‖,       0≤τ<1.

This follows by completing the square and taking the largest norm on a ball. It dominates the scalarized bound S+‖b−h‖ centered at h. It exploits a known direction of error. In the supplied grid b is available because the residual is injected exactly. If only an upper bound on its magnitude survives, do not assume its direction.

The file grid.py uses integer cross-products, no logarithm, no transcendental functions and no imports from Desktop. It enumerates ordered assignments on the same 59,049-point census. Exactly 39,681 meet the true tolerance.

| Score-shift allowance | Center h | Known b | Safe held with b |
|---|---:|---:|---:|
| Desktop D(R−1)/4 | 34,041 | 34,356 | 5,325 |
| D(R−1)/(R+3) | 34,113 | 34,443 | 5,238 |
| Sharp ratio | 34,146 | 34,488 | 5,193 |
| D times exact TV | 36,297 | 36,516 | 3,165 |
| Exact unsigned mean shift, diagnostic oracle | 38,661 | 38,748 | 933 |

All ten columns of decisions had zero false passes. Leaving out ρ from the original test gave 14,211 false passes. The known-center sharp test gains 447 cases over the original. Only 105 of those extra cases come from sharpening the spread term alone at center h. Exact TV needs paired distributions, and the oracle already knows the true shift. Neither is a free production calculation. The ordered grid contains repeats and is not a probability sample.

## A practical calculation for ρ

For positive ideal active weights αᵢ on the perturbed scores, decoded ideal values uᵢ, and actual h,

    b−h = Σ αᵢ(uᵢ−h) / Σ αᵢ.

This identity checks the delivered result without assuming its computation order. Enclose every αᵢ. For each residual coordinate multiply its signed value by the lower and upper endpoints in the appropriate order. Sum outward and use the larger absolute endpoint per coordinate, then bound the Euclidean norm and divide by a strictly positive lower mass. This also works with an interval for a decoder. Do not charge uncertainty twice. Exact centering can preserve cancellation. A direct check against the full true input uses the same idea and may be tighter.

**Candidate for Carbon to price.** Instead of resumming the entire cache, enclose each weight around an inexpensive dyadic center mᵢ with error eᵢ. With the active decoded value uᵢ, compute an exact or outward-bounded reduction of M=Σmᵢ and B=Σmᵢuᵢ while streaming values. For example a bounded integer accumulator can use a common dyadic scale with checked product widths and exact carry handling. Then use

    ρ ≤ (‖B−Mh‖ + Σ eᵢ ‖uᵢ−h‖) / (M−Σeᵢ).

A valid cheaper bound for the second term is Σeᵢ‖uᵢ‖ + ‖h‖Σeᵢ. Require a positive denominator. If B,M are enclosed, charge the errors of both, multiplied by ‖h‖ for the mass, and use the lower M at the denominator. Charge all residual arithmetic. Cached upper bounds on page value norms can replace per-token norms. Compare interval width, accumulator footprint, time and rereads. This proposed fast path has not been benchmarked.

## What the executable proof receiver covers

The 60 generated heads each have ten tokens and 64 coordinates. The first eight tokens are active. The last two are singleton omitted pages with known values for this synthetic study. The inputs are scores and values in units of 1/64. A deterministic generator supplies the exact and quantized alternatives. The producer reduces in binary32, uses system exp for test data only, and deliberately offsets every seventh result before storing the final 256 bytes. The receiver reads those bytes as exact integers in units 2⁻¹⁴⁹. It does not invoke the producer or trust an exp result.

- For a score gap i/64 in [0,16], evaluate e^(−i/2048) by exact alternating Taylor sums through degree 31 and 32. The reduced argument lies in [−1/2,0]. Round the lower sum down and upper sum up at 144 fractional bits and square five times with outward integer division. Guard every domain and require positive mass. Zero gap has exact weight one.
- To enclose ρ, use the perturbed weights with the actual decoded active values. The direct independent-of-budget decision uses full exact-model scores and values. With N=Σαv and Z=Σα, test the interval for 100‖N−Zh‖²−‖N‖². Its endpoints for each statement in receipt.json are in units of (2¹⁴⁴·2¹⁴⁹)⁻². Nonpositive upper means pass, positive lower means fail, and otherwise hold. No division by a near-zero target is needed.
- The complete additive budget passed 21, Cobalt's conditional rule passed 25, the combined-center rule passed the same 25 and direct interval checking passed 38. The remaining 22 directly failed, including all nine deliberate offsets. No accepted budget contradicted the direct test. The direct and budgeted implementations share the interval primitive. compare.py independently evaluates 3,840 coordinates and 300 component checks at 108 decimal digits using the same fixture generator. Decimal point checks are diagnostics only.
- This narrow receiver includes no real K dot products, real metadata parser, nondeterministic IO, device code or implicit timing claim. It sees the omitted values for the reference. It proves the mechanism on its finite domain and does not establish efficient production coverage. Frozen V71 source separates scores and hot accumulation (lantern_v71_io.hpp lines 905–919), progressive decode and post-check (1095–1142), delivered vector (1183) and dense accumulation (1477–1496). A cold-only residual cannot cover all these stages. See ../continuity for the earlier vectors.

## Boundary failures worth retaining

In witness.py the original six permutations at each of two scales reproduce Desktop's sequential failures and successful fsum tests. Replace the three nonzeros by 2⁶⁵, 2⁶⁶, −3·2⁶⁵ and 544, leaving 540 zeros. All values are BF16-exact. The exact uniform answer is +1. The exact sum of the individually rounded binary64 quotients by 544 is −15. All 24 orders of fsum give −15. Scaling by 2⁻⁶⁷ gives the same relative failure with max magnitude 0.75, also on all 24 orders. Summing these particular raw values with fsum and dividing once works. That repair is not a general theorem for nonuniform products.

For h=1, E equal to the binary64 value of 1/11 and target 1−E, the exact 11E exceeds one by 2⁻⁵⁵, but nearest binary64 multiplication returns one. A naive gate accepts a wrong boundary. Further tests cover a 1/1024 omitted mass canceling an active mean of 1, a return rounded to zero, BF16 format drift, underestimated mass and a downstream decision flip. None violates the theorem while satisfying its assumptions.
