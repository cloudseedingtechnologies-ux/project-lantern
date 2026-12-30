# Sparse corrections on a four-strip template

## Scope

This argument covers the numerical core using the frozen Fold table and sums with an extension of its gate. It requires a trusted build from the bound physical rows, or a receiver that redoes the build. A decoded result is evidence of what was recorded. To establish correctness independently, recompute against the physical input and compare the signed address, output, decision and policy.

Let each of the 2,048 rows carry a two-coordinate integer key and four integer value ticks in [−128,128]. One tick represents 1/128. A query q has integer coordinates and 1 ≤ ‖q‖₁ ≤ 16. Define H(p) as the five sums of (1, v₁, v₂, v₃, v₄) at key p, with the values in ticks. The target weights are exp(q·p/512).

## Exact decomposition

Let B be the reconstructed histogram with four complete strips of 256 positions, two rows per site, and component tick sums in [−256,256]. The narrow variant shares the count and four signed-value profiles. The wider variant allows up to nine distinct profiles including the count, and a separate shift d ∈ {0,1} per strip. Validate the support, counts and component bounds against these rules. At every physical or virtual key use C(p) = H(p) − B(p), including keys present on only one side. Store every nonzero residual. Then

    A(q) = Σ_p H(p) exp(q·p/512)
         = Σ_p B(p) exp(q·p/512) + Σ_p C(p) exp(q·p/512).

The equality is componentwise, including the denominator. Multiple arrivals at a key add. No inferred pairing, transfer log, or unique reconstruction is necessary. For the narrow variant, at each longitudinal position Mosaic takes the first available two-row aggregate, or an artificial two-row zero profile. Even missing contributors or disagreements are sound if the resulting differences are all retained. The decisive check is that B plus the recorded corrections gives H everywhere. Reject or defer if a key, a signed residual, or a count would be discarded. For at most sixteen absent positions and sixteen new aggregated positions this takes at most 32 correction terms. Count in-place corrections against the same total. The build accepts at most 32 distinct residual keys, each count or lane coefficient in [−32,767,32,767]. A collision may enlarge a coefficient after grouping. These sums stay in the numerical registers. Never clip or repack a grouped sum to a 16-bit field.

For each component j, Σ |Hⱼ| and Σ |Bⱼ| are at most 2¹⁸, hence Σ |Cⱼ| ≤ 2¹⁹ even without using sparsity. This bound also holds when missing and extra entries are stored separately as disjoint portions of the original two histograms. If q·p agrees for two keys, their signed residuals can be added before weighting. A zero total at one score says nothing about unmatched scores.

The wider variant shares incomplete profiles by agreement on every overlapping observed position. Each additional merge preserves observed entries. Fill all unresolved positions with zero and subtract the final template at every omitted site, regardless of what was guessed. Its occupied in-template sites contain exactly two rows each. With at most 16 omissions, at most 32 physical rows can be outside, so each extra signed aggregate has magnitude at most 4,096. At long-axis query component u, short-axis component v and strip coordinate k, the virtual weight of position x + d factors as exp(ux/512) exp((vk+ud)/512). Here x ranges from −128 through 127. Both constituent integer exponents have absolute value at most 2,048 before division by 512. The shift affects only the outer factor. Up to sixteen omitted virtual sites and up to sixteen off-template sites need no new numerical bound.

## Integer error bound

Use S = 2⁸¹⁶, K = 2⁴⁰⁸, U = 2¹²⁶. Write each score s = 256j + i with 0 ≤ i < 256 and −8 ≤ j ≤ 8. The 273 table entries are floors at scale S of α = exp(i/512) < 2 and β = exp(j/2) < 55. Run fold.audit_bank() to check every floor from rational degree-224 bounds, whose omitted tail is at most twice the absolute first omitted term since later ratios are at most 4/226.

For split factors hK+l and cK+d the flooring operation is exact on integers,

    floor((hK+l)(cK+d)/S) = hc + floor((hd+lc+floor(ld/K))/K).

Use signed floor shifts. The discarded fraction inside the outer floor is below one, added to an integer before division by K. It cannot cross the next quotient. The scaled product of the tabulated floors differs from Sαβ by less than 57 before final flooring, less than 58 after.

For a virtual longitudinal profile the weighted sum error is below 57·2¹⁸ + 17 < 2²⁴ in scaled units, from at most 17 group floors. Its unscaled magnitude is below 55·2¹⁸ < 2²⁴. Multiplication by each strip factor and final flooring therefore contribute in total less than 4(55·2²⁴ + 58·2²⁴ + 1) < 2³⁶. For each residual key, multiplying the split weight by its signed coefficient and reassembling with a 408-bit shift is exact. All correction errors together are below 58·2¹⁹ < 2²⁵. The total field error is below 2³⁷.

Write D,Vⱼ for the integer results and Xⱼ = U Aⱼ/A₀ for the exact answer in BF16 least-subnormal units. Physical mass lies between 2,048/55 and 2,048·55, irrespective of signed terms. Thus 2⁸²¹ < D < 2⁸³³, |Vⱼ| < 2⁸⁴⁰ and |Xⱼ| ≤ 2¹³³. This gives

    |Xⱼ D − U Vⱼ| < (2¹³³ + 2¹²⁶)·2³⁷ < E = 2¹⁷⁶.

This is an absolute enclosure. It remains valid in deep cancellation.

## Delivered words and the inclusive threshold

For magnitude p = U |Vⱼ| the approximation p/D has error below E/D < 2⁻⁶⁴⁵. Fold marks a lane uncertain for p ≤ E or if the doubled signed distance from its rounding midpoint in numerator units has magnitude at most 2E. With no risk bit, the entire enclosure lies on one side of the relevant midpoint. A binade boundary itself is representable, and the nearest midpoint on either side is at least half a least unit from that boundary. Exact zero takes +0 and an established negative nonzero value rounding to zero takes −0. A rounded approximation of zero or equality at an approximate midpoint alone cannot decide a sign or an exact tie.

If m = max p/D ≥ 15, the approximate nearest vector has true error at most 2(max(1/2,m/256)+E/D) < (m−E/D)/10. This proves accuracy even when some signed nearest words remain uncertain. Count full nearest evidence only where every risk bit is resolved.

A separate short test can prove impossibility even with uncertain signs. After the large-vector check, let P be the maximum approximate p over lanes without an exact identity. Any excluded exact lanes are known zeros here. If P > E and 2(P + E) < D, at least one true lane is nonzero and every true lane has magnitude below half a least unit. A nearest vector has all magnitudes zero, so the minimal relative norm error is exactly one. This excludes every finite BF16 answer without claiming any zero signs. A true all-zero target cannot meet the first condition.

If the short test does not apply, Fold withholds on any remaining unresolved lane. For certified nearest magnitudes zⱼ the grid spacing is one. Set k = D zⱼ, e = p − k. The exact constraint is 100 ‖X − z_signed‖₂² ≤ ‖X‖₂². Replacing p by p+δ with |δ| < E changes 100e² − p² by 2(100e−p)δ + 99δ². Summing four lanes using |e| ≤ D/2 and p < 15D gives a scaled error, including four final floors, below

    (520 D E + 404 E²)/S + 4 < 2²⁰⁴.

Hence a computed loss ≤ −2²¹⁴ proves delivery, while ≥ 2²¹⁴ proves strict impossibility because the nearest vector minimizes squared error over finite BF16 vectors. The intermediate band abstains. Equality in the original criterion is feasible. A separate exact identity can certify equality, including the all-zero target, which admits only a zero output. For example, if every physical per-key signed sum vanishes in a lane, that lane is exactly +0 for all queries. Only use such identities after checking their premises on the physical data.

## Exact constant lanes

For one lane j let Tⱼ be its signed tick total over the wire. If every nonempty projected score class s satisfies 2,048 v(s,j) = c(s) Tⱼ with v(s,j) the class tick sum and c(s) its row count, then yⱼ = Tⱼ / 2¹⁸ exactly. It suffices to check a finer partition on which the score is constant. Thus the per-key mask works for any query, the per-x mask for b = 0, and the per-y mask for a = 0. A zero total without the class identity does not suffice.

The exact routine maps Tⱼ = 0 to +0. Otherwise let n = |Tⱼ| and h = bit_length(n) − 8. Round n/2ʰ to nearest even u by an integer shift and remainder comparison. For h ≤ 0 the significand is exact. In least units the answer is u·2^(115+h), so the magnitude word is 128(115+h)+u, including carries. The sign is the sign of Tⱼ. Every nonzero exact lane has magnitude at least 2¹¹⁵ in least units. To check all 524,289 allowed signed totals independently, run from the extracted source directory

    python3 -IBS - <<'PYBLOCK'
    import os, sys
    sys.path.insert(0, os.getcwd())
    import mosaic, referee
    m = mosaic.F.Meter(20000000)
    for t in range(-262144, 262145):
        if mosaic.exact(m,t) != referee.rnd(t,262144):
            raise ValueError(t)
    print("PASS",524289)
    PYBLOCK

The common gate proof applies using exact magnitudes for certified lanes in the maximum m, with zero approximation error for those lanes. Assigning the peak flag to 16D on any nonzero exact lane merely selects the large-vector test. It does not substitute 16 for that magnitude in the mathematical bound. When only certified zero lanes are removed, their loss is exactly zero. If every lane is certified zero the whole output is exactly zero. These extensions preserve the inclusive threshold.

## Arithmetic limits

A correction score has magnitude at most 2,048. Its weight has magnitude below 55S, so its upper limb is below 2⁴¹⁴. A residual coefficient fits 20 magnitude bits. Each recombined product and any partial field fit within 844 magnitude bits using the absolute-sum bounds. In the template pass, partial profile limbs are below 2⁴²⁷, and strip products fit 850 magnitude bits. In the gate p < 2⁹⁶⁶. Splitting D before multiplying by the significand keeps shifted endpoints within 970 bits. Small-loss factors have magnitude at most 20D, so their upper limbs fit 430 bits. These operations respect 511-bit multiplier inputs and 1,023-bit outputs. Preparation, auxiliary routes and checks are separately metered.

For the basic sum with at most five profiles with a single common ROM cache, a conservative numerical charge is

    5·256 + 6·5·256 + 34·5·17 + 4(7+31+6+5(6+31+3)) + 4·342 + 800 = 14,994.

For each signed residual allow 5 for the dot, 1 for membership and 5 narrow sums to merge equal scores. Allow at most as many grouped terms as residuals. Each term needs at most 5 checks for complete cancellation, 3 operations for address arithmetic, 31 credits for the table product, 6 for a split, 5 checks for zero coefficients and 5(8+3+3+3) for limb products, shifts, recombinations and accumulations. Add two axis-mask tests. Even paying both costs for every term gives 14,994 + 32(11+135) + 2 = 19,668 credits. The 800 gate allowance covers four lanes at 100 each, four small-loss terms at 64 each and fewer than 40 shared credits. The exact route fits inside each lane allowance. These charges use one ROM cache and exclude fixed field extraction and structural addressing. A short budget can still trigger a hold.

The 19,668 ceiling is for at most five profiles. Replacing five by nine in the inner loops gives a conservative 28,124, larger than 24,576. The wider mode therefore relies on measured per-request charging with mandatory abstention before any overrun. This bound gives no guarantee of completion for the wider mode.

The narrow packet uses a 39-byte header, at most four explicit profiles of 512 bytes and at most 32 corrections of 14 bytes. It therefore takes at most 2,535 bytes, at most five 512-byte visits. The expanded narrow Fold layout takes at most 2,624 bytes. The wide packet uses the same header length, up to eight explicit profiles and 32 corrections, at most 4,583 bytes or nine visits. The wide layout omits constant-lane masks, so the general gate must prove its own decisions. For up to nine profiles, query storage can use 28,119 bytes for cached bank entries, 342 flags, the 151 named-constant bytes, up to 6,144 bytes for the packed form, 4,672 bytes for the expanded Fold layout, 128 registers of 128 bytes and up to 8,192 temporary bytes for grouped coefficients, indices and staging. This compact schedule totals 64,004 bytes and fits 65,536 bytes. It gives no bound on the Python heap. The separate startup, stream scan, any fallback, archive compression, receipt handling, and replay are outside the per-call ceiling. A data archive cannot replace the online packet or the original wire.
