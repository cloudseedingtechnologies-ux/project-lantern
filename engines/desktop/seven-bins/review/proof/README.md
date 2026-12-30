# Independent review of the fixed seven-bin decision

**Scope.** I reviewed the mathematical design, Astra's v2.9 model and the frozen `scripts/desktop.py` with SHA-256 `c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250`. I did not inspect the new challenge, run candidates or use trial outcomes. The argument assumes a validated bank, an exact image from the matching provisioner, and exact shifts and integer operations. The source checks the image header and length but does not authenticate its contents. Verify the whole image before use. This is a mathematical derivation with checked rational constants, without formal verification of the Python program.

## Result

For a nonzero target let $\eta$ be the smallest relative Euclidean error attainable by **any** BF16 vector. The following are sufficient margins. All YES decisions satisfy the inclusive $1/10$ rule, including decisions in the gap. All NO decisions exclude every BF16 vector. A HOLD remains possible within the gap. The proof does not establish whether any legal bank produces a HOLD.

| Frozen build | Forces YES if $\eta$ is at most | Forces NO if $\eta$ is at least |
|---|---:|---:|
| DIRECT | $1/10-2^{-2106}$ | $1/10+2^{-2101}$ |
| COMPACT | $1/10-2^{-2077}$ | $1/10+2^{-2072}$ |
| Fixed 160-bit translation comparison, either build, worst mass | $1/10-2^{-1898}$ | $1/10+2^{-1893}$ |

An exact zero target always yields YES with canonical zero. This proof concerns synthetic seven-bin banks and one proposed vector. It gives no general inference, performance or deployment claim.

### Notation and assumptions

After reversing bins for negative ticks, put $t=|T|/2^{149}\in[0,1]$, $X=\exp(t)$, and
\[
 D(x)=\sum_{j=0}^6 D_jx^j,\quad N(x)=\sum_{j=0}^6 N_jx^j,\quad
 M=\sum D_j,\quad D=D(X),\quad Y=N(X)/D,\quad y=\|Y\|_2 .
\]
Masses are nonnegative integers with $1\le M\le2^{160}$. The 64 integer coordinates of $N_j$ have absolute value at most $U D_j$ for $U=2^{133}$, one in minimum BF16 subnormal units. Thus $\|N_j\|\le VD_j$ with $V=8U=2^{136}$. A zero-mass bin has zero numerator. Output $Z$ is expressed in those same integer units, $g=\|Z\|$, with $g\le V$. For $y>0$ write $\rho=\|Y-Z\|/y$. All finite decimals in this note denote exact rationals.

Let $P=2254$, $S=2^P$, and $(m,R,e)$ be $(325,0,10)$ or $(65,30,39)$. Write $\delta=2^e/S$ and $\tau=V\delta$. The translation uses $B=2^b$, $r=\lceil\log_2 M\rceil$, $b=187-\lceil r/6\rceil$, or $b=160$ for the separate comparison. The integer formula in the source is exact since $171/1024=1/6+1/3072$ and $0\le r\le160$. The variable choice yields
\[
 2r+12b\le2244,\qquad B^{12}M^2\ge2^{2232}.
\]
Indeed $0\le6\lceil r/6\rceil-r\le5$ and $M>2^{r-1}$. Define
\[
 \xi=\max\{\tau,2^{20}/(B^{12}M^2)\}\le 2^{-1900}.
\]
For both variable-shift builds $\xi=\tau$. We will prove sufficiency of gaps $4\xi$ for YES and $128\xi$ for NO.

## 1. Weight enclosure and vector perturbation

For $C_i=\lfloor S/(i!\,2^{iR})\rfloor$, dividing $C_i$ by $(i+1)2^R$ gives quotient $C_{i+1}$. The factorial check gives $2S<(m+1)!\,2^{(m+1)R}$. Thus $C_{m+1}=0$ and all the stored remainders reconstruct their coefficients exactly.

Horner at $t$ approximates $\exp(t/2^R)$ from below. The series remainder costs less than one tick since successive tail ratios are at most $1/(m+2)$. The coefficient and multiply floors each lose less than $m$ ticks in aggregate. DIRECT thus loses less than 651 ticks. For COMPACT, an error with $k$ squares left grows by at most $2^k X$ by a difference of powers. Summing the initial error and square floors gives less than $3((2m+2)2^R-1)$ ticks. Both bounds are below $2^e$.

For the lower integer powers $L_j$, with $L_0=S$, telescoping the products gives
\[
 0\le SX^j-L_j<6\cdot3^5\,2^e+5\cdot3^4<2^{e+11},\qquad
 0\le\theta_j=1-\frac{L_j}{SX^j}\le j\delta+\frac{\max(j-1,0)}{S}<7\delta .
\]
The relative bound uses $X\ge1$. At $T=0$ all powers equal $S$ exactly.

Put $\widehat D=\sum_j D_j L_j/S$ and $\widehat Y=\sum_j N_j L_j/(S\widehat D)$. Average over the positive-mass bins with weights $\pi_j=D_jX^j/D$, and let $\bar\theta=\sum\pi_j\theta_j$. Then $\widehat D=(1-\bar\theta)D$ and
\[
 E=\|\widehat Y-Y\|
 \le\frac{V\sum_j\pi_j|\theta_j-\bar\theta|}{1-\bar\theta}
 \le\frac{3.5V\delta}{1-7\delta}<3.51\tau .
\]
The mean absolute deviation is bounded by the standard deviation, which is at most half the range by centering the second moment at its midpoint. This improvement uses the known direction of every power error.

## 2. Rounding, the guard and exact zero

The encoder takes the nearest BF16 word to each coordinate of $\widehat Y$. For magnitude $a/d$ the step in integer units is $2^s$, $s=\max(0,\lfloor\log_2(a/d)\rfloor-7)$ when $a>0$. The bit length estimate is at worst one high and the shifted comparison corrects it. The integer divmod rounds up on a strict upper half, or a tie with odd quotient. Carry enters the next binade. Sign reflection preserves distance and zero is canonical. Every coordinate lies in $[-U,U]$, so larger finite words cannot improve the distance. Write $Z_*$ for a nearest vector at $Y$. Since $Z$ is nearest at $\widehat Y$,
\[
 \|Y-Z\|\le\|Y-Z_*\|+2E \le y+2E .
\]

For an adjacent coordinate pair with sum $s$, the signed midpoint slack is, up to sign, $\sum_j q_j L_j$ with $q_j=2N_{j,h}-sD_j$. The two computed slacks are nonnegative and sum to at least $2S\widehat D$. The larger is safe since $S\widehat D\ge S$. The smaller is tested against
\[
 2^{e+11}\min\{8\,\mathrm{OR}(|q_1|,\ldots,|q_6|),\,2^{136+r}\}.
\]
This bounds its change on replacing $L_j$ by $SX^j$. The zeroth weight is exact. The absolute sum for $j>0$ is at most six times that bitwise OR and also at most $5UM<2^{136+r}$ because $|s|\le(2+1/128)U$. The guard is at most $2^{346}$. The zero-coefficient tie test includes $q_0$. Thus a true `near` flag proves nearest, including ties. Its failure alone gives no verdict.

For $T\ne0$, $X$ is transcendental by Hermite–Lindemann since $t$ is nonzero algebraic. Hence $Y=0$ exactly when every $N_j$ vanishes. For $T=0$, the contracted numerators are exact multiples of $S$ and their simultaneous zero is the criterion. Both imply $Z=0$. Conversely, if $Y\ne0$ were feasible then $\|Z_*\|\ge1$, so $y\ge10/11$ and $\rho\le0.1+2E/y<0.101$. In particular $Z$ could not be zero. This proves the `tiny` rule independently of the sign interval.

## 3. Sign enclosure and distance penalty

Let $F(x)=\|N(x)\|^2-100\|N(x)-D(x)Z\|^2$. Expanding and grouping terms of equal degree gives the source's symmetric Gram formula with off-diagonal entries counted twice. The sign at $X$ is exactly the output accuracy test since $D>0$. The translation has $a=\lfloor BL_1/S\rfloor$, $c=a/B$, $u=BX-a$ and
\[
 Q(u)=B^{12}F((a+u)/B), \quad
 0\le \ell=BL_1/S-a\le u\le h=\ell+B\delta\,\mathbf1_{T\ne0}<1+2^{-2028}.
\]
The 78 triangular updates implement Pascal translation. Directed interval Horner bounds each product by choosing the argument endpoint according to the sign of the incoming bound. The signed split arithmetic is justified below. Thus $L\le B^{12}F(X)\le H$. Nonnegative $L$ suffices for YES. Negative $H$ and a nearest proof suffice for NO.

The second NO route can work even without a nearest proof. Suppose feasibility and $y>0$. Then $\rho<0.101$, $g>0.899y$ and
\[
 \|Z-Z_*\|<0.201y<0.224g .
\]
Subtract the two squared distances at $Y$, using optimality of $Z$ at $\widehat Y$. The quadratic perturbation terms cancel, giving
\[
 100D^2(\|Y-Z\|^2-\|Y-Z_*\|^2)
 \le 200D^2 E\|Z-Z_*\|
 <160\tau g\widehat D^2 ,
\]
since $\widehat D\ge(1-7\delta)D$. Thus a feasible instance has $F(X)>-160\tau g\widehat D^2$. It suffices to bound this loss **conditional on feasibility**.

For $g>0$, write $g_\uparrow=2^{\lceil\log_2g\rceil}$ and similarly $\widehat D_\uparrow$. The bit lengths applied to $g^2-1$ and $S\widehat D-1$ implement both upward powers exactly, including at powers of two. The code's penalty is
\[
 J=\max\{1,1024 B^{12}\tau g_\uparrow\widehat D_\uparrow^2\}.
\]
Consequently $H<-J$ precludes feasibility. For later use, $J/(B^{12}D^2)\le8192\,\xi g$, using $g\ge1$ and $B^{12}D^2\xi\ge2^{20}$ even in the fixed comparison.

## 4. Width of the sign interval

Assume $g>0$. Since $1\le g\le2y+2E$, we have $y>0.49$ and $\rho<1.001$. Put $q=2/B\le 2^{-159}$ and $F(c+s)=\sum_i p_i s^i$. The local argument interval has width at most $B\delta$ and upper endpoint below 2. Even allowing independent argument values at each recurrence, two products of $i$ terms differ by at most $i2^{i-1}B\delta$ by telescoping. The two directed integer roundings cost at most $2\sum_{i=0}^{11}2^i=8190$ ticks. Therefore
\[
 \frac{H-L}{B^{12}}
 \le \delta\sum_{i=1}^{12}i|p_i|q^{i-1}+\frac{8190}{B^{12}}.
\]

Coefficientwise the absolute convolution is bounded by $401V^2D(x)^2$. Since $1\le c\le X$, translation gives $|p_i|\le401V^2D^2\binom{12}i$. Hence the tail $i\ge2$ contributes at most $\delta\cdot401V^2D^2\cdot264q$, using $12((1+q)^{11}-1)\le264q$. Together with rounding this consumes less than $0.05\,\xi yD^2$ because $401\cdot264Vq/0.49+8190/(2^{20}\cdot0.49)<0.05$.

For the first derivative put $R(x)=N(x)-D(x)Z$, $d=2^{-18}$, $u_0=1+d$, $v_0=\rho+2d$. The crude derivative bounds $6VD$ and $12VD$ on $[c,X]$ imply $\|N(c)\|\le u_0yD$, $\|R(c)\|\le v_0yD$, since $6Vq/y<d$. Now center the slopes. For any degree-six vector polynomial $W$,
\[
 cW'(c)=3W(c)+\sum_j(j-3)W_j c^j .
\]
Thus $\|N'(c)\|\le3(V+u_0y)D$ and $\|R'(c)\|\le3(V+g+v_0y)D$. In particular, using $g\le(1+\rho)y$,
\[
 \frac{|p_1|}{VyD^2}\le
 6(u_0+100v_0)+6\big(u_0^2+100v_0(1+\rho+v_0)\big)y/V .
\]
Substitution, including the preceding tail and rounding, gives
\[
 \frac{H-L}{B^{12}\xi y^2D^2}
 <
 \begin{cases}
 67/y+80/V & \rho\le0.101,\\
 2500/y & \rho>0.101.
 \end{cases}
\]
In the first branch $g\ge1$ implies $y\ge1/1.101$, so the bound is below 74. For $y\ge4.5$ it is below 15.

## 5. Coverage on both sides

**Feasible side.** Suppose $\eta\le0.1-4\xi$. If $y<4.5$, every coordinate of $Y$ lies within $0.45$ of its nearest word. Distinct word values are at least one unit apart. The perturbation $E$ therefore leaves every word unchanged, so $\rho=\eta$. For $y\ge4.5$ use $\rho\le\eta+2E/y\le0.1-2\xi$. In the two branches respectively the true margin $F(X)/(y^2D^2)$ exceeds $19\cdot4\xi$ or $19\cdot2\xi$, since $1-100(0.1-k\xi)^2=k\xi(20-100k\xi)$ for $k=4,2$. These dominate the interval widths 74 and 15 in the same units, forcing YES.

**Infeasible side.** Suppose $\eta\ge0.1+128\xi$. A zero proposal is already classified. Otherwise $\rho\ge\eta$ and $-F(X)/(y^2D^2)\ge2560\xi$. For $\rho\le0.101$ and $y<4.5$, every coordinate of $\widehat Y$ lies within $0.101\cdot4.5+E<0.46$ of its proposed word. Both slacks exceed $0.08 S\widehat D$, so the guard passes. Width below $74\xi$ in normalized units proves $H<0$. For $\rho\le0.101$ and $y\ge4.5$, the combined normalized width and penalty are below $(15+8192\cdot1.101/4.5)\xi<2560\xi$, forcing $H<-J$. Finally for $\rho>0.101$ the combined cost is below $(2500+8192\cdot2.001)\xi/0.49<40000\xi$. The true normalized loss exceeds $0.0201$, enough for $H<-J$. This gives NO in every branch.

## 6. Arithmetic widths and reproducibility

* The exponential series gives $\exp(1)<11/4$, so $L_j<433S$. The pre-shift Horner product is below $3S\,2^{149}$. Restored coefficients and their partial products never exceed $S$. All contraction, divmod scaling and doubled-midpoint operations fit under $5\cdot433\cdot2^{2254+160+133}<2^{2559}$. The coefficient mass bound $401V^2M^2<2^{281+2r}$ covers all Gram contributions and partial sums.
* Translation with absolute values majorizes all Pascal intermediates. Its total is below $2^{281+2r}(3B)^{12}<2^{2545}$. Since $h^{12}<2$, including all 12 directed rounding losses leaves every Horner accumulator below $2^{2547}$ in magnitude. The log penalty uses $g\le V$ and $\widehat D<433M$, so its exponent is also below 2559.
* For radix $W=2^k$, write $A=xW+y$, $C=zW+w$, $0\le y,w<W$. Even for negative $A$,
  \[
  \left\lfloor AC/W^2\right\rfloor=xz+
  \left\lfloor(xw+yz+\lfloor yw/W\rfloor)/W\right\rfloor .
  \]
  The discarded inner fraction is below one, so it cannot change the outer floor. Negate the floor of a negated operand for ceilings. The code uses $k=1127$ or $1034\le k\le1047$, doubling endpoint numerators when needed to make the scaling exponent even. In every call $|A|<2^{2547}$ and $0\le C<433W^2$. Thus $|xz|<2^{2556}$, the absolute cross sum is below $2^{2549}$ and the full shifted result below $2^{2556}$. A full unshifted product is unnecessary.
* The images occupy 411 and 338 bytes. Counting the recurrence plus Horner plus four-product/three-add split updates gives $2m-1+4(R+5)$ front-end products and $2m-1+3(R+5)$ additions. This counts 669/664 for DIRECT and 269/234 for COMPACT. Control operations, shifts, ORs, address math, state validation and provisioning are separate. The seven weights need larger slots than v2.9. Using 320 bytes each would add 448 bytes to its previous 7 × 256-byte reservation. These are logical sizes, without timings or measured peak storage.

Run `python3 -IBS review/proof/check.py` from the package root. This checks the reviewed source digest, coefficient remainders, dimensions, all 161 mass classes and the rational inequalities in this argument. It does not run the policy or prove that a processor implements these operations. Prior work used here is Astra's `Lantern_v2_9.tex`, `policy.py` and `review/REVIEW.md`, specifically the seven-bin model, translated interval recurrence and split products.
