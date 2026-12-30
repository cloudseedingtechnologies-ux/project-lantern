# Lantern • a four-coordinate BF16 gate audit

**Scope.** These are mathematical results for the signed Horizon synthetic model and exact checks on constructed examples. No challenge records, reader changes, timing or hardware claims are involved. The conditional results about a rounded center assume the reader has independently established its error enclosure. The executable checks finite statements. The proofs below use ordinary mathematics, including the transcendence of \(e\).

## 1. Which equality is possible?

There are \(N=2048\) rows, each with two integer keys and four signed integer value ticks in \([-128,128]\). A signed query has \(1\le |a|+|b|\le16\). Both the scalar and planar cases have integer scores \(k_i=ax_i+by_i\). Write

\[
T=e^{1/512},\quad D(t)=\sum_i t^{k_i},\quad V(t)=\sum_i v_i t^{k_i},
\qquad X(t)=\tau V(t)/D(t),\quad \tau=2^{126}.
\]

The physical target is \(X=X(T)\) in units of the least positive BF16 subnormal \(2^{-133}\). One raw tick is \(1/128\) in real units. The physical denominator is positive. A finite BF16 vector \(Z\) is integral in these same units. Accept the delivered vector exactly when

\[
G(X,Z)=100\|X-Z\|^2-\|X\|^2\le 0.
\]

Zero accepts only zero numerically. Exact zero uses canonical positive zeros in the wire checks. For \(X\ne0\), let \(\lambda=\|X-Z\|/\|X\|\). Coordinatewise nearest BF16 minimizes the Euclidean error. A strict positive gate there excludes every BF16 vector. A strict negative gate there certifies that answer alone.

**Theorem.** No nonzero physical target has nearest BF16 relative error exactly \(1/10\). In fact every nearest relative error in the open interval \((1/257,1)\) is transcendental, as proved in §6.

**Short proof for 10%.** Put \(p=\|X\|_\infty\). For \(p\ge128\), each nearest error is at most \(p/256\). This follows from the half spacing of a normal binade starting at \(128s\) with step \(s\), and half a unit for the subnormals. Physical magnitudes never approach BF16 overflow. Thus the Euclidean error is at most \(p/128\). For \(p<128\) it is at most 1. Equality at 10% would therefore imply \(\|X\|\le10\) and \(\|Z\|\le11\).

Since \(T^{512}=e\), \(T\) is transcendental, including over the algebraic numbers. If equality held, the Laurent polynomial \(D(t)^2G(X(t),Z)\) would vanish identically. Multiplying by a suitable power of \(t\) removes negative exponents. Evaluate the identity at 1. Then \(X(1)=2^{115}U\), with integer \(U=\sum_i v_i\). A nonzero \(U\) would force \(\|Z\|\ge(9/10)2^{115}\), impossible. If \(U=0\), equality forces \(Z=0\), whose relative error on a nonzero target is exactly **1**. This proves the claim.

The same substitution shows every algebraic physical target coordinate is a multiple of \(2^{115}\). In particular no subnormal half-integer tie can occur. Grouping like exponents gives a stronger coordinate test. A coordinate equals a constant \(r\) algebraic in these units precisely when each occupied score group has tick average \(r/\tau\).

### Controls with actual delivered words

* Constant ticks \((10,0,0,0)\) and delivered \((9,0,0,0)\) in raw ticks give exact 10% with a nonnearest answer. The next BF16 word upward passes strictly and the previous one fails strictly.
* A varying target is possible too. Use query \((1,0)\). Put 1280 copies of \((57,49,57,49)\) at key \(-128\), 512 of \((55,35,55,35)\) at 0 and 256 of \((45,45,45,45)\) at 128. Deliver \(49.5\) ticks in each lane. This is an isometric lift of the earlier two-coordinate example by \((u,v)\mapsto(u+v,u-v,u+v,u-v)/2\). Before lifting, the target in ticks is \((100+10P/D',10Q/D')\), delivery \((99,0)\), where \(r=T^{128}\), \(A=32,\ B=16(1+r),\ D'=A^2+B^2,\ P=A^2-B^2,\ Q=2AB\). The identity \(P^2+Q^2=D'^2\) gives equality at every positive \(T\). One BF16 step up in the first lifted coordinate passes strictly and one down fails strictly. The replay expands the full Laurent gate for each proposed vector.
* A constant zero target accepts the zero vector and rejects one subnormal unit. A physically nonzero vector rounding entirely to zero has relative error 1 and is impossible at 10%.
* An exact normal tie occurs with 1536 rows of 64 ticks and 512 rows of 65 ticks in one coordinate, scores zero and all other ticks zero. The mean is \(257/4\) ticks and the nearest-even answer is 64 ticks. This attains \(1/257\) exactly.

Keep the inclusive 10% rule for every delivery. For a proved nonzero target, even a lower bound **equal to zero** on the *globally minimized* gate suffices for strict impossibility. A bound on an arbitrary candidate cannot establish this. For example, the distance from a scalar to the nearest BF16 word is 1-Lipschitz, so a valid lower bound on the minimum gate is the sum of \(100\max(0,\mathrm{dist}(c_i,\mathrm{BF16})-\delta)^2-(|c_i|+\delta)^2\) over the coordinates, given the enclosure below. An unresolved enclosure remains unresolved. These results do not make outward numerical bounds unnecessary.

## 2. Exact cells and a margin for jammed centers

Consider a unit-spaced BF16 cell with proposed magnitudes \(n_i\in\{0,\ldots,15\}\). Reflect each coordinate so its proposed value is nonnegative. Write the reflected target as \(n_i+e_i\). Put \(Q=\sum n_i^2,\ L=\sum n_i,\ S=Q-L\). Every lane contributes

\[
g_i=99e_i^2-2n_i e_i-n_i^2.
\]

On \(|e_i|\le1/2\) the maximum occurs at the inward endpoint, with either endpoint equivalent for zero. Thus the exact closed-cell maximum is **\(99-S\)**. A boundary assigned to a neighbor by ties-to-even gives the same supremum. Each \(n_i(n_i-1)\) is even. Consequently \(S\ge100\) guarantees strict acceptance of the proposed vector everywhere in its cell. For \(S\le98\) a tiny inward displacement from the maximizing corner still fails strictly. A nonzero word vector passes at its center.

Suppose instead that a rounded center \(c\) yields these proposed words and \(\|c-X\|_\infty\le\delta\). For centers of the form \(c_i=t_i/2^F\) and the assumed two-unit bound, take \(\delta=2/2^F\). Then

\[
G\le99-S+(396+2L)\delta+396\delta^2.
\]

At \(S=100\), \(L^2\le4Q=4(S+L)\) gives \(L\le22\), attained by \((5,5,6,6)\). For \(S\ge102\), the simple bound \(L\le60\) suffices. Already \(\delta=1/512\) works, with worst upper bound \(-36468/512^2\). At \(1/256\) the expanded real box of \((5,5,6,6)\) contains a failed proposal. This last observation concerns the expanded-box argument only. The reader precisions \(F\ge105\) have much more margin.

| Family | Sorted magnitudes | Ordered magnitudes | Signed numeric vectors | BF16 bit patterns |
|---|---:|---:|---:|---:|
| Whole box | 3,876 | 65,536 | 923,521 | 1,048,576 |
| Uniform pass | 3,460 | 59,806 | 855,000 | 956,896 |
| Mixed or zero | 416 | 5,730 | 68,521 | 91,680 |
| \(S=98\) | 14 | 264 | 3,312 | 4,224 |
| \(S=100\) | 7 | 126 | 1,824 | 2,016 |

Different signs of zero count separately only in the last column. No omitted unit-spaced cell with a magnitude above 15 can be mixed since \(11\cdot10>99\). The maximum mixed \(Q\) is 119, attained by \((7,6,5,3)\). The minimum uniform \(Q\) is 116, attained by \((10,4,0,0)\). Squared magnitude alone leaves an overlap. The replay checks all 16 corners in every sorted orbit and independently counts the ordered box.

## 3. Every mixed pattern has physical witnesses

This section strengthens a continuous-cell argument to one about legal wires. There are **91,664** signed BF16 bit patterns with \(S\le98\) and at least one nonzero word. For each such pattern there exists a physical request on which it is the unique numeric nearest answer and passes strictly. There is another physical request with the very same nearest words on which every BF16 answer fails.

Let \(W=(t-1)^{13}(1+t)\) and \(R=(t-1)W\). For a magnitude \(n\) select its numerator polynomial independently per coordinate.

| Magnitude | Near the center | Near the inward corner |
|---|---|---|
| \(n>0\) | \(2nW\) | \((2n-1)W+R\) |
| \(n=0\) | \(R\) | \(W-R\) |

Negate that polynomial if the desired sign bit is set. At each integer score \(j=0,\ldots,15\), take the largest absolute coefficient among the 32 unsigned templates, divide by 128 and round up. This gives counts

~~~text
1  3  16  49  101  135  101  4  101  135  101  49  16  3  1  1
~~~

Add 11 to the count at 6 and 1220 at 7, for exactly 2048 rows. For query \((1,0)\), key \((j,0)\) realizes score \(j\). Split a signed coefficient over its count using floor quotient and nonnegative remainder. Every individual tick lies in \([-128,128]\). Independent choices in four lanes share the same rows and denominator.

The exact interval replay checks all 32 templates. Each center lies within \(1/512\) of its intended word, with strictly positive magnitude even for a zero word. With at least one nonzero word, \(\|X\|\ge1-1/512\) and \(\|X-Z\|\le2/512\). This is a strict pass. Each corner lies strictly inside its nearest cell and within \(1/512\) of the maximizing endpoint. Its gate is bounded below by

\[
99-S-(396+2L)/512+396/512^2>0\qquad (S\le98).
\]

The last inequality follows from \(L\le21\) for \(S\le98\). Thus all the mixed patterns are truly necessary if a shortcut sees only the nearest words. All 16 signed all-zero patterns also occur on nonzero targets and are strictly impossible. Exact zero remains a separate case. The proof combines 32 checked templates by independent coordinate choices. It does not claim to have run 91,664 requests.

## 4. Five intervals from the peak alone

Let \(m=\max_i |t_i|/2^F\), with \(\|c-X\|_\infty\le2/2^F\) and \(F\ge105\). Use the following **inclusive** sufficient intervals for the center peak. Each row gives integer numerators over the column denominator. Nonzero status must be established before the tiny refusal. Delivery assumes the proposed words are nearest to the center. Outside these intervals continue with the ordinary evidence checks.

| Action | Denominator 32 | Denominator \(2^{32}\) |
|---|---|---|
| Impossible for nonzero target | \([0,29]\) | \([0,3904515723]\) |
| Impossible | \([39,56]\) | \([5206020965,7528881875]\) |
| Impossible | \([78,82]\) | \([10412041930,11026970317]\) |
| Deliver | \([283,299]\) | \([37857645140,40232669333]\) |
| Deliver | \([307,\infty)\) | \([41150521332,\infty)\) |

The existing tiny comparison that first adds two integer units to the center peak is also safe with the same tiny numerators. All guards must preserve sign checks required for bitwise nearest rounding. Delivery accuracy and bitwise nearest are separate claims.

### Derivation

For a small nonnegative component \(x\) let \(g(x)=100(x-n)^2-x^2\), where \(n\) is its nearest integer. On a single cell,

\[
99g(x)=(99x-100n)^2-100n^2.
\]

If the true peak \(p<10/11\), every nonzero component has nearest relative error greater than 10%. For each \(k=1,2\), another interval of strict impossibility is

\[
\frac{40k}{33}<p<\frac{100(k+1)-10\sqrt{(k+1)^2+3k^2}}{99}.
\]

At \(p\le k+1/2\), the lower endpoint ensures \(g(p)>300k^2/99\) on the \(k\)-cell. At \(p\ge k+1/2\), the upper endpoint ensures the same inequality on the \((k+1)\)-cell. Every other coordinate lies in a cell with \(n\le k\), giving at least \(-100k^2/99\), or on the decreasing section of the \((k+1)\)-cell up to \(p\), giving at least \(g(p)\). The total is strictly positive. The replay checks both rounded endpoints including the worst \(|m-p|\le2^{-104}\) displacement.

For delivery, each of the three nondominant small center coordinates contributes at most \(99/4\). Thus on the peak cell \(n=9\) or \(10\), check

\[
99m^2-200nm+100n^2+297/4\le0.
\]

The two roots for \(n=9\) are \((900\pm\sqrt{749.25})/99\). For \(n=10\) the lower root is \((2000-\sqrt{10597})/198\), and the upper root exceeds 10.5. Convexity suffices between endpoints. For center peaks through 10.5 the nearest magnitudes are at most 10, including the even tie at 10.5. A shift to the true target increases the gate by at most \(476\delta+396\delta^2\), covered by the verified endpoint margins.

For \(10.5\le m\le128\), the error norm is at most \(1+2\delta\), and \(\|X\|\ge m-\delta\). For \(m\ge128\), the error norm is at most \(m/128+2\delta\) by normal spacing. Both imply strict delivery accuracy.

## 5. Physical sharpness of all eight finite edges

Each finite **movable** edge above is sharp on each indicated grid. Expanding any interval outward by one grid unit can misclassify a legal wire, even with the center uncertainty included. This statement concerns independent one-edge enlargements of these peak intervals. Other information about a request may safely decide additional cases.

| Wire | Approximate peak in subnormal units | Nearest magnitudes | Actual nearest gate |
|---|---:|---|---|
| tiny | 0.909090909133249 | 1,0,0,0 | Strict pass |
| 1lo | 1.212121212025246 | 1,1,1,1 | Strict pass |
| 1hi | 1.752954413107242 | 2,1,1,1 | Strict pass |
| 2lo | 2.424242424159155 | 2,2,2,2 | Strict pass |
| 2hi | 2.567416596579678 | 3,2,2,2 | Strict pass |
| 9lo | 8.814419884956965 | 9,1,1,1 | Strict failure |
| 9hi | 9.367398296886979 | 9,1,1,1 | Strict failure |
| big | 9.581102368208326 | 10,1,1,1 | Strict failure |

The wire definitions are the fixed integer coefficient dictionaries in `PEAK_TESTS` and `AUXILIARY` of `audit.py`. Multiply by \(W\), split as in §3, and add the listed counts before splitting. Realize each score \(j\) by \((j+t,t)\) with \(t\) alternating between \(-1\) and 1 and query \((1,-1)\). The candidate design used exploratory numerical searches for sparse shifted copies of \(W\), then extra rows to adjust the denominator by small finite differences. No floating-point search participates in verification.

The verifier repacks and decodes the 20,480-byte wire before computing its true signed projections. It bounds each \(e^{j/512}\) by the degree-180 Taylor sum plus or minus twice the absolute first omitted term. Subsequent term ratios are at most \(4/182\). A common integer denominator \(512^{181}181!\) makes this exact. Signed numerator and positive denominator bounds give outward dyadic coordinate endpoints at scale \(2^{160}\). The replay tests the entire resulting box against neighboring BF16 words and the strict gate at scale \(2^{320}\). Exact identity controls additionally use polynomial coefficients. An independent bit-slice decoder shifts each wire’s minimum score to zero and bounds positive powers of a single \(T\) with 512 fractional bits. It sums 61 individually rounded-down positive terms for \(T\), adds 62 units to cover all truncations and the remaining tail, then rounds every power product outwards. The replay requires exact equality of the dyadic coordinate boxes from both methods on all 21 samples. The decimals above are for orientation only.

## 6. A wider exclusion result

This section proves the stronger theorem from §1. Let the nonzero true target have nearest numerical answer \(Z\), and set

\[
A=\|X\|^2,\quad B=\|Z\|^2,\quad U=V(1),\quad R=\|U\|^2,
\quad A_0=2^{230}R,\quad C_0=2^{115}U\cdot Z.
\]

If \(Z=0\), then \(\lambda=1\). Suppose \(Z\ne0\) and \(\lambda\) is algebraic. The polynomial identity argument now applies to

\[
(1-\lambda^2)\tau^2\|V\|^2-2\tau D(Z\cdot V)+BD^2=0.
\]

Here \(\|V\|^2\) denotes the sum of coordinate polynomial squares. Evaluation at 1 implies \(R>0\). Eliminating \(1-\lambda^2\) without division gives

\[
2\tau\big[N(U\cdot Z)\|V\|^2-RD(Z\cdot V)\big]
=B\big[N^2\|V\|^2-RD^2\big].
\]

The coefficient \(\ell_1\) norm of \(\|V\|^2\) is at most \(4(128\cdot2048)^2=2^{38}\), also an upper bound on \(R\). The coefficient norm of \(D^2\) is \(2^{22}\). Every coefficient on the right has magnitude at most \(B2^{61}\) and is divisible by \(2\tau=2^{127}\). For \(0<B<2^{66}\) the right side must vanish. It follows that \(A=A_0\ge2^{230}\).

Normal nearest errors are at most \(1/257\) times their coordinate's magnitude. In a binade with step \(s\), the largest ratio occurs at the first midpoint \(128.5s\). All subnormal nearest errors are at most \(1/2\) in our units. Therefore

\[
\|X-Z\|^2\le1+A/257^2.
\]

For \(A\ge2^{230}\) this contradicts \(B<2^{66}\), by the reverse triangle inequality. Hence every nonzero nearest vector of squared norm below \(2^{66}\) has transcendental relative error. If \(\lambda\ge1/256\), the last displayed inequality gives \(A\le256^2 257^2/513<2^{24}\), and nearest implies \(B\le4A<2^{26}\). This covers the upper part of the theorem.

It remains to exclude algebraic \(1/257<\lambda<1/256\). By the triangle inequalities at 1 and \(T\),

\[
A_0/A\le((1+\lambda)/(1-\lambda))^2\le(257/255)^2.
\]

There is at least one normal component since \(A_0\ge2^{230}\), and at least one component below 128 since \(\lambda>1/257\). Hence \(\lambda^2-1/257^2\le3/(4A)\). The integer

\[
K=257^2(A_0-2C_0+B)-A_0
\]

satisfies \(0<K\le257^2(3/4)(257/255)^2<257^2\), with \(K\equiv257^2B\pmod{2^{115}}\).

One magnitude of \(Z\) is at most 128. Another exceeds \(2^{113}\), since \(\|Z\|\ge(255/256)2^{115}\). Thus at most two occupied binary exponents \(\lfloor\log_2|Z_j|\rfloor\) lie strictly between 7 and 64. Insert those exponents between endpoints 7 and 64. Consecutive entries \(a,b\) exist with \(b-a\ge19\). Every magnitude with exponent at least \(b\) is a multiple of \(2^{b-7}\) because BF16 has eight bits of precision. Its square vanishes modulo \(M=2^{2b-14}\), which divides \(2^{115}\). The remaining at most three terms have squared sum \(B_\mathrm{low}\) with

\[
0\le257^2 B_\mathrm{low}<3\cdot257^2\,2^{2a+2}<M.
\]

Also \(0<K<257^2<M\). Thus \(K=257^2 B_\mathrm{low}\), impossible for an integer \(B_\mathrm{low}\). This completes the proof. The replay separately verifies the integer inequalities for all 1711 ordered-by-size pairs of possible interior exponents with endpoints allowed as padding.

## 7. Portable sufficient conditions and limits

For \(d\) coordinates, \(N\) rows, \(|v_{ij}|\le M\), positive rational tick scale \(\tau\) in least-subnormal units and the same integer exponential model, assume no overflow. For a prescribed algebraic \(\lambda_0\in(1/257,1)\), equality at nearest rounding would give

\[
A\le A_{\max}=\frac{d}{4(\lambda_0^2-1/257^2)}.
\]

The substitution at 1 excludes equality whenever \((1-\lambda_0)\tau/N>(1+\lambda_0)\sqrt{A_{\max}}\). For integer \(\tau\), the stronger divisibility argument applies when \(0<B\) and \(2BdN^4M^2<2\tau\). It forces \(A\ge(\tau/N)^2\), contradicting nearest if \((1-1/257)\tau/N-\sqrt d/2>\sqrt B\). The sharper exponent-gap proof above uses the four-coordinate constants.

For a unit-spaced cell, the general worst gate is \(99d/4-S\). A center displacement of \(\delta\) adds at most \((99d+2L)\delta+99d\delta^2\). Recompute the parity margin for the dimension in use. These extensions assume the same BF16 rounding and signed conventions. They do not establish other dimensions' peak thresholds, a minimum distance from 10%, finite verifier completeness, real-model certification or a performance gain.

