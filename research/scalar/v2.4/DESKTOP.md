# Lantern • 136 additional signed query ticks by changing the proof basis

**28 December 2026 · independent research draft · exact tolerance 1/10**

For Desktop's centered verifier I obtain **3,041 sufficient signed ticks** including zero. The contiguous region grows from ±112 to **±126**. These are integer ticks T representing queries T / 2^149. Every old tick stays on the list. The proof changes no reader instruction, storage or division. It relies on the parent's legal bank, route, width, rounding and saturation lemmas. The count is neither a success rate nor a general flat inference result. It does not transfer to arbitrary keys or the cross-page tree.

| List | Positive ticks | Signed with zero | Exact row inequalities | Full-rank matrices |
|---|---:|---:|---:|---:|
| Desktop reconstructed | 1,452 | 2,905 | 29,040 | 2,904 |
| With integer row additions | 1,520 | 3,041 | 30,400 | 3,040 |

## Why the extra ticks work

The trick is to damp the large end lobes of a difficult row by adding integer multiples of other equations before bounding the error. Exact integer pairings and full rank survive. Only the proof computation uses these large integers.

Use the notation of Desktop Sign Comparison, rank/README.md. Write \(t=a/q=|T|2^{-149},\ q=2^k,\ a\) odd and \(0<t\le 2^{-64}\). For degree \(d\) and multiplicity \(p\) take
\[
 W=\prod_{i=0}^d(u-i)^p,\quad G_i=W/(u-i),\quad H_j=W(u-d/2)^j .
\]
Here \(H_j\) denotes W multiplied by the jth power. Delete s standard rows and include \(H_0,\ldots,H_{s-1}\). A row R has degree n and minimum multiplicity m. Define
\[
 D_R=\gcd_{0\le i\le d,\ m\le r\le n}
 \left(|[v^r]R(i+v)|\, (r!/m!) a^{n-r}2^{64(r-m)}\right),\quad
 f_R(x)=q^{n-m}t^nR(x/t)/m!,\quad F_R=\sum_{r=0}^n f_R^{(r)}.
\]
Then \(F_R(it)/D_R\) is integral by direct expansion. The unsheared rows have full rank by the parent's multiplicity argument. The checker also proves nonsingularity for each unscaled matrix modulo 1,000,000,007, then uses nonzero rational row scaling.

For nonzero integer h with \(\|h\|_1\le B\), suppose \(|\sum_i h_i e^{it}|\le\lambda\) (i here is a node index). For \(C_j=2^{64}/(2^{64}-j)\), put
\[
 A_R=\frac{C_{12}B a^{n+1}}{m!D_Rq^{m+1}},\qquad
 U_R=\frac{C_{12}\lambda n!q^{n-m}}{m!D_R}.
\]
Let \(r(R)\) be half the range of the primitive of R on [0,d]. The weighted primitive of \(e^{-tu}R(u)\) has range at most \(2r(R)\) by integration by parts. At a weighted midrange anchor, integrating \(F_R-F_R'=f_R\) shows the integer pairing has absolute value at most \(U_R+A_Rr(R)\). Indeed the anchor derivative sum is bounded using all roots in [0,d], by \(n!\sum_l(dt)^l/l!\le C_{12}n!\) before scaling. At an arbitrary anchor the area charge is at most twice as large.

For midpoint rows keep \(d=6,p=4,s=0,B=2^{296},\lambda=2^{-4450}\). First establish nearestness including the exact tie rule. Only then use the tighter margin parameters \(d=p=12,B=102\cdot2^{592}, b=\operatorname{bitlength}(6a), M=\min(168,2\lfloor820/b\rfloor)\) and
\[
 \lambda=\frac{2B C_6}{M!2^{\lfloor\log_2M\rfloor}}\left(\frac{2^b}q\right)^{M+1}.
\]

**New step.** For selected retained \(G=G_i\) take \(1\le l\le3,\ 2l\le s\). Define
\[
 L=[529-16(u-6)^2]^l,\quad J=G L/L(i)=G+\sum_{j<2l} c_jH_j,\quad
 c_j=[v^j]\frac{L(6+v)-L(i)}{L(i)(6+v-i)}.
\]
Add \(z_j=\operatorname{round}(c_j A_G/A_{H_j})\) times the normalized integer equation for \(H_j\) to the equation for G. Auxiliary rows remain untouched so this operation is reversible over the integers. Integrate **every term of this one row from the same anchor**, chosen at the midrange of J's weighted primitive. The combined area polynomial is \(A_GJ+\sum_j(z_jA_{H_j}-c_jA_G)H_j\). The correct sufficient test is therefore
\[
 U_G+A_G r(J)+\sum_j\left(|z_j|U_{H_j}
       +2r(H_j)|z_j A_{H_j}-c_j A_G|\right)<1 .
\]
This pays for both the multiplied anchor values and the full residual ranges. The primitive extrema of J occur among integer nodes and \(1/4,47/4\), so every bound uses exact rationals. If all rows pass, every integer pairing would vanish, contrary to full rank. Hence the required strict separation holds. Identically zero tests and T=0 use Desktop's exact path. Slope reflection covers negative ticks.

Example at T=113, delete nodes 0,1,3,5,6,7,9,11 and use l=3 at nodes 2 and 10. Search tried odd a through 255 and k descending from 149 to 86, stopping after the first unsuccessful new basis for each a. The search is heuristic. Each listed certificate is checked separately. **±127 lie outside the list and all eight controls there passed.** There is no failure or optimality claim at the boundary.

## Physical checks and independent scope

* Four post-hoc banks per new signed tick gave **544/544** matching decisions and words, 408 YES and 136 NO. For a signed integer vector Z and a pairwise rotation U perpendicular to Z, form \(Y=10Z/11+\delta V\) in subnormal units with \(\delta=(r-1)^6/(11\sum_{j=0}^6 r^j),r=e^{T/2^{149}}\). V=Z moves inward, V=0 gives equality, and V=U gives margin \(-99\delta^2\|U\|^2\), a twelfth-order exclusion. A fourth bank tests 64 simultaneous even-rounding ties at exact 10%. The new generator checks these predictions against the parent reader and its reference. These are designed controls.
* Directly exercised the supplement's integral implementation on the 12 historical exclusions recovered from HOLD (10 after_D, two pairs) and 120 pressure banks (61 direct, 59 mixed). All **132 returned NO** with nearestness. This uses Desktop's reader code. The centered reader also handled those 12. No claim of incremental YES. The four paired margin resolutions on F concerned an offline reviewer. They require nearestness, a nonempty set with \(Z_i=0, |Z_j|=1, 99(Z_jN_j-\sigma_iN_i)=D\), a check of **all 13 coefficients** of \(2F_Z=-99\sum_i(D-2\sigma_iN_i)^2\), and certified individual slacks. One strict slack excludes every vector. All zero gives equality. Pair detection alone is insufficient.
* The independent integer state count gives more than \(143.432503\cdot2^{131072}\) distinguishable states, hence **131,080 bits or 16,385 whole bytes**, conditional on Desktop's separation construction. Deterministic one pass, arbitrary order, delayed query, no reread, all retained channels charged, mandatory YES for nonzero targets with optimal error at most \(1/10-2^{-1059}\), no infeasible YES. This rechecks the count, not a complete formal verification of distinguishability. The 16,445-byte offline frame covers a different algebraic state space. The 60-byte difference is not an established online gap.

## Reproduce

[Private Desktop originals](private-source-omitted). Both external pins, sidecars and all 422 + 132 internal entries matched. CPython 3.12.16, CPU only. Base quick replay passed 31 subprocesses, supplement full replay passed 23 stages. Did not rerun the base full history or three optional historical passes. No native or hardware qualification.

* Lantern-Desktop-Seven-Bins-v1.0.0.zip — bd4ae4e14d2de4416adb3175d3962d29f52c0fbd3a4c82b1bfec2ff656d34d08
* Lantern-Desktop-Sign-Comparison-v1.0.0.zip — bc72f74f802aef89e18c80500a39323a51650389df558a32b7ca24494f2f6459

From the kit folder, set B and S to the extracted absolute package roots. Use fresh output directories. The first check needs only the included copy of rank/range.json. Compare each JSON stdout to the corresponding saved JSON, using desktop_result.json for the first.

    python3 -IBS desktop_check.py
    python3 -IBS desktop_physical.py "$B"
    python3 -IBS desktop_signs.py "$B" "$S"
    python3 -IBS "$B/replay.py" replay-base --quick
    python3 -IBS "$S/verify.py" "$B" replay-sign --full

Independent next test: rebuild these row additions directly as integer matrices, verify the common-anchor residual estimate and transfer bounds, then try a different multiplier or basis at 127. Preserve the original centered reader and the list above as controls.
