# Port32 independent scalar audit

**Verdict.** The supplied format fits one 512-byte record. Its ordinary addresses always decide under the stated arithmetic and input contract. The 18-bit fields preserve the exact nearest-even BF16 projection of each Q250 rational. They also resolve all exact true BF16 ties correctly. Some true near-ties round differently. Two explicit legal inputs below produce identical complete packets and different true nearest words, while all 64 returned vectors pass the accuracy gate.

The marked radius and both precision branches satisfy the stated enclosure. A marked query can remain undecided by these estimates. For nonzero legal targets, the optimal relative error never equals exactly 10%. This qualitative result supplies no useful numerical separation on its own.

## Inputs and independence

The review used [PORT.md](../paired/PORT.md), [BEAM.md](../paired/BEAM.md), [LENS.md](../paired/LENS.md), the earlier independent scalar and Lens audits and the scalar rules. I saw no producer implementation, challenge, challenge scores or experimental output from a producer. The checker is a distinct offline validation of the packet bytes. No query budget or implementation performance was tested.

* [port_ref.py](port_ref.py) exports layout(raw, packet, rom), verify_rom(rom), and vote(centers, F, radius, mask). The first returns a dictionary in ascending query order, with each value (tuple of four integer centers, F, shared radius, mask). The units are $2^{-133-F}$. A set mask bit means an exact zero coordinate with individual radius zero, independent of the shared radius.
* The checker loads [lens_ref.py](../lens_audit/lens_ref.py) and [verify.py](../finite_audit/verify.py) by path. It reuses their ROM proofs, row grouping, moments, high-precision stepping, BF16 search and verdict gate. The new geometry, markings, rank offsets, inverse ordinary-field checks and signed-floor checks are independent of any producer.
* A byte mismatch raises ValueError. An arithmetic premise violation raises ArithmeticError. On validated boxes, YES certifies the proposed BF16 words, IMPOSSIBLE certifies that no BF16 vector can pass, and HOLD leaves the decision open. Zero words are canonical positive zeros.
* All tests used synthetic streams under Linux x86-64, CPython 3.12.14, affinity {4}, niceness 19, serial standard-library arithmetic. The validation model assumes exact signed integer operations including right shifts and floor division. Host Python objects and offline tests are outside the logical reader budget.

## Physical model and zero mask

The raw bytes are 2,048 little-endian signed 16-bit rows of five ticks $(k,v_0,v_1,v_2,v_3)$, each in $[-128,128]$. Group rows by key. Use $d_k$ for the count and $v_k$ for the vector of signed tick sums at that key. For an integer query $q\in[-16,-1]\cup[1,16]$, put $z=e^{q/512}$ and express the exact target in least BF16 units as
\[
 Y=\frac{2^{126}\sum_k v_k z^k}{\sum_k d_k z^k}.
\]
The denominator is positive. Because $q/512$ is nonzero algebraic, the Hermite–Lindemann theorem makes $z$ transcendental. An integer Laurent polynomial in $z$ vanishes only if every coefficient is zero, after shifting by a power of $z$. This proves the global zero mask and the nonzero premise for any nonempty active set. The proof would require revision if zero were an allowed query.

## Packet and ROM

For $a=0,1,2,3,4$ active lanes the ordinary stride $J=\lceil18a/8\rceil$ is respectively 0, 3, 5, 7, 9 bytes. Mark a query if the Q250 moments $(D,V)$ satisfy
\[
 D\le 2^{128}\max_i|V_i|<64D,
\]
equivalently $1/4\le\max_i |B_i|<16$ for $B=2^{126}V/D$. The first three bytes are the count $n$, width $W$, and mask. Bytes 3–6 are a little-endian flag word. At index $i$, let $j$ count marked bits strictly below it. The ordinary offset is $7+(i-j)J$, the marked offset $7+(32-n)J+jaW$. Only the appropriate one is used. This gives both ascending subsequences and preserves active lane order. The seven header bytes, fields and padding through byte 15,871 are all checked.

If $n=0$, $W=0$. If $n>0$, then $a\ge1$ and
\[
 W=\min\!\left(42,\left\lfloor\frac{505-(32-n)J}{an}\right\rfloor\right).
\]
This is the largest permitted width with $7+(32-n)J+anW\le512$. Since $J\le 9$ and $3a\le12$, width 3 would always fit. With four active lanes and $n=1,2,3,4,5$, the widths are $42,29,20,15,13$. No fields are present for a fully masked input.

The verified Lens32 ROM uses 8,194 bytes for the 4,097 ranks, then 61,216 bytes for 1,913 Q250 floors, 61 bytes for the Q480 increment and 178 padding zeros. The rank checks cover unoccupied entries as well. The lower-precision proof sums outward Taylor intervals through order 112 at scale $2^{320}$, bounding the absolute tail by twice the outward term 113. The upper and lower implied Q250 floors agree for all arguments. The exact rational sum through order 39 for $e^{1/512}$ has denominator $512^{39}39!$ and an omitted tail below one reciprocal denominator. Both bounds imply the same Q480 floor. See [the scalar ROM audit](../finite_audit/README.md) and [the Lens32 audit](../lens_audit/README.md).

## Enclosure and integer widths

At Q250 every exact scaled weight exceeds $2^{244}$ since $e^4<64$. Weight flooring loses less than one. Subtract the approximate weighted tick average from each physical tick in the mean difference identity. Absolute deviations are at most 256, so $|B_i-Y_i|<2^{126}256/2^{244}=2^{-110}$.

For the high branch use $S=2^{480}$. The positive increment loses less than $1/S$ relatively. Every downward product with exact target at least one loses at most another $1/S$ relatively. Nonnegative relative losses add as an upper bound under products. Thus constructing the step takes less than $2|q|/S$ relative loss. Crossing at most 256 integer gaps, including empty keys, loses less than $256(2|q|+1)/S\le8448/S$. The omitted common exponential factor at the first occupied projected key cancels in the ratio. The same weighted-mean identity gives coordinate error below $2^{134}8448/S$.

A marked signed field has $F=8W-5$ at $W\le13$, otherwise $F=8W-6\le330$. The pre-floor errors at that scale are bounded by
\[
 \epsilon=2^{F-110}\le 2^{-11}\quad\text{or}\quad
 \epsilon=8448\cdot2^{F-346}\le 33/256
\]
respectively. Flooring adds less than one unit. The shared radius 2 therefore suffices. On the low branch $|B_i|<16$, so the signed floor fits even at the most negative endpoint. The high approximation differs from the lower one by less than one least unit, so its magnitude is below 17. The extra bit permits a range from $-32$ to just below $32$. The checker validates a signed center $c$ by $0\le 2^{F+126}V_i-cD<D$, including for negative $V_i$.

An ordinary field stores $m+(h\ll 10)+(\mathrm{sign}\ll17)$. For $x=8|B_i|$, $h=\max(0,\mathrm{bitlength}(\lfloor x\rfloor)-10)$. The bound $x\le2^{136}$ gives $h\le127$ exactly. The largest magnitude uses $h=127,m=512$. Let $s_i=2^h$. The checker verifies the exponent through $x<1024s_i$ and, for positive $h$, $x\ge512s_i$. A decoded even $m$ requires exact $x=ms_i$. An odd $m$ requires $(m-1)s_i<x<(m+1)s_i$. These are the inverse images of jamming. Thus $\big||C_i|-x\big|<s_i$ for the decoded center $C_i$. Verify its sign and reject all nonzero high padding. At $F=3$, $|8Y_i-C_i|<s_i+2^{-107}<2s$ with $s=2^H$ and $H=\max_i h_i$ or zero.

| Integer quantity | Maximum magnitude bits |
|---|---:|
| Q250 weight, mass, signed sum | 256, 267, 274 |
| Q480 increment or step, weight, mass, signed sum | 481, 492, 503, 510 |
| Step product, weight product before floor | 962, 973 |
| Marked numerator shifted by at most 456 | 966 |
| Ordinary inverse check, mass shifted by $h$, then multiplied by 10-bit $m$ | 394, 404 |
| Signed marked field times mass for offline validation | 838 |
| Taylor numerator shifted by 480 for offline validation | 985 |
| Largest finite BF16 search endpoint shifted by $F$ | 591 |

The weight bounds use $e^4<64$, $e^8<4096$ and $e^{16/512}<2$. The absolute grouped tick sum across keys in each coordinate is at most $2048\cdot128=2^{18}$. Those mass and signed-sum widths include every partial sum. The marked center magnitude is below $2^{335}$, and the nearest grid point is below $2^{336}$ in scaled units. The large binary-search endpoints are only shifted and compared. Squaring an error, summing four terms and applying the factor 100 stays below 690 bits. For example even a conservative error bound $2^{338}$ gives $4\cdot100\cdot2^{676}<2^{685}$. All numerical multiplications have at most 511-bit inputs and all numerical results fit 1,023 magnitude bits. Serialization, host test rationals and test-only high-precision Decimal calculations are outside these numerical limits.

## Exact jamming and true ties

**Rational nearest-even invariance.** Measure nonnegative values at scale eight. In the $h=0$ region $0\le x<1024$, adjacent BF16 points are eight units apart, so all relevant midpoints are $4\bmod8$. In a positive-shift region put $s_i=2^h$. Then $512\le x/s_i<1024$. This is the binade $[2^{h+6},2^{h+7})$ in least BF16 units. Adjacent BF16 points have spacing $2^{h-1}$ in least units, hence $4s_i$ at scale eight. In $x/s_i$ coordinates the grid starts at 512, ends at 1024 and has every midpoint of the form $4j+2$. The endpoints themselves are exact grid points. The last midpoint on the left of a changing binade is included in that binade, and the next midpoint on the right uses the new spacing.

In either region every relevant midpoint in normalized coordinates is an even integer. Exact integer inputs remain unchanged by jamming. A noninteger input moves to one of its two bounding integers, always the odd one. It cannot meet or cross any even integer. The jammed point stays in the closed binade, so no outside midpoint is reachable. This proves preservation of the nearest word, including exact ties, parity at carries, the subnormal-to-normal transition and the largest physical endpoint. Reflection handles negative inputs. An output zero uses the canonical positive-zero word.

**True ties are exact in Q250.** Suppose a true coordinate is exactly a midpoint $\mu$ between distinct consecutive real BF16 levels. The equation
\[
 \sum_k(2^{126}v_{k,i}-\mu d_k)z^k=0
\]
has rational coefficients. Clear denominators and shift to nonnegative powers. Transcendence implies $2^{126}v_{k,i}=\mu d_k$ for each occupied key. Thus every positive weighting of those same keys, including Q250, produces exactly $\mu$. The midpoint cannot be zero. Each $d_k\le2048$, so $|\mu|\ge2^{126}/2048=2^{115}$. This is necessarily an ordinary large address. The preceding result rounds the true tie correctly. This also proves that no marked or tiny address has a genuine halfway coordinate. Distinct signed-zero encodings represent the same real level and are handled canonically.

## Ordinary completeness and marked limits

For the gate let $Z=2^F Y$, let $C$ be the decoded scaled center, and $K$ its coordinatewise nearest scaled BF16 vector. The box has coordinate radius $r$ on active lanes and zero on the others. For any point $U$ of the box, $100\|U-K\|^2-\|U\|^2$ is convex in each coordinate. Nonpositive values on all corners suffice for acceptance, including equality. The quantities $\max(|C_i-K_i|-r,0)$ lower bound the coordinate distances of the true point to every word by nearestness at $C$ and the triangle inequality. Comparing 100 times their squared norm strictly against the squared norm of the magnitude upper bounds $|C_i|+r$ certifies infeasibility. If every active magnitude upper bound is at most half the least quantum, zero is nearest throughout. Any known nonzero target then fails the relative criterion. A fully masked input returns YES with four zeros.

**Tiny ordinary.** If $\max|B_i|<1/4$, the pre-jam magnitudes are below 2. The decoded magnitudes are at most 1, $H=0$ and $r=2$. The bound $1+2<4$ triggers the nonzero exclusion unless the mask is full.

**Large ordinary.** If $\max|B_i|\ge16$ and $H=0$, the norm $L=\|C\|$ is at least 128. Each nearest error is at most 4 scaled units, giving $\|C-K\|\le8$. With $\|U-C\|\le4$, the corner relative error is at most $12/124=3/31<1/10$.

For $H>0$, $L\ge512s$ with $s=2^H\ge2$. At spacing 8 the coordinate error is at most 4. On larger binades the coordinate magnitude is at least 128 times the spacing, so the rounding error is at most $|C_i|/256$. The triangle inequality gives $\|C-K\|\le8+L/256$. Every corner obeys
\[
 \frac{\|U-K\|}{\|U\|}
 \le\frac{8+L/256+4s}{L-4s}
 \le\frac{4+512/256+4}{512-4}=\frac5{254}<\frac1{10}.
\]
The ratio decreases with $L/s$. All large ordinary addresses therefore certify YES. This argument does not require true nearestness.

**Conditional bound on marked HOLD.** Let $D(X)$ be Euclidean distance to the scaled BF16 grid and $E=D(Z)/\|Z\|$. For $a$ active lanes, $R=2\sqrt a$ bounds any box displacement and $\|Z-C\|<\sqrt{a}(1+\epsilon)$. Put $A=\sqrt{a}(3+\epsilon)$. A failed corner implies $D(Z)>0.1\|Z\|-1.1A$ by the triangle inequality. Failure of the strict distance exclusion gives $D(C)\le0.1\|C\|+1.1R$, hence $D(Z)<0.1\|Z\|+1.1A$. If $K=0$, the latter center bound forces $\|C\|\le 44/9$ and triggers half-quantum exclusion since $F\ge19$. Thus on HOLD, $2^F\le\|K\|\le1.1(\|C\|+R)$ and
\[
 |E-0.1|<\frac{1.1A}{(10/11)2^F-A}<8\cdot2^{-F}.
\]
The last inequality already holds with $A=2(3+33/256)$ and $F=19$ in the denominator after factoring out $2^F$. The actual branch-specific bound is below $1.385\cdot10^{-5}$ across all 133 geometries. For four active lanes at two marks ($F=226$) it is below $6.733\cdot10^{-68}$. These are sufficient conditions only.

## A nonzero target cannot have optimal error exactly 10%

Work in unscaled least BF16 units. For a nonzero target $Y$ let $K_*$ minimize Euclidean distance over finite BF16 outputs. For any coordinate in the physical range, the distance to a nearest word is at most $1/2+|Y_i|/256$ by the same binade argument. In four coordinates this gives
\[
 D(Y)\le1+\|Y\|/256.
\]
If $D(Y)=\|Y\|/10$, then $\|Y\|\le1280/123$ and $\|K_*\|\le(11/10)\|Y\|<12$.

Let $k_0$ be the smallest occupied key and put $N(x)=2^{126}\sum_k v_k x^{k-k_0}$, $P(x)=\sum_k d_k x^{k-k_0}$. Equality would make the integer polynomial
\[
 100\|N(x)-P(x)K_*\|^2-\|N(x)\|^2
\]
vanish at $z$. Because $z$ is transcendental it must be identically zero. Its constant coefficient requires the same equality for $Y_0=2^{126}v_{k_0}/d_{k_0}$. If $Y_0\ne0$, one coordinate has magnitude at least $2^{115}$. The reverse triangle inequality would give $\|K_*\|\ge0.9\|Y_0\|>12$, impossible. If $Y_0=0$, the coefficient forces $K_*=0$, which has relative error 1 at a nonzero target. Both alternatives contradict the assumption.

This argument is specific to the nonzero queries, integer physical ticks, BF16 grid and bounded counts. It gives a strict distinction between feasible and infeasible optimal errors. It does not show that Port32 resolves every marked query, and it does not license a strict acceptance rule at box corners. The tests include a synthetic box $[10,12]$ with proposal 11 whose endpoint 10 passes exactly at equality.

## Same packet, opposite true nearest words

[nearest_pair.py](nearest_pair.py) derives two legal streams from the first 36 integer factors in [lens_edge.py](../lens_audit/lens_edge.py). These earlier factors are shared. The two multiplier polynomials and biased physical streams are new controls. Write
\[
 P(x)=\prod_{i=1}^{36}(x^{f_i}-1),\qquad
 A(x)=P(x)(x^{10}-1),\qquad B(x)=P(x)(5x^{48}-6).
\]
For each $k=-128,\ldots,127$ use eight rows at key $k$, with first-coordinate sum $257+[x^{k+128}]A(x)$ or $257+[x^{k+128}]B(x)$. Distribute the integer sum by Euclidean quotient and remainder. All other coordinates vanish. The coefficient ranges are $[-142,142]$ and $[-520,613]$, so both give legal ticks. There are 2,048 rows per stream.

At $q=1$, the shared base $257/8$ ticks is exactly halfway between the real BF16 levels 0x3e80 and 0x3e81. The sign of the perturbation is the sign of the corresponding polynomial at $z=e^{1/512}>1$, since the extra $z^{-128}$ and the denominator are positive. Every factor of $P(z)$ is positive. We have $z^{10}>1$ and $z^{48}<512/(512-48)<6/5$. The true perturbations therefore have opposite signs.

For the Q250 weight table $W$, set $D_q=\sum_{k=-128}^{127} W_{qk}$ and $b_q=\sum_k W_{qk}[x^{k+128}]A(x)$ or the corresponding sum for $B$. In units of the shift $h=125$ the pre-jam quantity is exactly $514+2b_q/D_q$. The checker verifies $0<2|b_q|<D_q$ for all 64 evaluations and $b_q>0$ exactly at $q\ge-1$ in the query set. At $q=1$, $b_1$ equals 179 and 1,263 respectively. The rational estimates are within $1/16$ tick of the shared midpoint. The Q250 error is below $2^{-110}$ least BF16 units, keeping both true values within $1/8$ tick of that midpoint. Thus the first true nearest is 0x3e81 and the second is 0x3e80.

Both full packets have header bytes (0,0,14,0,0,0,0), then fifteen three-byte codes $125\cdot1024+513$, then seventeen codes $125\cdot1024+515$, and then all zeros. Both return 0x3e81 at $q=1$ with three zero lanes. Every one of the 64 votes is YES. The entire 15,872-byte packet was validated against each raw stream and independently serialized by the row-wise fixture. Its SHA-256 is `c93d5749f165b6d9fa50be83671531959873a7ae952fe652e9567d4caba93bbe`.

No rule using only this packet, fixed ROM and query can guarantee exact nearest words on every legal stream. Both answers here meet the actual inclusive accuracy requirement. This pair establishes no obstruction to sound feasibility classification.

## Independent checks and reproduction

Run from this directory on a Linux host with CPU 4 available. The two checker dependencies remain in the original sibling directories.

    umask 077
    taskset -c 4 nice -n 19 python3 -IBS test_port.py
    taskset -c 4 nice -n 19 python3 -IBS nearest_pair.py
    taskset -c 4 nice -n 19 sha256sum --check SHA256SUMS

The Python commands also work without taskset and nice on platforms where they are unavailable. Python 3.10 or later is needed for the inherited checker. Only the Python standard library is required.

All 12 groups in [test_port.py](test_port.py) passed. [TEST_RESULTS.txt](TEST_RESULTS.txt) records a 22.857-second run including synthetic fixture work. [TEST_INITIAL.txt](TEST_INITIAL.txt) retains the initial pass before strengthening the synthetic equality test. [NEAREST.txt](NEAREST.txt) gives the two input hashes and the common packet identity. The timings are single-run observations for verification, independent of any reader cost comparison.

* The tests cover every one of the 16,256 adjacent nonnegative BF16 pairs from zero through one, both signs and perturbations of $0,\pm2^{-80}$ least units. These 97,536 exact probes verify parity and near-midpoint behavior of the jammed rationals. All 65,537 canonical unsigned exponent and mantissa points through the endpoint are also checked. Physical tie controls use per-key means of $\pm257/8$ and $\pm259/8$ ticks, exercising both parities.
* The tests check every mask, all 133 arithmetic geometries, all signed widths 3 through 42, exact classification thresholds, malformed rows and packet, ROM errors, sign and exponent errors, excess high bits, masks, flags, address changes and nonzero padding. Arithmetic geometries are not asserted to be physically reachable.
* Two generated 2,048-row streams have four marks ($W=15,F=114$) and five marks ($W=13,F=99$). The test checks both branches against direct row-wise serialization and independently compares box containment using 210-digit Decimal arithmetic. Decimal comparisons are numerical checks. The rigorous containment follows from the bounds above.
* Both earlier pairs from the [adaptive audit](../finite_audit/EDGE.md) and [Lens32 audit](../lens_audit/README.md) now return the verified IMPOSSIBLE and YES verdicts at query 1, respectively within each pair. This is a finite control result. It gives no estimate of success frequency or deployment performance.

The remaining mathematical question is effective quantitative separation for marked queries under the finite stream restrictions. No universal Port32 success claim was needed or established.

