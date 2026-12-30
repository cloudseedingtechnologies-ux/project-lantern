# Seven-bin centered reader | independent integer audit, revision 2

The archived 1,452 positive certificates and 68 additions give 1,520 distinct positive ticks, all their negatives and the separate exact zero. The first omitted positive integer **in this archived list** is 127. The list contains every integer from −126 to 126. This is a sufficient set for the documented mathematical policy under the assumptions below. No failure at 127 follows. The complete signed list is in [ticks_v2.json](ticks_v2.json), with query value $T/2^{149}$ for each integer T.

## Exact checks

| Check | Independent result |
|---|---:|
| Positive-tick matrices of sizes 7 and 13 | 3,040 |
| Integer entries at each of three stages | 331,360 |
| Exact strict inequalities | 30,400 |
| Modified rows with original bound ≥ 1 | 139 of 139 |
| Nonzero integer additions | 789 including 465 negative |
| Shear-rounding ties | 0 |
| Largest midpoint cost | < 0.222000903530639619 |
| Largest margin cost | < 0.998694552322185301 at 5,570,560, H10 |
| Largest modified margin cost | < 0.879009070231424396 at 59,904, G6 |

Each row cost must be strictly below 1. All comparisons use integers or rational arithmetic. The decimals enclose exact quantities, and the receipt labels floor and ceiling in units of $10^{-18}$ as `q18`. A small positive value can have enclosure [0, 1].

The positive tick digest in the archive matched sorted unsigned 19-byte big-endian ticks. The original desktop_range.json also matched the separate Sign Comparison rank/range.json byte for byte. The two zip digests in references.json match those printed in DESKTOP.md. The code uses its own arithmetic and only passive inputs. This audit did not run any archived code, another worker's implementation, bank generator or hardware implementation.

## How the independent constructions agree

Let $C_j=2^{64}/(2^{64}-j)$ and $t=|T|2^{-149}$. The midpoint test uses $(d,p,B,\lambda)=(6,4,2^{296},2^{-4450})$. The margin test uses $d=p=12$, $B=102\cdot2^{592}$ and the threshold in step 6 below. Each test seeks strict separation $|\sum_{i=0}^d h_i e^{it}|>\lambda$ for every nonzero integer vector h with $\|h\|_1\le B$. Here i indexes nodes.

Set $W(u)=\prod_{i=0}^d(u-i)^p$. For s omissions keep $G_i=W/(u-i)$ at retained nodes and add $H_j=W(u)(u-d/2)^j$ for $0\le j<s$. The midpoint test has no omissions. Write $t=a/q>0$ with odd $a$ and $q=2^k$. For each row R of degree $n$ and minimum node multiplicity $m$, set $f_R(x)=q^{n-m}t^n R(x/t)/m!$ and $F_R=\sum_{r=0}^n f_R^{(r)}$.

At node $i$ its raw integer entry is

$$
F_R(it)=\sum_{r=m}^n [v^r]R(i+v)\frac{r!}{m!}a^{n-r}q^{r-m}.
$$

The first computation multiplies the shifted linear factors and evaluates this sum by Horner. It computes $D_R$ by replacing $q$ by $2^{64}$ and taking the gcd of every term over nodes and orders. The common order factors can be pulled out of the gcd over nodes. Since $k\ge64$, each term is a multiple of $D_R$. Every actual raw entry was divided exactly. A second computation differentiates the unshifted polynomial, evaluates its derivatives on the grid and uses integer forward differences to recover the same gcd. The transformation from grid values to forward differences and its inverse are integral. Integrating these local Taylor expansions on each unit interval checks the unweighted primitive ranges for all base rows independently.

For $s$ omissions the $d+1$ retained and auxiliary polynomials are independent. Order $p-1$ at each retained node isolates its G row, and the remaining H rows have distinct degrees. Suppose a row combination of derivative sums F vanishes at each node. In $F-F'=f$, the corresponding f has order at least $p-1$ everywhere and $p$ on the omitted set. Thus F has at least $(d+1)p+s$ zeros with multiplicity, more than its degree. Both F and f vanish identically. This proves full rank. Division by positive row scalars preserves it, and the integer additions have an integer inverse because the H rows are unchanged.

Separately, exact elimination modulo $2^{31}-1$ gives nonzero determinants at the raw, normalized and final stages. The raw determinant equals the normalized determinant times the product of divisors modulo that number, and the final determinant equals the normalized determinant. These checks use the actual full integer matrices. A zero modular determinant alone would be inconclusive.

| Absolute tick | Degree | Raw determinant residue | Normalized and final residue |
|---:|---:|---:|---:|
| 113 | 6 | 973366610 | 1005798718 |
| 113 | 12 | 906568281 | 676735734 |
| 126 | 6 | 820940362 | 735251153 |
| 126 | 12 | 1010335100 | 1949467365 |

These four matrices also passed a literal repeated-differentiation test. For the negative tick the policy reverses bin order before the same positive-$t$ argument. There is no double-count of independent rank checks.

### Shared anchor and signed residual

Write $b_R=a^{n+1}/(m!D_R q^{m+1})$, $A_R=C_{12}B b_R$. Integrating $F_R-F'_R=f_R$ gives the anchor term **minus** the weighted integral of $b_R R$. For one modified row, select a single anchor at a midrange of the weighted primitive of J. The actual combined area polynomial after removing $C_{12} B$ is

$$
P=b_G J+\sum_j(z_j b_{H_j}-c_j b_G)H_j.
$$

Here $J=G_i L/L(i)$, $L=[529-16(u-6)^2]^\ell$ and $z_j$ is the nearest integer to $c_j A_G/A_{H_j}$. With $r(R)$ half the range of a primitive on $[0,d]$ and $U_R=C_{12}\lambda n!q^{n-m}/(m!D_R)$, the verified bound is

$$
U_G + A_G r(J) + \sum_j \left(|z_j| U_{H_j} + 2r(H_j)|z_j A_{H_j}-c_j A_G|\right)<1.
$$

An unchanged row uses $U_R+A_R r(R)<1$. If the separation test failed then each integer row pairing would have magnitude below one. Every pairing would vanish, contradicting full rank.

The coefficient identity $J=G+\sum c_j H_j$ is checked exactly, with the base of the multiplier factored as $(4u-1)(47-4u)$ to expose the two additional stationary points. If $R_0'=R$ and $x\le y$, integration by parts bounds the weighted increment by
$\operatorname{osc}(R_0)[e^{-ty}+\int_x^y t e^{-tu}du]\le\operatorname{osc}(R_0)$.
Continuity supplies a weighted midrange anchor for J, so its charge is half its unweighted range. Each H contribution must allow the full range from that same anchor. The auxiliary anchor values also cost $|z_j|U_{H_j}$. All roots of each original polynomial lie within $dt$ of the anchor after scaling. The derivative sum is bounded by $n!\sum (dt)^r/r!\le C_{12}n!$ before scaling, which justifies the stated U term even at a common interior anchor.

A second entry calculation works backward from this signed P. If $Q(u)$ is the normalized combined derivative sum at $tu$, then $Q-Q'/t=P/t$. Solving for coefficients from highest degree down uniquely determines Q. Its values at the nodes must equal the signed integer matrix entries. This check avoids the original shifted-factor formula. At 113, G2's original cost exceeds 85, the modified cost is below 0.023017 and its full residual contribution lies in $[2^{-71},2^{-70})$. Mutations dropping that residual, negating its sign, reversing a shear, changing a divisor or supplying a singular test matrix are all rejected.

A common anchor is essential in general. On $[0,2]$ take $P_1=2$, $P_2=2u-4$. At $t=0$, their separate primitive midranges sum to zero. Their combined primitive $u^2-2u$ at node 1 is −1 despite a half-range of 1/2. For $0<t\le2^{-64}$ each primitive and its midrange change by at most $8t$, leaving the magnitude at least $1-32t>1/2$. This elementary example tests the bounding rule independently of Hermite data.

## Transfer and limits

1. The contract assumes seven integer slopes, 1 to 65,536 legal tokens, binary masses with exponents −144 to 0, 64 finite BF16 values per token of magnitude at most one, and the documented 10% Euclidean limit. Integer masses sum to $1\le M_0\le2^{160}$, each lifted component has magnitude $\le U=2^{133}$ and each lifted vector has norm $\le V=2^{136}$. At a negative tick, bin reversal multiplies numerator and denominator by the same positive factor and preserves their ratio.
2. The documented route inequality holds at every nonzero signed tick. Reduced exponents are 78 through 149. Across signs, 450 ticks use order 164 and 2,590 use order 168. The documented degree rule is checked at all 39 table indices from 3 through 41. Actual source dispatch and table integrity are assumptions.
3. With $S=2^{4800}$, the small-series tail and the positive Horner floors cost less than 1.001 units in $S e^t$. A telescoping product bound gives errors below $2^{53}$ for powers through 6 and $2^{62}$ through 12. The proxy coordinate perturbation plus the high-limb truncation is below $2U2^{53}/S+(U+1)2^{-1600}<2^{-1465}$ using that the proxy and true mass denominators are at least the unweighted mass. The true coordinate and the clipped preliminary ratio are therefore less than half a minimum unit apart. For a preliminary nearest word the midpoint on the opposite side is at least half a unit away. Testing the adjacent pair toward the preliminary ratio suffices. The synthetic tests span 32,512 signed adjacent midpoints, each at the tie and one integer numerator unit to either side, plus two outward clips. They verify this mathematical rounding rule.
4. For midpoint sum $m$, the test coefficients $2N_{j,h}-m d_j$ have 1-norm at most $5U M_0<2^{296}$. The power error in this slack is below $G=2^{42+11+136+\lceil\log_2 M_0\rceil}\le2^{349}$. The nonidentity row separation yields true scaled slack $>2^{350}\ge2G$. Hence the computed slack exceeds G in magnitude with correct sign. A coefficientwise identity gives an exact tie at every power vector. Ties to even then determine a nearest word, including zero. The guard constants were checked at all 161 mass exponents.
5. Nearestness implies $\|Y-Z\|\le\|Y\|$. For nonempty bins put $x_j=N_j/d_j$, $w_j=d_j e^{jt}$ and $D_*=\sum_j w_j\le C_6 M_0$. Then $\sum d_j\|x_j-Z\|^2\le\sum w_j\|x_j-Z\|^2\le D_* V^2$. The last step follows by expanding about the exact weighted mean Y. For the integer polynomials $N(x)=\sum N_j x^j$, $D(x)=\sum d_j x^j$, the margin is $\|N(x)\|^2-100\|N(x)-D(x)Z\|^2$. Cauchy and the coefficient triangle inequality give margin height $\Phi\le(1+100 C_6)M_0^2 V^2<102\cdot2^{592}$. Omitting nearestness is invalid. For 65,536 identical all-ones tokens with unit masses in one bin, a proposed all-minus-ones vector gives $\Phi=399\cdot2^{592}$ and a negative margin despite a feasible all-ones vector.
6. For $b=\operatorname{bitlength}(6a)$, $M=\min(168,2\lfloor820/b\rfloor)$ and $s=\lfloor\log_2 M\rfloor$, the centered tail is bounded by $J(\Phi)=\Phi 2^{(M+1)(b-k)-s}/M!$. The geometric remainder uses $(M+1)(1-6t/(M+2))>M\ge 2^s$. The uncentered separation threshold is $2C_6J(102\cdot2^{592})$. Multiplication by $e^{-6t}$ leaves strict separation beyond twice the actual centered charge. Thus the approximation and strict vote both have the correct sign.
7. Width and saturation use the broader pre-nearest $\Phi<2^{601}$, with $bM\le1640$. Each update term sum is below $2^{2241}$. For cap $L=2^{2250}$, $2^{64}L-2^{2241}>L$. Once saturated, either sign remains fixed. Before clipping, magnitude is below $2^{2407}$ and the threshold is below $2^{2277}<2^k L$. A full Taylor expansion and independently clipped recurrence agree in 48 synthetic signed tests including ±113 and ±126. Forty nonzero examples saturate and vote strictly, and eight zero polynomials have no strict vote. The exact zero-polynomial interval is required for equality.
8. Reader-level completeness still assumes validated banks, verified coefficient image, exact signed limb operations and comparisons, faithful table and dispatch, sound earlier exits, the identity and tie branches, canonical zero delivery and the separate exact zero-tick path. The audit verifies the mathematical transfer under those assumptions. No source conformance, physical implementation, proof assistant, general query coverage, speed result, or claim for another reader follows.

## Reproduce

Linux x86-64, CPython 3.12.14, standard library, CPU 3, nice 18. Run from this directory with the extracted base and sign roots beside upstream at the paths below. The optional reference check uses the two original zip files.

```bash
umask 077
set -eo pipefail
sha256sum --check SHA256SUMS
taskset -c 3 nice -n 18 python3 -IBS signed_ticks.py ../upstream | cmp - ticks_v2.json
taskset -c 3 nice -n 18 python3 -IBS audit_rows.py ../upstream --witnesses | cmp - witnesses_v2.json
taskset -c 3 nice -n 18 python3 -IBS audit_rows.py ../upstream | cmp - row_receipt_v2.json
taskset -c 3 nice -n 18 python3 -IBS audit_transfer.py ../upstream ../desktop | cmp - transfer_receipt.json
taskset -c 3 nice -n 18 python3 -IBS challenge_assumptions.py ../upstream | cmp - challenge_receipt.json
taskset -c 3 nice -n 18 python3 -IBS inspect_references.py ../desktop/source | cmp - references.json
```

The matrix digests stream increasing odd part, increasing positive tick, degree 6 then 12. At each matrix encode vectors $(T,d)$, divisors, and all rows in retained-G then auxiliary-H order. Each vector is preceded by its length encoded like an integer. Each integer uses four bytes of unsigned big-endian byte count followed by signed big-endian two's complement of length $\lfloor(\operatorname{bitlength}(|x|)+8)/8\rfloor$. The separate signed tick digest uses a sorted compact JSON array including zero. Stored digests allow exact replay without retaining gigabytes of expanded data.

The first checkpoint contains the shorter calculation without global-polynomial recomposition. Revision 2 adds that test, independent finite-difference divisors and integral cross-checks. The two passes produced identical matrix digests and cost maxima in 64.289 and 130.773 elapsed seconds respectively. Timing files measure these offline audits on the shared host. The next independent task is conformance checking of the actual centered source and coefficient image against the assumptions above.
