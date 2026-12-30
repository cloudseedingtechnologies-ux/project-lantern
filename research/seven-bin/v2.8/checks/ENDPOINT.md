# Endpoint proof from integer polynomials

For `|T|=2^149`, orient the seven slopes first. Then the single exponential argument is exactly 1. Use the lower rational endpoint `P/Q` and upper rational endpoint `R/S` from `endpoint.py`, with `R/S` reused as the center. The four integer constants are universal for this query magnitude. The compiler takes no words, decision polynomials, answer thresholds or prior verdicts. Run the following from the release root to reproduce the pins.

    python3 -IBS checks/endpoint.py

## Why the interval is strict

For integer n ≥ 1 and 0 < x ≤ 1 take

    A_n(x) = sum_{j=0}^n [(2n−j)! / (j! (n−j)!)] x^j
    B_n(x) = A_n(−x)
    f(t)   = t^n (x−t)^n / n!

Successive integration by parts gives

    integral_0^x exp(t) f(t) dt = (−1)^n [ exp(x) B_n(x) − A_n(x) ].

Indeed an antiderivative is exp(t) times the sum of (−1)^j f^(j)(t) from j = 0 through 2n. At 0 this sum is (−1)^n A_n(x) by expanding (x−t)^n. At x use f^(j)(x) = (−1)^j f^(j)(0). The integral is strictly positive. The compiler checks positive denominators. Consequently every even order is a strict lower bound and every odd order a strict upper bound. A rational x is treated by scaling both polynomials by the denominator to the nth power.

At x = 1 the integer identities checked offline are

    (A_29, B_29) = (R, S)
    (A_30, B_30) = (2P + 101R, 2Q + 101S)
    RQ − PS = 1
    0 < Q,S ≤ 2^160 < Q+S,    0 < P,R ≤ 3·2^160.

The 30th ratio is strictly between the endpoints. It even exceeds their midpoint by direct cross multiplication. Thus

    P/Q < A_30/B_30 < e < R/S,    R/S − P/Q = 1/(QS) < 2^(−316).

This is an exact symbolic comparison. No decimal digits of e or high-precision exponential call are needed. The resulting interval still carries more information than a dyadic enclosure with 184 fractional bits. The additional information comes from both the query restriction and the certified rational representation.

## Sharp sign predicates for the open interval

For any integers A and B with A positive, a root B/A strictly in this interval satisfies

    h = RA − SB ≥ 1,    k = QB − PA ≥ 1,
    (B,A) = h(P,Q) + k(R,S).

Therefore A ≥ Q+S and B ≥ P+R. The mediant attains both bounds. In particular, among rationals of denominator ≤ 2^160 these endpoints are the closest possible one-sided bounds for e. No search or unproved continued-fraction identity is needed to establish optimality. An integer affine form aX+b is decided by the two endpoint signs whenever |a| < Q+S **or** |b| < P+R. Equality of just one endpoint value with zero causes no uncertainty because the argument is strictly interior. The mediant gives a sharp failure for interval information alone at equality of both caps. This sharpness applies to the open endpoint interval and affine sign tests, without asserting that an arbitrary mediant threshold is achievable by a physical attention request.

Dyadic roots admit a stronger result. The exact integer test

    floor(2^j P/Q) = ceil(2^j R/S) − 1

holds for every integer 0 ≤ j ≤ 314. It fails by one at j = 315. Hence this same cell decides the signs of **all** 2^j e − k for any integer k throughout that range, including the entire j = 200 family. The first ambiguous j = 315 remains ambiguous for all larger j by nested dyadic grids. These facts are proven by a finite loop of integer divmods in `verify()`. They require no additional query-time table. In particular, the j = 200 result can be tested directly by two signed cross-products without division. The affine function is a standalone mathematical diagnostic. Its arithmetic should be counted separately if used in an online design.

A verified factorization of a larger polynomial into such linear factors also yields its sign, including odd or even multiplicities. Exact equality of the polynomial product must first be verified. Budget any such factor checks separately. A proof covering a fixed candidate at seven homogeneous controls works directly on the whole interval and does not require a factorization. A failed candidate check alone cannot prove that all BF16 candidates fail.

## Storage and scope

The raw four-word payload is 96 bytes in 192-bit lanes. No center coordinates beyond the upper pair are needed. Endpoint lookup, dispatch and the downstream arithmetic must be counted in the enclosing reader. The compiler and its validation use unrestricted offline integer arithmetic. The distinction is essential to any resource claim.

The optional offline routine `compile_anchor(num,den)` supports other selected positive rational arguments at most one. It computes neighboring fractions around an even-order Padé lower bound by Euclidean division. It emits a cell only after exact adjacency, height, containment of the lower bound and upper Padé comparison all hold. The proof above suffices to check the emitted cell regardless of how those candidate fractions were obtained. A second magnitude such as 1/2 costs another 96 raw bytes in the same layout, plus dispatch. No claim follows for all 2^149 positive query ticks or arbitrary logits.
