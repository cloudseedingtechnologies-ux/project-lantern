# Beam • independent homogeneous gate audit

**Finding.** Under the bounded four-coordinate Horizon contract, the proposed cross-product enclosure and both strict margins are sound. The 800-credit decision reserve and separate 600-credit correction window cover the pinned arithmetic. Numerator cancellation can hide a true sign or midpoint. That limitation is intrinsic to the tuple \((D,V)\) alone. This audit concerns the exploratory homogeneous branch, with no claim of prospective testing or model performance.

## 1. Exact quantities and the ROM

There are 2,048 rows. Integer keys and four signed value ticks lie in \([-128,128]\). Integer query components satisfy \(1\le |a|+|b|\le16\). Collect rows by score \(s=ax+by\), obtaining positive counts \(c_s\) and signed tick sums \(v_{s,l}\). Thus \(\sum c_s=2048\) and \(\sum |v_{s,l}|\le2^{18}\). Use \(S=2^{816}\), \(K=2^{408}\), \(U=2^{126}\). With \(s=256j+i,\ 0\le i<256\), set

\[
\alpha_i=e^{i/512},\quad \beta_j=e^{j/2},\quad
d=\sum_s c_s e^{s/512},\quad v_l=\sum_s v_{s,l}e^{s/512},\quad
X_l=U v_l/d.
\]

The true coordinates are in units of one BF16 subnormal \(2^{-133}\). In these units \(|X_l|\le 2^{133}\). The implemented sums are

\[
D=\sum_{j=-8}^8\left\lfloor t_{256j}\sum_i t_i c_{256j+i}/S\right\rfloor,\qquad
V_l=\sum_{j=-8}^8\left\lfloor t_{256j}\sum_i t_i v_{256j+i,l}/S\right\rfloor.
\]

All missing entries are zero. Sign matters in the floor. In particular, taking the absolute value before flooring a signed grouped numerator can change the answer.

The replayer builds the pinned ROM and checks both limbs of every entry against an independent rational Taylor enclosure for \(e^{s/512}\). The degree-224 sum and twice the absolute first omitted term use the common denominator \(512^{225}225!\). Later ratios are at most \(4/226\). Both endpoints give the same floor after multiplication by \(S\) at all 273 stored addresses. Index 0 and macro index 264 both mean score zero. All Q816 factors are genuine floors.

The ROM uses 28,119 bytes. All 273 low blocks and 69 shared remainder blocks cost 1,368 credits if loaded once each. The final remainder block has only 20 bytes. Reloading in reverse does not increase the measured counts. The public total is 69,322 of 69,649 bytes. Startup is 39,159 credits including a 14,042-credit increment. The measured initialization maxima are 966 result bits and 486 multiplier bits.

## 2. Error, positive mass and signed splitting

Even allowing each factor to err by two Q816 ticks, \(1\le\alpha_i<2,\ 1/55<\beta_j<55\) imply

\[
\left|t_i t_{256j}/S-S e^{s/512}\right|\le 2(55+2)+4/S<115.
\]

There are at most 17 final group floors per field. Hence

\[
|D-Sd|\le235537,\quad |V_l-Sv_l|\le30146577,\qquad
2^{821}<D<112641 S<2^{833}.
\]

The absolute signed mass bound is needed in cancellation. A relative error bound applied directly to a nearly zero numerator would not suffice. Multiplying through by the approximate denominator gives

\[
|X_lD-U V_l|\le 2^{133}\cdot235537+U\cdot30146577=E_0<2^{152}.
\]

The implementation uses \(E=2^{154}\), safely larger. A separate full-domain recurrence multiplies outward intervals for \(e^{1/512}\) and \(e^{-1/512}\) at 1,104 fractional bits. On the actual ROM each composed error is below 34 ticks over all 4,097 scores. The largest computed upper enclosure occurs at score 1905. No sharp empirical bound is needed for soundness.

For any signed integers \(h,l,u,w\), without normalization of either low limb,

\[
\left\lfloor\frac{(Kh+l)(Ku+w)}{K^2}\right\rfloor
=hu+\left\lfloor\frac{hw+lu+\lfloor lw/K\rfloor}{K}\right\rfloor.
\]

To see this, split \(lw\) into its floor quotient and a remainder in \([0,K)\). The remainder contributes less than \(1/K\) after the outer division, too little to cross the next grid point. Python's signed right shift is the required floor. The executable also checks 1,470 products with mixed signs, overfull and negative low limbs, and large magnitudes.

## 3. Nearestness and delivery are different claims

Let \(u=U|V_l|\) and \(p=\lfloor u/D\rfloor\). Put \(h=\max(0,\operatorname{bitlength}(p)-8)\) and \(n=p\mathbin{\mathrm{div}}2^h\). The two candidate values bracketing \(u/D\) are \(n2^h\) and \((n+1)2^h\) in subnormal units. The latter may cross a binade. The signed gap

\[
2u-(2n+1)2^hD
\]

selects the nearer endpoint, with even parity on a tie. The step doubles exactly at a binade boundary. The midpoint below that boundary is at least half a subnormal unit away from a center already in the new binade. Only the gap above can be uncertain. A magnitude gap greater than \(2E\) certifies the side. A signed numerator magnitude greater than \(E\) certifies the sign. A negative underflow retains its minus sign.

When every projected coefficient of a lane vanishes, that lane is exactly zero. The converse also holds because \(T=e^{1/512}\) is transcendental and a Laurent polynomial over the integers cannot vanish there unless identically zero. Thus an empty hit mask certifies the zero vector, provided every omitted axis is proved zero at the source sites. An active lane whose approximate sum vanishes is different.

For a trusted fixed lane the physical ratio is exactly its unweighted average, so \(X_l\) is a multiple of \(2^{115}\). A nonzero fixed lane cannot contact zero. If such a lane contacts a midpoint within \(E/D\), it equals the midpoint exactly, since all midpoints are integer or half-integer in these units. The override to ties-to-even is then sound. For a nonfixed lane the contact remains unresolved unless an independent witness or a constant-ratio check supplies the missing information. The returned contact reference is the signed midpoint scaled by \(2^{816}\), or zero for zero contact. It is not an approximate coordinate.

A useful filter follows from a potential exact midpoint at \((2n+1)2^{h-1}\). Constancy as a function of \(T\) is necessary for any algebraic value at \(T\). Since each projected tick sum is integral, every occupied count must be divisible by \(2^{127-h}\) when \(h<127\). Hence \(h\ge116\) and there can be at most \(2^{h-116}\) occupied scores. Failure of the filter rules out an exact tie but does not determine which side is correct.

## 4. Why the strict test covers *all* BF16 vectors

Write \(m=\max_l U|V_l|/D\) and \(\delta=E/D<2^{-667}\). If \(m\ge15\), the nearest center word has norm error at most \(\max(1,m/128)\) by subnormal half-spacing and normal relative spacing. Adding \(2\delta\) controls displacement in four coordinates. For exact fixed ties the true endpoint has the ordinary half-spacing bound directly. Since \(\|X\|\ge m-\delta\), delivery is strictly accurate. A correction choosing the true nearest word can only improve accuracy.

For the tiny branch, an active lane proves \(X\ne0\). If \(2(\max_l U|V_l|+E)\le D\), then every true magnitude is at most half a subnormal unit. The zero vector minimizes the error, whose relative value is 1. Exclusion is strict even at a tie.

In the remaining branch \(m<15\). No nonzero fixed lane is possible at this scale. Each proposed magnitude \(k\) is an integer nearest to \(u/D\), so \(r=|u-kD|\le D/2\). Put \(x=D|X_l|\). Then \(|x-u|\le E\). For the proposed word, the distance to the signed level changes by at most \(E\), using signed centers before taking magnitudes. For the true nearest word, the distance to the set of all BF16 levels is 1-Lipschitz, giving exactly the same bound, even if the minimizing word changes. Therefore the difference in either lane's gate is at most

\[
100(DE+E^2)+30DE+E^2=130DE+101E^2.
\]

The code sums four signed floors of \((10(u-kD)-u)(10(u-kD)+u)/S\), giving \(G\). For both the proposed gate and the globally minimized gate \(F(X,Z)=100\|X-Z\|^2-\|X\|^2\),

\[
|G-D^2 F(X,Z)/S|<(520DE+404E^2)/S+4<2^{181}.
\]

This bound falls below \(2^{178}\) using \(E_0\). Replacing 115 by 34 in the source-specific calculation brings it below \(2^{176}\). The pinned symmetric guard \(2^{194}\) has ample slack. A negative margin certifies the actual proposed delivery. A positive margin certifies strict exclusion of every BF16 answer. An overlap is an honest HOLD. The 10% criterion itself remains inclusive.

## 5. Hidden contacts are unavoidable for the tuple alone

There are legal inputs with exactly identical \(D,V\) but different true nearest signs. This is an existence proof, not a claim to have enumerated or located a colliding pair.

Take query \((1,0)\), one site per score \(i=0,\ldots,118\), and inner factors \(t_i<2^{817}\). The \(128^{119}=2^{833}\) integer lists with \(0\le a_i\le127\) give sums \(\sum a_i t_i\) in a range of fewer than \(2^{831}\) integers. Two lists agree in sum. Their signed difference \(b_i\in[-127,127]\) is nonzero and satisfies \(\sum b_i t_i=0\). By transcendence, \(\sum b_i T^i\ne0\).

* One row per site carrying \(b_i\), padded by zero ticks at score 0, gives a centered numerator of exactly zero and a truly nonzero target. Negating all \(b_i\) flips the true sign. With other lanes zero, both requests are impossible. A second constant one-tick lane instead makes both deliverable while the signed underflow remains ambiguous.
* For a midpoint pair, use four rows per site totaling 257 ticks. Complete the 2,048 rows with groups of four also totaling 257 at score 0. Perturb the first four-row total at site \(i\) by \(+b_i\) or \(-b_i\). Each resulting total from 130 to 384 fits four legal ticks. Both variants and the unperturbed case have identical homogeneous \(D,V\), since the macro factor at \(j=0\) is exactly \(S\). The true targets straddle the 64.25-tick midpoint strictly, within \(E/D\) of it in subnormal units. The correct adjacent words differ.

These constructions explain the need for a projected identity test or directional witness, or an explicit uncertainty flag. The full projected source contains more information than the final tuple.

## 6. Arithmetic widths

All bounds refer to unsigned magnitude bit length, as in the inherited tariff. The logical model allows 511-bit multiplier inputs and 1,023-bit arithmetic results.

| Stage | Conservative bounds |
|---|---|
| Initial ROM | Actual maximum 486 multiplier bits and 966 result bits |
| Live input factors | Inner high limb below \(2^{409}\), outer high below \(2^{414}\), low below \(2^{408}\) |
| Signed accumulators | High magnitude below \(2^{427}\), low below \(2^{426}\) |
| Outer product | Multiplier inputs at most 427 bits. Intermediates below \(2^{842}\) |
| Final sums | \(D<2^{833}\), \(|V_l|<2^{840}\), \(u<2^{966}\) |
| Lane | \(p\le 2^{133}\), \(h\le126\), \(n\le255\) before rounding. Split \(D\) before multiplying by \(n\). Step, signed contact, level and doubled gap stay below \(2^{969}\) in magnitude |
| Small gate | Both factors at most \(20D<2^{838}\). High limbs at most 430 bits, product and accumulated shifted gate below \(2^{862}\) |

The small gate constructs \(10(u-kD)\) by shifts and an addition. Multiplying the unsplit wide residual directly would breach the 511-bit input rule.

## 7. Debit bounds

Let \(J\) be the occupied site count, \(P\) the projected count, \(a\) the number of evaluated axes including the denominator, \(H\le17\) the high-block count, \(I\le256\) the residue count and \(R\le69\) the shared remainder block count. These bounds follow the pinned numerical tariff including each wide surcharge. They describe logical debits, without predicting hardware speed.

* Projection costs at most \(7J-5P+57\). With \(J\le14\), four extra credits per site fit inside 56. Otherwise two seven-block axis loads cost at most 56.
* Grouping costs at most \((2+6a)P+(a-1)+34aH+4(I+H+R)\). Before the first hit, a zero test replaces the arithmetic for a zero value. At most one extra test exceeding the \(6P\) allowance occurs per numerator. Each outer signed product costs at most 31, with three more for accumulation.
* The decision starts with a six-credit split. Per active lane allow 6 for absolute value and scaling, 10 for floor division, 4 for step exponent and mantissa, 3 for step, 8 for the split denominator product, 3 for level, 9 for gap, 12 for sign and contact checks, 7 for the contact reference, 11 for rounding and 3 for encoding. This sums to 76. Allow three more for the peak. Large and tiny guards cost at most nine each. Each of four small gate terms costs at most 64, comprising 18 for residual and factors, 12 for two splits, 31 for multiplication and three for accumulation. Both final comparisons cost at most six. Total at most **602**, below 800.
* The high route constant allowance is at most \(101+4+57+25+17+4+1368+602=2178\), covering the inherited direct miss, active tests, projection overhead, selection, classes, leading tests, ROM and decision. Thus \(7J+(6a-3)P+2900+578a\) covers this stage. Here \(578=34\cdot17\). The 101-credit miss bound uses at most 16 certificates and at most one matching primitive direction per coordinate.
* For the prior medium and low stages, there are at most 516 or 260 ROM credits, 88 for centers and 245 for the ordinary gate. The latter counts ten initial operations, at most 36 per small lane, four for the first comparison, 21 per fallback lane and three for the last comparison. The large path is cheaper. The \(Q486\) final weight is at most 492 bits, so multiplying even a 19-bit signed tick total incurs no wide surcharge. A sparse lane contributes at most \(P+3n\le2P\) when \(3n\le P\). Medium constants total at most 1,057 under 1,250. Low constants total at most 801 under 1,100. Adding a low stage before the high one costs at most \((4+3a)P+597\), under the 900 constant allowance. Four exact proportionality checks cost at most \(20P\).
* Directional refinement costs at most 16 per witness for direction and reference screening, plus at most 72 per matching lane. This second term covers three sign operations, 29 for the oblique sign word or fewer for axis cuts, one zero test, four for the signed offset, three for absolute value and at most 32 for rounding. At most 16 certificates and four matches give **545** including the guard, below 600. The separate final exact check is explicitly charged in the pinned reader. Its priced cutoff includes \(5P\) for the proportionality scan and 120 credits of slack for the guard and exact rounding. It is subject to the live cap.

The replay tests policy boundaries and example arithmetic, not every combination of all permitted inputs. It assumes the earlier trusted source binding, header invariants and witness construction. Sampled refinement checks exercise reference scaling and consumption, not the validity of arbitrary external proof producers.

