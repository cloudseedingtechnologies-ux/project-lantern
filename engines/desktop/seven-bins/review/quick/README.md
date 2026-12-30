# Independent review of the quick delivery branch

**Conclusion.** For every validated bank, valid tick and matching verified coefficient image, the proposed gate in [quick.py](../../branch/quick.py) selects only requests for which that branch returns a certified YES. The actual returned words satisfy
\[
 \frac{\lVert Y-Z\rVert_2}{\lVert Y\rVert_2}<\frac1{18}<\frac1{15}<\frac1{10}.
\]
The contract includes equality at $1/10$. The quick branch has a positive signed margin and needs no second proposal. Its optional guard certifies true nearest-even rounding when set. Without the guard the stronger statement fails, as shown by the three-token example below.

I reviewed the quick source and the imported [encoder](../../scripts/desktop.py) pinned in the [receipt](receipt.json). This is a proof draft with exact checks. It assumes upstream validation, exact integer operations and offline verification of the entire 58-byte image. The online header and length alone cannot authenticate the payload. I did not load any study data, import or execute a candidate, or inspect the fallback source. The combined cost uses the [centered ledger](../centered/README.md) as a premise. The result supplies no empirical coverage, speed, physical memory or deployment evidence.

## 1. Gate and the selected sign

Use $A=2^{149}$, $t=|T|/A\in[0,1]$, $X=e^t$, $S=2^{192}$ and $U=2^{133}$ minimum BF16 units per one. For delivery reverse the bins at a negative tick. The nonnegative masses $d_j$ satisfy $1\le M=\sum d_j\le 2^{160}$ and $d_*=\max d_j$. Write $v_{jh}$ for bin $j$'s signed numerator at coordinate $h$, with $|v_{jh}|\le U d_j$. Define
\[
 D=\sum_{j=0}^{6}d_j X^j,\qquad N_h=\sum_j v_{jh}X^j,\qquad Y=N/D .
\]

Selection uses the original bank order. Take the first heaviest bin and, in it, the first coordinate of largest absolute numerator. For that coordinate sum the positive entries and the magnitudes of negative entries separately over all seven bins. Call the larger total $P$ and the smaller $Q$, with $\sigma$ the sign of the larger. Equal signed totals cannot pass. Reversing the bins leaves the two totals unchanged.

The test is $P>c(Q+512d_*)$, with
\[
 c=(1+t/2)^{15},\qquad P\,2^{2250}>(Q+512d_*)(2^{150}+|T|)^{15}.
\]
The Taylor sum through order four and a geometric bound from order five give $e<11/4$. Thus $e^6<(11/4)^6<433<(3/2)^{15}<438$. The weighted arithmetic-geometric mean inequality gives $1+t/2\ge (3/2)^t$, so $c\ge X^6$, including equality at zero.

For **any** seven weights $w_j\in[1,c]$, write $D_w=\sum d_jw_j$ and $N_w=\sum v_jw_j$. Passing the test gives
\[
 \sigma N_{w,h}\ge P-cQ>512c d_*,\qquad
 M\le D_w\le 7c d_*,\qquad
 \sigma N_{w,h}/D_w>512/7 .
\]
This argument covers either sign and both tick directions. It also rules out a zero target. The coordinate selection affects coverage but the implication holds for every chosen coordinate.

## 2. Proxy weights

Let $C_j=\lfloor S/j!\rfloor$. Euclidean division of $C_j$ by $j+1$ recovers $C_{j+1}$ and a remainder in $[0,j]$. Here $C_{46}=1$ and $C_{47}=0$. After 12 header bytes the image stores 46 one-byte remainders in descending order of $j$. After the initial byte at offset 12 the loop restores $C_{j-1}=jC_j+r_{j-1}$ from offset $59-j$ for $j=46,\ldots,2$. The constant term is $S$. The checker independently generates the image by repeated forward division.

The Horner floors use $\lfloor h|T|/A\rfloor$. The discarded tail is bounded by $48S/(47\cdot47!)<1$ tick. Each of the 46 nonconstant coefficient floors and 46 Horner floors loses less than one tick, with no amplification since $t\le1$. Thus $S\le L_1\le SX$ and $SX-L_1<93$. With $L_0=S$ and $L_j=\lfloor L_{j-1}L_1/S\rfloor$ for $j=2,\ldots,6$, induction gives $S\le L_j\le SX^j$. In particular $L_j/S$ meets the preceding gate hypothesis. For $e_j=SX^j-L_j$,
\[
 e_j\le X e_{j-1}+X^{j-1} e_1+1,\qquad
 0\le e_j<94j(11/4)^{j-1}\le 22708191/256<2^{17}
 \quad(1\le j\le6).
\]
At zero tick every $L_j=S$. The implementation uses the looser $2^{18}$ bound for certification.

Write $d=\sum d_jL_j$, $n=\sum v_jL_j$ and $\widehat Y=n/d$. Both $d$ and $SD$ are at least $SM$. For $E=2^{151} M$ one has
\[
 |SN_h-n_h|<E,\qquad |SD-d|<E/U,\qquad
 |Y_h-\widehat Y_h|\le
 \frac{|SN_h-n_h|+|\widehat Y_h|\,|SD-d|}{SD}
 <\frac{2E}{SM}=2^{-40}.
\]
The estimates use $|\widehat Y_h|\le U$ and do not assume a common sign among the numerators.

## 3. Returned words and the signed interval

The encoder takes $u=|n_h|$. For $u>0$, $\ell=\operatorname{bitlength}(u)-\operatorname{bitlength}(d)$ equals $\lfloor\log_2(u/d)\rfloor$ or exceeds it by one. Start with $s=\max(0,\ell-7)$ and decrement once if $s>0$ and $u<d\,2^{s+7}$. This selects spacing $2^s=2^{\max(0,\lfloor\log_2(u/d)\rfloor-7)}$. Zero uses spacing one. Dividing by $d$ times that spacing gives the lower significand and remainder. The low-bit tie test increments on an exact half only for an odd lower index. A carry into the next exponent uses the same adjacent index. Restoring the sign gives nearest-even BF16 at the proxy, with a canonical zero. The encoded magnitude at most one follows from convexity and the representable endpoint.

For any proxy coordinate $x$ the squared rounding error is at most $1/4+x^2/256^2$. Spacing one gives the first bound. Every larger spacing is at most $|x|/128$. Put $r=n-dZ$, $q=\|n\|_2$, $p=\|r\|_2$. The gate gives $q/d>512/7$ and
\[
 (p/q)^2\le16/(q/d)^2+1/256^2<197/65536<(11/200)^2,\qquad
 E/q<7\cdot2^{-50}=:\epsilon.
\]
Every actual scaled residual coordinate $S(N_h-DZ_h)$ differs from $r_h$ by less than $2E$. The corresponding Euclidean bounds on numerator and residual perturbations are $8E$ and $16E$. Consequently
\[
 \frac{\|Y-Z\|_2}{\|Y\|_2}
 <\frac{11/200+16\epsilon}{1-8\epsilon}<1/18.
\]
In particular $F=\|N\|_2^2-100\|N-DZ\|_2^2>(56/81)\|N\|_2^2$.

The actual integer record uses the scale $S^2=2^{384}$. Its center $C=q^2-100p^2$ and radius $J$ enclose this signed margin. Indeed, $|(a+b)^2-a^2|\le2|a||b|+b^2$ applied coordinatewise shows
\[
 |S^2F-C|\le J,\qquad
 J=E(2\|n\|_1+400\|r\|_1+25664E).
\]
The final constant is $64(1+100\cdot 2^2)$. At tick zero the code uses $J=0$ by exactness. Since $\|n\|_1\le8q$ and $\|r\|_1\le8p$,
\[
 C/q^2>279/400,\quad
 0\le J/q^2<\epsilon(16+3200\cdot11/200+25664\epsilon)<2^{-39}.
\]
Thus the lower record endpoint itself exceeds $(56/81)q^2>0$. The check that the center exceeds the radius always succeeds on this path under the stated assumptions. The proof pertains to the actual word vector, including cases when the guard is false.

## 4. Nearestness and a counterexample

For a signed proposed index $i$, each neighboring sum $m=Z_h+\operatorname{units}(i\pm1)$ defines a midpoint $m/2$. The next finite BF16 beyond either magnitude-one endpoint may be used as a sentinel. For either side the proxy distance is $|2n_h-md|/(2d)$. At a nonzero tick with the guard still active, the code enters its tie check exactly when
\[
 2^{39}|2n_h-md|<d.
\]
At **equality** the distance is exactly $2^{-40}$, enough to certify the side since the coordinate error is strictly smaller. Thus distances greater than or equal to $2^{-40}$ on both sides suffice. For a closer side the code requires an even index and the seven identities $2v_{jh}=m d_j$. They prove that the true and proxy coordinates both equal the midpoint. Only one neighbor can be this close because adjacent midpoints differ by at least one minimum unit. At tick zero the proxy is exact. Hence a true guard proves nearest-even rounding for the whole vector. A false guard by itself decides neither nearestness nor accuracy.

**Three-token witness.** Set $b=2^{100}$ and $T=2^{49}$, so $t=1/b$. All unlisted coordinates are zero.

| Bin | Mass exponent | Integer mass | Coordinate 1 in minimum units | Coordinate 2 in minimum units |
|---:|---:|---:|---:|---:|
| 0 | −44 | $b$ | 1024 | 0 |
| 0 | −144 | 1 | 1024 | 0 |
| 1 | −44 | $b$ | 1024 | 1 |

These are valid tokens. The first-coordinate BF16 word is 0x0200 and the nonzero second-coordinate word is 0x0001. The gate passes since $1024(2b+1)>512c(b+1)$. The first power is exactly $L_1=S+S/b$. Both terms are integers, all later terms are nonnegative, and the entire omitted positive part above the linear term is below one scaled tick. For example $S\sum_{j\ge2}b^{-j}/j!<S/b^2<1$. The integer Horner value retains the exact constant and linear terms.

Consequently the second coordinate has
\[
 \widehat Y_2=\frac{b(1+1/b)}{b+1+b(1+1/b)}=\tfrac12,\qquad
 Y_2=\frac{b e^{1/b}}{b+1+b e^{1/b}}\in(\tfrac12,1)
\]
by the strictly positive quadratic term. The quick word is zero and the true nearest word is one. The identity fails at bin 0, so the guard is false. Complementing coordinate 2 on all tokens exchanges the true side while leaving the proxy at the tie. That case also has a false guard, but the quick word is nearest. Both vectors satisfy the accuracy contract.

## 5. Widths and work

The gate's power chain has exponents $1,2,3,6,12,15$. Since $P+Q\le UM$, $Q\le UM/2$. At $M=2^{160}$ the left comparison operand is at most $2^{2543}$ and the right is bounded by $(2^{292}+2^{169})(3\cdot2^{149})^{15}$. Both fit 2,559 magnitude bits. The largest individual upper bound needs 2,551 bits. This includes the comparison product even on a failing gate.

For the other arithmetic use $d_0'=433SM$, $n_0'=Ud_0'$ as upper bounds on the denominator and on each absolute numerator including partial sums. Horner inputs are below $3S$. The largest weight product is below $433S^2$. The encoder's shift is at most 126. A neighboring magnitude is at most $(1+1/128)U$, an absolute residual at most $2n_0'$, and the shifted slack at most $2^{39}(4+1/128)n_0'$. A conservative bound for the center is $25664(n_0')^2$, for the radius $E(51328n_0'+25664E)$ and for either endpoint their sum. The checker records the full integer caps in bits.

| Quantity | Maximum magnitude bits from these bounds |
|---|---:|
| Gate power / left / right | 2259 / 2544 / 2551 |
| Horner product / weight product | 343 / 393 |
| Denominator / numerator / residual | 361 / 494 / 495 |
| Identity / shifted slack | 295 / 535 |
| Two absolute sums | 500 / 501 |
| Two squared sums | 994 / 996 |
| Center / radius / endpoints | 1003 / 821 / 1003 |

The [wide cost convention](../wide/COST.md) charges constant products, explicit accumulation from zero and $k-1$ additions for a supplied sum of $k$ terms. This upper bound even charges each coefficient restoration multiplication when the factor happens to be a power of two. Shifts, absolute values, signs, comparisons, bit operations, indexing, BF16 coding, control, data movement and offline provisioning are separate.

| Online path or phase | Products | Adds and subtracts |
|---|---:|---:|
| Gate | 6 | 8 |
| Restore 45 coefficients, 46 Horner steps, five powers | 96 | 91 |
| Total mass and 65 dots with zeroth terms shifted | 390 | 396 |
| 64 residuals and four accumulators | 192 | 320 |
| Two neighboring sums and slacks, at most seven identities per coordinate | 576 | 256 |
| Center, radius and two endpoints | 4 | 5 |
| **Gate plus quick delivery** | **1264** | **1076** |
| Centered route alone, supplied upper bound | 4474 | 4509 |
| **Gate plus centered route** | **4480** | **4517** |
| Budget | 5158 | 4522 |
| **Remaining against combined maximum** | **678** | **5** |

The gate uses one addition for the power base, five products for its exponent, at most six additions for the two signed totals, one addition of $512d_*$ to $Q$ and one final comparison product. Separately the two selections require six and 63 comparisons. There are seven sign tests, initialization checks for the two totals, max/min comparisons and the final strict test. The quick branch has 64 rounding divmods, up to 128 slack comparisons and up to 448 identity comparisons, plus parity, validation and control tests. The centered branch retains its own 64 divmods, side and identity comparisons, up to 336 clamp comparisons and two vote comparisons. The routes are exclusive. Charging comparisons as subtractions would require a different ledger.

The gate and the delivery can reuse storage after selection. One possible logical delivery schedule reserves seven weight lanes, seven masses, seven current coordinate entries, eight lanes for $d,M,n,Z_h$ and the four sums, and sixteen temporary lanes for encoder, residual and endpoint work. With 320 bytes per lane and 1,024 bytes for scalars, indices and output words this gives 15,424 bytes. The gate alone needs fewer lanes. Retaining the prior 22,896-byte scratch peak and adding 58 bytes to the 1,340-byte image with the 16,727-byte bank gives 41,021 logical bytes. This is a liveness allowance, with no measurement of the Python objects or allocator.

## 6. Replay

From this directory, run

~~~sh
sha256sum --check SHA256SUMS
python3 -IBS check.py | cmp - receipt.json
~~~

The independent checker uses the standard library and exact integers and fractions. It verifies the source pins, constructs the ROM, checks the proof constants and cost bounds, enumerates all nonnegative BF16 gaps through the upper sentinel, checks 70 power enclosures by a separate Taylor estimate and verifies the constructed tie cases. These finite checks support the derivation above. They do not formally verify the code. On the local Linux CPU, single-threaded runs pinned with taskset to CPU 0 on Python 3.12.14 and 3.13.5 produced byte-identical JSON.
