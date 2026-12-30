# Independent review of the centered reader

**Result.** I reproduce the plain sufficient condition on exactly **684 positive ticks**, their 684 negatives and zero, for **every** validated seven-bin bank. The upper odd numerator in that calculation is 73. The tested inequality gives a sufficient subset, with no claim that excluded ticks force HOLD. The code under review is `post/centered.py` at SHA-256 `085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707`. The original paired reader and the post-study reader share the image but have different source rules. This audit used no challenge data, scores or reader executions.

## 1. One preselected route

Let $t=|T|/2^{149}=a/2^k$ in lowest terms at a nonzero tick, and reflect the bins for negative ticks. The centered branch requires $0<t\le2^{-64}$ and $6a<2^{41}$. The other branch is the unchanged wide reader. The power, rounding and guard proofs in the [preceding audit](../series/README.md) depend on the small tick bound, so the larger numerator limit preserves them. Only the extra series certificate changes. Tick zero remains exact.

For $\ell=\mathrm{bitlength}(6a)$ the 42-byte order table agrees with $m=\min(168,2\lfloor820/\ell\rfloor)$ for every index 3 through 41. The three initial zeros are padding. Index 4 is unreachable for odd $a$. All active orders are even, with $40\le m\le168$ and $m\ell\le1640$.

Write $F(X)=\sum_{j=0}^{12}f_j X^j$ for the exact margin polynomial of the one proposed vector, and $\Phi=\sum|f_j|<2^{601}$. The centered function
\[
 W(t)=e^{-6t}F(e^t)=f_6+\sum_{j=1}^{6}\left(f_{6+j}e^{jt}+f_{6-j}e^{-jt}\right)
\]
has the same sign. For $s_r=r!2^{kr}$ times its degree-$r$ Taylor sum,
\[
 s_0=\sum f_j,\qquad
 s_r=r2^ks_{r-1}+\sum_{j=1}^{6}(f_{6+j}+(-1)^r f_{6-j})(ja)^r .
\]
The implementation starts the even lanes at the pair sums and the odd lanes at the pair differences times $ja$. It skips multiplication at $r=1$, then updates the selected parity by the squared stride. This gives the displayed terms exactly.

Every update sum and each partial sum is bounded by $\Phi(6a)^r<2^{2241}$. For $C_0=2^{2250}$, the inequality $2^{64}C_0-2^{2241}>C_0$ makes saturation permanent with the correct sign. Hence the stored state equals $\operatorname{clip}(s_r,-C_0,C_0)$. Updates before clipping stay below $168\cdot2^{2399}+2^{2241}<2^{2407}$ in magnitude. With $s=\lfloor\log_2 m\rfloor$, the threshold $\Phi\,2^{(m+1)\ell-s}$ is below $2^{2277}$, smaller than $2^k C_0$. The shifted final state is at most $2^{2399}$. Both comparisons are preserved and all quantities fit signed 2,560-bit lanes.

The series tail obeys
\[
 m!2^{k(m+1)}|W(t)-W_m(t)|
 \le\frac{\Phi(6a)^{m+1}}{(m+1)(1-6t/(m+2))}
 \le\Phi\,2^{(m+1)\ell-s},
\]
since the denominator exceeds $m\ge2^s$. This argument also covers the negative exponents by absolute values. In centered function units the radius is
\[
 J=\Phi\,2^{(m+1)(\ell-k)-s}/m!.
\]
A strict positive vote proves accuracy. A strict negative vote rules out the proposed words and requires nearestness to rule out **all** words. The source enforces this condition. A zero vote is inconclusive. The earlier interval, distance, tiny-target and geometry branches retain their proofs. In particular the general wide guarantee is preserved. For $\ell\le20$, $k-\ell\ge61$ and $m!\,2^{61(m+1)+s}>2^{5261}$. Even after the transfer factor $e^{6t}<2$ the previous small-branch sufficient margins still follow there. I do not extend those tighter margins to larger $\ell$ without a separate bound.

## 2. Plain Hermite count

Use the [short-tick integral argument](../short_proof/README.md) with $\alpha_j=jt$, $q=2^k$, $N=(d+1)p-1$ and parameters

| Polynomial | $d$ | $b$ | $p$ | $g$ |
|---|---:|---:|---:|---:|
| Adjacent midpoint | 6 | 296 | 4 | 2 |
| Uncentered accuracy margin | 12 | 601 | 12 | 7 |

The coefficient 1-norm is below $2^b$. The first possible derivative at a distinguished node, after scaling by $q^{dp}/(p-1)!$, is up to sign $a^{dp}(i!(d-i)!)^p$. The minimum valuation of $i!(d-i)!$ at two equals $g$. All higher derivatives at all nodes carry at least one $q$. Thus $D=2^{pg}$ divides the entire integer matrix when $k\ge pg$. The full rank proof is unchanged.

On $u\in[j,j+1]$, the product of the $d+1$ distances to the integer nodes is at most $(j+1)!(d-j)!/4\le d!/4$. Keep the two nearest factors together as $(u-j)(j+1-u)\le1/4$ and bound each remaining distance by the integer used in the original integral proof. The product with one node omitted is at most $d!$. Consequently the integrated absolute product with multiplicities $p$ except one $p-1$ is at most $d(d!)^p/4^{p-1}$. Taking $e^{dt}<2$, use the following bounds for every row,
\[
 E=\frac{2^{b+1}d(d!)^p a^{N+1}}{4^{p-1}(p-1)!D q^p},\qquad
 U=\frac{2N!q^{dp}}{(p-1)!D}.
\]
If $E+\lambda U<1$, every nonidentity integer linear form in scope has magnitude above $\lambda$.

For midpoint guards take $\lambda=2^{-4450}$. This leaves strict slack after the power approximation error. Exact identities pass the even-word check. For the margin take
\[
 \lambda=2^{603+(m+1)(\ell-k)-s}/m! .
\]
The exponent 603 includes 601 for $\Phi$, one factor of two to dominate both the Taylor error and the decision threshold, and one more for $e^{6t}<2$. Then $|F(e^t)|>\lambda$ forces $|W(t)|>2J$. The signed vote is strict. An identically zero margin has zero interval and passes, including at a zero target. Prior sound exits remain valid.

The checker tests the inequalities by integer cross multiplication. With $k\ge84$, all odd $a$ from 1 to 73 have a nonempty range ending at 149. Their first $k$ values, ordered by increasing $a$, are

```text
84  92  99 105 110 114 117 120 122 124 126 128 129
131 132 133 134 136 137 138 139 139 140 141 142 143
143 144 145 145 146 147 147 148 148 149 149
```

All use $m=168$. The maximum $E+\lambda U$ on these ticks is at most 0.158919 for the midpoint and 0.609381 for the margin. At $a=75,k=149$ the margin estimate $E$ alone exceeds one, and increasing $a$ or reducing $k$ cannot help it. This verifies the 684 count for the requested criterion.

**Optional change to the proof only.** Replacing $D$ by $2^{\min(k,pg)}$ is immediate from the same divisibility argument. It adds exactly $(a,k)=(1,81),(1,82),(1,83)$ in this calculation, giving 687 positive ticks. It changes neither the source nor the 684 count under the original $k\ge84$ requirement.

## 3. Work and replay

Following the prior ledger, the small-route cost before the series is 3,286 products and 3,471 additions/subtractions. Six strides, six initial odd products, six squares, $6(m-1)$ parity updates and $m$ state multiplications add $7m+12$ products. The second absolute sum costs 12 additions, the two sets of six pair sums or differences cost 12, and initialization costs six. Each recurrence adds another six. At order 168 this totals **4,474 products and 4,509 additions/subtractions**, leaving 684 products and only 13 additions under the convention. Also charged separately are 64 rounding divmods, 336 clamp comparisons, up to two vote comparisons, the preceding side and identity comparisons, scalar control, shifts, masks and table reads. A $k$-term supplied sum costs $k-1$ additions. Counting comparisons as subtractions would require a different budget.

The 42-byte table brings the logical image to 1,340 bytes. The centered phase can use 1,024 control bytes, 28 × 80 B polar entries, 13 × 80 B coefficients, six endpoint lanes, twelve parity lanes, six 8 B strides, six 12 B squares and ten temporary lanes. At 320 bytes per lane this is 13,384 B. The preceding logical scratch peak of 22,896 B therefore remains sufficient with the same liveness schedule. Total logical storage is **40,963 B** with the 16,727 B bank. No physical timing or peak-memory measurement follows.

Run `python3 -IBS review/centered/check.py` to regenerate the [receipt](receipt.json). It checks pins, every order entry, exact inequalities and 228 synthetic centered identities against unbounded direct Taylor expansions. This is an arithmetic audit, without formal verification or a prospective experiment.
