# Lantern v2 · Derivations and numerical contract

## 1. Geometry for a delivered vector

Let $D>0$, $N=Dy$ and let $z$ be exactly the finite vector that the caller receives. The identity

$$
\|99N-100Dz\|^2-100D^2\|z\|^2
=99(100\|N-Dz\|^2-\|N\|^2)
$$

gives the first equivalence even at zero. If $z=0$, the original inequality forces $N=0$. No test divides by a target norm that might vanish.

At any fixed $(s,e)$ the worst displacement in $\|f\|\le r$ adds exactly $99r$ to the residual norm by aligning $f$ with that residual. If the residual vanishes any direction suffices. After this maximization the objective is a norm of an affine map plus an affine function. Every point of the box is a convex combination of corners. Convexity bounds its objective by the largest corner value. The smallest denominator is $D_-$. This proves the equivalence for the entire outer set $\mathcal U_G$. A particular true output can still be accurate even when that set is too wide to certify it.

The same argument covers the earlier one-sided residual model. Use $0\le s\le R^+$, $m_s=\bar N$, $r(s)=E+s v_*$ and $D=\bar D+s+e$. Its radius is affine. Check $\bar D>E_D$ and the four endpoint pairs, substituting $r(s)$ at each corner.

The triangle inequality gives $\|y-z\|\le\Delta$. If $11\Delta\le\|z\|$, then $\|y\|\ge\|z\|-\Delta\ge10\Delta$. The converse fails for $y=1,\ z=29/32$. A fallback should first try any stronger permitted certificate on the same rounded output.

## 2. Summary and moment bounds

Use the uniform distribution on a nonempty page. With a common positive scale for each data stream, expand the exact integer sum of squared pair differences to obtain $J_P$. Stored vector values and each scalar key coordinate need only a count, sum and squared norm sum, plus coordinate extrema for the keys. The pair formula is an identity. There is no pair enumeration. Use a common exact scale when merging. The statements about integer storage concern representable inputs. Exact real arithmetic can instead use unscaled moments.

The score contribution of coordinate $j$ is a centered vector over the page. Its root mean square is $p_j$. The triangle and reverse triangle inequalities give both bounds on $\sqrt q$. Averaging $(b-t)(\ell+t)\ge0$ gives $q\le\ell b$. The support interval uses two signed extrema of a box. The earlier symmetric support has radius $\max(\ell,b)$ or greater. The radius grows linearly in the coordinate radii. The exponential amplifies it.

For a fixed $q$ and nonzero endpoint $a$, put mass $q/(q+a^2)$ at $a$ and the remaining mass at $-q/a$. These locations are feasible for either support endpoint. This law has moments $1,0,q$ and exponential moment $\Phi_\lambda(a,q)$. To see extremality, interpolate $\exp(\lambda t)$ by a quadratic matching its value at $a$ and its value and derivative at $-q/a$. The interpolation error at $t$ has the sign of

$$
(t-a)(t+q/a)^2
$$

because the third derivative is positive. Thus the left endpoint gives a minorant and the right endpoint gives a majorant. Expectations of the interpolating quadratic agree under all laws with those moments. This proves sharpness for the class of probability laws specified by those moments and support. Equal masses on a finite page can impose further constraints.

For $u=\lambda(a+q/a)$,

$$
\partial_q\Phi_\lambda(a,q)=
\frac{a^2 e^{-\lambda q/a}}{(q+a^2)^2}(e^u-1-u)\ge0 .
$$

This justifies using $q_-$ on the left and $q_+$ on the right. A zero support endpoint forces all centered scores to vanish. The zero branch gives moment 1. For a symmetric cap $b_0\ge\max(\ell,b)$ the resulting interval is inside $[1,\cosh b_0]$ by Jensen and the chord over $[-b_0,b_0]$ applied to the extremal laws.

Write $W=e^t$ and $m=\mathbb EW$. Bound the variance in three ways.

1. $\mathbb EW^2-m^2\le U_2-L_1^2$.
2. Averaging $(\beta-W)(W-\alpha)\ge0$ yields $(\beta-m)(m-\alpha)$. Its maximum over $[L_1,U_1]$ occurs at the midpoint of the range clipped to that interval. This gives a **constant** variance bound, preserving the convexity argument. It is at most $\sinh^2 b_0$.
3. The secant slope $(e^t-1)/t$ is nonnegative and increasing, with limit 1 at zero. Therefore $\mathbb E(W-1)^2\le q_+\eta(b)^2$. Subtract $(m-1)^2\ge(L_1-1)^2$.

The minimum of these upper bounds is valid. Vector Cauchy–Schwarz gives
$\|N_P-D_P\bar v_P\|=a_P\|\mathbb E[(W-m)(v-\bar v_P)]\|\le a_P\omega_P\sigma_P(v)$.

## 3. Grouping and containment

Write $D_P=\mu_P+\delta_P$ and $s_g=\sum_{P\in\Gamma_g}\delta_P$. Each $\delta_P$ contributes $\delta_P c_g$ to the modeled numerator and at most $h_P\|\bar v_P-c_g\|$ to the remaining error. This proves the grouped set contains the truth, including the separate center errors.

Splitting off any page while keeping the slope of the rest reduces the radius by exactly its old slope charge. Map the two new scalar offsets to their sum. The extra numerator displacement is bounded by the removed charge. The new enclosure is a subset of the old one. Selecting the largest charge maximizes this immediate radius reduction. This ranking alone makes no claim about the best final certificate.

For nested page intervals, $|\mu'_P-\mu_P|+h'_P\le h_P$. Absorb the midpoint shift into the old offset. The extra slope displacement is bounded by the radius saved, provided the covariance cap does not grow, groups and slopes are unchanged and the centers are exact. A new proposed output, regrouping with new slopes or extra numerical padding can break this comparison. In those cases a previous valid certificate can still be tried on the same input and vector.

In the two-page example, every common slope forces an interval of possible numerators of length at least $1/12$ at $D=2/3$. The allowed interval has length $20/297$. At $c=1/2$ the worst single-slope relative error occurs at $D=2/3,f=-1/24$. The two-slope model has no radius penalty. Its worst corner has masses $2/3$ and $1/3$, yielding $y=11/24$. These are enclosure worst cases. The same fixed vector $z=1/2$ is tested throughout.

## 4. A linear projection test

With the symbols on the examples sheet, set $u=z/\|z\|$ when $z\ne0$. For each unit support direction $w$, maximize the affine expression of the grouped box in that direction. Removing the constant $99r-\tau\bar D$ leaves

$$
 w^\top A+\sum_g H_g|w^\top a_g-\tau|+E_D|100w^\top z+\tau|.
$$

Write $\lambda=w^\top u$. The perpendicular contribution is at most $R_\perp\sqrt{1-\lambda^2}$. The parallel part is convex in $\lambda$, hence at most the chord between $B_-$ and $B_+$. Maximizing this chord plus the perpendicular bound gives $K-99r$. This costs $O(Gd)$ after setup, with each projection computed as $a-u(u^\top a)$. When $R_\perp=0$, the maximum is attained at $w=u$ or $w=-u$. Thus the test is then exact. Otherwise try the full vertex test if needed. At $z=0$ use the original predicate directly.

## 5. Finite precision

Always round to the requested output format first and certify those exact coordinates. Charge any further output transformation separately or repeat the test. A certificate on the stored inputs concerns the specified vector norm and does not automatically cover input quantization relative to a different data set.

- Use intervals rounded outward or exact arithmetic. Enclose transcendental functions, square roots, dot products, extrema, centers, slopes and norms. The tilde row on the main sheet expands the radius to cover rounded summaries. It follows by reusing the original offsets in the larger box. If a denominator, range or sign cannot be verified, increase precision or decline.
- The cancellation control evaluates each operation in binary64, round to nearest with ties to even, without contraction. The exact integer computation retains $2^{-106}$. A conservative signed width for a coordinate sum is $1+\operatorname{bitlen}(\max(1,n_PM))$. An unsigned width for the scatter operands is $\operatorname{bitlen}(\max(1,n_P^2d_uM^2))$. Widen before multiplication, squaring and addition. Verify operand ordering before unsigned subtraction.
- Choose $Q$ so the delivered $z$ is exactly representable on that grid. Bound all other data outward first. The integer predicate applies to the resulting box. Tiny outputs may require much larger $F$ or a different exact scale. The 470-bit bound assumes the printed scales, dimension and magnitudes simultaneously.
- The signed residual components have magnitude at most $A$. Both $W$ and $X+Y$ are at most $dA^2+Y$. Compare $W$ with $X+Y$ before subtracting. Then $H\ge0$ is mandatory. Both $H^2$ and $4XY$ are below $2^{2L}$ because $4XY\le(X+Y)^2$. Compute $L$ from proven bounds or arbitrary precision. A narrow preliminary product can invalidate the calculation.
- Once the sign guard passes, zero $X$ or $Y$ is an immediate success. For positive $X,Y$, zero $H$ fails. Otherwise compare $H/(2X)$ and $2Y/H$ by integer quotient and remainder. Equal integer parts with positive remainders permit reciprocal comparison in the opposite order. This terminates by the Euclidean algorithm. The largest inputs require at most $L+1$ unsigned bits. This is a width alternative with variable iteration count. Neither fixed width covers arbitrary upstream accumulators.

The BF16 example uses a segment with positive denominators and $t_*<1$. The two endpoint balls of relative radius $t$ cannot intersect for $t<t_*$ by the triangle inequality. At $t_*$ they touch at $z_*$. The whole segment is covered because for $t<1$ the inequality $\|u-y\|\le t\|y\|$ describes a closed ball in $y$ and the fractional interpolation traverses the segment. The finite minimizer is checked by enumeration in the proved bounding box. General minimax solutions need separate verification after rounding.

## 6. Scope of the cost claim

The per-query count uses a real RAM with unit-cost arithmetic, exponential, square root, comparisons and format rounding. Fixed page assignment takes $O(d)$ per append. Groups are preassigned or formed in $O(Bd)$. Gray-code enumeration updates one signed offset per step, so each vertex costs $O(d)$ including the residual norm. The stated memory keeps full K and V for the dense fallback. Bit widths can grow with the stream. The operation count does not bound bit complexity.

Under the sufficient family on the examples sheet, $e^t$ lies between $1/2$ and 2. Its mean is between 1 and $5/4$ and its standard deviation is at most $3/4$. Hence $H_1\le A_n/8$. The centered error allowance is bounded by $A_n/256$, the covariance contribution by $3A_n/128$, and the slope charge by $A_n/64$. Since $D_-\ge A_n-2E_D$, the fast gate passes with margin at least $3A_n/256$ before dividing by $D_-$. These assumptions are required at every prefix for this deterministic guarantee.

For the general two-stage model, with constant B, G and d and a dense scan on each failure, the expectation at length n is proportional to $1+np_n$. This yields bounded expected per-query work exactly when $p_n=O(1/n)$. A mean over many lengths is a different quantity. No independence of successive queries is assumed. A lower covariance radius can improve coverage but the synthetic counts do not imply a decay law for real inputs. A whole model also has costs outside this single-head calculation.
