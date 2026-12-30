# Lantern v2.6 | Why a shorter moment vector is safe

This is an arithmetic argument for the sealed scalar model. It assumes the v2.5 weighted seal, verified Q128 exponential table and correct numerical operations. The independent physical-row audit checks the resulting intervals on each test. The proof has not been formalized. It leaves general attention open.

## 1. Setup and reuse of the existing moment bound

There are 2,048 legal rows. Key ticks k and four signed value ticks lie in [−128,128]. The query q is a nonzero integer of magnitude at most 16. Let X = exp(q/512), D = Σ n_k X^k, N = Σ S_k X^k for the sums of signed ticks S_k, and y = N/(128D). The tolerance is the inclusive 100‖y−z‖² ≤ ‖y‖² for four actual BF16 words z. If y vanishes, z must vanish.

Each of the five columns has an exact prefix factor (1−X)^e, e≤13, times a shifted sum over signed integer coefficients b_k. To extract a factor at zero total, take prefix sums and difference them to recover the original coefficients. Only exact cancellations are used. Let A=2^a ≥ Σ|b_k|, a≤30, with integer displacement |k−h|≤128. Zero columns have a separate tag. The weighted root already stores the smallest positive integer R with

$$\sum_k |b_k||k-h|^{19} \le A R^{19}.$$

Put probability |b_k|/A on |k−h| and the missing probability at zero. Monotonicity of power means gives, for every 1≤p≤19,

$$\sum_k |b_k||k-h|^p \le A R^p.$$

This is the key transfer. No lower-order statistic is added to the seal. R is used for an average power only. Individual displacements can exceed R.

## 2. Metered selection before the query gate

The old coefficients are $C_j=\operatorname{round}(2^{38-a}\sum_k b_k ((k-h)/128)^j)$ for j=0,…,18 with rounding error at most one half each. The evaluated polynomial through degree m uses $C_j(q/4)^j/j!$. The sum of absolute rounding errors is at most $e^4/2<28$. One can bound the exponential by the sum through term 12 and a geometric tail from 13 with ratio 4/14. At every actual key, the exponential argument after translation has magnitude at most 4. Successive absolute tail terms have ratio at most $4/(m+2)$. Applying the weighted moment inequality to the first omitted term gives the following safe half-width in coefficient units, with $z=|q|R$,

$$E_m=28+\left\lceil\frac{2^{38}(m+2)z^{m+1}}{(m-2)\,512^{m+1}(m+1)!}\right\rceil.$$

The degree schedule is 4 for z≤5, 8 through 107, 12 through 372, 14 through 557, and 18 above 557. For each selected lower degree the ceiling is exactly one. At 18 the code calls the frozen integer tail function. All 2,048 positive integer z values were tested against the exact ceiling. At |q|>7 the primary policy takes degree 18 immediately. That cutoff is a cost heuristic. It never authorizes a delivery. The radius control tries the same schedule at all magnitudes.

For maximum selected degree M put $W=4^M M!$ and $d_j=W/(4^j j!)$. Compute one shared descending list by $d_M=1,\ d_{j-1}=4j d_j$. For each column start at $d_m C_m$, then apply $H\leftarrow qH+d_j C_j$ for j=m−1 through 0. The resulting H equals W times the selected polynomial exactly. Set the endpoints to $(H\pm WE_m)2^{154+a}$, in units of $W2^{192}$. Restore each factor of 1−X and the anchor X^h with the original fixed-sign interval product and outward shifts. For q≠0 the factor has a known sign. Nonnegative shifts and integer addition preserve enclosure. The new scale is common to all five columns. At M=m=18 the result equals the old box bit for bit. The count column is never empty. If every signed column is identically zero the shortcut uses $1\le D\le2048\cdot55$, which follows from $|kq/512|\le4$ and $e^4<55$.

## 3. The exact gate and the all-axis exclusion

The center ratio proposes BF16 words, clipped to [−1,1] and rounded to nearest even. The gate rejects unless the lower denominator endpoint is positive. Squaring and completing the square transforms the relative condition into

$$\|99N-12800Dz\| \le 1280D\|z\|.$$

For each of two denominator endpoints, the largest squared residual in each coordinate is attained at one of its endpoints. With exact integer BF16 lifts the code takes max(H−p,p−L) for scaled coordinate interval [L,H]. This equals max(|H−p|,|L−p|). An exact [0,0] gives a zero word and contributes nothing. Convexity of the norm minus the affine right side on the joint box extends the two endpoint tests to all D. The independent referee evaluates the original squared relative error on all 32 corners. It also derives enclosures for y directly from the rows and verifies the delivered words separately.

If any signed interval excludes zero, put $U=\sum_i\max(-L_i,H_i)$ in the raw numerator scale. If $11\cdot2^{126}U<10D_{\min}$ then $1.1\|y\|<2^{-133}$. Any nonzero BF16 vector is too far away, and zero fails because y is nonzero. The quick test is sufficient. If it fails, ordinary refinement continues. On the primary draw the independent lattice check confirms each of the 112 exclusions.

## 4. Preserve coverage when cancellation is severe

An unsuccessful short check followed by no exclusion triggers the full degree-18 check. If all selected degrees were already 18 it is unnecessary. Repeated work counts. Exact key shards need only be read once. The new mixed attempt recomputes all signed numerator intervals at Q128, ignoring only terms or whole columns proved zero. It multiplies them by the exact integer $W2^{64}$ to use the existing mass interval at $W2^{192}$. A joint box remains valid regardless of dependence between D and N. The retained D can be wider than the Q128 detail interval.

If this mixed box fails and no exclusion applies, recover the full denominator by iterating the 257 retained counts. The signed values are already exact Q128 intervals. By distributivity and the unchanged order this returns the original detail box, including the contribution of keys with nonzero counts but zero signed sums. Initial fixed, final detail and compact gates therefore retain a path to every legacy delivery, subject to the bounds below. Early approvals may produce other valid words. There is no nearest-to-true-vector guarantee.

The optional screen in SECOND.md is separate. It never admitted a case by itself. On the balanced draw it skipped zero proposals and raised charges. Keep it out of the default.

## 5. Resource accounting

The old layout is unchanged. Records use 31×512 = 15,872 bytes. Raw rows take 20,480, table 69,649, descriptor 128 and numerical workspace 65,536. Total 171,665. The same 500-byte weighted root plus 12 padding bytes is used in every comparison. The new list takes 19 of 192 coefficient slots and a five-entry plan fits there. Pack the 257 two-byte counts into nine of the existing 64-byte scratch slots. They are already available during decoding and have no second lifetime in the persistent store. The active list, box and gate budgets in the inherited workspace leave sufficient space. The immutable root, prior Q128 table and all tree nodes are shared in identity, with each reader separately charged the full layout. Auditors, ledgers, Python objects, executable code and IO buffers are outside the logical arithmetic model.

With $W<2^{89}$ and $|C_j|\le2^{38}$, the partial Horner values are bounded by $55 W 2^{38}$ using $j!\ge(j-i)!$ at partial index i. A deliberately loose tail bound $2^{43}$ covers every selected degree. After the maximum left shift of 184, endpoints are below $2^{318}$. The factors have magnitude below one and cannot enlarge a symmetric integer envelope under outward rounding. Translating by at most $e^4$ leaves endpoints below $2^{324}$. The Q128 products fit below $2^{460}$ before shifting. Gate residuals fit below $2^{472}$ and squared sums below $2^{947}$. The meter rejects operations beyond 1,023 magnitude bits.

A conservative ceiling is two preparations plus Horner passes at 1,900 each, four gates at 500 each, 500 combined for short tests, scale changes, routing and optional screen, and at most $257(45+15)+10$ for the two detail loops. This totals 21,730 credits below 24,576. For the loop bound, count one row check, at most 4×9 for nonzero and readiness tests plus signed products and additions, and 8 for the shared exponential interval. The mass loop costs 1+8+6. The dense scan control used 15,425. For each polynomial pass allow 200 for selection, 90 for the shared list and lookup, and 5×300 for column setup, 18 multiply-adds, restoration of at most 13 factors and one translation. The ordinary gate has four nearest proposals with at most one floor division each, four lifts and two endpoint scans. All adaptive dispatch on numerical data and all arithmetic are charged under the parent AST tariff including its wide-operand charge. Preselected method dispatch, loop and packed decoding infrastructure follow the same exclusions as v2.5. The recorded first cost includes the entire first gate. The selection column is a subset of that cost, including initial preparations where applicable. Credits equal first plus again plus after.

Every request uses at most nine summaries, zero raw reads and four gate attempts. The query model has no claim about host cache effects, physical RAM, CUDA, token throughput or the asymptotics of high-dimensional keys.
