# Independent audit of the experimental small-tick series

I reviewed `scripts/series.py` at SHA-256 `25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f`, the combined image and imported arithmetic. This is a mathematical review with exact checks, without a candidate execution or inspection of challenge data. It assumes the validated model and complete verified image from the [4,800-bit analysis](../wide/README.md). It applies to the separate experimental source only.

Let $\eta$ be the smallest attainable relative BF16 error for a nonzero target. Each row gives **sufficient** gaps for YES when $\eta\le1/10-h_+$ and NO when $\eta\ge1/10+h_-$. The actual limit is exactly $1/10$, including equality.

| Applicable cases | $h_+$ | $h_-$ |
|---|---:|---:|
| All inputs, retaining the earlier guarantee | $6\cdot2^{-4464}$ | $6\cdot2^{-4464}$ |
| Selected small ticks | $2^{-4665}$ | $2^{-4466}$ |
| Selected small ticks with the nearest flag true | $2^{-4984}$ | $2^{-4984}$ |

These bounds permit HOLD closer to the boundary. An OPEN interval can coexist with a sound series verdict. The series alone proves the sign for one proposal. Strict failure can justify infeasibility only with a nearest proof or another valid exclusion certificate.

## Preselection and power bounds

The code selects the small branch solely from the tick. It requires $0<t=|T|/2^{149}=a/2^k\le2^{-64}$ in lowest terms, with $a$ odd and $1\le a<2^{16}$. Thus $64\le k\le149$, $\ell=\mathrm{bitlength}(12a)\le20$ and $k-\ell\ge60$, since $12a\le12\cdot2^{k-64}<2^{k-60}$. Other ticks call the unchanged wide reader. There is one proposal and no retry.

Use $S=2^{4800}$, $U=2^{133}$, $V=8U$, $\alpha=V/S=2^{-4664}$ and $\xi=V^2 2^{64}/S=2^{-4464}$. The direct coefficients are $C_i=\lfloor S/i!\rfloor$. **$C_{73}$ is nonzero.** The direct image correctly stores all 4,456 bits of $C_{72}$ in 560 bytes, decoded as a 300-byte low digit and a 260-byte high digit. The 71 one-byte remainders reconstruct the remaining coefficients by $C_i=(i+1)C_{i+1}+r_i$.

The omitted exponential tail costs less than $2St^{73}/73!<2^{-221}$ ticks. The coefficient floors lose at most $t/(1-t)$ and the Horner floors at most $1/(1-t)$, since a loss at depth $j$ carries multiplier $t^j$. Therefore $0\le S\exp(t)-L_1<1.001$. The same carried convolutions as before produce $L_j$ through 12. This is strictly within the wide proof's bounds. Every preexisting sign route and the zero-target argument remain valid.

For $j\le6$ the relative deficits are below $(1.001j+j-1)/S<12/S$ for $j>0$, and zero at $j=0$. As in the earlier weighted mean argument, centering the deficits bounds the mean absolute deviation by half their range. The normalized vector perturbation and its coordinatewise counterpart satisfy
\[
 \|\widehat Y-Y\|_2<6.01\alpha,\qquad
 \|\widehat Y-Y\|_\infty<6.01U/S.
\]
The second bound follows by applying exactly the same argument to a single coordinate.

## Exact series, safe saturation and tail

Let $F(X)=\sum_{j=0}^{12}f_j X^j=\|N(X)\|^2-100\|N(X)-D(X)Z\|^2$ and $\Phi=\sum|f_j|<2^{601}$. For $X=\exp(t)$ let $A_m$ be the degree-$m$ Taylor sum of $\sum_j f_j\exp(jt)$ in $t$. Define $s_m=m!\,2^{km}A_m$. Directly,
\[
 s_0=\sum f_j,\qquad
 s_m=m2^k s_{m-1}+\sum_{j=1}^{12}f_j(ja)^m.
\]
The update sum has absolute value at most $\Phi(12a)^m<2^{2201}$ for $1\le m\le80$. Once an exact state reaches magnitude $C=2^{2250}$, the next exact state has the same sign and magnitude at least $2^{64}C-2^{2201}>C$. This remains true if the preceding state was clipped to $\pm C$. By induction the stored state is exactly $\operatorname{clip}(s_m,-C,C)$. The final threshold $\Phi 2^{81\ell-6}$ is below $2^{2215}$, less than $2^k C$. Clipping leaves both threshold comparisons unchanged.

The omitted terms after degree 80 have successive absolute ratios at most $12t/82$. It follows that
\[
 80!\,2^{81k}|F(X)-A_{80}|
 \le\frac{\Phi(12a)^{81}}{81(1-12t/82)}
 \le \Phi\,2^{81\ell-6},
\]
since $1/[81(1-12t/82)]<1/64$. The strict sign comparisons on the shifted clipped state are therefore sound. An exact equality never needs to be decided by a strict comparison.

In original polynomial units the comparison radius is
\[
 J=\Phi\,2^{81(\ell-k)-6}/80!\le\Phi\,2^{-5260}
\]
using $80!>2^{394}$. Whenever $|F(X)|>2J$, the series vote is the correct strict sign.

## Sufficient margins

Write $y=\|Y\|$, $g=\|Z\|$, $\rho=\|Y-Z\|/y$, $D=D(X)$. The zero-proposal branch is already proved in the wide review. For $g>0$, $y>0.49$ by comparison with a zero competitor. The exact margin divided by $D^2y^2$ is $1-100\rho^2$.

**If nearestness is proved**, $\rho=\eta$. For $\rho\le0.101$, the wide coefficient bound gives $\Phi<121 V^2 D^2 y^2$. Thus $2J/(D^2y^2)<2^{-4980}$. A gap $h=2^{-4984}$ produces normalized margin magnitude at least $h(20-100h)>2^{-4980}$. For $\rho>0.101$ the existing coarse negative margin proof suffices.

**YES without the flag.** Suppose $\eta\le0.1-\alpha/2$. Feasibility gives $y\ge10/11$, and optimality at $\widehat Y$ yields $\rho\le\eta+2\|\widehat Y-Y\|/y<0.101$. For any nearest vector $Z_*$ at $Y$, let $\Delta=Z-Z_*$. Then $\|\Delta\|_2<0.201y$. All entries of $\Delta$ are integers in minimum units, hence $\|\Delta\|_1\le\|\Delta\|_2^2$. Subtract the squared errors at $Y$ using optimality at $\widehat Y$ to obtain
\[
 \rho^2-\eta^2\le
 \frac{2\|\widehat Y-Y\|_\infty\|\Delta\|_1}{y^2}
 < 2(6.01/8)\,0.201^2\,\alpha<0.061\alpha .
\]
The resulting normalized margin exceeds $3\alpha>2^{-4980}$. The series can certify accuracy without a nearest flag.

**NO without assuming the flag.** Let $\eta\ge0.1+\xi/4$. For $\rho>0.101$ the original coarse interval proof suffices. Otherwise, if $y<4.9$, each coordinate is within $0.101\cdot4.9=0.4949$ of its proposed word. The tested midpoint is adjacent to that word and BF16 spacing is at least one. Therefore the proxy slack exceeds $0.01 S\widehat D$, much larger than the guard, at most $2^{349}$. The nearest flag must pass and the preceding series guarantee applies.

When $y\ge4.9$ and $\rho\le0.101$ use $g\le1.101y$. The wide review's weighted endpoint discrepancy in normalized units is bounded by
\[
 \xi(1+13\cdot2^{-22})
 \left(\frac{99}{4.9^2}+\frac{200\cdot1.101}{4.9V}+\frac{100\cdot1.101^2}{V^2}\right)<4.13\xi .
\]
The normalized distance penalty is below $0.01\xi$. The true negative magnitude is at least $5\xi$, so the distance route already proves NO.

## Resources and checks

* The seed and coefficient operations stay within the preceding Horner width bound. Series digits and all partial sums are below $2^{2201}$ in magnitude. The largest update before clipping is bounded by $80\cdot2^{2250+149}+2^{2201}<2^{2406}$. The final shifted state is at most $2^{2399}$. Every individual signed magnitude fits the 2,559-bit allowance.
* Following the [wide ledger](../wide/COST.md), replace its 1,194 front-end products and 1,277 additions by 286/357 in direct Horner and 176/165 for eleven convolutions. Charge twelve products for the precomputed $ja$, plus $80\cdot13$ products for updates, two separate 12-add sums for $\Phi$ and $s_0$, and $80\cdot12$ additions for the recurrences. The small branch totals **4,338 products and 4,455 additions/subtractions**, including carries. This leaves 820 and 67 respectively. There are also 64 rounding divmods, **160 clamp comparisons**, up to two final vote comparisons, the prior signed and identity comparisons, and scalar routing, shifts, masks and control operations. These are logical costs.
* After the interval and translated signs, the powers can be released. The series phase can use the 1,024-byte control reservation, 28 × 80 B polar entries, 13 × 80 B coefficients, six 320 B endpoint lanes, twelve 320 B iterates, twelve 4 B strides and ten other 320 B temporaries. This totals 13,312 B. Even retaining the two large proof values across pivots adds only 640 B to the earlier 20,784 B pivot phase. The previous 22,896 B peak scratch schedule still suffices. With 1,298 B of combined ROM and 16,727 B of bank state the total is **40,921 logical bytes**. No physical memory or throughput measurement follows.
* Run `python3 -IBS review/series/check.py`. The [receipt](receipt.json) records source pins, direct image reconstruction, 32,768 odd numerators and comparison against unclipped, fully expanded Taylor sums for 195 synthetic polynomial identities. This is a derivation with independent arithmetic checks, without formal program verification or a new untouched trial.
