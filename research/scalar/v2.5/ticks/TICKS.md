# Seven bins | A discrete anchor for the centered reader

Private research note, 28 December 2026. This calculation concerns Desktop's seven-bin centered BF16 reader at inclusive relative error 1/10. It is separate from GPU measurements and scalar-key panels. The new work changes the offline proof only.

| Sufficient list | Signed ticks with zero | Contiguous interval | ±127 | ±131 |
|---|---:|---:|---|---|
| Prior Astra 2.4 | 3,041 | −126 to 126 | open | open |
| Carbon addition | 3,043 | −130 to 130 | covered | open |
| Discrete anchor | **3,939** | **−172 to 172** | covered | covered |

All 449 new positive ticks relative to 2.4 pass the two independent finite calculations. This includes tick 127, so the gain over Carbon is 448 positive or 896 signed ticks. The rest of the list beyond the contiguous interval is scattered. These are sufficient all-bank guarantees conditional on Desktop’s earlier reader lemmas, the accuracy of the prior list and the proof below. The count does not measure delivery frequency. No formal kernel review or external custody.

## Review of Carbon's claim

Source receipt SHA-256 a5a54f64c908e8f1f4fead48f0e7babfec3693d90cd63012df4ae9db19af05a0 from [the original swarm](private-source-omitted). We took the 13×13 integer matrix from that receipt and rebuilt the polynomials directly from the stated roots. The 151 through 163 degree chain has the required common multiplicities. The matrix is unit triangular after simultaneous ordering of the helper rows first. We divided all 169 margin entries exactly, checked rank after the integer changes at two primes, and reproduced the maximum 23,313-bit entry. Direct conversion on 24 half intervals gave the original Bernstein upper bound **0.191109660054** rounded up, below one. The midpoint upper bound is below 4.711 × 10⁻²⁹.

Our first improvement needs no new matrix. The same Carbon matrix at 127 gives a largest margin bound of **0.033380780971** using the node test below. A second improvement chooses integer row additions by interpolating cell integrals. With that change and a new degree chain the largest row bound at 131 is **below 5 × 10⁻²²**. These numbers measure proof slack, not relative output error. The new method bypasses the uniform single-row family. We did not need or verify the separate Farkas obstruction.

## Proof of the discrete test

Use positive orientation after reflecting slopes. Write $t=|T|2^{-149}=a/q$, $a$ odd, $q=2^k$ and $0<t\le 2^{-64}$. We seek to exclude
$$0\ne h\in\mathbb Z^{d+1},\qquad \|h\|_1\le B,\qquad \left|\sum_{j=0}^d h_j e^{jt}\right|\le \lambda .$$
For a monic integer polynomial $R_i$ of degree $n_i$ with all roots in $\{0,\dots,d\}$ and minimum node multiplicity $m_i$, suppress subscripts and define
$$ D=\gcd_{j,r\ge m}\left\{|[v^r]R(j+v)| (r!/m!)a^{n-r}2^{64(r-m)}\right\},\qquad
 f(x)=q^{n-m}t^nR(x/t)/(D m!),\qquad F=\sum_{r=0}^n f^{(r)} .$$
In the gcd take every node $0\le j\le d$ and $m\le r\le n$. Substitution gives integer $F(jt)$ because $k\ge64$. Put $C_d=2^{64}/(2^{64}-d)$ and
$$A_i=\frac{C_{12} B a^{n_i+1}}{D_i m_i!q^{m_i+1}},\qquad U_i=\frac{C_{12}\lambda n_i! q^{n_i-m_i}}{D_i m_i!}.$$
At any $\rho\in[0,d]$ every root of $t^nR(x/t)$ is within $dt$ of $\rho t$, hence the sum of absolute derivatives is at most $n!\sum_{\ell=0}^n(dt)^\ell/\ell!\le C_{12} n!$ before scaling.

For a **whole** transformed row $z\in\mathbb Z^{d+1}$, put
$$P_z(u)=\sum_i z_i A_iR_i(u),\quad W_z(x)=\int_0^x e^{-tu}P_z(u)\,du,\quad V_z(x)=\int_0^x P_z(u)\,du.$$
Choose a single $\rho$ satisfying
$$W_z(\rho)=\frac{\max_{0\le j\le d}W_z(j)+\min_{0\le j\le d}W_z(j)}2,\qquad j\ \text{integer}.$$
Continuity supplies this anchor between the two extremizing nodes. Use this **same anchor for every term and every node in the row**. Different rows may use different anchors. Integrating $F-F'=f$ gives exactly
$$e^{jt-\rho t}\sum_i z_i F_i(\rho t)-\sum_i z_i F_i(jt)
=\frac{e^{jt}}{C_{12}B}\left[W_z(j)-W_z(\rho)\right].$$
Pair this with h. The first term costs at most $\sum_i |z_i|U_i$ since the derivative estimate already bounds $F_i(\rho t)$ and $e^{-\rho t}\le1$. For the right side use $e^{jt}\le C_{12}$ and the one-norm bound on h. The area cost is at most half the span of **only the node values** of W. Interior overshoot is irrelevant.

Write $c_{i,j}=\int_j^{j+1}R_i(u)\,du$. No base polynomial changes sign inside a cell. Therefore, with $0\le1-e^{-tu}\le dt$,
$$\max_j|W_z(j)-V_z(j)|\le E_z=dt\sum_i|z_i|A_i\sum_{j=0}^{d-1}|c_{i,j}|.$$
Half the node span changes by at most $E_z$. The integer pairing vanishes whenever
$$ \sum_i|z_i|U_i+\frac{\max_jV_z(j)-\min_jV_z(j)}2+E_z<1.$$
Checking all rows and verifying full rank forces $h=0$, a contradiction. Each nonzero modular determinant suffices for rank over the rationals. For the unsheared midpoint rows, use the unweighted half span directly. Their unweighted primitive attains its extrema at nodes. Integration by parts bounds any difference of its weighted primitive by the full unweighted span, since the positive weights over an interval $[l,r]$ total $e^{-tl}\le1$.

The separate second.py computation replaces the primitive by that of $(1-tu)P_z(u)$ and charges $(dt)^2/2$ times the same absolute base areas, using $0\le e^{-x}-1+x\le x^2/2$ for $x\ge0$. It checks both midpoint and margin with this rule. It rebuilds the base coefficients as polynomials at zero and evaluates primitives and derivatives at every node. The first implementation instead multiplies shifted factors within each cell.

## Constructing the new rows

Use the degree-6 midpoint problem with seven base polynomials $\prod_{j=0}^6(u-j)^4/(u-i)$. For the margin use $d=12$, $W_p=\prod_{i=0}^{12}(u-i)^p$. For $(H,p)=(6,12)$ or $(10,11)$ take the ordered nodes $(0,4,8,12,2,10,6,1,11,3)$. The 13 rows are

1. $W_p$ divided by the product of the first s node factors for $s=H,H-1,\ldots,5$.
2. $W_p$ divided by the first four factors, multiplied by $(u-6)^j$ for $j=0,1,2,3$.
3. The helpers $W_p(u-6)^j$ for $0\le j<13-H$, where multiplication is meant.

Use the first basis for odd parts through 169 and the second starting at 171. Their degrees are 150–162 and 133–145. The Carbon basis is the same formula with $(H,p)=(5,12)$.

Process helpers first, then low rows. Eliminate cell integrals over the rationals, choosing the largest absolute remaining cell as each pivot. A zero residual contributes no pivot. In reverse order of the earlier pivots, round the scaled coefficients to integers while compensating along those earlier rational rows. The resulting matrix is unit triangular in processing order. The construction is a search heuristic. Every saved integer row is checked by direct substitution regardless of how it was chosen. The search tries odd parts through 255 and $k=149$ down to 86, skipping prior certified ticks and stopping at the first unsuccessful candidate for that odd part. No optimality or monotonicity assumption is used.

## Transfer and checks

The added positive ticks have $11\le a\le255$, $100\le k\le149$, maximum $T=6192449487634432<2^{85}$. The small route accepts all since $6a<2^{41}$. Write $b=\operatorname{bitlength}(6a)$, $M=\min(168,2\lfloor820/b\rfloor)$, giving 168, 164 or 148 as in the reader. The physical tests call the reader's route and verify its order for both signs of each added tick.

* Apply the seven midpoint tests first with $B=2^{296}$ and $\lambda=2^{-4450}$. A coordinate comparison has height at most $5\cdot 2^{133+160}<B$. With the reader's 4,800-bit interval and inherited guard bound $2^{349}$, the scaled separation exceeds $2^{350}$. Identical midpoint forms use the parent's ties-to-even rule.
* Only after nearestness use $B=102\cdot2^{592}$ and $\lambda=2 B C_6(2^b/q)^{M+1}/(M!2^{\lfloor\log_2 M\rfloor})$. The nearest-proposal height bound is $(1+100C_6)2^{592}<B$ from the parent's variance estimate. Removing the centering factor loses at most $C_6$. Thus separation is more than twice the guard on the centered series, enough for both the Taylor remainder and the strict decision. An identically zero margin uses the exact path. The underlying gate remains $100\|y-z\|^2\le\|y\|^2$.
* Check $Mb\le1640$, $\Phi<2^{601}$, hence each added term has magnitude below $2^{2241}$. A clipped magnitude $2^{2250}$ stays clipped with fixed sign thereafter since $2^{64+2250}-2^{2241}>2^{2250}$. The largest preclip bound is $168\cdot2^{2250+149}+2^{2241}<2^{2407}$ inside signed 2,560-bit lanes. The threshold is below $2^{601+1640+11}$, smaller than the final saturated magnitude. This supplements the inherited legal-bank, interval construction, midpoint selection, margin representation, exact-path and other dispatch lemmas. The code proves finite inequalities and checks example outputs. It does not formally verify the entire reader.

All 8,980 added inequalities and 898 post-addition ranks pass each calculation. The first uses 1,000,000,007 and the second 998,244,353. Maximum margin test ≤0.853484679198. Maximum midpoint test ≤0.336418051436. In the first check 2,398 integer matrix entries for the 11 missing positive ticks below 173 also undergo exact division. A singular row, loss of the shear at 131 and the first failed basis at 173 were all rejected. The same degree 133–145 proposal at 173 has a computed bound above $7\cdot10^{16}$. This is a gap in this inequality only.

Four designed legal streams per added signed tick gave 3,592/3,592 matching reference results and words, 2,694 YES and 898 NO. Eight controls at ±173 passed separately. These are reused test shapes and include the eight observations at ±127. They supply no independent sampling claim.

## Reproduce

From this directory with CPython 3.12.16, standard library only, use

    python3 -IBS ticks.py | cmp - result.json
    python3 -IBS second.py | cmp - second.json
    python3 -IBS ticks.py --find | cmp - panel.json

The first two check supplied witnesses. The third repeats discovery. prior.json contains the inherited positive list, pinned at e8ec5347…4182, and Carbon's matrix. panel.json carries the full new coefficients, route and stop records. Entries have fields T, a, k, H, p, row order and Z. New positive list SHA-256 e0b88d3011bc2d7526e96ed2e68390293a7642d83d34b58276cd8d454f1ec2b5 uses ascending unsigned 19-byte big-endian ticks. Reproducing old guarantees from scratch requires the prior proof packages.

Optional physical replay uses the [Desktop Seven Bins v1.0.0 private archive](private-source-omitted), SHA-256 bd4ae4e14d2de4416adb3175d3962d29f52c0fbd3a4c82b1bfec2ff656d34d08. Set BASE to its extracted root. The adapter checks the pinned manifest, then invokes the original reader and reference.

    python3 -IBS physical.py "$BASE" | cmp - physical.json

All checks use the same host and inherited problem definitions. Further work should independently verify the weighted-node transfer, the previous dispatch lemmas and the change of order at odd part 171.
