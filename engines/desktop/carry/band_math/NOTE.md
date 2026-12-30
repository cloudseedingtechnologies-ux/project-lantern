# Quartz low-bit refinements

For a correctly matched, selected record, the following gaps from the optimum BF16 relative error threshold guarantee a decision. The bound assumes the original exact zero mask, unchanged Q234 center errors, correct signed arithmetic and enough remaining online budget to finish the vote and exclusion tests.

| Extra bits per field \(k\) | Raw suffix bytes | Refined shifts \(d-k,\ p-k\) | Strict cutoff, rounded up | Sufficient \(\lvert\eta-0.1\rvert\) |
|---:|---:|---|---:|---:|
| 16 | 10 | 294–305, 167–185 | \(1.527\,10^{-16}\) | \(2^{-52}\) |
| 24 | 15 | 286–297, 159–177 | \(5.964\,10^{-19}\) | \(2^{-60}\) |
| 32 | 20 | 278–289, 151–169 | \(2.330\,10^{-21}\) | \(2^{-68}\) |

Storage excludes selection metadata. No coverage assumption is made for entries that lack suffixes.

## Decoding

The screen \(-2\le p-d+125\le5\) with \(310\le d\le321\) gives \(183\le p\le201\). For center \(v\) and original drop \(j\in\{d,p\}\), retain the next \(k\) bits as an **unsigned** suffix. If \(u=\lfloor v/2^j\rfloor\), the refined integer is
\[
 2^ku+\big(\lfloor v/2^{j-k}\rfloor\bmod2^k\big)
 =\lfloor v/2^{j-k}\rfloor .
\]
Sign-extend the old signed quotient before combining. Derive the new shift from the old shift and tier. The original biased mass nibble alone cannot encode the reduced shift. Decode with the same allowance \(E\) as before. The residue interval with endpoints \(u'2^{j-k}-E\) and \((u'+1)2^{j-k}-1+E\) is nested within the old interval, even for negative centers.

## Separation proof

Use \(Q=2^{344}, C=2^{126}, D_*=2048Q/55\), and the [original Quartz bounds](../quartz_math/REVIEW.md)
\(E_D=56\cdot2048\cdot2^{110}+1,\ E_N=56\cdot262144\cdot2^{110}+1\).
Write \(D,N\) for true Q344 sums and \(m=C\|N\|/D\) for the output norm in least BF16 units. Put
\[
 e=E_D/D_*,\quad f=4CE_N/D_*,\quad
 a=(1+e)2^{-40-k}+e,\quad b=(1+f)2^{-38-k}+2f .
\]
The top powers of two in the central mass and largest absolute central numerator give mass half-width at most \(aD\) and Euclidean numerator half-width at most \(b\max(\|N\|,D/(4C))\). Only the bin widths shrink. The original exponential error remains. For \(0<m<1/4\), \(1+2b<2(1-2a)\) implies the tiny nonzero exclusion. Exact zero retains the zero vote.

Otherwise let \(P\) be the midpoint proposal residual normalized by \(Dm\), with the target numerator scaled by \(C\). Midpoint optimality and the triangle inequality give \((1-a)\eta-a-b\le P\le(1+a)\eta+a+b\). Indeed the proposal norm divided by \(m\) is at most \((1+b+P)/(1-a)\), and a true optimum has norm at most \((1+\eta)m\). A corner residual is thus at most \((P+a+b)/(1-a)\) against target norm at least \(1-2b\). The gate includes equality.

For strict exclusion take \(g=a/(1-a)\). The lower residual before multiplying by ten, divided by \(2Dm\), is at least \((1-g)P-b-g(1+b)-4/D_*\), accounting for the four ceilings. This is at least \((1-2a)\eta-2(a+b)-4/D_*\), against upper norm at most \(1+2b\). Hence both verdicts are guaranteed for
\[
 |\eta-0.1|>R_k,\qquad R_k=\frac{2.2(a+b)+4/D_*}{1-2a}
 < 0.688\,2^{-36-k}.
\]
[Exact checks](check.py) verify the cutoff and both original inequalities for every integer \(0\le k\le32\).

## Preserving the first decision

Complete the unchanged ordinary reader, including negative certification, before spending extra credits or visits. Return any YES or IMPOSSIBLE immediately. Only a genuine unresolved `outcome=="HOLD"` without budget denial is eligible. The status flag alone also covers IMPOSSIBLE. Keep all original charges, visits and attempts. On insufficient remaining resources preserve HOLD and never grant from an incomplete refinement. A narrower interval can change the proposed word, so retaining the first decision is the explicit protection. Any up-front overhead needs a separate cap argument to preserve decisions at the same budget.

[Standard](check.json) and [optimized](check_optimized.json) Python 3.12.14 receipts agree outside runtime metadata. Both ran on local CPU 1 without data or candidate code. Replay from this directory with `taskset -c 1 python3 -IBS check.py`.
