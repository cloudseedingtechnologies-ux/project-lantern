# Numerical methods and limits

## Scope and freeze

Carbon W142 document 411, lines 29–34, defines A1 on the exact real values of the stored tensors. The returned vector is the vector after any shrinkage and rounding. The experiment uses one head, d = 64, four sinks, one 128-row cold page, scale 1, no trailer, 132 total rows. The call uses binary64 0.1, exactly 3602879701896397 / 36028797018963968. The referee uses exactly 1/10. A refusal is a separate outcome.

The enumerated reference was written first, then a second mathematical check and a local Astralis save. The rare Q112 endpoint behavior, raw input/output layout, claim tests and 32 controls were fixed before the native capture or review of any new candidate results. The authors knew the prior two v1.2 observations and the supplied fixture design. The exercise uses a locally frozen arithmetic check on these fixtures. Repetitions are not statistically independent. Post-capture diagnostics are identified below. The freeze hashes are local commitments, without an external timestamp authority.

- Exact reference file SHA-256 `6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976`
- Checker manifest SHA-256 `012f953b21bbdff9a6642113419febec5c4f97c44eede5672f53a739c1306005`
- Original transcript SHA-256 `8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66`

## Independent reference

Write n = 132 − m and δ = 2⁻⁵⁶ d. The exact scores are S² + 65536, S² + δ, S². Subtracting the maximum cancels the common shift. Put

```text
a = exp(−65536)
h = exp(−65536 + δ)
R = b h + (n − b) a
Z = m + R
weights per row = 1/Z, h/Z, a/Z
target coordinate t = (m + v R) / Z
```

For v = +1 this is 1 exactly. For v = −1 the deficit 1 − t = 2R/(m+R) is strictly positive. Since e > 2 and every nonmaximum gap exceeds 65535, each a and h is strictly below 2^−65535. Thus 1 − t < (2n/m) 2^−65535 < 2^−65526. For compact records the code uses a looser H = 2^2048. The following open bounds are sufficient, and strictness rules out false point claims at 1, 1/m and 0.

```text
(mH − n)/(mH + n) < t < 1             for v = −1
H/(mH + n) < w_max < 1/m
0 < w_nonmax < 1/(mH)
```

The tail family has one nonzero logit −g, 131 zero logits, and a single possible value A. Put u = exp(−g). The special weight is u/(131+u), every other weight is 1/(131+u), and t = A u/(131+u). The g = 712 case uses Q = e₀. For g = 708 + j/256, Q = e₀ + e₁ and K₀ = −708e₀ − (j/256)e₁. Each stored term is exact BF16, including both j = 190 and 191. The amplitudes are 0 and both signs of 2²⁰, 1, 2¹⁰⁰, 3/2, 2⁻³⁸ and 2⁻⁸⁰. Every nonzero amplitude has a nonzero target, even below the format grid.

Three separate computations check the references.

1. `reference.py` brackets exp(−g/1024) between the odd 65th and even 64th Taylor sums. Terms decrease strictly because 0 < g/1024 < 1. It rounds the endpoints outward to integers on the 2^−1536 grid and squares ten times, flooring the lower and ceiling the upper endpoint after each square. The positive lower bound survives. It applies the monotone weight functions with exact rational arithmetic. Negative signs reverse the endpoints.
2. `crosscheck.py` decodes the BF16 data, recomputes each logit, and uses an independent 2^−3072 maximum-family pad. For tails it sums the positive series for exp(+g) directly through order 2304, with directed integer arithmetic on a 2^−640 grid. The omitted positive terms sum to at most the last upper term times g/(2305−g). Reciprocal bounds lie strictly inside the first bracket for each gap.
3. The independently authored `independent_reader.py` reads no reference or adjudication files. It uses integer BF16 quanta 2^−133, exact dot products in units of 2^−266, a 96th-order positive Taylor bound on the reduced argument and corner ratios over grouped masses. All nontrivial mass bounds are strict. The true ratio is a convex combination of the corner ratios with strictly positive weights after scaling by their denominators. It checks the raw vectors in binary64 subnormal quanta. It shares the single original capture and the Python standard library. It checks the original simulator execution independently.

The primary truth intervals in `frozen/reference.jsonl` use reduced numerator/denominator strings. A pair labeled open has neither boundary included. Equal endpoints are exact points. Squared relative errors use closed enclosures, except exact values. The zero-target case is handled directly.

## Physical input and transformations

Original row labels are zero-based. The two preselected holdouts are `swap4`, swapping 0↔4, 1↔5, 2↔6 and 3↔7, and `split`, swapping 0↔131 and 2↔65. Both permute K and V together. Each of the three orders is tested unchanged and after mapping eⱼ to (−1)^(j+1) e₆₃₋ⱼ in Q, K and V. All unspecified words are +0. The maps leave logits invariant up to row order. The output axis moves from e₀ to −e₆₃.

The maxima grid has 4 multiplicity pairs × 2 shifts × 4 d choices × 2 signs = 64 base fixtures. The tail grid adds 3 gaps × 13 amplitudes = 39. Multiplying 103 by six transformations yields 618 fixtures, each with six ordered calls. Some parameter choices coincide bitwise, including different b labels at d = 0. Each fixture retains its request identity. `results/duplicates.json` compares row groups after removing just the varying sequence number.

The observer reads BF16 words and widens them to FP32 exactly. Sealing uses the unmodified default 402 sealer. `wire.py` independently decodes all eight serialized packet positions, the header and all six part CRCs, the cold-key format and full V bit planes plus exceptions. Position 0 contains the four sink K rows then the four sink V rows. Position 1 is the 832-byte header. Position 2 is the key page. Positions 3–7 carry the value planes and can include an empty final part. The reader compares every BF16 word in physical order and verifies the FP32 query. It also checks counts, bytes and fetch bitmaps. Temporal order is inferred from the single-page source. The link does not expose a timestamped fetch trace.

## Adjudication

For true vector t eⱼ and full returned vector z, the decision is

```text
99 t² − 200 zⱼ t + 100 Σ zᵢ² ≤ 0.
```

For proxy y and pre-output radius E, test t² − 2 yⱼ t + Σ yᵢ² − E² ≤ 0. Convexity bounds the maximum by the endpoints. The minimum occurs at the clamped vertex. A zero minimum only on an excluded endpoint is a strict failure. An unresolved overlap stays HOLD. These two tests do not rely on the correctness of the weight helper. In particular, zero can pass the first test only for a zero target.

Format representability uses exact round-to-nearest-even grids, including spacings 2^−1074, 2^−149 and 2^−133. To test whether any legal delivery exists, zero out inactive coordinates and seek a format point in [0.9 |t|, 1.1 |t|]. Directed bounds establish success over the whole truth bracket or impossibility over its union. A nonzero representable value need not fall inside that band.

The budget tests use 411 section 4. Link 1 is zero representation error for A1. Link 2 compares the target with exact center weights applied to stored values. Link 3 checks replacing those values with the page approximation. Link 4 checks the exact center-weighted approximation against the nominal proxy. A separate Link 2 calculation uses the progressive V(s) wording from 407. This uses the pinned decoding sequence and exact grouped weight bounds. The output diagnostic checks the distance from the proxy to the actual return. It is never added to the pre-output radius. Box-03 checks

```text
||0.99 y − z||₂ + 0.99 E ≤ 0.1 ||z||₂.
```

The checker compares squared rational norms after isolating the cross term and checking its sign. A true conditional inequality here does not make the supplied E a valid bound. See the 1,152 false proxy enclosures. A refusal has no y or z in the API. Any attached diagnostic terms are kept outside the delivery counts.

## Weights and proof availability

The fast observation is a separate call to 407’s public midpoint/radius routine on the same lossless Q and K. Endpoints are interpreted as the exact sum and difference of the reported dyadics. The Tier 1B integer intervals are reconstructed from the source for this gap domain only. Three orthogonal-value calls per fixture observe the original Tier 1B helper’s center weights rounded to FP64. All 81,576 values agreed with the principal reconstruction. These probes do not expose low Q112 bits or a standalone internal proof. No helper result replaces an actual router return.

For L = 2^112 and a near gap g = 65536 − δ, the upper gap integer is ceil(gL). With d = 0 the large-gap shortcut applies. With d = 2⁻⁵⁶, gL = 2^128 − 1 is representable. With d = 2⁻⁵⁷ or 2⁻⁶⁴, gL is 2^128 − 1/2 or 2^128 − 1/256. The upward endpoint is 2^128. At 407 line 1118 it wraps to zero. In this domain the large positive arguments yield [0,1] in Q112 units while the wrapped zero yields [L,L]. Combining the two gives reversed [L,1]. In fixture 28 the low exponential sum is 3L and the high sum is 2L+130. The maximum and near weight pairs reverse, and their midpoint radii clamp to zero. Order and representation fail before these could be used as enclosures. The failure here precedes weight division.

At 407 line 1140 the addition reads the exact-division flag and calls the divider in separate operands. The checker keeps the conventional post-call reading and the alternative early read, which may raise an exactly divided endpoint by one Q112 unit. It bounds even mixtures of those center choices for the link tests. The 288 affected deliveries have reversed intervals under both readings. `w_sum_all_orders` conservatively leaves 144 center normalization claims undecided. The main delivery and proxy results never depend on this ambiguity.

Separate questions are whether every weight is contained, whether the center sum equals one, and whether any probability vector is feasible. For the last test, intersect ordered intervals with [0,1] then require Σ lower ≤ 1 ≤ Σ upper. An unrepresentable or reversed witness is ineligible. Approximate centers need not sum to exactly one when their radii accommodate the residual. A normalization diagnostic alone cannot prove containment.

A fixture evidence PASS requires a matched raw record, witness, acceptable delivery, format, ordered and feasible weight enclosures, and checked budget components. This describes a finite external reconstruction. No native standalone proof object was available. In the isolated binding control, a missing detached proof yields HOLD and an explicit contradiction yields FAIL. The full replay stops on a missing ledger proof, a missing mandatory raw field or any mismatch with the sealed record. The ledger binds the source digest, original request, stored data, wire, setting, raw result, observation source and independent reference. The external ZIP pin anchors the ledger. No digital signature or external attestation is claimed.

## Refusal diagnostics

These are post-capture source deductions in `refusals.py`. They do not alter the frozen main claims. For the lower transition every nonzero row reached a refusal. At this status the one-page source reaches exact decoding and retains the fast diagnostic budget if the alternatives are unsuccessful. With one nonzero V value, the last fast multiplication can be reconstructed from the observed midpoint.

Write u = 2^−1074. For the special weight at 708 + 190/256, the observed midpoint is 24328925257086 u. With physical amplitude −2⁻⁸⁰ the exact product is negative and has magnitude strictly between 0 and u/2. Round-to-nearest-even gives negative zero. The conditional absolute value at 407 lines 173–174 preserves that sign bit. The shift at line 236 tests the sign and exponent together, treating negative zero as normal. With a power-of-two V the product-error charge is skipped. The raw arithmetic budget is zero for those 36 refusals. The positive counterpart has a positive charge. The combined recorded radius still covers the inferred proxy in all 432 lower-transition refusals.

For a charged subnormal product, the local error is 3u after upward addition. Its square rounds to zero and the two upward steps give 2u. Subsequent positive additions, including zero addends, give a square ceiling of 130u for axis 0 or 4u for axis 63. An integer square root followed by the two upward steps reproduces the recorded arithmetic budgets exactly. Product sign is inferred from the source and words. The router exposes no product trace.

A separate scale issue explains a conservative refusal. For 48 refused FP64 requests, reconstructing the nonzero unshrunk fast product p gives 11 E ≤ |p|, the exact Box-03 inequality when z = y = p. However, any positive residual sent through the squared upper-bound path at 407 lines 384–422 contributes at least 2u before the square root. The left side then exceeds 2^−537. Its grid spacing is at least 2^−591, so every coordinate of the tiny proposed z floors to zero on the right. The nonzero left side cannot pass this grid check. These are mathematical diagnostics of the final fast attempt. They are never credited as deliveries.

For the midpoint exponential, the source calculation at 397 lines 175–183 takes k = −1022 and −1023 at the two adjacent dyadics. The latter crosses the explicit cutoff. Gap 712 also crosses the direct x ≤ −709 cutoff. At 407 line 876 the proposed tail padding multiplies the minimum normal binary64 number by the binary64 approximation to 10^−308. Its rounded product is zero. The directly observed midpoint and radius for the special token are both zero on the two larger gaps.

