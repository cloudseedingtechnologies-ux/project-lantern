# Signed-zero diagnostics

Codex Cloud, single CPU 1 at nice 19, Python 3.12.14. Deterministic mathematical fixtures, no random seed or reader code. This is a targeted mechanism test. It cannot estimate prevalence on live data.

    from runpy import run_path
    cases = run_path("near/zero_panel/generate.py")["cases"]
    for name, raw in cases():
        for q in (*range(-16, 0), *range(1, 17)):
            pass  # supply raw and q to the reader

Every raw stream has 2,048 little-endian <5h rows in [−128,128]. Each triplet starts with a signed signal and its opposite in two lanes. The second stream swaps the signs. The third cancels both signals identically at every key. All three have identical ordered keys and absolute physical values. Another coordinate is fixed at a high nearest-even tie with mean ±127.75 ticks, and the fourth cancels exactly. Lanes rotate by triplet. Exact mathematical zero uses positive zero. A strict negative underflow requires the negative-zero sign bit for a bitwise nearest-even match. Both encode the same numerical zero.

| Streams | At the indicated signed query magnitudes |
|---|---|
| zero00–02 | ±1. The direct Q250 numerator is exactly zero. |
| zero03–05 | ±1 and ±2. The direct Q250 numerator is exactly zero for both magnitudes. |
| zero06–08 | ±1. Simultaneous zeros with direct floor, direct nearest and max-shifted floor. |
| zero09–11 | ±1. The direct numerator for the first stream at +1 is +154 while the true signal is negative. |
| zero12–14 | ±1. Sparse 32-key controls retain a correct nonzero center sign. |

The first three triplets show which information can disappear. At the indicated ticks the four direct Q250 weighted sums and denominator coincide across a triplet. Its three correct signed-output vectors differ. A rule using only those sums cannot correctly pick every zero sign. This also holds if a constant 1/2 is added to every weight floor, because each signal's coefficients sum to zero. The conclusion does not extend to an implementation retaining extra sign information.

## Independent sign proof

Put t = q/512 and X = exp(t). Let P_j(X) be the product of (X^f − 1) over the first j entries of F in generate.py. For the first four triplets j is even, so P_j is strictly positive for t ≠ 0. Its degree 2d gives P_j(1/X) = X^(−2d) P_j(X). A shift (a,h) in the generator has r = −a−d > 0. Antisymmetrization and duplication make the first stream's signal polynomial

    C(X) = −4 X^(−d) P_j(X) sum_r h_r sinh(r t).

For zero00 equivalently C(X) = 2 X^(−126) P_36(X) (1−X^22)(1+X^28), which is negative for positive q. For all four triplets, write A = sum h_r r, H = sum |h_r| r³ and R = max r over nonzero terms. Since |t| ≤ 1/32, the cubic and higher terms have successive ratio at most R²/(20×32²). Consequently

    |sum h_r sinh(r t)/t − A| ≤ H / [6×32² (1−R²/(20×32²))].

| First stream | A | H | R | Upper bound |
|---|---:|---:|---:|---:|
| zero00 | 22 | 15,652 | 25 | 31,304/11,913 |
| zero03 | 2 | 9,984 | 10 | 1,664/1,019 |
| zero06 | −27 | 63,587 | 25 | 127,174/11,913 |
| zero09 | 25 | 15,625 | 25 | 31,250/11,913 |

Every bound is strictly below |A|, hence sign C = −sign(A q) on the entire nonzero query range. The sparse case uses 21 positive-exponent difference factors and a monomial, so the sign is sign q. The other signal lane has the opposite sign. These arguments establish signs. Underflow and all nearest words are checked from the physical rows separately.

## Reproduction

    sha256sum -c SHA256SUMS
    taskset -c 1 nice -n 19 python3 -IBS verify.py | cmp - verify.log

The witness reconstructs per-key counts and sums. It encloses every exponential using degree 192 and twice the absolute first omitted term. Even with max subtraction the successive ratio is at most 8/194. It checks both endpoints before accepting a Q250 integer and works in units Y = 2^133 y with 448 fractional bits. Q250 columns are the signed integer sums for floor(2^250 exp(qk/512)), nearest weights at that precision and floor after subtracting the exact largest exponent. The direct nearest columns have no weight ties for this grid. The output nearest words are obtained by binary search and exact even tie breaking. All pass the 10% criterion using outward bounds. The JSON factor field reports multiplicity of X−1, common residual coefficient sign (0 for mixed) and maximum residual coefficient bit length. Multiplicity −1 denotes the zero polynomial.

Across 480 vectors, 236 contain a negative underflow. Among those, direct Q250 erases 16 signs, including four simultaneous erasures for all three conventions. Four more vectors have an opposite direct sign. The exact-zero members are excluded from erasure counts. No new reader decisions are claimed.

Design history. A small sum of three signed shifts did not yield the dual case. A search over a ten-term antisymmetric basis built from the 40-factor product of degree 234 found no qualifying repeated-row construction for coefficient limits through five. Limit six supplied the fixed dual coefficients, requiring 1,980 rows before filling the unchanged 2,048-row budget. For simultaneous weight conventions, 18 and 20 signed shifts with coefficients in {−1,0,1} yielded no example in the tested enumeration. The 22-shift run supplied the fixed third family. These are search outcomes without optimality claims. Replay requires only the fixed constructions. This folder preserves the full verifier ledger.
