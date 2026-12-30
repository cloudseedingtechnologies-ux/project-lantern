# Margins for the scalar and projected plane readers

**Result.** In the stated integer model the Q344 fallback certifies every nonzero target with optimum relative error $\eta\le 1/10-2^{-199}$. It certifies impossibility when $\eta\ge 1/10+2^{-198}$ and the target is known nonzero. These bounds imply both requested margins. An exact optimum of $1/10$ is impossible for a nonzero target. This last statement leaves open how close a realizable optimum can get. It does not rule out HOLD inside the remaining gap.

For a symmetric box induced by a common positive polynomial weight approximant with uniform error at most $1.18\cdot10^{-9}$, the early gate succeeds already at $\|N\|_2\ge 1/129$. The guarantee at $1/55$ also survives a looser model permitting midpoint clipping.

## Notation and the decision rule

There are $m=2048$ rows, $w_i=\exp(t_i/512)$ with integer $|t_i|\le2048$, and $v_i\in[-128,128]^4$ integral. Put

$$
D=\sum w_i,\quad N=\sum w_i v_i,\quad M=\|N\|_2,\quad
y=N/(128D),\quad H=1/10,\quad U=2^{-133}.
$$

$U$ is the smallest positive BF16 value. True coordinates lie in the unit cube. Clipping any candidate to that cube cannot increase its distance to $y$, and ±1 are representable. Thus a nearest vector $z_*$ among finite BF16 outputs can be found coordinatewise in the cube. For $M>0$, set $\eta=\|y-z_*\|_2/\|y\|_2$.

The reader uses a center $(D_0,N_0)$ and radii $(A,r)$, with $R=\|r\|_2$. Its proposal $z$ minimizes $\|N_0-128D_0z\|_2$ over that same cube lattice, even when the center quotient requires clipping. Either nearest word works at a tie. The integer implementation chooses even. At a box point $(d,n)$, success means

$$
\|n-128dz\|_2\le H\|n\|_2.
$$

Completing the square gives $\|99n-100\cdot128dz\|_2\le 10\cdot128d\|z\|_2$. For fixed $d$, maximize each absolute component at an endpoint. The norm minus the right side is convex in $d$, so its two endpoints suffice. Thus proving the first inequality throughout the box with $d>0$ proves that both rectangle implementations accept the proposal. Tests of arithmetic functions here are unmetered. Coverage additionally requires that the corresponding route actually runs to completion.

## A common rescaling recovers margin

Let $Q=2^{344}$ and write $t=64a+b$, $0\le b<64$, including negative ticks by floor division. Let $f=e^{a/8}$, $g=e^{b/512}$ and $w=fg$. The split product uses

$$
h=\left\lfloor\lfloor Qf\rfloor\lfloor Qg\rfloor/Q\right\rfloor.
$$

The center is $(h+29)/Q$ with radius $29/Q$. The lost amount $Qw-h$ is nonnegative and below $1+f+g<3+w$, since $g\in[1,2)$. Also $1/55<w<55$. Hence

$$
-166\le(h-Qw)/w,\qquad (h+58-Qw)/w\le3190.
$$

The midpoint and half-width of these two *relative* limits are 1512 and 1678. Write $\alpha=1+1512/Q$, $\delta=1678/(Q+1512)$. Then

$$
|(h+29)/Q-\alpha w|+29/Q\le\delta\alpha w.
$$

The proof uses the fact that the center is the split product plus 29. A bound of ±29 alone would not imply this stronger rescaling. Both endpoints still enclose the original weight, since $3+w<58$. The script checks the inequalities independently for all 4,097 ticks using a common-denominator Taylor evaluation and an explicit remainder.

Set $\bar D=\alpha D,\bar N=\alpha N,\bar M=\alpha M$. The target $y$ is unchanged. Define $E=\|N_0-\bar N\|_2$ and $F=|D_0-\bar D|$. Summation and the triangle inequality give

$$
F+A\le\delta\bar D,\qquad E+R\le J=256\delta\bar D.
$$

Here $\|v_i\|_2\le256$ and the norm of the vector of accumulated componentwise absolute values is bounded by the sum of the row norms. Grouping before charging absolute values can only reduce the radius. All denominators are positive. Define $\rho=J/\bar M=2\delta/\|y\|_2$.

### Positive certificate

If $\eta<1$, then $z_*\ne0$ and $(1+\eta)\|y\|_2\ge U$. The zero candidate is feasible at the midpoint, giving $128D_0\|z\|_2\le2\|N_0\|_2$. For $\eta\le H$ both $128\bar D\|z\|_2$ and $128\bar D\|z_*\|_2$ are at most $2\bar M(1+\rho)/(1-\delta)$. Compare $z$ against $z_*$ at the center and use triangle inequalities on either side. For every box point,

$$
\begin{aligned}
\|n-128dz\|_2
&\le \eta\bar M+E+R+128(F\|z_*\|_2+A\|z\|_2)\\
&\le\bar M\left(\eta+\rho+\frac{2\delta(1+\rho)}{1-\delta}\right),\\
\|n\|_2&\ge(1-\rho)\bar M.
\end{aligned}
$$

With $\rho\le2(1+H)\delta/U$, the needed margin $(1+H)\rho+2\delta(1+\rho)/(1-\delta)$ is below $0.992\cdot2^{-199}$. This proves the claimed YES region.

### Negative certificate

After removing the shared integer scale, the code compares $10\|L\|_2$ strictly against $\|V\|_2$, where

$$
L_j=(|N_{0,j}-128D_0 z_j|-r_j-128A)_+,\qquad
V_j=|N_{0,j}|+r_j.
$$

For any candidate in the cube the midpoint residual in each coordinate is at least that of the proposed nearest word. Subtracting the radii therefore bounds its true absolute residual from below. Conversely, to show the exclusion *fires*, use $\|z\|_2\le2$ and optimality at the true target:

$$
\|L\|_2\ge\eta\bar M-E-256F-R-256A\ge\eta\bar M-2J,
\qquad \|V\|_2\le\bar M+J.
$$

A sufficient strict margin is $(2+H)\rho$. For $\eta\le1/8$, use $\rho\le2(1+1/8)\delta/U$. The margin is below $0.968\cdot2^{-198}$.

If the separate small-value test passes, every true coordinate has magnitude at most $U/2$. Zero is then a closest vector, including ties, with relative error 1 on a nonzero target. If that test fails, some $V_j>64U(D_0-A)$. Thus

$$
\bar M+J>64U(1-\delta)\bar D,\qquad
\rho<\frac{4\delta}{U(1-\delta)-4\delta}.
$$

The resulting margin is strictly below $1/8-H$. This covers $\eta>1/8$.

**Zero handling matters.** The small-value test requires a genuine nonzero premise. Under scalar or projected integer ticks, a nonzero grouped tick sum suffices by transcendence of $\exp(1/512)$. In a plane, unequal keys can share a projected tick. Nonzero sums grouped only by the original pair do not imply a nonzero output. Use exact directional flags or projection grouping before calling the negative test. A verified zero should be delivered as zero directly. A merely enclosing numerator interval around zero may prevent the regular gate from certifying it.

## The exact optimum cannot equal one tenth

For a normal BF16 coordinate, half a spacing is at most $1/256$ of its magnitude. For subnormals the absolute rounding error is at most $U/2$. Summing over four coordinates gives nearest-vector error at most $\|y\|_2/256+U$. If $\eta=H$, this forces $\|y\|_2\le U/(H-1/256)$ and $\|z_*\|_2\le(1+H)\|y\|_2$.

Set $X=\exp(1/512)$. Squared equality $100\|N-128Dz_*\|_2^2=\|N\|_2^2$ is a rational Laurent polynomial relation in $X$ since BF16 words are dyadic. By transcendence it must hold identically. Evaluate at $X=1$. Now $N(1)$ is an integer vector and $D(1)=2048$, so

$$
(1-H)\|N(1)\|_2\le128m\|z_*\|_2<1-H.
$$

Consequently $N(1)=0$, forcing $z_*=0$ by the same equality, contradicting $\eta=H$ at the nonzero target. This is a statement about an optimum. A nonoptimal candidate or a synthetic rational box can attain the exact boundary.

## Polynomial gate

Put $e_0=1.18\cdot10^{-9}$, $A=m e_0$, $B=256A$, $\epsilon=55e_0$. Assume a symmetric **charged** box with mass radius at most $A$, each numerator radius at most $128A$, and the true values inside it. Any rounding or extra sealing error must fit these radii. We have $A/D\le\epsilon$, $D\le55m$, $\|N_0\|_2\ge M-B$ and $d>0$ throughout.

**General box with clipping allowed.** The nearest comparison above also works with $F,A\le\epsilon D$ separately and $E,R\le B$ separately, with the unscaled true center. More explicitly, $128D\|z_*\|_2\le2M$ and $128D\|z\|_2\le2(M+B)/(1-\epsilon)$. Hence at $r=B/M<1/2$,

$$
\frac{\|n-128dz\|_2}{\|n\|_2}\le
\frac{1/256+128(55m)U/M+2r+2\epsilon+2\epsilon(1+r)/(1-\epsilon)}
     {1-2r}.
$$

The right side decreases in $M$. It is below 0.077214 at $M=1/55$ and 0.099103 at $M=1/70$.

**Common per-row approximant.** A common approximate weight is positive since $e_0<1/55$. Thus the midpoint quotient is in the physical cube, and BF16 rounding directly gives

$$
\|N_0-128D_0z\|_2\le\|N_0\|_2/256+128D_0U,\qquad
\|z\|_2\le(257/256)\|N_0\|_2/(128D_0)+U.
$$

Put $c=1/256+(257/256)\epsilon/(1-\epsilon)$ and $b=128m(55+2e_0)U$. For $M>2B$, every box point satisfies

$$
\frac{\|n-128dz\|_2}{\|n\|_2}
\le\frac{c\|N_0\|_2+B+b}{\|N_0\|_2-B}
\le\frac{c(M-B)+B+b}{M-2B}.
$$

The right side decreases in $M$. It is at most 0.040560 at $M=1/55$ and 0.099243 at $M=1/129$. A sufficient floor is $B+((1+H)B+b)/(H-c)<0.007701$. This is a sufficient condition and leaves smaller signals open to direct verification. A polynomial error bound alone cannot constrain a reader that inflates its intervals arbitrarily.

### An independent weight polynomial

Let $x=t/2048$. Expand the degree-32 Taylor polynomial for $\exp(4x)$ in Chebyshev polynomials using

$$
x^k=2^{-k}\sum_{j=0}^k {k\choose j} T_{|k-2j|}(x).
$$

This follows by setting $x=\cos\theta$ and expanding the complex exponentials. Retain degrees 0 through 16. The discarded coefficients are nonnegative and $|T_j(x)|\le1$ on $[-1,1]$. Their sum plus $55\cdot4^{33}/33!$ is below $1.031870\cdot10^{-9}$. Convert back to ordinary powers and round each coefficient to a multiple of $2^{-36}$. Even charging $17\cdot2^{-37}$ for rounding suffices. Using the actual coefficient errors gives an upper bound $1.088818\cdot10^{-9}$ on the continuum. The script records the 17 scaled integer coefficients in increasing order and separately checks all 4,097 ticks by integer Horner. Evaluating these coefficients exactly is a mathematical witness. No storage or work credit is inferred for an implementation.

Degree 15 cannot achieve this tolerance on all legal ticks. Use $t=128s$ for $s=0,\pm3,\pm6,\pm9,\pm11,\pm13,\pm14,\pm15,\pm16$. Even a fixed query $(16,0)$ realizes these with keys $(8s,0)$. Define $\lambda_s=1/\prod_{v\ne s}(s-v)$ over these nodes. Lagrange interpolation shows that $\sum_s\lambda_s s^j$ vanishes through degree 15 and equals 1 at 16. For higher powers use the generating identity

$$
\sum_s\frac{\lambda_s}{1-sz}
=\frac{z^{16}}{\prod_s(1-sz)}
=\frac{z^{16}}{\prod_{s>0}(1-s^2z^2)}.
$$

The first equality follows by clearing denominators and using the first 17 moments. All coefficients are nonnegative. Hence $\sum_s\lambda_s e^{s/4}\ge1/(4^{16}16!)$. Every degree-15 approximant incurs maximum absolute error at least $1/(4^{16}16!\sum|\lambda_s|)>4.1583\cdot10^{-9}$ on those nodes.

## Replay and scope

Run the standard-library checker from the project root with Python 3.12. It uses only the numerical sources and synthetic boxes. No scored inputs, generators or external data were accessed.

```sh
umask 077
export TMPDIR="$PWD/proof_review"
python3 -IBS proof_review/margins.py > "$TMPDIR/replay.json"
cmp proof_review/results.json "$TMPDIR/replay.json"
```

The checks ran on Linux with one CPU worker pinned to core 2. All inequalities use exact fractions. Decimal upper bounds round toward positive infinity. Ten synthetic arithmetic tests cover signed ties, clipping, zero, both tightened margins and an exact inclusive boundary on an abstract box. These tests do not certify a particular sealer, deployment or formal proof kernel.
