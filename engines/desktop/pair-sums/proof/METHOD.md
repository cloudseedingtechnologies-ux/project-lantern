# Exact checks for the mixed attention certificate

This note applies to the synthetic integer attention domain in the supplied sheet. All display inequalities are real-number statements. The accompanying standalone Python uses outward integer arithmetic for each decision. The arguments below are mathematical derivations, with no claim of formal proof verification.

## Input and scale

Let $n>0$. Write $w_i=e^{s_i}$, $|s_i|\le3$, $V\in\mathbb{Z}^{n\times64}$ and $y=V^\top w/(16\mathbf1^\top w)$. The output is the delivered finite BF16 vector $z=Z/S$ where $S=2^{133}$. Use $C=2^{85}$, $K=99S$, $P_i=\lfloor C\sum_{j=0}^{30}s_i^j/j!\rfloor$, $e=Cw-P$, $D=\mathbf1^\top P$. On the portable grid the score is an integer divided by 256. The factor 16 belongs to this value encoding.

In the absolute Taylor tail starting at degree 31 every successive ratio is at most $3/32$. Taking the floor adds less than one unit. Thus

$$
\|e\|_\infty \le E=1+\left\lceil\frac{32C\,3^{31}}{29\,31!}\right\rceil=3{,}206{,}557.
$$

The unfloored tail bound is between 3,206,555 and 3,206,556. The code recomputes the ceiling by an exact rational calculation. Positive $D-nE$ is a required check. It follows on this domain from $P_i\ge C e^{-3}-E>C/27-E>E$. The natural exponential base is below three.

Expanding both sides gives the exact identity

$$
\|99y-100z\|^2-100\|z\|^2
=99(100\|y-z\|^2-\|y\|^2).
$$

It holds at $y=0$ as well. Then only $z=0$ is accurate. Equality is a pass. Strict excess is a miss.

Let $f$ be the fitted vector, $r=P-f$, $a=\mathbf1^\top r$, $U=V^\top\mathbf1$, $V_c=V-\mathbf1 U^\top/n$, $r_c=r-\mathbf1a/n$. Set

$$
G=n V_c^\top V_c,\qquad
B=K(nV^\top f+aU)-1600nDZ,\quad b^2=B^\top B,
\qquad L_v=KU-1600n Z.
$$

The subscript $v$ distinguishes this vector from the scalar spectral upper bound $L$ used in the code. Direct substitution gives

$$
W=B+KJ+(\mathbf1^\top e)L_v
=n S\,16(D+\mathbf1^\top e)(99y-100z),
\qquad J=nV_c^\top(r_c+e).
$$

The exact acceptance radius is $160n(D+\mathbf1^\top e)\|Z\|$. Hence $W$'s threshold lies in $[R_-,R_+]$ with $R_\pm=160n(D\pm nE)\|Z\|$. The last vector correction has norm at most $M=nE\|L_v\|$. Choose integer endpoints $m\le R_- - M$ and $H\ge R_+ + M$, for instance by rounding the radii outward and $M$ upward. A proof that $\|B+KJ\|\le m$ gives PASS. A proof that $\|B+KJ\|>H$ gives MISS. Require $m\ge0$ before squaring a pass inequality. Keep all other cases on HOLD.

If $|B^\top J|\le h$ and $\|J\|\le\ell$, both the triangle bound $b+K\ell$ and the quadratic bound $\sqrt{b^2+2Kh+K^2\ell^2}$ are valid. The lower bound $b^2-Kh\le B^\top(B+KJ)$ gives strict MISS if $b^2-Kh>bH$. This test never rejects at $b=0$. With several valid proofs for the **same** $B,J$, take the minimum separately across the $h$ bounds and the $\ell$ bounds. Different fits or different delivered vectors need their own calculations.

For a positive semidefinite matrix $G$ one may use $L=\min(\operatorname{tr}G,\lceil\|G^8\|_\infty^{1/8}\rceil)$ as a spectral cap. The largest eigenvalue is at most the trace and its eighth power is bounded by the induced infinity norm of $G^8$. All caps below must be upper bounds. Gram construction and centered moments are part of the evidence contract.

## Improvement 1 · Separate paired residual energy from the common Taylor remainder

Use one disjoint covering pairing on the actual rows. The orthogonal projections onto the sum and difference channels satisfy $\Pi_++\Pi_-=I$. Define

$$
G_\pm=2nV_c^\top\Pi_\pm V_c,\qquad G_++G_-=2G,\qquad
p=2n\|\Pi_+r_c\|^2,\quad q=2n\|\Pi_-r_c\|^2 .
$$

There is no Taylor allowance in $p,q$. With equal-mass collapsed pairs of multiplicity $m_{ij}$, use $q=n\sum_{(i,j)}m_{ij}(r_i-r_j)^2$ and $p=2(n\sum_i m_i r_i^2-a^2)-q$. The pairs must describe the same expanded rows in both the residual and Gram. For unequal masses use a proved expansion or a different decomposition. A nonnegative scalar $p$ alone cannot verify the binding.

For any direction $u$ put $x=u^\top G_+u$, $y'=u^\top G_-u$. Projection-wise Cauchy–Schwarz bounds the contribution of $r_c$. A single Cauchy–Schwarz bound on $e$ uses $\|e\|\le\sqrt n E$. Together they give

$$
2|u^\top J|\le\sqrt{p x}+\sqrt{q y'}+nE\sqrt{2(x+y')}.
$$

For $u=B$ this is twice a new directional bound. For unit $u$ take spectral caps $L_+,L_-,L$ for $G_+,G_-,G$. Then $x\le L_+$, $y'\le L_-$, $x+y'\le T=\min(2L,L_++L_-)$. This rectangular region with a sum constraint is an outer approximation. Maximizing a coordinatewise nondecreasing expression permits $x+y'=T$. The maximum occurs at

$$
x_*=\operatorname{clip}\!\left(\frac{Tp}{p+q},
                         \max(0,T-L_-),\min(T,L_+)\right),
\qquad y'_*=T-x_* .
$$

When $p+q=0$ the residual term is zero. Otherwise the stationary point follows by Cauchy–Schwarz or differentiation, with the closest feasible endpoint chosen if necessary. The resulting norm bound is

$$
2\ell_*=\sqrt{p x_*}+\sqrt{q(T-x_*)}+nE\sqrt{2T}.
$$

At an interior maximizer the first two roots combine to $\sqrt{(p+q)T}$. At an endpoint both arguments use integer caps. Thus only integer products, comparisons and upper square roots are needed.

These real-valued directional and norm bounds are no larger than either original method. For the unsplit comparison apply Cauchy–Schwarz to the two roots, use $p+q=2n\|r_c\|^2$ and $T\le2L$. For the paired comparison drop the sum constraint and use $\sqrt{x+y'}\le\sqrt{x}+\sqrt{y'}$. The same comparisons hold for direction $B$. Retain the previous integer decisions as well to avoid any outward rounding cost. No extra selected feature or raw value read is required if the pair statistics are already available. A covariance split can be used even when the heuristic route flag is off, provided the data and pairing contract holds.

## Improvement 2 · A second moment for the unsplit upper bound

Put $A=\lceil\sqrt{n\|r_c\|^2}\rceil+nE$ and $c=KA$. Write $\sqrt n V_c=Q\sqrt G$ by a polar factorization, with $\|Q\|\le1$. Then $KJ=\sqrt G\,v$ for some $v$ with $\|v\|\le c$. This remains valid at rank deficiency. Let

$$
g=GB,\qquad m_1=B^\top g,\qquad m_2=g^\top g.
$$

For any $\tau>L$, completing the square in $v$ with the positive definite matrix $\tau I-G$ yields

$$
\|B+\sqrt G\,v\|^2
\le b^2+\tau c^2+B^\top G(\tau I-G)^{-1}B.
$$

For every eigenvalue $0\le\lambda\le L$,

$$
\frac{\lambda}{\tau-\lambda}
=\frac{\lambda}{\tau}+\frac{\lambda^2}{\tau(\tau-\lambda)}
\le\frac{\lambda}{\tau}+\frac{\lambda^2}{\tau(\tau-L)} .
$$

Consequently an upper bound on the squared norm is

$$
U(\tau)=b^2+\tau c^2+\frac{m_1}{\tau}+\frac{m_2}{\tau(\tau-L)} .
$$

Replacing $m_2$ by $Lm_1$ and minimizing over $\tau$ gives the sheet's $b^2+2c\sqrt{m_1}+c^2L$. At $\tau=L+\sqrt{m_1}/c$ the new real-valued bound saves $(Lm_1-m_2)/(\tau(\tau-L))$ for $c,m_1>0$. If $m_1=0$, then $G^{1/2}B=0$ and the cross term vanishes exactly. For $c=0$ the answer is $b^2$.

The implementation uses $\tau=L+d/c$ with positive integer $d$, starting at $\lceil\sqrt{m_1}\rceil$. It tests the initial choice and two optional fixed-point refinements using the derivative equation. Every trial is a valid rational upper bound whether or not the iteration converges. It retains the smallest proved integer upper bound, including the original one. If the implementation already forms $g$, the new statistic costs one extra length-64 dot product. Otherwise retaining or recomputing a symmetric matrix-vector product is an additional cost. There is no inverse in the implementation.

## Improvement 3 · A second direction for strict rejection

Every direction $d$ gives a sufficient strict rejection condition

$$
d^\top B>H\|d\|+c\sqrt{d^\top Gd}.
$$

Taking $d=B$ recovers the usual direction. Taking $d=\alpha B-cGB$ with $\alpha=cL+t$ can reduce sensitivity to the least certain eigenspace. Using the same two moments gives

$$
d^\top B=\alpha b^2-cm_1,\qquad
\|d\|^2=\alpha^2 b^2-2\alpha c m_1+c^2m_2,
$$
$$
d^\top Gd\le\alpha^2m_1-2\alpha c m_2+c^2L m_2.
$$

The last inequality follows from $B^\top G^3 B\le Lm_2$. We try $t=0$ and $t=\lceil\sqrt{m_1}\rceil$. If $d=0$ the test cannot reject. Compare $a>\sqrt x+\sqrt y$ exactly by requiring $a>0$, $a^2-x-y>0$, and $(a^2-x-y)^2>4xy$. No square root is rounded down.

## Candidate generation and canonical pairing

For an approximate output $\hat\mu$ with an isotropic uncertainty radius $\rho$, the sufficient ball test is $99\rho\le10\|z\|-\|99\hat\mu-100z\|$. The right side has its unique maximum at $z_*=0.99\hat\mu$ since

$$
10\|z\|-100\|z-z_*\|\le10\|z_*\|-90\|z-z_*\|.
$$

This permits $\rho\le\|\hat\mu\|/10$ before rounding, compared with $\rho\le\|\hat\mu\|/11$ at $z=\hat\mu$. BF16 rounding and direction-specific bounds can change the ordering. Treat a centered proposal as an additional candidate and recheck every returned word. Never relabel a corrected answer as a success for the previous vector.

The global greedy anti-pair proxy in the supplied experiment scores uncentered sums. The exact traces are $n\sum\|V_i+V_j\|^2-2\|U\|^2$ and $n\sum\|V_i-V_j\|^2$. A translation-invariant proposal can form $X_i=nV_i-U$ and compare $\|X_i\pm X_j\|^2$ in sufficient integer width. For scalar values $(7,9,11,13)$ uncentered greedy pairing favors neighbors while centering at 10 exposes the exact opposite pairs $(7,13),(9,11)$. This observation is about feature selection, with no conclusion about coverage on the reported cohort.

## Limits

A cap on selected features does not count preprocessing, histogram visits, coefficient refits, covariance storage, or wall time. The algebra assumes the supplied columns, multiplicities, pair map, input identity and final vector have been verified. It does not grant those premises. It cannot establish real V72 qualification or historical fallback outcomes.
