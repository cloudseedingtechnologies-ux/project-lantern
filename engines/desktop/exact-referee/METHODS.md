# How to certify a final vector without losing tiny targets

## A test on the delivered words

Let the stored logits be sᵢ = Q·Kᵢ. Use exact dyadic dot products on the stored BF16 words and scale one. Every finite BF16 number is an integer multiple of 2⁻¹³³, hence every dot product is an integer multiple of 2⁻²⁶⁶. Group equal logits s, counting each row. Let nₛ be its count and Vₛ its vector sum. Let z be all 64 actual returned coordinates widened without changing values. Work in integer units of 2⁻¹⁰⁷⁴ for the vectors.

    D = Σ nₛ exp(s)                     D > 0
    N = Σ Vₛ exp(s)                     y = N / D
    H = Σ (nₛ z − Vₛ) exp(s)           H = Dz − N

Then 10‖z−y‖₂ ≤ ‖y‖₂ is equivalent to **100‖H‖₂² ≤ ‖N‖₂²**. No floating-point square root, small positive denominator or rounded target is needed. If the true target is exactly zero, this inequality requires every output coordinate to vanish. The requested format is checked before the decision. Signed zeros are numerically equal and retain distinct byte identities.

### Calculation A · collect equal exponents

[referee.py](src/referee.py) forms coefficient pairs for the exponential polynomial

    Σₛ,ₜ [100 (nₛz−Vₛ)·(nₜz−Vₜ) − Vₛ·Vₜ] exp(s+t).

Equal exponents are combined exactly. A strictly positive or strictly negative list gives the sign immediately. An empty list proves equality. Otherwise divide out the largest remaining exponential and the common positive integer factor. For each nonnegative gap g, enclose exp(−g) on a dyadic grid. At g ≥ p the upper endpoint 2⁻ᵖ suffices since e > 2. Else halve g k times until the reduced gap is at most 1/8. Alternating Taylor sums ending on an odd term are lower bounds and the preceding even sums are upper bounds. Round every term outward with p+k+16 fractional bits and square both nonnegative endpoints outward k times. The requested precision increases from 128 to 4,096 bits if necessary. A remaining straddle is HOLD. This calculation is limited to 96 distinct scores because the pair count grows quadratically.

### Calculation B · bound each coordinate separately

[linear.py](src/linear.py) uses a different exponential enclosure. It computes lower and upper bounds on ln 2 using 2 atanh(1/3), accounting for each integer rounding and bounding the remaining geometric tail by 9/8 of its first term. For nonnegative score gap g choose r = floor(g / upper_ln2), so u = g − r ln 2 ≥ 0. Require the computed interval for u to be within [0,1]. Enclose exp(u) by its positive Taylor series with outward integer rounding. Once a term has index at least one, the subsequent ratios are at most 1/2. Twice the current upper term bounds the remaining series including that term. Reciprocate outward and retain a separate factor 2⁻ʳ. If g ≥ 4096 or r ≥ 4096, [0,2⁻⁴⁰⁹⁶] suffices. A zero output lets one remove every group whose Vₛ is exactly zero from both sides before choosing the common shift.

All signed numerator and difference components are added as intervals on one integer scale. For [a,b] the minimum squared magnitude is max(0,a,−b)² and the maximum is max(|a|,|b|)². Use the error upper and target lower to prove PASS, or the error lower and target upper to prove FAIL. Increase the working precision from 64 to 128, 320 and 768 bits before returning HOLD. The exponent scale is separate, so 64 working bits here do not mean binary64 arithmetic. For fixed precision and vector length the enclosure pass scales linearly with the number of distinct scores. Grouping also sorts the integer keys.

The two calculations share input parsing and output-format checks. On the finite grid the linear method settled all 2,700 old deliveries and 2,748 new synthetic witnesses at its first precision. One deliberately exact boundary with three distinct logits produced overlapping intervals. Calculation A resolved equality by cancellation of every coefficient. [score.py](score.py) uses every decisive available verdict and returns HOLD if they disagree or all abstain.

A third implementation by an independent reviewer decodes directly from the rc1 capture. It uses exact rational numerator and denominator intervals, adjacent 192-digit decimal neighbors and a convex quadratic, with no shared scorer code. See [its scope](independent/README.md). It agreed on every original raw call, true verdict and modeled reporting verdict. The ordered 864 missed raw-line digests, decoded to bytes before concatenating, have SHA-256 `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`.

## Why the reporting rule can lose the answer

Lines 1802–1829 of the pinned V72.3 CUDA file contain the host reference. The numerical reporting expressions at lines 2088–2091, 2220–2225 and 2253–2259 compare against a quantity formed from serial binary64 sums of squared components. A zero reference norm selects absolute error, with threshold 0.10 + 10⁻¹². The direct comparison in the FP64 G1 branch is a different check against another implementation. See [counter interpretation](advisory/README.md).

[reporting.py](src/reporting.py) models C++ source order, separate nearest-even binary64 operations, gradual underflow and correctly rounded exponential values. For each of the five distinct rounded gaps, its outward endpoints round to the same word. Actual compiler choices and device behavior were not observed. It consumes old rc1 returns as proposed answers. It does not recreate or execute an engine.

- On the 864 affected calls all returned coordinates are zero. The exact target is nonzero, so relative error is exactly one. In these cases the winning value sum vanishes and every smaller term has gap at least 540. The L1 sum of the remaining grouped coefficients times 2⁻ᶠˡᵒᵒʳ⁽ᵍ⁾ divided by the number of maxima bounds each target coordinate below 2⁻⁵⁴⁰. The stored-input calculation checks this stronger size condition on each case. The independent calculation proves nonzero and the same magnitude limit by another method.
- Even a correctly rounded target of this size has each square below half the minimum binary64 subnormal, 2⁻¹⁰⁷⁵. The error squares also vanish. The actual serial model retains a nonzero target word in 720 misses and loses the target earlier in 144. Indices 64 and 75 are examples in the two categories. [triage.py](src/triage.py) isolates the final reduction without changing those reference words.
- For equal scores and four zero sinks, use three cold values 2⁶⁴, 2¹⁰, −2⁶⁴ on one axis with all other values zero. Every entry is exact BF16. The true result is 256/33. For p = RN(1/132) the middle contribution is below half the upward spacing at p·2⁶⁴. It vanishes, then the large values cancel. Swapping the last two values preserves the exact target and restores a nonzero reference. The proposed zero is wrong, while 7.75 has relative error 1/1,024. Both modeled reporting votes flip under this permutation.
- At the upper boundary, use values 1320 and −2⁻³⁰, all other entries and logits zero, and propose 11. The true relative error exceeds 1/10 by 11/14173392076790. The reporting margin lets this pass. Using −2⁻⁶⁰ instead hides the difference in the reference itself. An extra tiny component at coordinate 63 also changes an exact equality into a failure. The [small controls](expected/synthetic/cases.json) record correct answers, wrong answers, exact zero, nonuniform scores and both signs.

## The conditional 11E guard and the absolute budget

The source at lines 1262–1266 and 1577–1581 combines a numerator charge, a denominator uncertainty term, a division charge and an output charge. The ten logged Lean theorems supply useful algebra under hypotheses. The log is producer evidence. No Lean kernel was run here. The following separate real-vector argument explains why an absolute-distance claim and a relative-accuracy implication need different checks.

Let D be the true positive denominator, A its positive selected midpoint, α=A/D, h the rounded quotient vector, z the final vector and y the true target. With estimated numerator N̂, set v=N̂/A−h and w=(N−N̂)/D. Then y = α(h+v)+w. Assume ‖v‖≤d, ‖w‖≤R, ‖h−z‖≤q, ‖h‖≤H, r≥|α−1| and a verified real inequality B≥R+rH+d+q. The usual denominator interval yields r when its lower endpoint is strictly positive and it actually encloses D. Require **11B ≤ ‖z‖**.

1. For α≤1, ‖y−z‖≤R+rH+αd+q≤B. The reverse triangle inequality gives ‖y‖≥10B.
2. For α>1 the division term scales with α. The same bound gives ‖y−z‖≤αB. Also

       ‖y‖ ≥ α(‖z‖−q−d)−R
           ≥ 10αB + α(B−q−d)−R
           ≥ 10αB.

Thus the relative rule holds under those assumptions. To claim a separate absolute error budget, a sufficient replacement is R+rH+(1+r)d+q with outward rounding. The original unscaled B can be too small in the abstract equations. For α=17/16, h=z=1, v=2⁻²⁴, w=0, H=1, d=6·10⁻⁸ and r=1/16 the absolute excess is 349169/104857600000000. The relative rule still holds. This real-arithmetic example makes no claim that those exact terms occur in a kernel. In a finite signed scalar test 686 of 11,156 admitted algebraic cases exceed the unscaled distance allowance. All satisfy the relative implication, including 48 gate equalities.

### Upstream premises that still need checking

The [independent bridge review](bridge/README.md) supplies controls for a mean residual lost to cancellation, key reconstruction rounded to zero error and scaled upper norms that omit small components. Additional padding elsewhere may cover the deficits. The conditional proof above does not establish these missing premises.

[premises.py](src/premises.py) tests exact substitutes. In units U=2⁻¹⁴⁹, all finite binary32 values and widened BF16 values are integers. With a stored centroid c, put Sⱼ=Σᵢ(Vᵢⱼ−cⱼ) in integer units. For a 128-row page, test a nonnegative supplied mean-residual bound δ by (128·δ/U)²≥ΣⱼSⱼ². Each magnitude is below 2²⁷⁷ units. A residual magnitude is below 2²⁷⁸, a component sum below 2²⁸⁵ and the 64-square sum below 2⁵⁷⁶. Binary search of nonnegative finite words yields the smallest valid upper value or an explicit overflow status. Key errors use the same scale for |K−kmin−code·step|. No square root or cancellation-prone floating sum is needed.

## Scope and figure provenance

The prescribed grid and the 180-call archive are separate populations. Historical decisions are preserved. The large synthetic control uses 32,768 distinct logits −i/4096 and 64 value coordinates in [62,66]. Convexity gives an independent check. The all-64 answer has relative error at most 2/62, the all-80 answer at least 14/66 and the all-zero answer exactly one. These are mathematical controls, with no performance extrapolation.

The [original figure](Reporting-checks.svg) comes from [figure.py](figure.py). Run `python3 -IBS figure.py ../new-figure.svg` inside a verified extraction. The figure reads two fully pinned per-row files, including the serial ledger SHA-256 `77d8b4442c439f97d55fdd8cd3cc1e377e8875ab8bd5727c98e4ad46e04354f8`. Counts are exhaustive for this archive. No sampling, imputation, clipping, interpolation or confidence interval. All bars span 1,116 wrong returns. The right column has a different denominator of 1,584 accurate returns. The script cross-checks the totals and four plotted widths. The optional PNG preview is rendered with Inkscape 1.4 at 1,360 × 790. The SVG is the reproducible source.
