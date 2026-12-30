# Spectral cap without additional value scans

Let $G$ be a symmetric positive semidefinite integer Gram matrix. The original rule uses the smaller of its trace and the eighth root of the absolute maximum row sum of $A=G^8$. If $A$ is already available, the following additions each cost a fixed number of matrix-vector products, with integer widths increasing during the products. They need no new selected features or value data. They do add sealing time, so compare that time and any route changes separately.

## Absolute row rescaling

Let $W=|A|$ elementwise and $w=W\mathbf1$. Delete zero rows and corresponding columns temporarily. Symmetry makes these isolated coordinates. All retained entries of $w$ are positive and remain positive under multiplication by $W$. For every such positive vector $v$ the similarity $A\mapsto \operatorname{diag}(v)^{-1} A\operatorname{diag}(v)$ gives

$$
\lambda_{\max}(A)\le\max_i (Wv)_i/v_i .
$$

The starting choice $v=\mathbf1$ reproduces the original maximum row sum. If $Wv\le t v$ then $W^2v\le tWv$ by nonnegativity. Updating $v$ to $Wv$ can only improve the cap. Use ceiling integer ratios or a common exact fraction before rounding upward.

## Block bound from one direction

Also $\lambda_{\max}(A)\le\min(\operatorname{tr} A,\|A\|_F)$. A tighter alternative uses any nonzero vector $v$. Let

$$
p=v^\top v,\qquad q=v^\top A v,\qquad s=(Av)^\top(Av),\qquad T=\|A\|_F^2 .
$$

In an orthonormal basis with first vector $v/\sqrt p$, the matrix $p A$ has leading diagonal $q$, off-diagonal coupling vector $g$ and complementary block $D$. Orthogonality of the basis preserves the Frobenius norm. Consequently

$$
\|g\|^2=p s-q^2,\qquad \|D\|_F^2=p^2 T-2ps+q^2.
$$

Put $\beta=\left\lceil\sqrt{p^2 T-2ps+q^2}\right\rceil$. On a unit vector with components $a$ and $b$ in this decomposition, the quadratic form is at most $qa^2+2|a|\|b\|\|g\|+\beta\|b\|^2$. Bounding that two-variable form by its larger eigenvalue gives

$$
\lambda_{\max}(A)
\le\frac{q+\beta+\sqrt{(q-\beta)^2+4(ps-q^2)}}{2p}.
$$

The routine starts with a largest-norm column of $A$ and updates $v$ to $Av$ once per trial. Every nonzero trial gives a proof. The method requires neither convergence nor separation of the leading eigenvalues. It retains the smallest proved upper bound, including all previous routes. Take three successive upper square roots to return from the eighth power to $G$, then take the minimum with the original trace.

## Integer arithmetic and limits

The routine for computing the eighth power uses three symmetric squares. Each product entry is a dot product of two rows bounded in magnitude by the largest squared row norm $d$. The signed lane base $B$ is a power of 256 chosen so that $d<B/2$. Pack a row as $\sum_j x_jB^j$ using arbitrary-precision signed integers. The linear combination giving an output row is exact by distributivity. Adding $\sum_j(B/2)B^j$ only at the end puts every final digit strictly between zero and $B$. Decoding the fixed-width bytes and removing the bias yields all exact entries, including negative ones. The tests compare every intermediate power to an independent uncompressed product.

Positive semidefiniteness is a premise supplied by constructing the Gram from rows. Symmetry, integer types, and some necessary shape checks alone cannot establish it. Use the Gram from the same source and pairing as the query. For a frozen witness comparison, retain the earlier routing choice and apply the lower cap only to the certificate. Changing a pairing switch or the fitted proposals is a separate experiment.
