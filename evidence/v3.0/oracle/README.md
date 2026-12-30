# Independent scalar reference | Evidence Engine v3

**6,656 decisions. 6,177 feasible, 479 impossible, 0 unresolved.** This is a retrospective full-grid test of four synthetic Factor panels. It is small enough to regenerate without a GPU. Run these commands here with CPython 3.12. The optional full rerun requires Desktop's joined Factor v1.0.0 ZIP.

    python3 -IBS check.py
    python3 -IBS oracle.py /path/to/Lantern-Desktop-Factor-v1.0.0.zip | cmp - truth.csv
    python3 -IBS check.py /path/to/Lantern-Desktop-Factor-v1.0.0.zip | cmp - summary.json

The middle command also accepts a directory containing the original records/ad{Four,Seal,Relay,Side}/streams.{json,xz} files. The first command checks the saved CSV, evaluates controls and recomputes equivalence classes. The third regenerates every row before reading the four original Zero102 ledgers, then joins by full physical input digest and query, checking nearest words even on exclusions and exact returned words on deliveries. The joined archive pin is 0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b.

This reference shares the archived inputs, model definition and standard Python integer implementation with the sender. It uses a distinct alternating series and interval arithmetic. No project solver or generator is executed. The offline checker has no fixed-credit claim. The 224, 480 and 864 fractional precision levels settled 6,373, 251 and 32 requests, respectively. Further 1,536 and 3,072 levels were available. All precision levels apply to the exponential grid only. Earlier work on these streams means that no fresh-draw or population-frequency interpretation follows.

## Argument

The accepted wire is 2,048 little-endian signed tuples of five 16-bit integers with entries in [−128,128], legacy parameter m=7 under the sender's layout, query 1 ≤ |q| ≤ 16. Each tuple contains key k and four value ticks v. The physical coordinate is v/128. Group equal keys into counts dₖ and sums Vₖ. In units of the smallest positive BF16 value, 2⁻¹³³, set

    r = exp(−|q|/512)
    wₖ = r^(128−sign(q) k)
    D = Σ dₖ wₖ > 0
    N = 2^126 Σ Vₖ wₖ
    Y = N / D.

The common shift cancels in the ratio. The alternating Taylor terms for r decrease in magnitude. For odd j the exact truncation through j lies below r and the truncation through j−1 lies above it. Integer division rounds the former down and the latter up on a grid 2⁻ᵇ. Positive interval multiplication with outward rounding encloses each of 256 successive powers. Signed sums swap endpoints for negative coefficients.

For each coordinate, divide by the appropriate endpoints of the positive mass. Rounding both extreme rationals to an identical signed BF16 word proves that word for the interval by monotonicity. The integer rounding procedure chooses the bin spacing from the integer part and rounds the quotient by an exact remainder comparison, including parity at ties. If the endpoints disagree, a constant coordinate can still be certified by exact proportionality to all dₖ. Exact zeros receive +0 and a negative value rounding to zero receives −0.

For decoded BF16 vector Z in the same units, the only acceptance predicate is

    F = ‖N‖² − 100 ‖N−D Z‖² ≥ 0.

Square intervals outward, taking zero as the minimum when contained. A nonnegative lower endpoint proves acceptance. A strictly negative upper endpoint disproves the proposal. When the proposal is the true coordinatewise nearest vector, that strict failure excludes every finite BF16 answer by separability of the squared norm. A non-nearest proposal failure alone yields FAIL, never IMPOSSIBLE. A zero target permits only a numerically zero vector. On overlap, an identically zero coefficient vector for the quadratic polynomial in the weights, formed by convolution in the integer key index, proves exact equality. Otherwise increase the precision and abstain on exhaustion. No separation theorem is needed.

The receipt margin fields enclose F for the shifted weights above. An integer followed by p and a signed exponent e denotes the integer times 2^e. The endpoints retain at most 36 high bits before outward rounding. These are unnormalized score bounds. Nearest words on an impossible case are recorded only as reference witnesses.

## Controls and information loss

The test exercises exact 1/10, a one-word neighbor, one added least subnormal at a contact, exact cancellation, signed zero, proportional ties, malformed input and all 65,278 signed finite adjacent midpoint choices with 65,278 positive flank checks. The archive matches all 6,656 decisions and all 26,624 reference words. Reproducing a nearest answer alone cannot prove the decision. Among 3,475 observed groups sharing the exact signed nearest words and query, 75 contain both verdicts. A deterministic two-answer lookup on that key alone must err on at least 140 requests. A sound lookup restricted to the same information must abstain on all 329 requests in the mixed groups. Neither number constrains a method that stores additional information or reads the raw rows.
