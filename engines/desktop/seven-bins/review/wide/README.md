# Independent mathematical review of the 4,800-bit reader

**Scope.** I reviewed `scripts/wide.py` with SHA-256 `71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99` and its imported arithmetic. I inspected no new challenges, seeds or scores, and did not execute a candidate. This is a mathematical derivation with independently checked constants. It assumes the validated seven-bin model, exact signed operations and a matching verified coefficient image. The reader checks only image header and length. The [receipt](receipt.json) pins the full 651-byte image and all four source files.

**Result.** With $Y\ne0$, let $\eta$ be the smallest relative Euclidean error attainable by any BF16 output. The following sufficient conditions hold for the unchanged policy.

| Gap $h$ | $\eta\le1/10-h$ | $\eta\ge1/10+h$ |
|---|---|---|
| $2^{-4461}$, conservative | YES | NO |
| $6\cdot2^{-4464}$, sharper | YES | NO |

The tolerance is exactly $1/10$, inclusive. YES and NO stay sound inside the gap, where the proof permits HOLD. A zero target receives the canonical zero vector. No completeness, deployment or performance claim follows.

## 1. Weights

For the reflected bank when $T<0$, write $t=|T|/2^{149}\in[0,1]$, $X=\exp(t)$, $D(x)=\sum_{j=0}^6 d_j x^j$, $N(x)=\sum_jN_jx^j$. The $d_j$ are nonnegative integers with $1\le M=\sum d_j\le2^{160}$, $r=\lceil\log_2 M\rceil$. In minimum BF16 units $|N_{j,h}|\le U d_j$, $U=2^{133}$, $\|N_j\|\le Vd_j$ and $V=8U=2^{136}$. Put $D=D(X)$, $Y=N(X)/D$, $y=\|Y\|$. All decimals below denote exact rationals.

The conceptual scale $S=2^{4800}$ is represented in different radices. Use $W=2^{2400}$ for Horner, $H=2^{1200}$ for convolution and $B=2^{1600}$ for stored weights. In each case the top part has extra headroom. In particular $S$ has stored triple $(B,0,0)$. We use
\[
 \delta=2^{42}/S,\qquad \tau=V\delta=2^{-4622},\qquad
 \xi=V^2\,2^{64}/S=2^{-4464}.
\]

The integer coefficients $C_i=\lfloor S/(2^{32i}i!)\rfloor$ obey $\lfloor C_i/((i+1)2^{32})\rfloor=C_{i+1}$. Since $128!\,2^{4096}>2S$, $C_{128}=0$. The remainders fit in 39 bits. Reconstructing a low and high part in radix $W$ restores the coefficients. The Horner updates carry the low product up before shifting by 149, retaining the discarded high bits at the top of the new low part. Thus they evaluate $C_i+\lfloor t\,h\rfloor$ exactly, ending with $C_0=S$.

The discarded exponential series at $t/2^{32}$ is below one tick because the first missing term is below half a tick and subsequent ratios are below $1/129$. Coefficient and Horner floors lose fewer than 254 further ticks. A lost tick with $k$ squarings left grows by at most $2^k X$ by factoring the difference of powers. The 32 square floors contribute a geometric tail. Hence
\[
 0\le SX-L_1<3\cdot256\cdot2^{32}<2^{42}.
\]
The seven convolution positions each sum products of digits of matching total index, adding the previous carry. The lower four positions can be discarded after carrying. Positions 4 and 5 give the low part, and position 6 including its incoming carry gives the high part. This implements $\lfloor xy/S\rfloor$ exactly. Conversion to stored triples cuts the two $W$-parts at positions 800 and 1,600 with no arithmetic loss.

For $1\le j\le12$, telescoping gives
\[
 0\le SX^j-L_j\le j(11/4)^{j-1}(2^{42}+1)
 <\begin{cases}2^{53}&j\le6,\\2^{62}&j\le12.\end{cases}
\]
Here $X<11/4$, and $L_0=S$. The relative deficits satisfy
\[
 \theta_j=1-L_j/(SX^j)\le j\delta+(j-1)/S
 <\begin{cases}7\delta&j\le6,\\13\delta&j\le12.\end{cases}
\]
At zero tick every weight is exact.

Set $\widehat D=\sum d_j L_j/S$, $\widehat Y=\sum N_j L_j/(S\widehat D)$, $\pi_j=d_jX^j/D$, $\bar\theta=\sum\pi_j\theta_j$. Then $\widehat D=(1-\bar\theta)D$ and
\[
 E=\|\widehat Y-Y\|\le
 V\frac{\sum\pi_j|\theta_j-\bar\theta|}{1-\bar\theta}
 \le\frac{7\tau}{2(1-7\delta)}<3.51\tau .
\]
The mean absolute deviation is bounded by the standard deviation, itself bounded by half the range by taking the midpoint as a trial center.

## 2. Rounded coordinates and midpoint evidence

A signed triple for $n$ is $(n_h,n_m,n_l)$ with $n=n_hB^2+n_mB+n_l$ and both low digits in $[0,B)$. Signed floor carry and masking implement this convention for negative numbers too. For a contracted numerator $n$ and denominator $d=S\widehat D$, $d_h\ge B$ and
\[
 |n_h/d_h-n/d|<(U+1)/d_h\le(U+1)/B .
\]
This follows by writing the two remainders in $[0,B^2)$. Clipping the high ratio cannot increase the error. Including $E$, the actual coordinate is within $2^{-1465}$ of that clipped ratio.

The imported encoder finds the step from the bit-length difference with one corrective comparison and rounds by divmod, taking the even word on a tie. Finite in-range BF16 values are at least one minimum unit apart. The untested midpoint on the other side of the preliminary word is at least half a unit from the clipped ratio. Clipping tests the outward side. No midpoint beyond the tested neighbor can be reached either. The normalized triple of $2n-md$ for the selected adjacent sum $m$ therefore suffices. Its sign and the preliminary parity yield exactly the nearest-even word at $n/d$, including signed indices and zero.

For $G=2^{42+11+136+r}$ the computed slack changes in absolute value by less than $G$ on replacing lower powers by true powers, since $|m|\le(2+1/128)U$ and $2^{53}\cdot5UM<G$. The code's `weak` test is exactly $|2n-md|\le G$. On the negative side the only possibility is $h=-1,m_{\rm digit}=B-1$ and $(B-1)\operatorname{xor} l<G$, since the magnitude is then $B-l$. Also, comparing the seven signed identities $2N_{j,h}=md_j$ proves an exact tie if all hold. The even word is checked. Thus `near` proves nearestness at $Y$. Its failure alone is inconclusive.

## 3. Packed Gram, sign and geometric routes

In radix $Q=2^{600}$, `packs` forms $a=x+yQ$ and must produce $b=x+yQ^2$. The two inputs obey $|x|,|y|\le2^{293}$. When $x\ge0$, $a$ shifted right by 600 is $y$. When $x<0$, it is $y-1$ and the low digit is $Q+x$, with bit 599 set. Replicating this sign into the next field gives $Q^2+x$. OR with the shifted upper part therefore recovers $b$ in both cases. The identity also holds for negative $y$ with signed arithmetic shifts.

Each product of packed pairs contains four entries at offsets $0,1,2,3$ times 600. Every accumulated signed digit has magnitude at most $64\cdot2^{586}=2^{592}$. Adding $Q/2$ to each field simultaneously makes all digits nonnegative and strictly below $Q$. The unpacking recovers the 36 lower-triangular Gram entries.

Let $Z$ be the proposed vector and $g=\|Z\|\le V$. With $a_j=100N_j\cdot Z-50d_jg^2$, the polar matrix is
\[
 C_{jk}=99 N_j\cdot N_k-d_ja_k-d_ka_j,\qquad
 F(x)=\|N(x)\|^2-100\|N(x)-D(x)Z\|^2=-\sum C_{jk}x^{j+k} .
\]
The code doubles off-diagonal terms. Write $F=\sum f_i x^i$, $\Phi=\sum |f_i|$ and $R=\sum f_iL_i$. For $x\ge0$ coefficientwise absolute majorization gives
\[
 \sum |f_i|x^i\le(99V^2+200Vg+100g^2)D(x)^2 .
\]
The stored triples enclose $SF(X)$ by $R\pm 2^{64}\Phi$ for nonzero ticks, using the absolute weight bound. Tick zero is exact. A nonnegative lower endpoint proves YES and a negative upper endpoint with `near` proves NO.

If $Y=0$ at a nonzero tick, Hermite–Lindemann makes $X$ transcendental and every integer numerator polynomial vanishes identically. The proposal and polynomial are zero. At tick zero exact evaluation gives the same verdict. If $y>0$ is feasible, any nearest $Z_*$ obeys $\|Z_*\|\ge1$ and $y\ge10/11$. Optimality at $\widehat Y$ gives $\|Y-Z\|\le\|Y-Z_*\|+2E<0.101y$, ruling out a zero proposal. This justifies the `tiny` rule.

The inherited geometric routes are covered by the [polar review](../polar/README.md). Briefly, unanimous coefficients after translating $x=1+u$ give the corresponding weak sign at $u>0$. If $C\mathbf1=0$, substituting $v=N(1)/M$ gives $C_{jk}=99(N_j-d_jv)\cdot(N_k-d_kv)$, a Gram matrix. The cone tests certify nonnegativity on nonnegative vectors by entrywise sign, diagonal dominance, or completion of squares at positive pivots. The third pivot uses the original three-by-three block adjugate and determinant. A nonzero $F$ cannot vanish at this transcendental $X$, so the relevant weak negative signs are strict. The NO branches all require `near`. These extra routes are unnecessary for the coverage bounds.

## 4. Distance penalty

For $g>0$ the code uses its enclosing power $g_\uparrow$. The denominator exponent is **`den[0].bit_length() - 1600`**, since the high digit is $\lfloor B\widehat D\rfloor$. Therefore $\widehat D\le D_\uparrow\le2\widehat D$, allowing a factor of two at an exact power. The penalty
\[
 J=1024 S\tau g_\uparrow D_\uparrow^2
\]
fits in one digit. Its negative is exactly $(-1,B-1,B-J)$.

Suppose a feasible nonzero answer exists. Then $g>0.899y$ and $\|Z-Z_*\|<0.201y<0.224g$. Subtracting the two squared distances at $Y$ and using optimality at $\widehat Y$ cancels the squared perturbation term. Consequently
\[
 SF(X)\ge-200 S D^2 E\|Z-Z_*\|>-160 S\tau g\widehat D^2>-J.
\]
Thus an upper endpoint below $-J$ proves NO independently of `near`.

## 5. Sufficient margins

Take $y>0$, $g>0$ and $\rho=\|Y-Z\|/y$. Zero proposals were already settled. We have $1\le g\le2y+2E$ by comparison with the zero vector, so $y>0.49$. Normalize both endpoints and the true sign by $SD^2 y^2$. The true margin becomes $1-100\rho^2$. The normalized penalty is at most $8192\tau V/0.49^2<0.01\xi$.

**Conservative proof.** The true value is within $2^{62}\Phi$ of $R$, so either endpoint differs by at most $(5/4)2^{64}\Phi$. For $\rho\le0.101$ we have $1\le g\le1.101y$ and
\[
 \Phi/(V^2D^2y^2)\le1.101^2(99+200/V+100/V^2)<121.
\]
The normalized discrepancy is at most $151.25\xi$. If $\eta\le0.1-8\xi$, then $\rho\le\eta+2E/y<0.1-7.9\xi$ since $y\ge10/11$. Hence the normalized margin exceeds $7.9(20-790\xi)\xi>157\xi$, forcing YES. If $\eta\ge0.1+8\xi$ then $\rho\ge\eta$ and the normalized margin is at most $-160\xi$, forcing NO in the same range. For $\rho>0.101$ the negative magnitude exceeds $0.0201$ and dominates even $(5/4)401\xi/0.49^2+0.01\xi$. This proves the requested $2^{-4461}$ gaps.

**Sharper proof.** The key is to bound the weighted error directly instead of applying the worst absolute weight error to every coefficient. Specifically
\[
 |R-SF(X)|\le13\cdot2^{42}\sum|f_i|X^i .
\]
Using the majorant both at 1 and at $X$ and $M\le D$ gives a normalized discrepancy for either endpoint at most
\[
 \xi(1+13\cdot2^{-22})
 \frac{99+200g/V+100(g/V)^2}{y^2}.
\]
For $\rho\le0.1001$, use $1\le g\le1.1001y$ to bound the multiplier by $(1+13\cdot2^{-22})1.1001^2(99+200/V+100/V^2)<119.82$. If $\eta\le0.1-6\xi$, then $\rho<0.1-5.999\xi$ and the normalized margin exceeds $119.97\xi$. If $\eta\ge0.1+6\xi$, the negative magnitude is at least $120\xi$, above both discrepancy and penalty together. In the remaining range $\rho>0.1001$, the negative magnitude exceeds $0.002001$, and the coarse discrepancy plus penalty is below $2000\xi$. This proves both sharpened bounds.

## 6. Online widths

All large products of scales in the proof are mathematical quantities. No unrestricted 4,800-bit product is required online.

| Item | Upper bound on individual magnitude |
|---|---:|
| Coefficient carry | $<2^{2440}$ |
| Reduced Horner input before the 149-bit shift | $<2^{2552}$ |
| Four-digit convolution positions with carries | $<2^{2439}$ |
| Denominator and numerator high limbs | $<2^{1769}$ and $<2^{1902}$ |
| Midpoint products and signed slack | $<2^{1905}$ |
| Packed Gram after field biases | $<2^{2400}$ |
| Coefficients and translated sums | $<2^{601}$ and $<2^{613}$ |
| Signed interval high and other limbs | $<2^{2220}$ and $<2^{2202}$ |
| Interval radius and penalty | $<2^{665}$ and $\le2^{662}$ |
| Polar pivots and dominance sums | $<2^{2411}$ |

The Horner states are below $3S$, so high products before the shift are bounded by $4W\,2^{149}+2^{150}$. Each convolution digit is below $2^{18}H$ and a position sums at most four products plus the carry. For $j\le6$, $L_j<433S$. This bounds even the signed slack by $5\cdot433\,UM B+5$. The sign contraction uses $\Phi<2^{601}$ and $L_j<2^{18}S$. Polar widths follow from two scaled Schur stages bounded by $2^{1203}$ and $2^{2407}$, then the original-block adjugate. Thus all intermediates fit the 2,559 magnitude bits.

The [cost note](COST.md) gives the full operation ledger and a logical storage schedule. Run `python3 -IBS review/wide/check.py` at the package root. It verifies the reviewed file digests, independently reconstructs the image using forward division, checks constants and operation counts, and probes limb identities without importing any candidate code.
