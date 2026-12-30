# Streaming tensor moments for signed attention

This appendix gives a deterministic approximation theorem in exact real arithmetic and a separate certificate for a finite-precision implementation. It contains no timing or model measurements.

The unconditional guarantee controls **absolute error in every product direction**. For attention with signed values, a relative guarantee also needs control of cancellation, or a certificate that succeeds on the particular output. The tolerance throughout is exactly \(1/10\).

## 1. Stream, representation and guarantee

Fix an order \(q\ge 2\), mode dimensions \(d_1,\ldots,d_q\), and an integer rank cap \(r\ge1\). Write \(b=q-1\) and \(s=r+1\). At time \(t\) append the real rank-one tensor \(X_t=\bigotimes_{\ell=1}^q a_{t\ell}\). Define

\[
T_n=\sum_{t=1}^n X_t,\qquad
M_n=\sum_{t=1}^n\prod_{\ell=1}^q\|a_{t\ell}\|_2,\qquad
\|E\|_{\rm inj}=\sup_{\|u_\ell\|_2\le1}
\left|\left\langle E,\bigotimes_{\ell=1}^q u_\ell\right\rangle\right|.
\]

All factors may have arbitrary signs. The \(i\)-th cut unfolds a tensor into a matrix \(E_{[i]}\) with modes \(1,\ldots,i\) as rows and the remaining modes as columns. Write \(\|\cdot\|_*\), \(\|\cdot\|_{\rm op}\) and \(\|\cdot\|_F\) for matrix nuclear, spectral and Frobenius norms.

A tensor train (TT) represents each entry by a product of matrix slices \(G_1[k_1]\cdots G_q[k_q]\) with outer dimensions one. For a nonzero tensor the smallest possible internal dimension at each cut equals its unfolding rank. Indeed, the product representation bounds each cut rank by that dimension. Conversely, successively factoring the leftmost unfolding into a full-column-rank matrix and a remainder constructs the train. The full-rank left interface preserves the ranks of the remaining cuts. Exact QR with dependency removal suffices. A zero tensor can be stored with dimension one and a zero core.

**Theorem.** Starting from zero, the append-and-compress procedure below maintains a tensor \(\widehat T_n\) of TT ranks at most \(r\), with

\[
\boxed{\quad
\|T_n-\widehat T_n\|_{\rm inj}\le \frac{C b}{s}M_n
\quad\text{at every prefix } n .
\quad}
\]

- Exact singular value decomposition (SVD) of the small cut matrix gives \(C=1\).
- With only exact addition, subtraction, multiplication, division, square roots and comparisons, any fixed \(0<\eta\le1/4\) gives \(C=(1+\eta)/(1-2\eta)\). In particular \(\eta=1/5\) gives \(C=2\).

The theorem holds simultaneously in all product directions, so the query may depend on the stream. For order one the vector can be summed directly. No compression is needed.

## 2. Why compressing one cut respects the others

Adding a rank-one tensor by block addition raises every TT rank by at most one. Visit each cut once. Skip a cut whose actual rank is already at most \(r\). At a cut of rank \(s\), orthogonalize both train interfaces and write the unfolding as \(U A V^\top\), where \(U,V\) have orthonormal columns and \(A\) is an invertible \(s\times s\) matrix. The interfaces need never be materialized as tall matrices. Thin QR sweeps on the cores produce this form. Exact dependency checks allow a redundant bond to be reduced first.

For any replacement \(A'\), with \(M=U A V^\top\),

\[
U A' V^\top
=(U A'A^{-1}U^\top)M
=M(V A^{-1}A'V^\top).
\]

At a cut strictly to the left, the right-hand map acts only on the column indices of that unfolding, tensored with an identity. At a cut strictly to the right, use the left-hand map on its row indices. Thus **no other unfolding rank increases**. This applies also to a residual formed by replacing the core with a difference. If both displayed maps have spectral norm at most one, no other unfolding nuclear norm increases either, by the nuclear norm inequality for multiplication. A sweep therefore leaves all cuts at rank at most \(r\). Remove any redundant bond dimensions by exact QR before the next append.

Use the nonnegative potential

\[
\Psi(E)=\sum_{i=1}^{b}\|E_{[i]}\|_* .
\]

Each append raises it by at most \(b\prod_\ell\|a_{t\ell}\|_2\), since every unfolding of an incoming tensor has rank at most one. For any local residual \(R\), \(\|R\|_{\rm inj}\le\|R_{[i]}\|_{\rm op}\) at every cut, by grouping the query factors into two unit-bounded vectors.

## 3. Exact SVD rule and telescoping

At the selected full cut let \(A=P\operatorname{diag}(\sigma_i)Q^\top\), with \(\sigma_1\ge\cdots\ge\sigma_s>0\). Put \(\tau=\sigma_s\) and replace the core by

\[
A'=P\operatorname{diag}(\sigma_i-\tau)Q^\top .
\]

The new rank is at most \(s-1\). Both maps in Section 2 are contractions, since the multipliers in the singular bases are \(1-\tau/\sigma_i\in[0,1]\). The selected nuclear norm falls by \(s\tau\). The residual has spectral norm \(\tau\) at that cut.

Sum all compression events through prefix \(n\). The potential starts at zero and ends nonnegative, so \(s\sum \tau\le bM_n\). The true sum minus the stored sum is the sum of the removed tensors, because each update appends the same incoming tensor to both. The triangle inequality gives the theorem with \(C=1\). This version counts an exact small SVD as an additional primitive.

## 4. Elementary real-arithmetic variant

The following construction avoids an exact singular-vector primitive. Singular values appear in its proof. The computation uses the elementary operations listed in Section 1.

### A uniform approximation to the polar factor

At a full cut let \(B=A^\top A\), and let \(e_i\) be the elementary symmetric sums of its eigenvalues \(\lambda_i=\sigma_i^2\) in decreasing order, with \(e_0=1\). Compute them by Newton identities,

\[
i e_i=\sum_{k=1}^i(-1)^{k-1}e_{i-k}\operatorname{tr}(B^k).
\]

For \(1\le i\le s\) define \(y_i=\sqrt{e_i/e_{i-1}}\). Then

\[
\frac{\lambda_i}{i}\le y_i^2\le(s-i+1)\lambda_i .
\]

For the lower bound, each product of \(i-1\) distinct eigenvalues can be extended by at least one of the first \(i\) eigenvalues. The sum over all extensions counts each size-\(i\) product \(i\) times. For the upper bound, each size-\(i\) product contains an index at least \(i\). Summing extensions by those indices counts every product at least once and each extension factor is at most \(\lambda_i\).

Form

\[
C_0=\frac1s\sum_{k=1}^s y_k A(B+y_k^2 I)^{-1},\qquad
C_{h+1}=\frac12 C_h(3I-C_h^\top C_h).
\]

In the singular frames of \(A\), the initial gain at \(\sigma_i\) is the average of \(y_k\sigma_i/(\sigma_i^2+y_k^2)\). Each term is at most \(1/2\), and the term \(k=i\) is at least \(\sqrt s/(s+1)\). Hence the average lies in \([1/(2s^{3/2}),1/2]\). The iteration sends \(g\) to \(g'=g(3-g^2)/2\). Until \(g\ge1/2\) it grows by a factor of at least \(11/8\). Thereafter \(1-g'=(1-g)^2(2+g)/2\le3(1-g)/4\). All gains stay in \((0,1]\). A fixed \(O(\log s+\log(1/\eta))\) iterations thus give a matrix \(C_h\) with all gains in \([1-\eta,1]\). Iteration counts can be set using these scalar inequalities.

### Shrink until the last direction is inexpensive

Choose \(p\) a power of two with \(p\ge\max(1,\log_2 s)\), using the smallest such power. Set

\[
\tau=\left(\operatorname{tr}(B^{-p})\right)^{-1/(2p)},\qquad A'\gets A-\tau C_h.
\]

Repeated squaring and square roots suffice. Since \(\sigma_s^{-2p}\le\operatorname{tr}(B^{-p})\le s\sigma_s^{-2p}\), one has \(\sigma_s/2\le\tau\le\sigma_s\). Each diagonal coefficient in the singular frames decreases by an amount between \((1-\eta)\tau\) and \(\tau\) and stays nonnegative. Both maps are contractions. The potential drops by at least \(s(1-\eta)\tau\), the residual spectral norm is at most \(\tau\), and the new minimum singular value is at most \(3\sigma_s/4\).

Repeat with fresh \(A,B,C_h,\tau\), stopping immediately if rank drops. Otherwise perform \(T\) rounds, where \(T\) is the smallest positive integer satisfying

\[
(3/4)^T\le\frac{\eta}{2b\sqrt s}.
\]

Let \(\Gamma\) be the sum of the steps \(\tau\), and let \(\sigma_0\) be the initial smallest singular value. Then \(\Gamma\ge\sigma_0/2\). If the core is still full rank, use its **current** matrix \(A\). Choose a longest column \(w\) of \(A^{-\top}\), put \(u=w/\|w\|_2\), and replace \(A\) by \((I-uu^\top)A\). Its rank drops by one. The projection residual has Frobenius norm

\[
\|uu^\top A\|_F=\|A^\top u\|_2=\frac1{\|w\|_2}
\le\sqrt s\,\sigma_{\min}(A)
\le\frac{\eta\Gamma}{b}.
\]

The first inequality uses \(\sqrt s\|w\|_2\ge\|A^{-\top}\|_F\ge1/\sigma_{\min}(A)\).

### Paying for the projection

The last projection contracts the selected nuclear norm. It can increase other nuclear norms. Section 2 bounds every unfolding rank of its residual by \(s\). Each such nuclear norm is at most \(\sqrt s\) times the residual Frobenius norm, which is invariant under unfolding and the two isometric interfaces. The total possible increase at other cuts is thus at most \(s\eta\Gamma\). If the earlier shrink already reduced the rank this increase is zero.

Consequently the full cut operation decreases \(\Psi\) by at least \(s(1-2\eta)\Gamma\) while contributing at most \((1+\eta)\Gamma\) in product-direction error. Telescoping as in Section 3 proves the claimed constant. This argument explicitly pays for rank deletion even when the projected vector is only an approximation to a singular direction.

### Resource model

The train occupies \(O(s^2\sum_\ell d_\ell)\) real words and a product query takes \(O(s^2\sum_\ell d_\ell)\) real operations. Recomputing thin QR sweeps independently for each cut gives a conservative append cost for the elementary version of

\[
O\left(b s^3\sum_\ell d_\ell+
 bT\left[s^4+s^3\log(s/\eta)\right]\right).
\]

Matrix powers for the traces can be processed sequentially. For fixed order, rank and \(\eta\), these counts are independent of prefix length and linear in the sum of the mode dimensions. They assume exact real arithmetic. Inverse powers and alternating sums can be ill-conditioned. They give no guarantee of a fixed numerical word length or of practical speed.

## 5. Application to signed softmax attention

Let \(x,k_i\in\mathbb R^d\), \(v_i\in\mathbb R^{d_v}\), and \(t_i=x^\top k_i\). Assume \(\|x\|_2\|k_i\|_2\le B_0\) uniformly for every tested query and prefix. This norm-product condition is needed for the tensor error estimate. A bound on the scalar scores alone need not control it.

Write \(w_i=e^{t_i}\), \(D=\sum_i w_i\), \(N=\sum_i w_i v_i\) and \(y=N/D\). For degree \(m\ge0\) take

\[
P_m(a)=\sum_{j=0}^m a^j/j!,\qquad
Q_m(t)=e^{-B_0}P_m(B_0+t)=\sum_{j=0}^m\alpha_j t^j/j!,\qquad
\alpha_j=e^{-B_0}P_{m-j}(B_0)\in[0,1].
\]

The relative loss \(1-e^{-a}P_m(a)\) on \(a\ge0\) has nonnegative derivative \(e^{-a}a^m/m!\). Thus \(0\le w_i-Q_m(t_i)\le\tau_m w_i\), where \(\tau_m=1-e^{-2B_0}P_m(2B_0)\).

Maintain separate trains for the two moment families

\[
T_j^D=\sum_i k_i^{\otimes j},\qquad
T_j^N=\sum_i k_i^{\otimes j}\otimes v_i,\qquad 0\le j\le m.
\]

Sum scalars and vectors of order zero or one directly. For higher orders contract each train against \(x^{\otimes j}\) on the key modes, weighting by \(\alpha_j/j!\), to obtain \(\widehat D,\widehat N\). To bound a vector error take a supremum over a unit test vector in the last mode. Both families have at most \(j\) cuts. Their compression errors at degree \(j\), before multiplying by the coefficient, are bounded by

\[
\frac{Cj}{s}nB_0^j,\qquad
\frac{Cj}{s}B_0^j\sum_i\|v_i\|_2
\]

respectively. Since \(w_i\ge e^{-B_0}\) and \(\sum_{j\ge1}jB_0^j/j!=B_0 e^{B_0}\), this gives the simultaneous bounds

\[
\delta=\tau_m+\frac{C B_0 e^{2B_0}}s,\qquad
|\widehat D-D|\le\delta D,\qquad
\|\widehat N-N\|_2\le\delta\sum_i w_i\|v_i\|_2 .
\]

These hold for arbitrary signed values. The rank for a fixed \(\delta>\tau_m\) depends on \(B_0\) and the desired bound, and can be very large. The total train storage for \(m\ge1\) is \(O((m^2d+md_v)s^2)\). Fixed \(m,s\) give prefix-independent real-operation costs. Computing the coefficients also requires the fixed exponential constant or its certified enclosure.

**Relative corollary.** Suppose \(\sum_i w_i\|v_i\|_2\le\kappa\|N\|_2\) for a fixed \(\kappa\ge1\), \(\delta<1\), and the actual returned vector \(z\) obeys \(\|z-\widehat y\|_2\le\rho\|\widehat y\|_2\) for \(\widehat y=\widehat N/\widehat D\) and \(0\le\rho<1/10\). Subtracting the fractions gives

\[
\|\widehat y-y\|_2\le\frac{(1+\kappa)\delta}{1-\delta}\|y\|_2,\qquad
\|z-y\|_2\le
\left(\rho+(1+\rho)\frac{(1+\kappa)\delta}{1-\delta}\right)\|y\|_2.
\]

It suffices to choose

\[
\delta\le\frac{1/10-\rho}{11/10+(1+\rho)\kappa}.
\]

Fixed parameters satisfying these assumptions at **every** prefix give deterministic constant real-operation cost in prefix length for a single head. At \(N=0\) the conditioning assumption forces all values to vanish. An exact cancellation of nonzero contributions lies outside that corollary. A fixed output format may also fail the rounding assumption near underflow.

## 6. A posteriori certificate for stored numerical trains

There is a separate route that uses the actual stored states. Interpret each finite stored core as its exact represented number, for example a dyadic rational. For each moment family and each append form the residual

\[
R_{j,t}=\widehat T_{j,t-1}+X_{j,t}-\widehat T_{j,t}.
\]

Here \(X_{j,t}\) is the exact outer product of the specified stored input factors. The new state may have been produced by any numerical routine. If both stored trains have ranks at most \(r\), their difference plus the incoming rank-one term has a direct block representation of ranks at most \(2r+1\). Keep the previous state until the residual has been enclosed.

Accumulate \(b_j\) upward by an upper bound on \(\|R_{j,t}\|_F\), starting at zero for an exact zero state. In a residual train with slices \(G_\ell[k]\), the recursion

\[
H_0=[1],\qquad H_\ell=\sum_k G_\ell[k]^\top H_{\ell-1}G_\ell[k],\qquad
H_q=[\|R_{j,t}\|_F^2]
\]

costs \(O((2r+1)^3\sum_\ell d_\ell)\) arithmetic operations. Use exact or outward-rounded arithmetic throughout, including block assembly, the square root and accumulation. A nonzero initialization needs its own charge. The same residual accounting works for scalar or vector sums. Telescoping now bounds the product-direction error by \(b_j\) without trusting the numerical decomposition or its theoretical shrink constant.

Let \(\bar D,\bar N\) be the evaluated centers and \(e_D,e_N\) verified upper bounds on all query contraction and coefficient errors, respectively in absolute value and Euclidean norm. With separate accumulated bounds \(b_j^D,b_j^N\), conservative radii are

\[
\begin{aligned}
E_D &= e_D+\tau_m n e^{B_0}+
 \sum_{j=0}^m |\alpha_j|\|x\|_2^j b_j^D/j!,\\
E_N &= e_N+\tau_m e^{B_0}\sum_i\|v_i\|_2+
 \sum_{j=0}^m |\alpha_j|\|x\|_2^j b_j^N/j!.
\end{aligned}
\]

The value-norm sum can be accumulated upward on append. The convention for \(j=0\) is \(\|x\|_2^0=1\). Enlarge all radii outward. If the score bound, state residuals, ranges or arithmetic errors cannot be verified, this route supplies no certificate.

For the actual finite post-cast \(z\), put \(D_\pm=\bar D\pm E_D\). Require \(D_->0\) and at both endpoints \(a\in\{D_-,D_+\}\) require

\[
\boxed{\quad \|99\bar N-100az\|_2+99E_N\le10a\|z\|_2 .\quad}
\]

The left side minus the right side is convex in \(a\). The numerator ball contributes at most \(99E_N\) by the triangle inequality. These two checks therefore imply \(\|99N-100Dz\|_2\le10D\|z\|_2\). Squaring and expanding yields precisely \(\|y-z\|_2\le\|y\|_2/10\), including \(y=0\). The procedure never divides by the target norm.

This posterior can be conservative, particularly under cancellation. An inconclusive result calls for refinement, another certificate or a refusal. If a dense fallback is used, its cost must be included. The posterior alone gives no bound on fallback frequency.
