# Four exceptions to a common affine shift

**Conditional result.** The original Plus radii and the sufficient absolute gaps of $2^{-192}$ at zero shift and $2^{-178}$ otherwise survive arbitrary signed exceptions. Each routed query must use an inlier-certified representative, the correct shared list of physical rows, its own exact projected zero mask, and the original symmetric, inclusive gate and exclusion rule to completion. Each stored representative must pass the screen or a direct field-fit test. The shared layout takes exactly 400 bytes.

These are mathematical guarantees under those assumptions. Selection, the number of eligible classes, physical metering, fallback, and actual reader compliance are outside this study. The controls use synthetic rows and an independent integer implementation.

## Exact identity and errors

Take $Q=2^{344}$. Each row consists of a key $p_i$ and four signed ticks $v_i$ in $[-128,128]$, with $b_i=(1,v_i)$. There are 2,048 rows. Legal queries have $1\le\lVert q\rVert_1\le16$. Write $t_i=q\cdot p_i$ and $s_i=q_0\cdot p_i$. Let $E$ be the indices of up to four physical exceptional rows, counting repeated rows with multiplicity. All remaining rows satisfy $t_i-s_i=\delta$, certified by the sealer. The anchor stored to recover $\delta$ must be an inlier.

Write $W$ for the original low-bit-first reconstruction from downward-rounded Q344 exponential powers and define
$$
h=\lfloor W(\lfloor\delta/2\rfloor)W(\lceil\delta/2\rceil)/Q\rfloor.
$$
Both arguments are supported even at $\delta=\pm4096$. At zero shift $h=Q$. Given $A=\sum_i W(s_i)b_i$, the reader computes, componentwise,
$$
\left\lfloor\frac{h}{Q}\left(A-\sum_{i\in E}W(s_i)b_i\right)\right\rfloor+
\sum_{i\in E}W(t_i)b_i
=\left\lfloor \frac{\sum_{i\notin E}hW(s_i)b_i+\sum_{i\in E}QW(t_i)b_i}{Q}\right\rfloor .
$$
This follows from exact integer cancellation and translation through the floor by an integer. Use floor toward negative infinity, one rounding for the inlier sum, and the same $W$ that built $A$. Include the mass entry for every exception. Raw center values are needed for subtraction even if the representative has a true zero coordinate. Apply query-specific zero masks only after the correction. Distinct keys can project to the same tick, so use grouped signed sums at the actual query. They characterize exact zero by transcendence of $e^{1/512}$.

Every input floor and intermediate truncation loses less than one unit before propagation. Each remaining positive-factor product and each product omitting one input is bounded by $e^4<55$ because the positive tick sum is at most 2,048. At most eleven positive bits and one possible negative initializer give
$$
0\le Q e^{t/512}-W(t)< w=55(2\cdot11+1)=1265.
$$
Thus $0\le Qe^{\delta/512}-h<H=110w+1$. For a nonzero shift the loss per inlier weight before rounding the aggregate, in Q344 units, is bounded by
$$
K=3025w+55H,
$$
using $e^8<3025$ and $W(s)/Q<55$. Each outlier has the smaller bound $w$. For any column use the triangle inequality with absolute tick values. The mass has total coefficient 2,048, a signed column at most 262,144. At nonzero shift add one unit for the final floor. At zero shift use $w$ on every row with no final loss. These estimates also hold with any exception count if the arithmetic and storage are provisioned separately.

| Shift | Mass midpoint bound | Mass radius | Per-coordinate midpoint bound | Per-coordinate radius |
|---|---:|---:|---:|---:|
| Zero | 2,590,720 | 4,194,304 | 331,612,160 | 536,870,912 |
| Nonzero | 23,510,896,641 | 68,719,476,736 | 3,009,394,770,048 | 8,796,093,022,208 |

The signed midpoint bounds use 128 times the mass bounds. The script additionally encloses every tick and shift by degree-159 Taylor sums at positive arguments, bounding the remainder by twice the first omitted term and using directed reciprocals for negative arguments. The actual maximum losses are below 447 at tick 2,045 and 48,491 at shift 4,090. The proofs above use the larger analytic bounds.

## Storage and intermediate widths

Slot 31 retains its first 112 bytes for four ordinary entries. Each of two 184-byte records contains 46 bytes of unsigned mass, four 32-byte signed numerators, four signed 16-bit integers for the representative and inlier anchor, then two padding zeros. The common 32 bytes contain a count, three reserved zeros, and four seven-byte tuples. Six signed 9-bit values use 54 of 56 bits per tuple. The checker uses little-endian two's complement, zero high bits, and zero inactive tuples. This gives $112+368+32=512$ bytes. The 13 extra 44-byte power floors give 69,422 bytes including the original 68,850-byte ROM, below 69,649.

The ordinary Quartz screen uses $d=\operatorname{bitlength}(D_b)-40$ and $p=\max(0,\operatorname{bitlength}(\max_j|N_{b,j}|)-39)$ on its Q344 centers before compression. For $310\le d\le321$ and $-2\le p-d+125\le5$ one has $p\le201$ and $|N_{b,j}|<2^{240}$. A pair of floored Q234 axis factors loses less than $56\cdot2^{234}$ per product because their exact exponential factors sum to less than 56 under the query norm bound. The Q344 shift then gives per-column error at most $56\cdot262144\cdot2^{110}+1$. Adding that error and the direct Plus error shows $|A_j|<2^{241}$. This reasoning must be applied to each stored representative. One selected query alone does not constrain an arbitrary neighbor once exceptions are allowed.

All following widths are magnitude bounds. Add a sign bit where needed.

- $A_D<2048\cdot55 Q<2^{361}$. General signed partial sums at the sealer and reconstructed signed outputs can require up to 368 magnitude bits.
- During exception subtraction $|A_j|+4\cdot128\cdot55Q<2^{359}$. The 256-bit storage type is too small here.
- $W<2^{350}$, $h<2^{356}$ and the product forming $h$ is below $2^{700}$. For an inlier, $hW(s_i)\le Q^2e^{t_i/512}$. Consequently the unshifted mass product is below $2^{705}$ and the analogous absolute signed product below $2^{712}$. This joint bound uses the verified affine condition. Even the separate bounds $2^{717}$ and $2^{715}$ suffice if that dependency is inconvenient.
- These widths cover the correction. The original gate requires its own wide arithmetic. The number and cost of reconstruction calls and physical reads must be accounted separately.

## Why the same decision margins hold

Let $D,N$ be true Q344 sums. Set $C=2^{126}$, $X=CN$, $m=\lVert X\rVert_2/D$, and $D_*=2048Q/55$. Thus $X/D$ is the output in least-BF16-subnormal units. Consider a nonzero target and optimal relative BF16 error $\eta$. The zero candidate gives $\eta\le1$. Exact all-zero targets retain their zero vote. Denote the decoded midpoints by $d,x$ for $D,X$, the absolute mass midpoint bound and radius by $c,r$, and $m\ge m_0$. Put
$$
a_0=c/D_*,\quad a=r/D_*,\quad b_0=256Cc/(D_*m_0),\quad b=256Cr/(D_*m_0).
$$
The factor 256 covers the four signed coordinates by the Euclidean bound. Setting exactly masked numerator intervals to zero can only reduce these errors. All four ratios are under 0.01 at $m_0=1/4$.

Let $z$ be a nearest BF16 vector to $x/d$ in the permitted cube, and $P=\lVert x-dz\rVert/(Dm)$. Comparing to the true nearest vector and applying the triangle inequality to $x-(d/D)X$ yields
$$
(1-a_0)\eta-a_0-b_0\le P\le(1+a_0)\eta+a_0+b_0.
$$
Zero is available, hence $\lVert z\rVert/m\le2(1+b_0)/(1-a_0)<3$. At every box point the residual normalized by $Dm$ is at most $P+b+3a$ and the numerator norm is at least $1-b-b_0$. This gives the inclusive positive gate whenever the ratio is at most $1/10$.

For the strict exclusion let $R_j$ be each numerator radius in $X$ units. The original lower residuals before multiplication by ten are
$$
\left(2|x_j-dz_j|-2R_j-\left\lceil 2(|x_j-dz_j|+|x_j|)r/d\right\rceil\right)_+.
$$
Dividing their norm by $2Dm$, the four ceiling errors cost at most $1/(Dm)$. With $g=a/(1-a_0)$ the result is bounded below by
$$
(1-g)P-b-g(1+b_0)-1/(Dm)
\ge (1-a-a_0)\eta-(a+a_0+b+b_0)-1/(Dm).
$$
The corresponding upper norm is at most $1+b+b_0$. Strict separation by a factor of ten therefore fires the exclusion. For both directions a sufficient strict gap from $1/10$ is
$$
G(m_0)=3(a+a_0)+1.1(b+b_0)+1/(D_*m_0).
$$

If $0<m<1/4$, the tiny rule succeeds because every coordinate endpoint has twice its magnitude at most $2D(1+b+b_0)/4<D(1-a-a_0)$ using the constants at $m_0=1/4$. This also follows directly from $\lVert X\rVert<D/4$ and the absolute widths. Exact nonzero confirmation is essential. At $m\ge1/4$, the checker verifies $G(1/4)<1/9-1/10$, so only $\eta\le1/9$ needs a tighter estimate. Its optimizer is nonzero and has norm at least one, forcing $m\ge1/(1+\eta)\ge9/10$. Exact fraction evaluation gives

| Shift | Upper bound on $G(9/10)$ | Sufficient absolute gap |
|---|---:|---:|
| Zero | $0.849561\cdot2^{-192}$ | $2^{-192}$ |
| Nonzero | $0.704851\cdot2^{-178}$ | $2^{-178}$ |

Thus at or below $0.1$ minus the stated gap the completed gate delivers YES. At or above $0.1$ plus the gap it certifies IMPOSSIBLE. The remaining interval permits HOLD. This proof assumes symmetric boxes at the computed centers and the original relative-denominator penalty, including outward ceiling.

## Finding a line and recognizing limits

For nonzero $q-q_0$ a valid inlier set lies on an affine line. Among the first six **distinct** keys at most four keys can be outside the line, since each costs at least one physical row. At least one of the fifteen pairs determines the line. Check every proposed line against the full multiset with integer cross products, counting physical exceptions. For fewer than six keys test all pairs, and include a singleton whenever one key has at least 2,044 physical rows. A singleton permits every query difference and pairs alone may miss some directions. The identity query $q=q_0$ needs no line. A query routes through a stored line only if its difference annihilates that line's tangent, or the retained support is a singleton.

Existence of a line does not imply uniqueness. With 2,040 origin rows, four distinct horizontal rows and four distinct vertical rows, either axis works but they require disjoint exception lists. A common list covers the selected family only. In general two representatives may share the same list if both use its remaining support. Selecting the first working line can miss another family.

## Synthetic controls and replay

The script checks 18 signed arithmetic routes plus a displaced mass-only pair and replicated variants covering every exception count. A constructed case has two copies each of rows with first signed channel +128 at $(95,128),(124,126)$ and opposite signed counterparts at $(109,127),(110,127)$. At $(1,15)$ and $(1,14)$ projected multisets agree, interchanging partners. A small signed thirteenth difference on $y=127$ supplies the remaining signal. Both representatives store 235-bit signed magnitudes. Removing four off-line rows reaches 359 bits. The neighbor $(1,0)$ would require 343 magnitude bits. The direct control also verifies odd positive and negative shifts, nonintegral negative floors, and one count-zero layout.

In the displaced pair a single mass-only row moves from $(25,0)$ to $(25,1)$. Both representative records for $(\pm1,0)$ remain byte-identical. The shared list differs. At $(1,15)$ the mass changes by $W(40)-W(25)$, a 339-bit quantity, while all signed numerators stay fixed. The two zero-shift mass intervals are disjoint. This example concerns the 368 representative bytes alone. It makes no whole-packet or feasibility-collision claim.

Run from the project root on Linux. The recorded run used CPython 3.12.14 on CPU 2 and no reader imports.

```sh
export TMPDIR="$PWD/ridge_math"
taskset -c 2 python3 -IBS ridge_math/check.py | cmp - ridge_math/results.json
(cd ridge_math && sha256sum -c SHA256SUMS)
```
