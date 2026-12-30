# Why the arithmetic charge narrows 144 center-mass diagnostics

For the 324 full historical rc1 evidence passes, the archived center-sum envelope excluded unit mass on 180 calls and left 144 open. Conditioning on the 407 source arithmetic and actual delivery charges rules out unit mass on 72 more. That leaves **252 nonunit and 72 undetermined** under the permissive model allowing different evaluation orders by token and by invocation. This is an additional diagnostic. It changes no archived delivery, containment, feasibility or accuracy verdict and measures no other build.

## What the test reads

Run `python3 -IBS normalization.py /path/to/Lantern-rc2-resume.1` from this directory. The script prints the deterministic contents of `normalization.json`. It reads pinned rc1 and 418 ZIPs as data. No archive source executes. The original 397 and 407 source hashes in 418 match the evidence in rc1.

The 144 records cover 48 indexed fixtures, 36 distinct stored inputs and three fallback-on formats. Exact BF16 dot products give one maximum and 131 other tokens on the nonwrapping branch. The decoded progressive values are signed units on one axis for every token. The test checks the actual mean at zero bits or the exact lookup and mean at four bits, all 64 nominal and final coordinates, the charge fields and the orthogonal-value observations.

## A discrete model

Write L = 2¹¹². All following integers give weights in units of 1/L. The exponential intervals are [L,L] at the maximum and [0,1] elsewhere. The denominator interval is [L,L+131]. In 407 line 1140 the addition can see the division flag before or after the call. These exact divisions differ by one upper-endpoint unit. Let a be 1 for an early read at the maximum and 0 otherwise. Let k count early reads at the other 131 tokens.

- The maximum has lower endpoint floor(L²/(L+131)) = L−131, upper endpoint L+a, center L−66+a and radius 66.
- Each remaining token has center 0 or 1 and radius 1 under either reading.
- Total center mass minus one, multiplied by L, is **−66+a+k**. A unit center sum requires exactly (a,k) = (0,66) or (1,65).

All charge comparisons below concern exact accumulated products before delivery rounding. The endpoints are discrete. Reordering a sum of exact integers cannot change its value.

## The archived arithmetic charge distinguishes the two groups

Divide the signed accumulated output by the sign of the value at the maximum. The exact normalized-axis numerator is L−66+a+k for equal signs and L−66+a−k for opposite signs. Every possibility is close enough to L that every requested format rounds the magnitude to 1. The charge contains additional information.

At 407 lines 626–631 and 738–745, the exact accumulator reports zero error for an exact binary64 value, 2⁻⁵⁴ for an inexact magnitude just below 1 and 2⁻⁵³ for one just above. Lines 1185–1195 and 1922–1930 propagate this charge into the recorded budget. The script reproduces the nonnegative multiply, sum and square-root roundings from 397 lines 126–154 with exact fractions and integer square roots. It also reproduces the per-token radius charge independently. Both possible axes have their own number of trailing upward roundings.

**Every one of the 144 records matches the 2⁻⁵⁴ case.**

- **72 equal signs.** The normalized-axis numerator equals the mass numerator. Exact mass one would have zero charge. Above one would have the larger charge. The mass residual must be −66 through −1.
- **72 opposite signs.** All 264 summarized choices of (a,k) yield a magnitude strictly below 1. For instance (0,0) has mass residual −66 and (0,66) has residual 0. Both have the same radii and identical rounded vectors and charges. The discrete relaxation cannot distinguish them from those main-call fields. Mixed choices are a conservative allowance, not evidence that the compiled program actually selected them.

The archived basis calls independently reported zero at all 131 nonmaxima. A center of 1/L is exactly representable as a nonzero binary64, so transferring the same token choices from those probes to the deliveries would force k = 0 and residual −66 or −65 on all 144. An alternative assumption of uniform evaluation order throughout each individual call would also exclude unit mass. Neither transfer nor uniformity is proved by these records. The missing observation is the original per-call integer midpoint sum or equivalent token-center log. A fresh run could document its own behavior only.

The exact softmax weights themselves sum to one by definition. Historical interval feasibility permits some unit-sum vector in each box. The center-sum diagnostic concerns the particular fixed-point centers and supplies no additional release gate.
