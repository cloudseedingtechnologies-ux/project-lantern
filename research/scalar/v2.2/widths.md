# A priori signed-width audit

Run `python3 -IBS width.py` to reproduce every integer envelope in this note. The checker does not import a generator, producer or numerical referee. The bounds apply to the stated ordering of operations before optimization. Separate checks are needed for reciprocal approximations, fused truncations, narrower hardware or a different expression order.

Let each node describe a disjoint set of at most \(n=2^{20}\) rows. Each scalar key and four values are integers of magnitude at most 128, with physical unit \(1/128\). The exponent is \(qk/512\), where \(1\leq |q|\leq16\). The extrema, sums and product sums merge exactly by taking min, max and integer addition. An upper magnitude \(a\) receives \(1+\operatorname{bitlength}(a)\) signed bits, including one extra bit at a power of two.

## Stored fields

| Item | Largest signed width needed | Field choice that fits |
|---|---:|---:|
| A, count, first sums, second sums | 22, 29, 36 | 64, 64, 64 |
| B, orders 0 through 4 | 59 | 64 |
| B, orders 5 through 7 and residuals | 81 | 96 |
| C, count, value sum, displacement sum | 22, 29, 27 | 32 each |
| C, displacement times value, displacement squared | 34, 32 | 40, 32 |
| C, value extrema | 9 | 16 |

For C the farthest key from its closest knot has distance 32 when \(m=6\) and 16 when \(m=7\). A signed 32-bit displacement-times-value field would fail the general contract. For example, exactly \(2^{20}\) copies of key 128 and value 128 give \(2^{32}\) on the degree-six grid.

A uses 188 bytes including ten 16-bit extrema and 21 signed 64-bit entries. B uses 440 or 500 bytes of payload. Each order holds five entries and the remainder has two buckets of five entries each. C uses 448 or 512 bytes of payload, 64 bytes per bin. The equal allocation is 512 bytes per node. Padding remains charged. One 16-page full binary tree has 31 nodes and costs 15,872 bytes for its summaries. Input, table, traversal state, arithmetic workspace and any retained proof objects are additional. The sentinels ±129 for empty C bins also fit the signed 16-bit extrema fields.

## Weight bounds

Use \(E=55\cdot 2^{128}\) as a bound for every outward weight endpoint. A positive Taylor sum through degree 20 and a geometric tail with ratio at most \(4/22\) give \(e^4<55\). Every exact inner Horner sum for the degree-80 exponential polynomial has magnitude at most \(e^4\). Rounding each outward division in Q160 contributes at most one unit there, with propagated sum at most \(e^4\) units since the multipliers have magnitudes \(4/j\) or less. The final Taylor remainder is at most \(55\cdot4^{81}/81!<2^{-160}\). The rational upper bound leaves room for both terms in the chosen envelope. The Horner products need at most 178 signed bits.

## A · Secant and covariance

For endpoint keys \(l,h\), the secant gap \(r_i\) over the exponential is nonnegative and upper bounded in Q128 units by

\[
 E q^2 (k_i-l)(h-k_i) / (2\cdot512^2) \leq 8E .
\]

The equal-endpoint branch uses the single weight. For a coordinate, set \(S=\sum r_i,\ V=\sum v_i,\ L=n\sum v_i^2 - V^2\) using the actual node count. If \(r_i\leq c\) and \(S\leq H\) then Cauchy–Schwarz gives

\[
 |n\sum r_iv_i-VS|^2 \leq n c H L.
\]

Indeed, \(\sum r_i^2\leq cH\) and \(\sum(nv_i-V)^2=nL\). The ceiling square root is safe. With \(c\leq8E, H\leq8En, L\leq128^2 n^2\), the radicand and the square of its rounded root fit **369 signed bits**.

## B · Newton evaluation with signed residuals

Define \(P_j(k)=\prod_{i<j}(k-g_i)\) and \(M_j=\max_{k=-128}^{128}|P_j(k)|\), enumerated directly over the 257 legal integer keys. Every mass moment is at most \(n M_j\) in magnitude. Each value moment is at most \(128 n M_j\). The positive and negative residual magnitudes together obey the same bound at order \(m+1\).

For each fixed query let \(f(k)=\exp(qk/512)\). Away from the knots the residual of the interpolating polynomial \(p\) is

\[
 f(k)-p(k)=P_{m+1}(k)F(k),\qquad F(k)=[g_0,\ldots,g_m,k]f.
\]

For distinct off-grid \(x<y\), the difference \(F(y)-F(x)=(y-x)[g_0,\ldots,g_m,x,y]f\) has sign \(q^{m+2}\). To see this, subtract the degree-\((m+2)\) interpolant from \(f\) and apply Rolle's theorem repeatedly. Thus the quotient lies between its two endpoint values. At a knot the residual vanishes exactly. The sign of the product, including the value coordinate, selects which endpoint to use. The simpler safe implementation takes the min and max over both outward endpoint intervals.

Let \(R=32^m m!\), \(W=P_{m+1}(128)=|P_{m+1}(-128)|\). In units of \(R\) times Q128 the absolute Newton coefficients are bounded by \(C_j=2^j E R/(32^j j!)\) from the absolute sum of the binomial coefficients in a forward difference. Put \(B=\sum C_jM_j\). The scaled endpoint quotient in units of \(RW\) times Q128 is at most \(RE+B\). The pre-division numerator of a value component is therefore bounded by

\[
 128 n\left(W B +(RE+B) M_{m+1}\right).
\]

This triangle bound also covers intermediate partial sums. The positive denominator divides outward. Allowing one denominator for a ceiling adjustment still fits **275 signed bits**.

## C · Local correction

Within a bin let \(d=k-g\). The linear multiplier \(512+qd\) lies in \([0,1024]\). Convexity gives a nonnegative residual bounded above by \(E q^2 d^2/(2\cdot512^2)\le E/2\). Thus with the derivative envelope evaluated on the entire relevant interval, a sum of squared displacements and the value extrema including zero suffice. For edge bins any derivative lookup must cover the actual interval. Clipping an extension to the legal key range is valid when every true key lies in that range.

## Combined gate and work model

For A and C, \(16E\) per token covers the absolute denominator contribution, with room for rounding. Value contributions multiply this bound by 128. For B divide its pre-division envelope outward. Use the larger of these bounds and sum over disjoint nodes, including exact opens. The resulting D and N interval endpoints require at most 168 and 175 signed bits. The four-coordinate interval-width priority including 128 times the denominator width fits 178 bits.

With \(D>0\), a delivered BF16 vector in units \(Z_i/2^{133}\) passes the exact relative condition for a given pair \((D,N)\) iff

\[
 \sum_i (99\cdot2^{133} N_i - 100\cdot128 D Z_i)^2
 \leq \sum_i (10\cdot128 D Z_i)^2.
\]

Here the numerator still uses integer value units. Maximizing the unsquared norm minus its affine right side over a positive denominator interval and numerator box reduces to vertices by convexity. For each of the two denominator endpoints take the worse numerator endpoint independently on each coordinate. Squaring then preserves the comparison. The zero-vector case is included. With any finite BF16 word the signed pre-square argument fits 443 bits. The sum of squares requires up to **632 bits** by this envelope for outputs in the unit box, or **886 bits** for arbitrary finite BF16. A 512-bit input lane suffices with a full 1,024-bit square and accumulator. Narrowing the square to the input width has no justification from these bounds.

Equal logical ceilings are meaningful only with the same accounting convention. Count each visited summary, failed gate, open token, merge and retry. Record the work of precomputing or looking up weights, division, integer square root and wide multiplication separately from the final decision. The interval gate has two denominator endpoints even when there is only one delivered vector. Combining two indistinguishable endpoints as a speed optimization requires the same convention on every branch. A fixed tariff bounds a comparison in those units only. It establishes neither equal physical latency nor equal energy. Python object sizes and host execution are separate from logical lane limits.
