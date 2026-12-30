# Independent arithmetic review for two normalized votes

**Conditional result.** The first proposal reproduces every original Quartz midpoint BF16 word. For nonzero targets, the first vote excludes all vectors at scale codes \(c\le-2\) and delivers at \(c\ge5\). Thus the proposed screen \([-2,5]\) is sufficient. The narrower \([-1,4]\) also works, and legal examples require both endpoints. With a correctly selected second record, a sufficient absolute gap from the optimal 10% error is
\[
 |\eta-0.1|\ \ge\ 7.262\,2^{-F}.
\]
The simpler binary gaps are \(2^{-323},2^{-245},2^{-189},2^{-21}\) for \(F=326,248,192,24\), respectively. The last protects all four tiers. The same formula covers the optional Prism computation for every integer \(24\le F\le326\).

**Decision preservation.** Any route that supplies \(F\ge109\) on each remaining HOLD preserves every completed conclusive Quartz verdict. The 24-bit route can lose both feasible and impossible decisions. The two explicit pairs below each have 50 addresses at which the stored fields agree across opposite feasibility verdicts.

Assume legal 2,048-row inputs, exact arithmetic with the stated floors, correct ROM, correctly sealed and matched records, and the original exact projected-zero test. Both votes use the original inclusive rectangle gate, strict exclusion and tiny exclusion, with sufficient budget to complete the selected route. Every first HOLD in the screen must have the promised fallback for the universal guarantee. These are proofs for the mathematical design. The controls use no candidate or challenge files. They establish no claim about implementation, packet selection, metering or operating speeds.

## Coordinates and the first enclosure

Let \(C=2^{126}\), \(X_i=CN_i/D\), \(r=\|X\|_\infty\), \(m=\|X\|_2\). The units of \(X\) are the least positive BF16 subnormal. The true physical output is \(X/2^{133}\). Throughout, \(D,N\) use the same scale, initially \(B=2^{344}\). Write \(D_b,N_b\) for the original Quartz integer centers, \(t,p\) for their drops, and \(c=p-t+125\). From the [Quartz proof](../quartz_math/REVIEW.md),
\[
 D>D_*={2048B\over55},\qquad E_D=56\cdot2048\cdot2^{110}+1,\qquad
 E_N=56\cdot262144\cdot2^{110}+1.
\]
Put \(e=E_D/D_*<2^{-222}\), \(f=CE_N/D_*<2^{-89}\).

For decoded endpoints let \(u_i\) be \(C(N_{i,l}+N_{i,h})/(D_l+D_h)\), clipped to \([-2^{133},2^{133}]\). Equivalently the proposed first center before jamming is \(16u_i\). Relative to \(D\), mass midpoint error is at most \(a=e+(1+e)2^{-40}\). Relative to \(D\max(r,1)\), midpoint error in \(CN_i\) is at most \(b=f+(1+f)2^{-39}\). Indeed the half bin widths before adding the center error are bounded by \(2^{-40}D_b\) and \(2^{-39}\max_i |N_{b,i}|\) respectively. At zero drop the integral center has zero bin width. An exact zero mask removes that lane's midpoint error. Clipping cannot increase error, so
\[
 \|u-X\|_\infty\le {a+b\over 1-a}\max(r,1)<\rho\max(r,1),\qquad \rho=2^{-38}.
\]

Let \(h_i=2^{\max(0,\lfloor\log_2|16u_i|\rfloor-11)}\), with step one at zero, and \(H=\max_i h_i\). Jam the absolute quotient to odd on an inexact division, keeping the sign. Then \(|J_i-16u_i|<h_i\). Since \(16\|u\|_\infty<4096H\), one has \(16\max(r,1)\le4096H/(1-\rho)\). Consequently
\[
 \|J-16X\|_\infty<(1+2^{-24})H<2H .
\]
Use a **common** radius \(2H\). The control with a saturated lane and a small thirteenth difference in another lane misses the true second coordinate if each radius uses its own step. The common Quartz shift causes this discrepancy.

For either vote write \(K\) for the integer scale, \(M_i\) for the stored center and \(R_i\) for its radius. Use \(K=16,M=J,R_i=2H\) initially. Exact masked zeros can have zero radius. The normalized box \(D'=2^{133}K,\ N'_i=128(M_i\pm R_i)\) encloses the true **ratio** because \(CN'_i/D'=(M_i\pm R_i)/K\). It need not contain the original unnormalized sums. At a true vector zero retain the exact zero vote.

## Midpoint rounding

In the units of \(16X\), BF16 spacing below \(4096\) is 16. On a binade beginning at \(2^j\) for \(j\ge12\), spacing is \(2^{j-7}\). Every BF16 decision midpoint in the current binade is therefore an even multiple of the jam step. An inexact jam chooses an odd lattice point less than one step away and cannot reach or cross such a midpoint. An exact grid value is unchanged. Jamming stays in the same binade when the step exceeds one, and magnitudes below one remain below the first BF16 midpoint. This also covers the endpoint clipped to \(2^{137}\).

Thus nearest-even at the jammed midpoint reproduces the original Quartz midpoint proposal, including ties. The [frozen nearest function](../input/old/numeric.py) canonicalizes both signs of a rounded zero to word 0. Equality here concerns the first proposals. A second proposal may change. Even the original Quartz proposal can differ from tie-even on the *true* mean. At one constant key with signed sums \(257,-259,0,0\), exact rounding gives \(256,-260\) in units of \(2^{115}\) least subnormals, while Quartz and the jam give \(258,-258\).

## Which scale codes require the second vote

* **Low codes.** The mass midpoint sum is \((2q_D+1)2^t-1>2^{40+t}\). Each signed numerator midpoint sum has magnitude at most \(2^{40+p}\), using the signed 40-bit floor quotient. Hence \(|16u_i|<2^{c+5}\). At \(c\le-2\), \(H=1\) and \(\max|J_i|\le7\). Up to 6 the upper endpoints are at most 8 in magnitude, so tiny exclusion holds for a known nonzero target. At 7 that lane leaves residual at least \(7-2=5\) after the radius, while the upper norm is at most \(2(7+2)=18\). Thus the strict test fires.
* **High codes.** For \(p>0\), the bit lengths imply \(2^{c-1}<r_b=C\max |N_b|/D_b<2^{c+1}\). For \(p=0\) the upper bound still holds. At \(c\ge5\), \(m\ge r>16(1-e)-f>15\). Hence \(H/m\le\max(1/15,(1+\rho)/128)=1/15\). Ordinary BF16 rounding has relative error at most \(1/256\) on normal numbers and absolute error at most half a least unit on each subnormal coordinate. Thus \(\eta\le1/256+1/m\), where \(\eta\) is the optimal relative BF16 error.

For the positive assertion, if \(v=M/K\) is the proposal midpoint, put \(s=\|v-X\|_2+\|R\|_2/K\). The distance to the nearest admissible vector is 1-Lipschitz. Therefore the midpoint proposal has residual at most \(\eta m+s\) at every box point, whose norm is at least \(m-s\). For the high codes
\[
 \eta+1.1s/m\le1/256+1/15+1.1(3+2^{-24})/120 <0.1 .
\]
This proves delivery. At \(c\le5\) all jam steps equal one. The screen locates possible HOLDs, and by itself does not classify them.

## Second vote and errors

Now \(Q=2^{480}\) scales \(D,N\). Reconstruct \(W(t)\) from the downward floors of \(Q\exp(t/512)\) at \(-2048\) and the twelve positive powers of two through 2048. Start at the negative initializer for \(t<0\) with residual tick \(t+2048\), otherwise start at \(Q\) with residual \(t\). Multiply low bit first and floor after each division by \(Q\).

Every exact exponential prefix exceeds \(1/55\). Each positive factor is at least one. A factor floor contributes less than \(1/Q\) relative loss and a truncation less than \(55/Q\) relative to the new exact prefix. These upper losses add by expanding the product of nonnegative downward approximations. The initializer costs less than \(55/Q\), and there are at most eleven positive factors. Thus the reconstructed weights lose less than \(671/Q\) in relative terms. The 13 unsigned 61-byte entries use 793 bytes, bringing the specified ROM to 69,643 of 69,649 bytes.

For direct sums \(T=\sum W,\ V=\sum vW\), mass loss relative to \(D\) is below \(671/Q\). The true mean is a convex combination of the reconstructed mean and the mean of the lost mass. Each coordinate of either mean in least units has magnitude at most \(2^{133}\), so
\[
 |X_i-CV_i/T|\le 671\cdot 2^{134}/Q.
\]
This argument tolerates arbitrary signed cancellation.

**Optional Prism variant.** Use \(W(ax)W(by)\), accumulate the full sums including signed ticks, then floor each total once after division by \(Q\). Each product loses less than \(1342/Q\) relatively. Since \(D>37Q\), the final floors give \(|D-T|<1343D/Q\) and \(|N_i-V_i|<128\cdot1343D/Q\). Throughout the screen \(c\le5\), \(r<64(1+e)+f<65\). Thus
\[
 |X_i-CV_i/T| < {(2^{133}+65)1343\over Q-1343}
 <\epsilon={672\cdot2^{134}\over Q}.
\]
In Prism an exactly zero projected coordinate can have \(V_i\ne0\) because the two rounded axis products can differ at equal projected logits. Three controls have \(\mu_i=-1\) on a true zero at every tested precision. A radius of two still contains zero.

For either computation set \(K=2^F,\ M_i=\mu_i=\lfloor KCV_i/T\rfloor,\ R_i=2\). Since \(K\epsilon<2^{-10}\), the center errors are below \(1+K\epsilon\) grid units. The original screen gives \(|\mu_i|<65K\), which fits the proposed signed widths of 42, 32, 25 and 4 bytes for the listed precisions. With \(c\le4\), \(r<32(1+e)+f\) and \(|\mu_i|<33K\), so a signed field of \(b\) bytes suffices when \(F\le8b-7\) and \(24\le F\le326\).

## Sufficient margin

The positive argument above applies with \(s\le d/K\), \(d=2(3+\epsilon K)\). The denominator is now a point. The relative mass penalty in [the exclusion rule](../atlas/kernel.py) is exactly zero. After canceling the common scale, the lower residuals are \((|v_i-z_i|-R_i/K)_+\) at the nearest midpoint proposal \(z\). Their norm is at least \(\eta m-s\) by the same Lipschitz bound. The upper norm is at most \(m+s\). The gate includes equality, while exclusion must be strict.

For \(0<m<1/4\), \(m+d/K<1/2\) gives tiny exclusion. For \(m\ge1/4\) and \(\eta=1\), \(4\cdot1.1d/K<0.9\) yields strict exclusion. Otherwise an optimizer is nonzero, so \(m\ge1/(1+\eta)\). At an unresolved address the gap \(g=|\eta-0.1|\) must satisfy
\[
 g\le {1.1d\over Km}\le {\alpha(1.1+g)\over K},\quad
 \alpha=1.1d,\qquad
 g\le {1.1\alpha\over 1-\alpha/K}\,2^{-F} < 7.262\,2^{-F}.
\]
The [receipt](results.json) checks every integer \(F=24,\ldots,326\) by exact fractions. This is a sufficient condition. A smaller gap permits HOLD.

## What survives from a completed Quartz vote

In the band \(0.09\le\eta\le0.11\), the normal and subnormal rounding bound gives \(m<12\). Revert to the ordinary \(B=2^{344}\) scale. Consider one column with ticks \(v_j\). Put \(V_*=262144\) and \(P_\pm=\sum_j(\pm v_j)_+\). Since \(|N_i|\le12D/C<D\) and each true weight is below \(55B\),
\[
 127D < 128D\mp N_i \le 55B(V_*-P_\pm+P_\mp)\le110B(V_*-P_\pm).
\]
The axis product errors are one-sided and each is below \(56\cdot2^{110}\) in ordinary units. Bounding the positive and negative contributions separately, the signed center error is at most \(56\cdot2^{110}\max(P_+,P_-)+1\). Even at a bin edge, the old allowance therefore leaves slack in each unmasked coordinate in least units exceeding
\[
 {C\over D}\,56\cdot2^{110}\,{127D\over110B}
 = {56\cdot127\over110}2^{-108}>2^{-102}.
\]

Hold the physical mass fixed. The old box contains the ball of radius \(\sigma=2^{-102}\) about \(X\) in the active coordinates. The old midpoint word and an optimizer both vanish on masked coordinates. For a certified YES perturb \(X\) by \(\sigma\) directly away from that midpoint word. Its residual increases by \(\sigma\), and the allowed error increases by at most \(0.1\sigma\). Thus \((0.1-\eta)m\ge0.9\sigma\). For strict exclusion perturb toward a true optimizer. The optimizer's residual decreases by \(\sigma\), and the required threshold decreases by at most \(0.1\sigma\). This forces \((\eta-0.1)m>0.9\sigma\). Both perturbations stay in the physical cube. The tiny test would imply \(\eta=1\), outside this band. Thus any conclusive ordinary verdict has \(|\eta-0.1|>0.9\sigma/12>2^{-106}\) here. The outer cases are separated by at least 0.01, and true zeros retain their vote. The binary sufficient gap proves preservation at \(F\ge109\). This result protects verdicts and does not require the second proposal to repeat old words.

**Equality observation.** A nonzero legal target cannot have optimal \(\eta=0.1\) exactly. Otherwise \(m<11\) and an optimizing BF16 vector in least units obeys \(0<\|z\|<13\). Clearing denominators in \(100\|CN-Dz\|^2=\|CN\|^2\) gives an integer Laurent polynomial vanishing at \(e^{1/512}\), using unscaled exponential sums. It must vanish identically. At argument 1 the target becomes a vector of multiples of \(2^{115}\), since all 2,048 weights equal one. Equality would require either \(z=0\) or \(\|z\|\ge0.9\cdot2^{115}\), a contradiction. This supplies no quantitative separation. The gate still includes equality.

## Two collisions for the 24-bit fallback

Let \(w\) be a formal variable and \(P(w)=w^{-10}(w-1)^{17}(w+1)^3\). Use keys \((x,0)\), first column active. For coefficient \(v\ne0\) at power \(x\), take \(\lceil |v|/128\rceil\) rows and split \(v\) into values of the same sign of magnitude at most 128. Leave the other columns zero. Add the indicated counts of mass-only rows **at each sign** of the four successive absolute keys.

| Pair | Signed polynomial | Active rows | Absolute keys | A counts per sign | B counts per sign |
|---|---|---:|---|---|---|
| Original | \(2P\) | 314 | 60 to 63 | 143, 53, 667, 4 | 142, 56, 664, 5 |
| Both screens | \((7-2w^{90}-2w^{-90})P\) | 1,690 | 26 to 29 | 35, 17, 59, 68 | 30, 32, 44, 73 |

The A-to-B changes are multiples of \((-1,3,-3,1)\), which cancels the first three powers in each local count sequence. The [independent integer checks](check.py) compare the logical fields by equality across all 544 addresses. They include the drops, code, mask, jammed values, step, eligibility and every selected \(F=24\) center. For \(q=(a,b)\), the original screen selects \(|a|=4,5\), respectively 50 and 46 addresses. Their codes are 0 and 5 in the first pair, \(-1\) and 4 in the second. Thus the second pair still selects 96 addresses with the tighter screen. In both pairs the \(|a|=4\) addresses are unresolved. Their optimum has one word of magnitude one in least units. Directed bounds give the following closed intervals.

| Pair | \(10^{24}(\eta-0.1)\) on A | \(10^{24}(\eta-0.1)\) on B |
|---|---:|---:|
| Original | [−159347995753074, −159347995753073] | [73082252887680, 73082252887681] |
| Both screens | [−242752316831266, −242752316831265] | [269020756088563, 269020756088564] |

Each 24-bit run has 320 YES, 174 IMPOSSIBLE and 50 HOLD. Both ordinary Quartz and a 37-bit direct fallback resolve all 544 addresses on each stream, gaining 50 YES on A and 50 IMPOSSIBLE on B. A reader limited to the identical logical fields, common public inputs and the same query cannot be sound and always decide on either pair. The conclusion includes zero-error randomized readers required to decide. Extra precision, a different summary or other distinguishing information can change this outcome.

The logical SHA-256 values in the receipt cover compact JSON rows \([a,b,t,p,c,\text{mask},J_0,H,\mu_0,\text{first outcome}]\) in increasing query order, with null for an unselected center. Inactive columns are identically zero. The equality comparison precedes hashing. This control checks the proposed information. Physical byte equality requires the separate packet implementation. The witnesses are constructed development controls, with no random-draw or population interpretation.

## Widths

The following are upper bounds on **magnitude** bits. Keep signs separately. The first jam numerator, denominator times the clip limit, and denominator times a step fit 499 bits. The Q480 weight and prefix product need at most 486 and 966 bits, since the exact prefix is below 55. Direct \(T,V\) need 497 and 504 bits. The undivided \((CV_i)2^F\) needs at most 956 bits. Prism accumulations before the final floor use at most 977 and 984 bits since \(e^{(ax+by)/512}<55\). Multiply the first axis weight by the signed tick before the second axis, or group first-axis sums of at most 504 bits. This avoids using a full product as a multiplicand.

| Quantity | First | Second at \(F=326\) |
|---|---:|---:|
| Absolute normalized numerator endpoint | 145 | 340 |
| Nearest routine clip constant \(2D'2^{133}\) | 272 | 594 |
| Largest rectangle gap term before squaring | 278 | 473 |
| Sum of four squared rectangle gaps | 558 | 948 |
| Sum of squared scaled lower residuals | 553 | 943 |

For word and endpoint magnitudes bounded by \(x,y\) in least units, the gap term is at most \((100x+99y)D'\). The lower residual before the factor of ten is at most \(2(x+y)D'\). Use \(x=2^{133},y=2^{133}+2^{123}\) initially and \(x=y=67\) on the selected second path. The rectangle comparison sum and upper norm squared are smaller than the displayed conservative sum bounds. The 594-bit clipping constant is a temporary comparison value. The screened argument stays within 511-bit multiplicands and 1,023-bit results. Applying the second gate to arbitrary off-screen magnitudes would require a new width check.

## Two independent guards

**A zero code cannot replace the zero witness.** At query \((1,0)\), take one row at each of the 257 axis keys. Choose digits from 0 through 7 independently. Each Q234 axis floor and Q480 reconstructed weight is below twice its scale. The two integer weighted sums together have fewer than \(2^{246+492}\) possible pairs, while there are \(8^{257}=2^{771}\) digit strings. Subtract two distinct strings with identical pairs and fill the remaining physical rows with zeros. The resulting coefficients in \([-7,7]\) have both approximate sums exactly zero, giving \(p=0,J=0,V=0,\mu=0\) for the active column. Their nonzero Laurent polynomial at \(e^{1/512}\) cannot vanish by transcendence. The exact nonzero flag is essential. This is a one-query existence argument.

**Optional 10-bit first precision.** Replacing 11 in the step exponent by 9 keeps all BF16 midpoints at even lattice multiples, since the local spacing is at least four steps. The enclosure proof still holds with the larger steps. At high codes the term \((1+\rho)/128\) becomes \((1+\rho)/32<1/15\). The same scale proof follows. The width table still holds after replacing \(2^{123}\) in the first endpoint bound by \(2^{125}\). A nonzero jam preserves the step recovered from its magnitude. For 10 significant bits there are at most \(1023+127\cdot512+1=66,048\) positive magnitudes, including clipping. Two signs and two zero states fit 18 bits per lane by ranking those magnitudes. Four such fields use nine bytes. A tag or index locating the tail needs separate provision. The primary design remains at 12 significant bits.

## Controls and replay

[check.py](check.py) uses a directed rational degree-160 Taylor sum, a positive tail below \(2^{-544}\), and directed reciprocals. All 4,097 independent Q480 floors are unambiguous. The largest reconstructed loss is below 450 units at tick 2047. The script checks both signs at and on both sides of all 16,256 positive BF16 midpoints for each precision. It enumerates all possible signed-magnitude sizes through the clip endpoint.

Synthetic axis controls use the coefficients of \((z-1)^{13}\) or \((1+z)(z-1)^{13}\) at consecutive ticks with specified integer lane multipliers. Counts allow each lane to be split among physical rows bounded by 128. Additional mass-only rows complete each input. At each of \(c=-1,4\) the controls produce both a true YES and a true IMPOSSIBLE following first HOLD. Re-expressing those four controls at query \((1,1)\) preserves the true projected sums. All 1,212 Prism decisions across the 303 precisions agree with independent directed truth tests. An early control included an empty coefficient bucket, which the row validation rejected. The final construction skips zero-count buckets.

The local Linux CPython 3.12.14 runs use CPU 4 at nice 19. Both ordinary and optimized runs check the same deterministic receipt with 560,942 checks. From this directory run

~~~sh
taskset -c 4 nice -n 19 python3 -IBS check.py | cmp - results.json
taskset -c 4 nice -n 19 python3 -IBS -O check.py | cmp - results.json
taskset -c 4 nice -n 19 sha256sum -c SHA256SUMS
~~~
