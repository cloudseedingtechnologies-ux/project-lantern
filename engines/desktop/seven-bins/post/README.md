# The center of the sign polynomial

The original signed reader is `../scripts/series.py`. The reader examined here is `centered.py`, SHA-256 `085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707`. These programs use the same 1,298-byte image. The later program also needs the 42 order entries in its source. Selecting the original image alone does not identify the decision rule.

## A negative result that shaped the new design

After trial D, we constructed a 35-point parameter grid with $k=132,\ldots,136$ and seven odd numerators, including 65,535 and 65,537. In minimum BF16 units consider
\[
 L=2^{149}\sum_{i=0}^4 X^i,\qquad H=(1+X^2)L,\qquad D=99H,
\quad N=(100H+10(1-X^2)L,\ 20XL,\ p,\ 0,\ldots).
\]
Here $p$ is the order-20 contact numerator constructed by `at(T,7,3)` from the fourth generator. For $Z=(1,0,\ldots)$ the cross terms cancel using $(1-X^2)^2+4X^2=(1+X^2)^2$. Direct polynomial arithmetic gives
\[
 F_Z=\|N\|^2-100\|N-DZ\|^2=-99p^2.
\]
The integer polynomial $p$ is nonzero. At a nonzero rational tick its value cannot vanish at the transcendental $X$. Independently, the input-only referee checks every coordinate and strict sign. At $k=132$ the two nearby numerators give two legal 35,357-token requests. The former received a NO, the latter a HOLD. The old sign rule's explicit cutoff at $2^{16}$ explains this transition. Among all 35 attempts, 19 did not fit the physical stream construction and were excluded before evaluation. The 16 legal requests were all infeasible. The signed reader excluded eight and abstained eight times. See `controls.json` for the complete grid including failures. These deliberately chosen cases have no sampling interpretation.

`expanded.py` was an intermediate schedule. `followup.py` records its controls and `retrospective.json` records previously evaluated inputs with changed route. `generalized.py` is exploratory construction code, outside the decision path and the claims. Earlier negative sign constructions were retained. None of this material was used for the prospective grade of D.

## Center the exponents before computing the sign

Reflect bins when the tick is negative. Write $t=|T|/2^{149}=a/2^k$, in lowest terms. When $0<t\le 2^{-64}$ and $6a<2^{41}$, multiply the true polynomial by the positive factor $e^{-6t}$, shifting all exponents to $-6,\ldots,6$. The other route is the frozen 4,800-bit wide reader. Define $\ell=\operatorname{bitlength}(6a)$ and $m=\min(168,2\lfloor820/\ell\rfloor)$. Both are fixed by the input alone.

With $F(X)=\sum f_jX^j$, let $W=e^{-6t}F(e^t)$, $\Phi=\sum|f_j|$ and $s=\lfloor\log_2m\rfloor$. Start from $s_0=\sum f_j$ and advance
\[
 s_r=r\,2^k s_{r-1}
    +\sum_{j=1}^6 \left(f_{6+j}+(-1)^r f_{6-j}\right)(ja)^r .
\]
Even and odd updates reuse the six squared strides. Before clipping, $s_r=r!2^{kr} W_r$, where $W_r$ is the Taylor sum through order $r$. The proof in [the centered audit](../review/centered/README.md) shows that the actual clipped value is the true value clipped to $\pm 2^{2250}$, including at intermediate steps. This uses $m\ell\le1640$ and $k\ge64$. Clipping preserves both final comparisons. With
\[
 J=\Phi\,2^{(m+1)(\ell-k)-s}/m!,
\]
the omitted terms have absolute sum at most $J$. A strict comparison of $2^k|s_m|$ with $\Phi\,2^{(m+1)\ell-s}$ gives a signed vote. Zero vote is inconclusive. Acceptance uses the exact inclusive limit, and a negative Taylor vote alone only rejects the proposal. Excluding every BF16 vector by this vote also requires the separate nearest-word proof.

## Uniform theorem draft for a listed set of ticks

**Claim.** For every validated input bank described in [STATEMENT.md](../STATEMENT.md), every signed tick in `region.json`, and the named centered reader with its pinned image, a YES with a valid BF16 vector or a genuine NO follows. This includes all ticks from −100 through 100. No performance or maximality claim is made. Code checks below use integer or rational arithmetic.

**Why there are two tests.** The algorithm must select the correct BF16 word and also decide the relative error. A nonidentity midpoint comparison is an integer-coefficient exponential sum of degree at most six, coefficient 1-norm below $2^{296}$. The margin for the resulting vector has degree at most twelve, coefficient 1-norm below $2^{601}$. Identities are handled directly. At zero the general route is exact.

Take $q=2^k$. Use the [rank and integration argument](../review/short_proof/README.md) with $C=2$ as an upper bound for $e^{dt}$. For degree $d$ and multiplicity $p$ put $N=(d+1)p-1$, $G_i(u)=\prod_{j=0}^d(u-j)^{p-[i=j]}$, $I_i=\int_0^d|G_i(u)|du$ and let $D_i$ be the gcd of the integers
\[
 [x^r]G_i(j+x)\,\frac{r!}{(p-1)!}\,a^{N-r}2^{64(r-p+1)},\qquad
 j=0,\ldots,d,\quad p-1\le r\le N.
\]
The row normalization is valid at every actual $k\ge64$. No new data-dependent term is needed in the online computation. For each row check
\[
 E_i+\lambda U_i<1,\qquad
 E_i=\frac{2^{b+1}a^{N+1}I_i}{(p-1)!D_i\,q^p},\qquad
 U_i=\frac{2N!q^{dp}}{(p-1)!D_i}.
\]
The full-rank integer matrix gives a row with nonzero integer pairing for every nonidentity. The integral bound forces the true uncentered magnitude to exceed $\lambda$.

* For midpoints use $(d,b,p)=(6,296,4)$ and $\lambda=2^{-4450}$. Multiplying by $2^{4800}$ gives true slack greater than $2^{350}$. The approximation error is strictly below the guard, which is at most $2^{349}$. This leaves a strict guard on the proxy. The identity case uses the exact coefficient test and ties to even. The single adjacent comparison, all signed coordinates including subnormals and the zero case are covered by the [wide proof](../review/wide/README.md).
* For the margin use $(d,b)=(12,601)$ and the listed $p$ of 12 or 13. Use $\lambda=2^{603+(m+1)(\ell-k)-s}/m!$. This exceeds $4J$. Since $e^{6t}<2$, the centered magnitude then exceeds $2J$, enough to decide its sign even after charging the series remainder. If the polynomial is the zero polynomial then its interval is exactly zero, which passes. All earlier exits are justified separately, and nearestness is already established for the negative vote.

**Counting and challenge.** The smaller preliminary count of 1,369 signed ticks in `../review/centered` uses a coarser bound. The larger claim uses per-row divisors and exact polynomial areas. `region.py` forms shifted coefficients by synthetic division, sums segment integrals over a common integer denominator, and searches for sufficient ranges. For each record `a → [first, p, m]` the positive integer ticks are $a\,2^{149-k}$ for every integer $k$ from `first` to 149. The ranges have distinct odd parts. There are 1,254 positive ticks across 65 odd numerators, their negatives and zero. This gives 2,509 signed ticks. A tick absent from the list has no implication for its actual outcome.

`region_check.py` rebuilds the bounds by a separate implementation based on direct polynomial multiplication and exact fractions, checks the source pin, enumerates every tick and verifies both tests. Maximum left sides rounded upward to millionths are 0.660105 and 0.934317. `all_ticks.py` separately exercises three physical banks at every signed tick, with 5,019 YES, 2,508 NO and 160,576 exact midpoint words. The 7,527 executions are controls. The uniform claim rests on the inequalities, not an extrapolation from executions.

## Reproduction and limits

The top-level replay checks the fixed conditions. `check_center.py` compares a literal sum on all thirteen nodes with the clipped recurrence and checks outputs on 16,882 recorded requests, including the 16 post-D requests. Its `comparison.json` is retrospective. The new paired policy was fixed after those cases. See PLAN5 for the separate trial. The proof is a draft. Reviewers should challenge the rank and gcd normalization, the factor four in the transfer, the treatment of identities, the signed rounding guard and the live lane counts. No claimed extension to arbitrary queries, general flat inference or real V72 follows.
