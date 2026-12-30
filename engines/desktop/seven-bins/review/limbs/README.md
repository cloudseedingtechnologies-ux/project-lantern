# Mathematical review of the split-integer reader

**Result.** For the pinned implementation and the validated seven-bin contract, the proof below supports a sufficient gap of **$2^{-3021}$ on both sides**. If the true scaled target $Y$ is nonzero, let $\eta$ be the least relative Euclidean error attainable by any finite BF16 vector.

| Condition | Forced verdict |
|---|---|
| $\eta\le 1/10-2^{-3021}$ | YES with an accurate vector |
| $\eta\ge 1/10+2^{-3021}$ | NO, no accurate vector exists |
| $Y=0$ | YES with the zero vector |

The tolerance itself is exactly $1/10$. YES and NO remain sound between the two sufficient margins. HOLD is allowed there. The same sufficient gap holds with either value of the geometric switch. No claim of completeness at every attainable input, throughput, peak working memory or deployment follows.

This is a mathematical source review and a replay of rational inequalities. I inspected no challenge inputs or scores and ran no candidate. I assumed exact integer operations, the upstream validated v2.9 bank, and the matching provisioned image. The reader checks the header and length. Its caller should check the **entire image** against the expected digest. The pinned source hashes and independently regenerated image hash are in [receipt.json](receipt.json). The latter is `519ca359b3b9b0685284006911d437f04937670a864c765198345122ef29ed2c` for 466 bytes.

## 1. Weight arithmetic and perturbation

Let $X=\exp(|T|/2^{149})$, with $|T|\le2^{149}$ an integer. Reverse the bins for negative ticks. For $0\le j\le6$ let the integer masses be $d_j\ge0$ and the 64-dimensional integer numerator vectors be $N_j$. Define

$$
\begin{aligned}
 U&=2^{133},\quad V=8U,\quad M=\sum_j d_j\in[1,2^{160}],\quad r=\lceil\log_2 M\rceil,\\
 |N_{j,h}|&\le U d_j,\quad D(x)=\sum_j d_j x^j,\quad N(x)=\sum_j N_j x^j,\\
 D&=D(X),\quad Y=N(X)/D,\quad y=\|Y\|_2.
\end{aligned}
$$

One scaled BF16 minimum positive subnormal equals 1. The code uses $H=2^{1120}$ and $S=H^3=2^{3360}$. Its pair for an integer $a$ is $(\lfloor a/H\rfloor,a\bmod H)$, also when $a<0$. Write

$$
 \delta=2^{42}/S,\qquad \tau=V\delta=2^{-3182},\qquad
 \xi=V^2\,2^{64}/S=2^{-3024}.
$$

The offline coefficients are $c_i=\lfloor S/(i!\,2^{32i})\rfloor$. Division of $c_i$ by $(i+1)2^{32}$ has quotient $c_{i+1}$, with $c_{91}=0$. Five bytes store each remainder. Restoring the coefficient in two parts is ordinary radix-$H$ carry. The Horner loop computes $c_i+\lfloor h|T|/2^{149}\rfloor$ by passing the low carry upward and retaining the bottom 149 bits of the resulting high part at the top of the new low part. The constant term is $S$.

The Taylor tail for the reduced argument costs less than one tick because $91!\,2^{32\cdot91}>2S$ and its successive ratios are at most $1/92$. Coefficient floors and Horner floors lose fewer than 180 further ticks. For a pair of positive weights, write the operands as $b+uH+vH^2$ and $d+wH+zH^2$. The code forms the carries of degrees 0, 1 and 2, then the degree-3 digit and the remaining high part. This computes exactly $\lfloor xy/H^3\rfloor$. Sequentially carrying integer digits before each discard preserves the outer floor.

After 32 squarings the error is less than $3\cdot182\cdot 2^{32}<2^{42}$ ticks. Indeed a lost tick with $k$ squares left grows by at most $2^k X$ by the difference of powers, and the square floors give a geometric sum below $2^{32}$. All errors are downward. The lower powers $L_j$ satisfy $L_0=S$ and, for $1\le j\le12$,

$$
 0\le SX^j-L_j\le j(11/4)^{j-1}(2^{42}+1)
 < \begin{cases}2^{53}&j\le6,\\2^{62}&j\le12.\end{cases}
$$

This follows by telescoping products with $X<11/4$. For $j\le6$ the relative deficits $\theta_j=1-L_j/(SX^j)$ are at most $j\delta+\max(j-1,0)/S<7\delta$. At tick zero all powers are exact.

Set $\widehat D=\sum d_j L_j/S$, $\widehat Y=\sum N_j L_j/(S\widehat D)$ and $E=\|\widehat Y-Y\|_2$. With weights $\pi_j=d_jX^j/D$ and mean deficit $\bar\theta$,

$$
 \widehat D=(1-\bar\theta)D,\qquad
 E\le V\frac{\sum\pi_j|\theta_j-\bar\theta|}{1-\bar\theta}
 \le\frac{7\tau}{2(1-7\delta)}<3.51\tau.
$$

This uses the standard deviation bound by half the range, obtained by centering the second moment at the midpoint. All decimal constants in this review stand for exact rationals.

## 2. Single-midpoint rounding

Let $n=n_hH+n_l$ be a contracted numerator and $d=d_hH+d_l=S\widehat D$ the denominator. Signed contraction correctly adds the floor of the low accumulator divided by $H$. Since $d_h\ge H^2$ and $|n/d|\le U$,

$$
 \left|n_h/d_h-n/d\right|
 =\frac{|(n/d)d_l-n_l|}{H d_h}
 <\frac{U+1}{H^2}<2^{-2106}.
$$

Clipping the high ratio to $[-U,U]$ cannot increase this error. The imported encoder chooses its nearest signed index $i$ with value $z$. The bit-length difference estimates the binade exactly or one high. A shifted comparison corrects the latter. Integer division rounds up past the halfway point and on an exact tie with odd quotient. Sign reflection preserves parity and the carry to the next binade preserves the even endpoint.

The code checks **one** adjacent midpoint on the side of $n_h-zd_h$, choosing the upper side at equality. The untested midpoint on the other side of $z$ is at least $1/2$ unit away from the clipped high ratio. If clipping was active the tested midpoint is the outward one. A midpoint beyond the tested neighbor is at least one full additional unit away from the tested midpoint. Hence neither $n/d$ nor the actual coordinate, within $2^{-2105}$ of the clipped high ratio, can cross any other relevant midpoint.

With neighbor $j$ and $m=z+\mathrm{units}(j)$, the pair $(h,l)$ in the code represents $2n-md$ exactly. The sign comparison chooses the nearer word at $n/d$. At zero, odd $i$ changes to $j$ and even $i$ stays. This also holds for negative signed indices and adjacent binades. The output cannot go beyond $\pm U$ since $|n/d|\le U$. Thus the vector $Z$ is nearest at $\widehat Y$, including exact ties, and for any nearest $Z_*$ at $Y$,

$$
 \|Y-Z\|\le\|Y-Z_*\|+2E\le y+2E.
$$

Replacing the computed powers in the signed slack by their true values changes it by less than

$$
 2^{53}\sum_{j=0}^6|2N_{j,h'}-m d_j|
 \le 2^{53}\cdot5UM < 2^{42+11+136+r}
$$

when the absolute coefficient sum is positive. For a zero sum the change is zero. Here $h'$ denotes the coordinate. Even the outward neighbor gives $|m|\le(2+1/128)U$. The guard implements strict comparison with this last threshold, which is below $H$. In particular when $h=-1$ the distance is $H-l$, so $(H-1-l)\ge\mathrm{limit}$ is exactly the strict test. A true guard proves actual nearestness. An exact tie at a nonzero tick can leave the guard false. This is conservative.

## 3. Gram, sign and geometric decisions

Put $g=\|Z\|\le V$ and let $F(x)=\|N(x)\|^2-100\|N(x)-D(x)Z\|^2=\sum_{j=0}^{12} f_j x^j$. The ordered vector entries for a Gram update are the seven numerators and the proposed coordinate. In radix $Q=2^{600}$, an input pair packed at offsets $0,1$ times another at offsets $0,2$ gives the four products at offsets $a+2b$ for $a,b\in\{0,1\}$. Every accumulated signed digit has magnitude at most $64(UM)^2\le2^{592}$. Adding $Q/2$ independently at every digit makes all four nonnegative and strictly below $Q$. Thus digit extraction recovers each signed entry exactly even for negative products. The block lower triangle and the within-block lower triangle recover the complete symmetric Gram.

Expanding the polynomial gives $a_j=100N_j\cdot Z-50d_jg^2$ and

$$
 C_{jk}=-99 N_j\cdot N_k+d_j a_k+d_k a_j,\quad
 f_i=\sum_{j+k=i} C_{jk},\qquad
 \Phi=\sum_i|f_i|\le (99V^2+200Vg+100g^2)M^2.
$$

The implementation doubles off-diagonal entries when forming $f_i$. For the linear combination $R=\sum f_i L_i$ it uses base $B=2^{1680}$, so $S=B^2$. Splitting the upper weight part 560 bits from the right reconstructs both digits in base $B$. The normalized endpoint pairs are lexicographically ordered signed integers. For nonzero ticks they represent $R\pm2^{64}\Phi$. The exact $SF(X)$ is within $2^{62}\Phi$ of $R$. Therefore **either endpoint** differs from $SF(X)$ by at most $(5/4)2^{64}\Phi$. For tick zero the interval is exact.

A nonnegative lower bound proves YES. A negative upper bound together with nearestness proves NO. If $Y=0$ at a nonzero tick, transcendence of $X$ by Hermite–Lindemann forces every numerator polynomial to vanish identically. Then $Z=0$ and the interval is exactly zero. At tick zero the same conclusion follows directly from the exact contraction. If $Y\ne0$ were feasible then $\|Z_*\|\ge1$, $y\ge10/11$, and $\|Y-Z\|/y\le0.1+2E/y<0.101$. Thus a zero proposal after the lower-bound check proves infeasibility.

For $T\ne0$, $u=X-1>0$. The triangular additions produce the coefficients of $F(1+u)$ by Pascal translation. Unanimous nonnegative coefficients prove YES. Unanimous nonpositive coefficients with at least one nonzero prove strict failure of the proposal.

**Tangency.** If $C\mathbf1=0$, write $v=N(1)/M$ and $\alpha=\sum_j a_j/M$. Each row gives $a_j=99N_j\cdot v-d_j\alpha$. Summation gives $2\alpha=99\|v\|^2$. Substituting recovers

$$
 C_{jk}=-99(N_j-d_jv)\cdot(N_k-d_kv),\qquad
 F(X)=-99\|N(X)-D(X)v\|^2.
$$

When some $f_i\ne0$ and $T\ne0$, transcendence of $X$ ensures $F(X)\ne0$ and the sign is strictly negative. Both negative geometric routes require nearestness before returning NO. The code’s interval sign field can stay OPEN even when a geometric route establishes the verdict.

## 4. The distance penalty

For $g>0$ the exponent for $g$ gives its least enclosing power of two $g_\uparrow$. For the denominator the code uses $D_\uparrow=2^{\mathrm{bitlength}(d_h)-2240}$. Because $d_h\le H^2\widehat D<d_h+1$, this gives $\widehat D\le D_\uparrow\le2\widehat D$, including an extra factor of two at an exact power. The penalty is

$$
 J=1024 S\tau g_\uparrow D_\uparrow^2 .
$$

Suppose a feasible nonzero target exists. Then $g>0.899y$ and $\|Z-Z_*\|<0.201y$. Subtract the squared distances to $Z$ and $Z_*$ at $Y$, using the optimality of $Z$ at $\widehat Y$. The squared perturbation cancels, so

$$
 S F(X)\ge -200S D^2E\|Z-Z_*\|>-160S\tau g\widehat D^2>-J.
$$

Thus an upper endpoint below $-J$ precludes feasibility. Since $0<J<B$, its negative is encoded exactly by the pair $(-1,B-J)$.

## 5. Coverage proof

Assume $y>0$ and put $\rho=\|Y-Z\|/y$. Divide the margin and both endpoints by $S D^2 y^2$. The true normalized margin is $1-100\rho^2$. When $g>0$ we have $1\le g\le2y+2E$, hence $y>0.49$. The normalized penalty is at most $8192\tau V/0.49^2<\xi$.

For $\rho\le0.101$ we also have $1\le g\le1.101y$ and thus

$$
 \frac{\Phi}{V^2D^2 y^2}\le1.101^2(99+200/V+100/V^2)<121.
$$

The normalized discrepancy of either endpoint is then at most $151.25\xi$. For $\rho>0.101$, the coarser $\Phi\le401V^2M^2$ bounds the discrepancy by $(5/4)\cdot401\xi/0.49^2$.

* **YES.** If $\eta\le0.1-8\xi$, feasibility gives $y\ge10/11$, $g>0$ and $\rho\le\eta+2E/y<0.1-(63/8)\xi$. Thus $1-100\rho^2>(63/8)\xi(20-100(63/8)\xi)>151.25\xi$. The lower endpoint is positive.
* **NO.** If $\eta\ge0.1+8\xi$, the zero proposal case is already settled. Otherwise $\rho\ge\eta$. When $\rho\le0.101$ the normalized true margin is at most $-160\xi$, absorbing both discrepancy and penalty. When $\rho>0.101$ its magnitude exceeds $0.0201$, larger than the coarse discrepancy plus penalty. In both branches the upper endpoint is below $-J$.

This gives the claimed sufficient gap $8\xi=2^{-3021}$. The argument does not require the geometric refinements.

## 6. Width ledger and replay

These are bounds on the absolute values of individual online integer operands and intermediates. The large powers in this proof and in offline provisioning are mathematical scales. The online code stores split parts only.

| Step | Conservative bound |
|---|---:|
| Coefficient low carry | $<2^{1160}$ |
| Reduced exponential high Horner updates before shifting | $<2^{2392}$ |
| Three-digit convolution, including carries | $<2^{2279}$ |
| Denominator and numerator high contractions | $<2^{2409}$ and $<2^{2542}$ |
| Signed low contractions | $<2^{1413}$ |
| Midpoint products, signed slack and encoding shifts | $<2^{2545}$ |
| Biased packed Gram and prior packed products | $<2^{2400}$ |
| Coefficient sums, then translated sums | $<2^{601}$ and $<2^{613}$ |
| Sign-dot high and low parts with endpoint corrections | $<2^{2300}$ and $<2^{2282}$ |
| Interval charge and penalty | $<2^{665}$ and $\le2^{662}$ |

Indeed the series states are below $3S$. For the weight convolution each digit is below $2^{18}H$. A convolution position sums at most three products plus a carry smaller than another such bound. The contraction bounds use $L_j<433S$ for $j\le6$ and $\sum_j|N_{j,h}|\le UM$. The midpoint bound uses $5\cdot433\,UM H^2$ plus the low carry. The Gram and coefficient bounds follow from §3, with Pascal growth at most $2^{12}$. Finally $L_j<2^{18}S$ for $j\le12$ and $\Phi<2^{601}$ give the sign-dot bounds. These estimates fit signed 2,560-bit limbs. They do not establish the total number of simultaneous registers or an in-place schedule.

From the package root, run `python3 -IBS review/limbs/check.py`. The script pins both sources, regenerates the coefficient image independently by forward divisions and checks the rational inequalities and width constants for all 161 mass exponent classes. It imports no candidate code. This is a reproducible algebraic audit, without formal verification of the implementation.
