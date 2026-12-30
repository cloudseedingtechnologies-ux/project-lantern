# Why the Orbit comparison is sound

The physical target is the vector of four weighted means, each divided by 128. Write T = exp(1/512), s = ax+by and X = 2^133 y. A BF16 unit at zero is 2^-133. Compute a nearest word in each lane, round ties to even and retain the sign of strict negative underflow. Numerical accuracy and signed nearestness are separate claims.

## What grouping preserves

Add the counts and four signed tick sums first at the exact key pair and then at equal integer scores. Each count is positive. Each occupied projected bin contributes count times T^s to the denominator, even when all its signed sums are zero. Every score is in [−2048,2048]. The result after these two exact groupings is identical to a raw row calculation.

For any rational r, X_j = r implies every projected coefficient 2^126 V_sj − r c_s vanishes. Clearing powers of T and rational denominators gives a polynomial in T. This number is transcendental since its 512th power is e. The converse follows immediately. Thus true zeros and exact BF16 midpoint ties survive replacing the exponentials by any strictly positive function of s. This includes the retained integer weights. The test for a zero vector inspects the projected signed coefficients. A tiny retained mean alone cannot prove zero. See the separate zero check for Direct.

## Two levels of retained weights

Write s = 64h+t with 0 ≤ t < 64. The two real factors u, v are exp(h/8) and exp(t/512). Put M = 2^p. The exact floors of M times both factors are recovered on this finite grid. The Q704 builder is checked by rational enclosure. The low bank is extracted from the high bank.

* For p = 248 multiply the factor floors and shift down by 248. The discarded fractional part costs less than one unit. Including both floors gives one-sided relative loss less than (1/u + 1/v + 1/(uv))/M < 111/M.
* For p = 672 split the first integer after 424 low bits and the other after 248. Retain the product of the upper limbs and floor each cross product separately. The omitted low product divided by M and each discarded cross remainder are below one. Relative loss is less than (1/u + 1/v + 3/(uv))/M < 220/M. The unnormalized low accumulator is permitted to carry. See planar_budget/REVIEW.md for the precise decomposition and widths.

orbit9/weights.py checks all 4,097 actual approximations at both levels against rational lower and upper bounds. The worst upward-rounded scaled losses are 91 and 162 respectively. No lookup needs a fractional comparison at runtime.

## Error at the rounded output

Let δ be one minus the retained weight divided by the exact scaled weight. Take expectations under the true normalized weights. For one coordinate set x = 2^126 v_tick. Its magnitude is at most 2^133. Let Y be the retained mean in these units. Then

    X − Y = Cov(x,δ)/(1 − Eδ).
    |X − Y| ≤ 2^132 ρ/(1 − ρ)       when 0 ≤ δ ≤ ρ < 1.

This follows from Cauchy–Schwarz and SD(δ) ≤ ρ/2. Using ρ = 111/2^248 at F = 108 or 220/2^672 at F = 532 gives an error below 2^-F. Put K = 2^F. A signed Euclidean division forms floor(KY) and sets the last bit to one only if the remainder is nonzero. For the high path the 658-bit shift is decomposed into 327 and 331. The resulting integer μ satisfies |μ − KX| < 2. This odd intermediate cannot cross or falsely equal an exact dyadic rounding boundary. Thus the word is nearest to Y. It can differ from nearest to X when the true word lies almost halfway or the true value lies extremely close to zero. The low contact guard recomputes any active lane within one integer of such a boundary, if the two-pass reserve fits. There is no universal signed nearestness guarantee on the final high path.

For a proposed BF16 vector Z in the same units as X, the exact gate is

    ||99X − 100Z||² − 100||Z||² = 99 (100||X − Z||² − ||X||²).

For each lane write x = |μ| and k for the proposed magnitude. In the small branch, k is an integer. An upper bound on |99KX − 100KZ| is |99x − 100kK| + 198. Pass if the sum of its four squares is at most 100 times the sum of the (kK)². To exclude every word, use the distance to the BF16 set, which is 1-Lipschitz. Its one-dimensional lower bound is max(0, |x − kK| − 2) in these fine units. Exclude strictly if 100 times the sum of the squared lower bounds exceeds the sum of (x + 2)². An overlap with neither certificate yields a retry or HOLD.

When max x + 2 ≤ K/2 and the target is proved nonzero, zero minimizes the error and has relative error one. When max x ≥ 15K the norm of X is at least 15 − 2/K. Standard BF16 nearest rounding contributes at most 1/256 of the center norm plus one in these units for the four rounding tails. Add at most 4/K for the displacement. This gives a strict relative error below 10%. Exact vector zero passes only with numerical zero. Rational enclosure of the true physical ratio is used for every retained research claim. No printed decimal is used for a gate.

## Selection and practical bounds

Write J for distinct key pairs and P for distinct projected scores. The 2-byte header and 110-bit sites use ceil(110J/8)+2 bytes. At J = 558 this is 7,675 bytes or 15 visits. Projection costs 11J − 5P. Counting public blocks, partial sums, two-digit division, the final checks and dispatch gives a high-only reserve 11J + 49P + 1,706. Two passes fit under 11J + 69P + 2,600. Consult orbit_checks/deliver/README.md for the independent invoice. The earlier design estimate in planar_budget omits final dispatch and witness costs. Use the implemented bounds.

Before requests are known, Switch upper-bounds P by min(J,1 + 16 max(Δx,Δy)). It requires J ≤ 558 and a high-only reserve at most 24,576. Thus all supports through 381 sites fit, including 24,566 credits at the boundary. Every subset of a 22 by 22 consecutive grid fits. This bounds resources. An unresolved mathematical comparison still withholds output. For eligible streams Orbit takes the high stage immediately if there is no two-pass reserve at the actual P. Otherwise it tries the low stage first. Outside eligibility Switch releases the initial attempt and prepares Split, charging both raw accesses and both setup fees. There is no online rescue with an uncharged second reader.

A possible compact high layout is 4,097 slots of 12 bytes, 1,116 live-score bytes, 10,965 cached bytes and 4,096 bytes of control and temporaries. Total scratch is 65,341 bytes. Public factors occupy 15,093 bytes plus 386 bytes of masks. Sealing can use two 14,336-byte row arrays, counters, and a streaming output. Serialized input, packet, public, scratch and descriptors have a joint logical ceiling of 171,665 bytes. These are constructive layouts and numerical counts. Python objects, diagnostics, wall time, digest operations and real device traffic are outside this model.

## How to challenge the result

Run portable/smoke.py from a verified reader kit. Recompute orb24 and orb25 from their raw bytes. Their nearest words agree and their exact outcomes differ. Inspect the signed coefficient product in orbit_checks/deliver for the 33-factor low-precision sign reversal. Rebuild the eight summary tables. Compare both sides of the workload reversal before recommending a reader. Examine the extra 66 sign fixes separately and retain the fresh limitations of applying only a sign fix to Split. A public-looking hash alone cannot establish custody, author identity or the ordering of experiments.
