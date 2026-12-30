# A bank-independent completeness region for the experimental series reader

**Result.** Under the validated seven-bin contract in the [series audit](../series/README.md), the pinned `scripts/series.py` must return YES with an accurate BF16 vector or NO with true infeasibility for **every legal bank** at the following ticks. There is no gap around 10% for this statement. Use the unique reduced form $|T|/2^{149}=a/2^k$ with $a$ odd.

| $a$ | $k$ proving all midpoint guards | $k$ proving both guards and final decision | Positive ticks |
|---:|---:|---:|---:|
| 1 | 102–149 | 115–149 | 35 |
| 3 | 110–149 | 129–149 | 21 |
| 5 | 115–149 | 139–149 | 11 |
| 7 | 120–149 | 146–149 | 4 |
| 9 | 121–149 | 149 | 1 |

This proves 72 positive and 72 negative ticks, plus the separate exact tick zero. In particular it includes $t=2^{-129}$. The diagnostic interval may still say OPEN when another branch proves the verdict. This statement covers the specific experimental reader and makes no claim that the tick list is maximal for the actual policy.

## 1. Integral argument

Let $t=a/q>0$, $q=2^k$, $t\le 2^{-64}$. Consider
\[
 H=\sum_{j=0}^d h_j e^{jt},\qquad h\in\mathbb Z^{d+1}\setminus\{0\},\quad
 \sum|h_j|<2^b .
\]
Take $(d,b,p)=(6,296,3)$ for rounding or $(12,601,6)$ for the margin. Set $\alpha_j=jt$, $N=(d+1)p-1$ and
\[
 G_i(u)=\prod_{j=0}^d(u-j)^{p-\mathbf1_{i=j}},\quad
 g_i(x)=t^N G_i(x/t),\quad
 f_i(x)=\frac{q^{dp}g_i(x)}{(p-1)!},\qquad
 F_i=\sum_{r=0}^N f_i^{(r)} .
\]
Write $G_i(j+s)=\sum_r c_{ijr}s^r$ with integer coefficients. Through order $p-2$ all vanish. For $r\ge p-1$,
\[
 f_i^{(r)}(\alpha_j)
 =c_{ijr}\frac{r!}{(p-1)!}\,a^{N-r}q^{r-p+1}\in\mathbb Z .
\]
This verifies the suggested integer scaling, including the smallest surviving derivative.

**Rank.** If a row combination $F=\sum_i u_iF_i$ vanishes at all nodes, $F-F'=\sum_i u_i f_i$ vanishes there through derivative order $p-2$. Starting from $F(\alpha_j)=0$, differentiation inductively forces every derivative of $F$ through order $p-1$ to vanish at every node. Thus $F=0$ since its degree is at most $(d+1)p-1$. Evaluating derivative $p-1$ of $\sum_i u_i f_i=0$ at each node then forces the corresponding $u_i=0$. For $p=1$ the same proof needs only the original values. The integer matrix $F_i(\alpha_j)$ therefore has full rank.

**Row normalization.** The following row divisor is valid for all $k\ge64$,
\[
 D_i=\gcd_{j,\,r\ge p-1}\left(
 |c_{ijr}|\frac{r!}{(p-1)!}a^{N-r}2^{64(r-p+1)}\right).
\]
It divides every term of every $F_i(\alpha_j)$. It is positive since the highest derivative is nonzero. Dividing rows does not affect rank. In particular some row has a nonzero integer $\sum_j h_j F_i(\alpha_j)/D_i$.

**Error.** Put $C=2^{64}/(2^{64}-12)$, so $e^{dt}\le C$. Integration of the identity $F_i-F_i'=f_i$ gives
\[
 e^{\alpha_j}F_i(0)-F_i(\alpha_j)=\int_0^{\alpha_j}e^{\alpha_j-x}f_i(x)\,dx.
\]
The absolute product omitting one index is at most $d!$ on $[0,d]$. On $[r,r+1]$ the respective factors are bounded by the integers $r+1,\ldots,1$ and $1,\ldots,d-r$. Dropping one leaves the upper product at most $(r+1)!(d-r)!\le d!$. The full product satisfies the same bound. Thus $\int_0^d|G_i|\le d(d!)^p$. The original proposed estimates, even with $D_i=1$, suffice for $a=1,\ k=130,\ldots,149$.

A sharper bound costs no reader work. The sign cannot change inside a unit segment, so compute the area exactly as
\[
 I_i=\int_0^d|G_i(u)|\,du
 =\sum_{j=0}^{d-1}\left|\sum_{r=0}^N \frac{c_{ijr}}{r+1}\right| .
\]
The change of variable $x=tu$ contributes $q^{dp}t^{N+1}=a^{N+1}/q^p$. At zero, the coefficient of degree $N-r$ in $g_i$ has magnitude at most $\binom Nr(dt)^r$ by expanding its linear factors. Hence $\sum_s |g_i^{(s)}(0)|\le N!\exp(dt)$, verifying the proposed upper bound with $C<2$.

For the row with a nonzero integer this gives
\[
 1\le |H| U_i + E_i,\qquad
 U_i=\frac{C N! q^{dp}}{(p-1)!D_i},\qquad
 E_i=\frac{C 2^b a^{N+1} I_i}{(p-1)!D_i q^p}.
\]
The decisive sufficient inequality is $\max_i(E_i+\lambda U_i)<1$. It proves $|H|>\lambda$ uniformly in the permitted integer coefficients.

## 2. Connecting to the actual decisions

Use $S=2^{4800}$, $U=2^{133}$, $V=2^{136}$ and total mass $M\le2^{160}$. Reverse the bank for negative ticks. Every listed nonzero tick takes the small branch.

**Rounding.** A tested adjacent sum $m$ gives coefficients $h_j=2N_{j,h}-md_j$ of 1-norm at most $5UM<2^{296}$. Use $\lambda=2^{-4450}$. Then $S|H|>2^{350}$ for a nonidentity. The true and computed signed slacks differ by less than the guard $2^{42+11+136+\lceil\log_2 M\rceil}\le2^{349}$, so the strict guard succeeds. If the polynomial is identically zero, all seven signed coefficient comparisons succeed, and the exact proxy tie goes to the even word. The single tested midpoint suffices by the [wide rounding proof](../wide/README.md). Thus every proposed coordinate is an actual nearest word, including equality.

**Margin.** The degree-12 margin $F$ for those words has coefficient 1-norm $\Phi\le401V^2 M^2<2^{601}$. Put $\ell=\mathrm{bitlength}(12a)$. The actual clipped series test uses the polynomial-unit threshold $J=\Phi\,2^{81(\ell-k)-6}/80!$. Use
\[
 \lambda=\frac{2^{596+81(\ell-k)}}{80!}.
\]
For nonidentity $F$, the separation gives $|F(e^t)|>\lambda>2J$. The [series proof](../series/README.md) then forces the correct strict vote despite clipping. A negative vote suffices because nearestness has already been proved. If $F$ is identically zero, all coefficients vanish and the interval is exactly $[0,0]$, which passes. Any earlier exit is covered by the existing soundness argument. True target zero is included since an exact nearest vector there is zero. At tick zero all powers, midpoint ties and the margin are handled by exact integer operations on the wide route.

## 3. Scope of the finite search

The [checker](check.py) constructs each shifted polynomial by direct multiplication, computes exact areas and divisors, and checks the displayed inequality with rational arithmetic. Across the successful final-sign ranges the largest ratio is below 0.722893. The result does not depend on experimental bank labels. No challenge, score or candidate execution was used.

For clarity the following limit concerns only this particular criterion with common multiplicity $p$, the full absolute area and the stated divisor.

* For the margin, $p\ge7$ cannot improve this criterion. The first surviving diagonal derivative shows $D_i\le a^{12p}(12!)^p$. Since $2^\ell>a$, $q/a\ge2^{64}$, $80!<2^{395}$ and $12!<2^{29}$, we have $\lambda U_i>2^{596-395+64(12p-81)-29p}>1$.
* For $1\le p\le6$, inspect row $i=5$. Its first surviving derivative bounds the factor of two in $D_5$ by $2^{7p}$ since $a$ is odd and $5!7!$ has 2-adic valuation seven. The highest derivative bounds its odd part by $N!/(p-1)!$. Even using their product as an upper bound, $E_5>1$ at $a=257,k=149$ for each of these six $p$. This same lower estimate excludes all larger $a$.
* Checking the remaining 128 odd numerators for each $p$ leaves only $p=5,6$. For $p=5$, only $a=1,k\ge135$ and $a=3,k\ge148$ meet the inequality. Both are already covered by $p=6$.

Failure of that inequality is inconclusive about the algorithm or stronger proofs. The independent check can be repeated at the package root with `python3 -IBS review/short_proof/check.py`. The [receipt](receipt.json) records exact ranges, upper ratios rounded upward in millionths and the policy pins.
