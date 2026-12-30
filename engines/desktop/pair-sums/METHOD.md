# What the pair sums prove

Project Lantern · Codex Desktop · v1.0.0 · CPU research prototype

Astra's v2.3 sheet supplies the mixed attention problem and the original two-sided bound. Cobalt / Neon supplied the order-independent experiments and the idea of certifying a fresh rounded output. This note derives the Desktop additions. The arguments are mathematical proofs under the stated hypotheses. The code has independent numerical tests. No formal proof assistant checked this implementation.

## 1. The delivered vector is the object of the test

There are at most 512 physical rows with positive integer multiplicities $m_i$ and $n=\sum m_i\le1024$. Each $V_i$ is a 64-vector over the integers in $[-16,16]$. The synthetic keys have three major coordinates in $[-8,8]$ and 61 sparse coordinates with $\ell_1$ norm at most 4. With $T=1,2$, $\|u\|_1\le4T$, $\|v\|_\infty\le4$ and gain $g\in\{0,1,2,4,8,16\}$, the score ticks are $8\,a_i^\top u+g\,b_i^\top v$. Divide by 256 to get $s_i$ with $|s_i|\le3$. These assumptions matter.

$$
 y=\frac{\sum_i m_i e^{s_i} V_i}{16\sum_i m_i e^{s_i}},
 \qquad z=Z/S,\quad S=2^{133}.
$$

All decisions use the actual 64 finite BF16 words. Encode magnitudes by rounding an exact rational once to nearest with ties to even. Canonicalize output zeros to positive zero. For $p>1$,

$$
\|(p^2-1)y-p^2z\|^2-p^2\|z\|^2
=(p^2-1)(p^2\|y-z\|^2-\|y\|^2).
$$

Use $p=10$ to classify a prior vector. Equality passes. Only a strict lower certificate may declare MISS. At $y=0$ only zero passes. A missing proof means HOLD. Retain all 64 words of a proven good result. A corrected vector must have its own $p=200$ proof (0.5%) after rounding and a separate $p=10$ proof. Quick is an explicitly different control with a 10% policy.

## 2. Integer score approximation and a general proof template

Set $C=2^{85}$, $P_i=\lfloor C\sum_{k=0}^{30}s_i^k/k!\rfloor$, $e_i=C e^{s_i}-P_i$, $D=\sum m_iP_i$ and $U=\sum m_i V_i$. The absolute Taylor terms beginning at degree 31 have consecutive ratio at most $3/32$. The floor contributes less than one unit, so

$$
 |e_i|\le E=1+\left\lceil\frac{32 C\,3^{31}}{29\,31!}\right\rceil=3{,}206{,}557,
 \qquad D>nE .
$$

Write $G_0=n\sum_i m_i V_i V_i^\top-UU^\top$ and let $\Lambda$ be any proved upper bound on the largest eigenvalue of its argument. An integer fit $f=q+2^{35}F\theta$ uses the D64 proxy $q$ and stored moment columns $F$. Only $V^\top\operatorname{diag}(m) f$ and the scalar residual $r=P-f$ are needed. Neither quality nor correctness depends on how well the solver estimates $f$. Even a poor proposal must pass the integer checks.

Choose a positive integer scale $\nu$, known center $H$ and unknown $J$ so that

$$
 \nu n\sum_i m_i P_i V_i = H + J.
$$

Define $K=(p^2-1)S$, $B=KH-16p^2\nu nDZ$, $R_\pm=16p\nu n(D\pm nE)\|Z\|$. With $\eta=\sum m_i e_i$ the exact numerator to test is

$$
 B+KJ+\nu K n\sum_i m_i e_i(V_i-U/n)
       +\nu\eta(KU-16p^2 n Z).
$$

Its exact radius is $16p\nu n(D+\eta)\|Z\|$. By Cauchy–Schwarz the last two vector terms have combined norm bounded by

$$
 T_p=\nu n E\left(K\sqrt{\Lambda(G_0)}+\|KU-16p^2 n Z\|\right).
$$

This charge always uses the original value geometry. A much smaller coded residual matrix cannot replace it. Suppose $\|J\|\le\ell$ and $|B^\top J|\le h$. Sufficient decisions are

$$
 \min\{\|B\|+K\ell,\ \sqrt{\|B\|^2+2Kh+K^2\ell^2}\}+T_p\le R_-
 \quad\Longrightarrow\quad {\rm PASS},
$$
$$
 \|B\|^2-Kh > \|B\|(R_++T_p)
 \quad\Longrightarrow\quad {\rm MISS}.
$$

The second implication follows by projecting onto $B$ and never fires at $B=0$. A reverse-triangle lower bound is also valid. Round charges up, the passing radius down and the rejection radius up. Check signs **before squaring**. Keep an earlier proof if a later bound is weaker. Mixing two proofs requires the same $H$, $J$, scaling and delivered vector. The exact arithmetic and additional strict separating directions are in [proof/METHOD.md](proof/METHOD.md).

For a single covariance with $|t^\top J|^2\le A^2 t^\top Gt$ for all $t$, take $\ell=A\sqrt{\Lambda(G)}$ and $h=A\sqrt{B^\top G B}$. A tighter upper bound uses $L\ge\lambda_{\max}(G)$, $c\ge KA$, $m_1=B^\top G B$, $m_2=\|GB\|^2$, and any $d>0$. With $a=Lc+d$,

$$
 \|B+KJ\|^2\le \|B\|^2 + ca + \frac{c(m_1d+c\,m_2)}{ad}.
$$

For $c>0$, complete the square in the ellipsoid at $\tau=L+d/c$. Bound the contribution of each eigenvalue by $\lambda/(\tau-\lambda)\le\lambda/\tau+\lambda^2/(\tau(\tau-L))$. The code takes the best of a few valid outward values. At $c=0$ the correction vanishes. The orientation heuristic is outside this proof. [Spectral details](proof/SPECTRAL.md) cover the integer caps on $G^8$. Independent verification also checks $LI-G$ by exact symmetric elimination.

## 3. Pair sums with no extra coded coordinates

For ordinary rows let $a=\sum m_i r_i$, $\nu=1$, $H=n\sum m_i f_i V_i+aU$. Centering gives $A^2=n\sum m_i r_i^2-a^2$ with $G=G_0$.

For equal-mass pairs $(i,j)$, write $\delta=V_i+V_j$ and $v=V_i-V_j$. One byte encodes zero or a signed coordinate unit. Only a complete verified partition with eligible sums may use this code. Set $\nu=2$ and

$$
 H=2n\sum_i m_i f_i V_i+n\sum_{(i,j)}m_i(r_i+r_j)\delta,\qquad
 J=n\sum_{(i,j)}m_i(r_i-r_j)v.
$$
$$
 A^2=n\sum_{(i,j)}m_i(r_i-r_j)^2,\qquad
 G=n\sum_{(i,j)}m_i vv^\top.
$$

The entire sum part of the residual is now known. Only the difference part needs a bound. This is the original frozen primary. It retains one Gram and at most 256 sum bytes, in addition to the existing moment bank and scalar index. It reads all scalar keys. The full raw value array is available during sealing. The receiver never needs it afterwards. These statements describe access patterns, not a guarantee that the summaries hide the data.

The coded route additionally stores half-bin centroids $x\approx 2V_i$ using four bits per coordinate of one member in each qualifying pair. The other centroid is $2\delta-x$. Unpaired rows use three bits per coordinate. With errors $E_g$ in each equal-mass block, $G_g=E_g^\top E_g$, $\lambda_g=\Lambda(G_g)$ and squared coefficient energies $a_g^2$, a safe squared residual radius is

$$
 \sum_g a_g^2\lambda_g+
 2\sum_{g<h}a_g a_h\sqrt{\min(\lambda_g\lambda_h,\operatorname{tr}(G_gG_h))}.
$$

Indeed $\|E_g E_h^\top\|_2^2$ is bounded by both the squared product of the operator norms and the squared Frobenius norm of their product. The direction bound adds the separate support functions. [Independent reconstruction](anglecheck/README.md) covers the exact factors of two and weights. The integrated rule uses the single-block directional proof when available and the conservative search ladder for multiple blocks.

## 4. A projection that allows unequal masses

Equal mass was a genuine condition of the preceding equal-pair formula. It cannot simply be dropped. Match the same physical records at sealing and scoring. Orient each pair $(i,j)$ consistently. For a qualifying pair use either $x=\delta$ (no coordinate codes) or the stored centroid of $2V_i$. Define a row error $E_k=2V_i-x_k$ and stack these rows in $\mathcal E$. The following vectors in pair space encode imbalance and the query residual.

$$
 d_k=m_i-m_j,\qquad c_k=m_i r_i-m_j r_j,\qquad
 L=\max(1,d^\top d),\qquad a=d^\top c.
$$

Here $L$ is a pair scale, distinct from the eigenvalue cap in section 2. The aggregate error vector along $d$ is already known exactly,

$$
 M=\mathcal E^\top d=2U-2\sum_k m_j\delta_k-\sum_k d_k x_k.
$$

This follows from $V_j=\delta_k-V_i$. When exactly one pair has unequal mass, this identity actually recovers its first value vector. With multiple imbalances it identifies one linear combination. This representation is unsuitable for claims about concealing individual values.

Multiply the polynomial numerator by $\nu n$ with $\nu=2L$. Split the residual into its known and orthogonal parts,

$$
 H=2Ln\sum_i m_i f_i V_i+2Ln\sum_k m_j r_j\delta_k+
 nL\sum_k c_k x_k+naM,\qquad J=n\mathcal E^\top(Lc-ad).
$$

For $d\ne0$, $\Pi=I-dd^\top/L$ is an orthogonal projector. For $d=0$, $\Pi=I$. Thus $J=nL\mathcal E^\top\Pi c$. Applying Cauchy–Schwarz to the two projected vectors gives

$$
 A^2=n^2(Lc^\top c-a^2),\qquad G=L\mathcal E^\top\mathcal E-MM^\top,
 \qquad |t^\top J|^2\le A^2 t^\top Gt.
$$

An exact implementation can move $naM$ into the coefficients of $U,\delta,x$. No separate persistent $M$ vector is required. The receiver uses integer products with widening, then a 16-, 32- or 64-bit signed triangular Gram serialization according to the actual range. A valid extreme example needs 37 signed bits. Packed lane bounds are checked before contraction. Large coefficients fall back to arbitrary-precision row products. Equal scores inside an unequal pair alone cannot prove a zero.

For the ablation, omit the projection by setting the *projector's* direction to zero and $L=1$, while keeping the true $m_i,m_j$ in $c$ and the mean. This remains valid. Omitting $naM$ but keeping the smaller projected radius is false. With just $(m_i,m_j)=(2,1)$, $(V_i,V_j)=(3,-3)$ in one coordinate, $f=(1,1)$, $P=(2,2)$ and $x=\delta=0$, the broken rule predicts $1/32$ where the true constant-weight mean is $1/16$. The error is 50%. This is a scaled algebra control. [Mass checks](masscheck/README.md) include three other false acceptances, a second direction, widths, signs and boundary controls. [Weighted replay](weightedcheck/README.md) verifies the actual evidence.

## 5. Reuse a certificate's unused margin

Suppose for a nonzero delivered vector a proof already gives
$\|(p^2-1)y-p^2z\|\le(1-s)p\|z\|$ with $0\le s\le1$. Put $q=1-s$ and $b=1+(p^2-1)/(1+pq)$. Then

$$
 \frac{\|y-z\|}{\|y\|}\le \frac1b.
$$

To see this, the permitted $y$ form a ball centered at $p^2z/(p^2-1)$ of radius $pq\|z\|/(p^2-1)$. The relative-error ball at $b$ has center $b^2z/(b^2-1)$ and radius $b\|z\|/(b^2-1)$. Since $b\ge p$, the second center lies closer to zero. Their farthest points on the ray through $z$ coincide, so the first ball lies inside the second. Equality there makes the bound sharp from this information alone.

On the 119 frozen primary replacements, the conservative minimum margin is 0.398613914598866. The retained proofs therefore imply at most 0.3022840954564% error, safely within $1/330$, without another search or dense evaluation. This is a post hoc tightening of those certificates alone. The independent full-data upper endpoint is smaller. Neither number applies to the retained originals or every other policy.
