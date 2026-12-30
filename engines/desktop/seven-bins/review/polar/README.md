# Independent review of the polar certificates

**Conclusion.** Both reviewed versions preserve soundness and the sufficient $2^{-3021}$ gaps of the [split-integer analysis](../limbs/README.md) under its assumptions. The later version also preserves the earlier tangency proof. These are sufficient certificates. Failure to find one permits HOLD. I reviewed the source and exact algebra only. I did not inspect either challenge or execute a reader.

The [receipt](receipt.json) pins the early and later geometry sources. Removing the later two-line tangency branch in memory gives exactly the early digest. The underlying proposal, error interval, penalty and power image are unchanged.

## Symbolic tie

For signed code $i$ and its chosen neighbor, let $m$ be the sum of their values. A zero bitwise OR of all seven signed residuals $2N_{j,h}-md_j$ means every residual is zero. Then $2N_h(X)=mD(X)$ identically and the actual coordinate lies at their exact shared midpoint. An even code wins the tie. A negative residual cannot disappear from a bitwise OR. All residual magnitudes are below $5UM<2^{296}$. This check can only add a proof of nearestness.

## Polar sign and pivots

The new matrix $C$ has the **opposite sign** to the coefficient matrix in the prior analysis. With $w=(1,X,\dots,X^6)^\top$, $F(X)=-w^\top Cw$. It suffices to prove $v^\top C v\ge0$ on $v\ge0$. Either entrywise nonnegativity or symmetric diagonal dominance with nonnegative diagonal suffices. The second condition follows from $2|v_i v_j|\le v_i^2+v_j^2$.

For a strictly positive pivot $a$, write the remaining column as $b$ and trailing block as $B$. The smaller matrix is $R=aB-bb^\top$. For pivot coordinate $t$ and remaining vector $v$,

$$
 a (t,v)^\top C(t,v)=(at+b^\top v)^2+v^\top Rv.
$$

Hence a certificate for $R$ on nonnegative remaining vectors suffices. It need not establish that $R$ is positive semidefinite. Each pivot is taken only when its diagonal is positive.

At pivot three let $A$ be the original $3\times3$ principal block in pivot order. The successively positive pivot quantities are $a$, the leading $2\times2$ determinant, and $a\det A$. Therefore $A$ is positive definite. The computed trailing matrix is exactly

$$
 (\det A) C_{II}-C_{IP}\operatorname{adj}(A)C_{PI}
$$

for pivot set $P$ and remaining indices $I$. This is the ordinary Schur complement times $\det A>0$. Completing the block square proves the same implication. Cyclic row and column complements in the adjugate provide precisely the cofactor signs. The index composition recovers original indices in all 210 pivot orders.

For nonzero ticks, $X$ is transcendental. If any coefficient of $F$ is nonzero, $F(X)$ cannot vanish. Each successful certificate then proves **strict** failure of the proposal. The code requires actual nearestness before concluding that every BF16 answer fails. Tick zero and the identically zero polynomial bypass this reasoning.

## Why keep the row sums

The later branch tests $C\mathbf1=0$. In this model it implies $C$ is 99 times the Gram matrix of $N_j-d_jN(1)/D(1)$, as derived in the prior analysis with the sign reversed. This is a separate sufficient certificate.

A matrix-only counterexample explains why three pivots cannot generally replace that test. Index the seven standard basis vectors from zero. Take the sum of the outer squares of $e_i-e_6$ for $i=0,1,2$ and $32(2e_3-3e_4+e_5)$. Its row sums vanish. The first three unit pivots each remove one contrast. Throughout, the original row 3 has both positive and negative off-diagonal entries, so all four simple tests fail. The degree-2 and degree-6 coefficients of $-w^\top Cw$ after translating $X=1+u$ are $-1101$ and $7540$. This also defeats coefficient unanimity. This example concerns matrix implications only. It establishes no actual delivery loss or legal-bank counterexample.

## Widths, cost and replay

Starting from $|C_{ij}|<2^{601}$, the first two scaled remainders are below $2^{1203}$ and $2^{2407}$ in magnitude. Using the original block at step three keeps the adjugate entries below $2^{1203}$, the determinant and left products below $2^{1806}$, the final entries below $2^{2409}$ and row sums below $2^{2411}$. The signed 2,560-bit budget survives. Multiplying two second-stage remainders directly would lack this guarantee.

| Incremental step | Products | Additions or subtractions |
|---|---:|---:|
| Recompute the tie side and seven identities for 64 coordinates | 512 | 512 |
| Three pivots including the adjugate | 169 | 101 |
| Four diagonal-dominance checks, upper bound | 0 | 82 |
| Later row-sum test, upper bound | 0 | 42 |

These counts use $k-1$ additions to sum $k$ terms. They exclude comparisons, indexing, absolute values, shifts, ORs and data movement. Short-circuit exits can reduce work. The row-sum increment is relative to the early polar version. The split-integer reader already had a tangency check.

Run `python3 -IBS review/polar/check.py` from the package root and separately replay the prior review. The check verifies the source change, both symbolic adjugate products, all 24 terms in the bordered determinant, pivot indexing, the matrix example, and the width and cost constants.
