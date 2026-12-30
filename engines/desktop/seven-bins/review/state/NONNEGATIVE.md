# Positive and nonnegative streams

This note checks `theory/SMALL.md`. These examples use equal logits, so the target is the componentwise mean. The horizon may be known. The lower bounds count all retained information, including a final output choice when counting width over layers.

## Original arguments

* For signed sums, the three suffix cases are legal. At the two opposite extremes the chosen coordinate has magnitudes $m$ and $m$. The triangle bound on the sum of target norms is sufficient for disjoint 10% balls. The feasible-only claim correctly restricts $n$ to $2^{130}$ because the smallest nonzero mean is then at least eight minimum units. The underflow counterexample at $n=2^{134}$ is valid.
* For the six nonnegative values in minimum units, the original contact discriminant is $1719-198^2Q$. The first-coordinate derivatives are $91$ and $-109$. The stated common residual bound is strictly less than $91\cdot3/8$. Distinguishing word choices does require a delivery obligation on both feasible inputs. A label-only machine need not separate them.
* For the positive normal alphabet, appending each of the two symbols provides both recurrences for $F_t$. Each strict jump or index zero can increase the potential by at most one. The number of such positions is bounded by the number of distinct maximal counts, hence by the layer width. At the terminal layer the active BF16 spacing is $1/256$ and the last active index has $k=230$. The first interval has normalized length $1/484$, the next 46 intervals length $5/484$. Their staircase integral is $26567/191664$. At $n=65536$ the exact potential lower bound $595369496$ exceeds the width-9820 upper bound and fits the width-9821 bound. Hence 9,821 is a necessary width, without any assertion that this width suffices.

## A tighter six-symbol construction

With $d\ge3$ and **the same alphabet** $\{0,1,2,3,4,5\}$ in minimum units, a deterministic sound reader required to deliver on all nonzero feasible targets needs at least
\[
 \left(1+\left\lfloor\frac{n}{14d}\right\rfloor\right)^d
\]
states. If $n$ is even and $d\ge34$, replace $14$ by $6$. At $n=65536$ and $d=64$, the latter gives $171^{64}$ states, or **475 bits**. The original construction remains useful for $d=2$. This result does not use cancellations. It does use very small BF16 inputs and exact threshold behavior.

Let $C=7$ generally, or $C=3$ in the even case, $m=\lfloor n/(2Cd)\rfloor$. If $m=0$ the claim is trivial. With $m$ prefix rows from $\{0,2\}^d$ each coordinate total lies independently in $\{0,2,\ldots,2m\}$. Given distinct totals $J,K$, exchange and permute axes so $\Delta=K_1-J_1=\max_i|K_i-J_i|\ge2$. Put $t=\Delta/n\le1/(Cd)$ and $b_i=(J_i+K_i)/(2n)$ for $i\ge4$. Then
\[
 Q=\sum_{i\ge4} b_i^2\le(d-3)/(C^2d^2)<119/198^2 .
\]
For $C=7$, $(d-3)/d^2$ peaks at $d=6$. For $C=3$ it decreases from $d=34$ onward.

Use $z_k=(k,2,1,0,\ldots,0)$ for $k=4,5$ and $F_k(y)=100\|y-z_k\|^2-\|y\|^2$. Both polynomials vanish at
\[
 c=\left(9/2,\frac{400+\sqrt{119-198^2Q}}{198},\frac{100}{99},b_4,\ldots,b_d\right).
\]
The third coordinate sets its derivative to zero and decreases the second-coordinate derivative magnitude below 11. For the first three suffix totals round $nc_i-(J_i+K_i)/2$ to nearest integers. Use zero elsewhere. These totals are in $[0,5(n-m)]$ since $m\le n/42$, $n\ge42$ and each $c_i$ on the first three axes lies in $[1,4.5]$. All such totals can be realized independently using the six symbols.

The actual two means are $c+e$ with different perturbations. In each of the first three coordinates $|e_i|\le3t/4$ by the half-integer rounding allowance and $\Delta\ge2$. The first offset has opposite signs, negative for $J$ and positive for $K$, with magnitude at least $t/4$. If $n$ is even the first rounding is exact and $|e_1|=t/2$. For $i\ge4$ we have $|e_i|\le t/2$ and $b_i+|e_i|\le1/(Cd)$. Consequently
\[
 \begin{aligned}
 F_4(c+e)&=91e_1+R,\qquad F_5(c+e)=-109e_1+R,\\
 R&=\sqrt{119-198^2Q}\,e_2+99\sum_{i=1}^3e_i^2
       +99\sum_{i\ge4}(2b_ie_i+e_i^2),\\
 |R|/t&\le 11\cdot3/4+\frac{99}{Cd}\left(27/16+d-3\right)
 < 11\cdot3/4+99/C .
 \end{aligned}
\]
The tail inequality uses $|2b_ie_i+e_i^2|\le 2|e_i|(b_i+|e_i|)$. For $C=7$ the bound is below $91/4$. For $C=3$ it is below $91/2$. Thus each target admits exactly one of these two proposed vectors. The first mean coordinate lies in $(4,5)$, with no other BF16 value between those integers. All remaining coordinates are nearest to $2,1,0,\ldots,0$ respectively. The least error among outputs with first value $\le4$ is attained by $z_4$, and among those with first value $\ge5$ by $z_5$. No BF16 output can serve both prefixes.
