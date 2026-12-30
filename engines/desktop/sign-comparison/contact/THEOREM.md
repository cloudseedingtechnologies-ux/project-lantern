# A sign rule for exponential polynomials with high contact

**Analytic proof draft, 28 December 2026.** All variables below are real. This note explains a limitation of the synthetic challenge and gives a way to design controls of the opposite sign. It has had internal mathematical review. It has no external review, mechanized proof or priority claim. The numerical study stands independently.

## What the statement says

Let $n\ge2$ be even, $h\ge1$ integral, $L=h(n+1)$. Define
\[
 F(t)=\sum_{j=0}^n p_j(t)e^{jt},\quad \deg p_j\le h,\qquad
 B(x)=\sum_{j=0}^n b_j x^j,\quad b_j=p_j(0).
\]
Write $r$ for the order of vanishing of $F$ at zero. Require $B\ne0$ and $B(1)=0$.

| Hypotheses | Conclusion |
|---|---|
| $h$ odd, $B(-x)\ge0$ for every $x>0$, $r\ge L+1$ | $r=L+1$ and $F(t)<0$ for every real $t\ne0$ |
| $h$ even, $B(x)\ge0$ for every $x>0$, $r\ge L+2$ | $r=L+2$ and $F(t)>0$ for every real $t\ne0$ |

In the even case the contact requirement can be relaxed to $r\ge L+1$ if $B(x)=x^n B(1/x)$. At $t=0$ the function vanishes. A change of sign in every coefficient reverses the appropriate conclusion. Nothing here forces arbitrary attention margins to lie in one of these classes.

For the supplied $n=12$ generators, the first row applies to all eight $h=3$ shapes with order 40, the second to all six $h=4$ shapes with order 54. The actual attention margin has the **opposite** sign after the physical construction. See `README.md` and `shapes.json` for a shorter independent check of those 14 special cases using only integer recurrences. The argument below covers all polynomials under the displayed hypotheses, even without the alternating or symmetric coefficients found in the examples.

## 1. Remove the polynomial parts of the coefficients

Let $D=d/dt$, $W(u)=\prod_{j=0}^n(u-j)^h$ and $G(t)=F(t)/t$ with the removable value at zero. The parts $(p_j(t)-b_j)e^{jt}/t$ are annihilated by $W(D)$. Since $B(1)=0$, the remaining function is $\sum_j b_j(e^{jt}-1)/t$. Therefore
\[
 H(t)=W(D)G(t)=\sum_{j=0}^n b_j\int_0^j W(u)e^{tu}\,du .
\]
The operator is monic of degree $L$. All derivatives of $G$ up to order $L-1$ vanish at zero under either contact hypothesis. Inverting a factor $D-j$ with zero initial value integrates its right side against $e^{j(t-s)}$ from 0 to $t$. This preserves strict sign for positive $t$ and reverses it for negative $t$. Every intermediate initial value needed in the $L$ inversions is zero.

## 2. A common positive integral for the unit intervals

For $u=k+s$, $k=0,\ldots,n-1$ and $0<s<1$, put $w(v)=(1+v)^{-n-2}$ and
\[
 I_k(s)=\int_0^\infty v^{k+s} w(v)\,dv,\qquad
 c(s)=\frac{\prod_{j=0}^n |s-j|}{I_0(s)}.
\]
Integration by parts gives $I_{k+1}/I_k=(k+s+1)/(n-k-s)$ wherever the next moment is used. The product of distances at $k+s$ has the same ratio. Hence
\[
 W(k+s)=(-1)^{kh} c(s)^h I_k(s)^h.
\]
Here even $n$ fixes the sign. Use $h$ independent integration variables, $V=\prod_{i=1}^h v_i$ and
\[
 d\mu=c(s)^h\,ds\prod_{i=1}^h v_i^s(1+v_i)^{-n-2}\,dv_i.
\]
The interval sum is finite. Every required moment through order $n-1$ is finite. The geometric identity $\sum_j b_j\sum_{k<j}y^k=B(y)/(y-1)$ gives
\[
 H(t)=\int e^{ts}\frac{B((-1)^h e^t V)}{(-1)^h e^t V-1}\,d\mu.
\]
Use the polynomial quotient at 1. These integrals are a proof device. No numerical integration enters the checker.

## 3. Odd h

The quotient is $-B(-e^t V)/(1+e^t V)$. It is nonpositive and strictly negative on an open set of positive measure since $B$ is nonzero. Thus $H(t)<0$ for every real $t$. The $L$ inversions, with $L$ odd, and the extra factor $t$ give $F(t)<0$ for $t\ne0$. Also $F^{(L+1)}(0)=(L+1)H(0)<0$. This proves the exact order.

## 4. Even h

Set $Q(x)=B(x)/(x-1)$ and change variables to $z=t+\sum_i\log v_i$. With $c_0(x)=(2\cosh(x/2))^{-n-2}$, let $C$ be the convolution of $h$ copies of $c_0$. Then
\[
 e^{-nt/2}H(t)=\int_{\mathbb R} f(z) C(z-t)\,dz,\qquad
 f(z)=Q(e^z)\int_0^1 c(s)^h e^{(s-n/2)z}\,ds .
\]
The sign of $f(z)$ is the sign of $z$ away from finitely many roots. The function $c$ is bounded on $(0,1)$ by its defining ratio. The quotient polynomial has degree at most $n-1$, so $|f(z)|\le K e^{n|z|/2}$ for a finite constant $K$. The density $c_0$ has a finite absolute exponential moment at $n/2$, and $|c_0'|\le(n+2)c_0/2$. Convolution preserves both properties, justifying the integrals and differentiation around zero.

**Shape of the kernel.** $C$ is positive, even and strictly log-concave. To see the last property directly, translations of $c_0$ have strictly positive ordered two-by-two determinants because $(\log c_0)''<0$. For increasing row and column arguments, the determinant of the convolution kernel equals the integral over $u<v$ of the product of the two corresponding ordered determinants with intermediate arguments $u,v$. Expanding the two products and exchanging the variables proves the identity. Thus the strict determinant property passes to $C$. Equivalently $C(z-t)/C(z)$ increases strictly with $z$ when $t>0$ and decreases strictly when $t<0$. The same property implies strict midpoint log-concavity and hence strict log-concavity by continuity. In particular $C'(z)<0$ for $z>0$.

The extra contact condition gives $H(0)=0$. Subtract $(C(-t)/C(0))\int f(z)C(z)\,dz=0$ from the transformed integral. The difference in parentheses in
\[
 \int f(z)C(z)\left(\frac{C(z-t)}{C(z)}-\frac{C(-t)}{C(0)}\right)\,dz
\]
has the sign of $tz$ off zero. Therefore $H(t)$ has the sign of $t$. Also $H'(0)=-\int f(z)C'(z)\,dz>0$. Since $L$ is even, inversion and multiplication by $t$ give $F(t)>0$ for all $t\ne0$ and $F^{(L+2)}(0)=(L+2)H'(0)>0$.

**Shortcut for reciprocal B.** Substitution $v\mapsto 1/v$ yields $I_0(1-s)=I_{n-1}(s)$. Reflection of the distance product at $n/2$ then gives $c(1-s)=c(s)$. Reciprocity gives $Q(e^{-z})=-e^{(1-n)z}Q(e^z)$, so $f$ is odd. This supplies $H(0)=0$ from symmetry. The transformed integral on the positive half-line reduces to $\int_0^\infty f(z)[C(z-t)-C(z+t)]\,dz$. In this reciprocal case strict decrease on the positive axis suffices. It also follows elementarily by convolving even decreasing functions and differentiating one factor.

## 5. Limits and a consequence for stress testing

The sign result survives fixed nonnegative mixtures within a row when at least one weight is positive and the nonzero condition persists. It also applies **pointwise** if a generator chooses a different such mixture for each request and then evaluates at its tick. No uniform derivative conclusion is asserted for the composite function of a changing mixture. A change in the target, stored rows, origin or sign convention still requires recomputing the exact polynomial identity.

In particular the positive edge grid, built from order-40 shapes with a negative physical multiplier, cannot generate failures of the chosen vector merely by exploring more ticks. Order-54 shapes with the same negative multiplier supply the opposite sign. For a strict negative margin, the nearest-word argument is still needed before excluding every possible BF16 vector. A zero residual or a missing identity requires a separate check. The result describes two families of constructed data. It does not count the prevalence of cancellation or settle general fixed-memory inference.
