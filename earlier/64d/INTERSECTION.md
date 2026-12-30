# One center, two valid enclosures

This optional extension combines a Euclidean error cap with coordinate caps about **the same center**. Frozen Cobalt V71 uses the ball candidate $(1-t^2)M$ for nonzero progressive error when Box-01 is enabled. This section assumes that all errors, including errors in the hot rows and weights, have already been bounded. The V71 progressive residual alone need not do that. The following example is synthetic.

## Decision in linear time

Suppose $y=c+e$ with $e$ in
$$
K=\{e: |e_i|\le r_i,\ \|e\|_2\le R\},\qquad r_i,R\ge0.
$$
Cap $R$ by $\|r\|_2$. For $0\le t<1$ put $d=1-t^2$, $a=t^2c$ and $b_i=\operatorname{clip}(a_i,-r_i,r_i)$. **A common real return exists if and only if**
$$
S=d(R^2-t^2\|c\|^2)-\|a-b\|^2\le0.
$$
If so, $z=c-b$ works. This is a fixed-tolerance decision. The sign test is exact for the intersection. Rejection of an outer enclosure does not imply rejection of the actual attainable set.

**Proof.** For any $z=c-k$ the squared violation is
$$
\|z-y\|^2-t^2\|y\|^2=\|k\|^2-t^2\|c\|^2+2(k-a)\cdot e+d\|e\|^2.
$$
When $k=b$, maximizing the linear term over the box gives $(b-a)\cdot(-b)$ before the factor of two, since $b$ is the box projection of $a$. Bounding the final term by $dR^2$ yields $S$.

For necessity, assume $S>0$. Then $R>t\|c\|\ge\|b\|$. Choose magnitudes $s_i$ with $|b_i|\le s_i\le r_i$ and $\|s\|=R$ by continuity. Choose random signs of $e_i=\pm s_i$ independently to give mean $-b_i$, using zero for a zero magnitude. All samples belong to $K$ and have norm $R$. The expected violation for $z=c-b$ is $S$. At any alternative $z'$ it is $S+\|z'-z\|^2$, since $z$ equals the mean of $y$. Thus every proposed return fails somewhere. This is an adversarial mixture for the proof, not a distributional assumption.

**Sharper value.** If $p$ is the Euclidean projection of $a$ onto $K$, the same upper bound and mixture argument with $p$ replacing $b$ gives the exact minimum worst squared violation $d(R^2-t^2\|c\|^2)-\|a-p\|^2$ at $c-p$, even when the faster sign test has slack. Here the linear maximum is at $-p$ by the projection inequality and symmetry, and $\|p\|\le R$ always. Neither formula divides by a possibly zero output.

## Exact check after rounding

Given any actual output $z$, set $k=c-z$, $u=k-a$. The maximum violation equals
$$
\|k\|^2-t^2\|c\|^2+dR^2+2h_K(u),
\qquad h_K(u)=\max_{e\in K}u\cdot e .
$$
One linear maximizer can attain norm $R$. Align signs and assign magnitudes $\min(r_i,\alpha |u_i|)$ to reach that norm. If all nonzero coefficients saturate first, fill the remainder in zero-coefficient coordinates. Optimality follows by maximizing $u\cdot e-\|e\|^2/(2\alpha)$ over the box when $\alpha>0$ is finite. The zero-radius and fully saturated cases follow directly.

Sort nonzero coefficients by $r_i/|u_i|$ and saturate the smallest thresholds until the remaining unconstrained proportional allocation fits. For saturated indices $J$ the support is
$$
\sum_{i\in J}r_i|u_i|+\sqrt{(R^2-\sum_{i\in J}r_i^2)\sum_{i\notin J}u_i^2}.
$$
This costs $O(n\log n)$ after the $O(n)$ quick test replacing $h_K$ with $\sum r_i|u_i|$. For rational inputs the exact score has form $A+2\sqrt B$. Accept precisely for $A\le0$ and $A^2\ge4B$. Rejecting a rounded candidate does not exclude another representable output.

## A strict 64-dimensional separation

Use $t=1/10$, all $c_i=1$, $r_{1:62}=1/4096$, $r_{63:64}=3/4$, $R=801/1000$.

- The box alone fails the sign test with $R=\|r\|$. The ball alone fails because $R>t\|c\|=0.8$.
- Even on the intersection no scalar multiple of $c$ works. For $k=\beta c$, test errors $e$ with the final two coordinates both $\pm R/\sqrt 2$ and all others zero. The worse violation is $64\beta^2-0.64+dR^2+2\sqrt 2 R|\beta-0.01|$. Its minimum occurs at $\beta=0.01$ since $2\sqrt 2 R>128(0.01)$. The minimum is positive, $0.00158499$.
- The BF16 vector consisting of 62 ones followed by two copies of $253/256$ works. Its quick upper bound is $+0.000918632578125$, inconclusive. Its exact maximum violation is about $-0.00034368$. At $R=3201/4000$ even the quick bound certifies this vector.

Run `python3 -IBS intersection.py` for both 64-D cases, 2,187 direct box-corner comparisons, 576 scalar interval checks and sign/boundary controls. This tests an output decision and assumes the enclosures are supplied. For different original centers, translate each cap conservatively before use or keep distinct bounds. Charge the cost of obtaining the extra metadata in any I/O comparison.
