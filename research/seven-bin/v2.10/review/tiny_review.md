# Independent review of the tiny-query arithmetic

Run `python3 -IBS review/audit_tiny.py` from the kit root. The script has no data dependencies. It uses independent transcriptions and integer oracles, with no invocation of the frozen implementation, no challenge inputs and no score. Its conclusions concern the formulas in v2.9 and its separate midpoint experiment.

## What the seven extra steps buy

Write \(A=2^{149}\), \(S=2^{1936}\), \(K=2\cdot13!=12{,}454{,}041{,}600\) and \(J=KS=13!A^{13}\). The six nonconstant Horner evaluations give exact integers

\[
W_j=\sum_{i=0}^{13}(13!/i!) (j|T|)^i A^{13-i}.
\]

The term at degree 13 starts at one before Horner multiplication. Descending from degree 12 to zero multiplies the factorial coefficient successively by 13 down to 1. The oracle instead sums each monomial directly. The common shift by 32 cancels from each proposal ratio. Use the **unshifted** \(W_1\) for the local argument.

For radix \(R=2^{288}\), initialize \(q=r=0\). Append each of seven digits of \(W_1\), most significant first including leading zeros. Divide \(rR+d\) by \(K\), keep its remainder and append its quotient digit to \(q\). The invariant is \(Kq+r=\text{prefix}\) with \(0\le r<K\). Each dividend is at most \(KR-1<2^{322}\) and each quotient digit is below \(R\). Seven digits cover 2,016 bits. Six cover only 1,728 bits. The script checks all seven prefixes and the full quotient and remainder.

| Logical work per request | Frozen wide route | Tiny route |
|---|---:|---:|
| Generator products | 185 | 162 |
| Generator additions before digit concatenation | 155 | 78 |
| Whole-reader products | 3,799 | 3,776 |
| Whole-reader additions before digit concatenation | 3,832 | 3,755 |
| BF16 rounding divmods | 64 | 64 |
| Extra 322-by-34-bit divmods | 0 | 7 |
| Candidate vectors | 1 | 1 |

The tiny generator counts six argument products, 78 Horner products, 78 factorial updates and 78 coefficient additions. The quoted wide counts use 65 Horner steps followed by 30 split products with four multiplications and three additions each. The two digit concatenations in each tiny division use disjoint bit fields. As written with plus signs in the experiment they add 14 operations, giving **3,769** whole-reader additions. Bitwise OR can replace these additions. Shifts, masks, decisions, addressing and the internal work of divmod are separate. The tiny branch therefore performs **71 total divmods**, including 64 rounding operations. A budget of 64 total divisions would require an explicit change. This accounting models neither execution time nor hardware occupancy.

A five-byte divisor and a one-byte cutoff give 8,072 image bytes with the wide table. Derive \(J\) by shifting \(K\) by 1,936. Either enlarged cutoff below needs two whole bytes, giving 8,073 bytes, or six combined bytes for the divisor and cutoff if bit-packed. Compute the local quotient before shifting the seven weights in place to avoid keeping a second weight array. These are logical allocations. The script does not establish a native scratch layout.

## Three different cutoffs

Let \(x=j|T|\). For positive \(x<15A\), the raw omitted tail satisfies

\[
\frac{x^{14}}{14A}
< J\exp(x/A)-W_j
\le \frac{x^{14}}{14A}\frac{1}{1-x/(15A)} .
\]

The first omitted term supplies the lower bound. Every later ratio is at most \(x/(15A)\). All bounds increase with \(x\), so the largest tested slope controls the full interval.

| Requirement | Largest integer cutoff certified | What fails at the next integer |
|---|---:|---|
| Replace the geometric factor by two and demand less than one raw tick | 306 | The coarse bound exceeds one |
| Demand less than one raw tick using the geometric bound | 321 | The first omitted term exceeds one at slope six |
| Demand less than \(2^{45}\) ticks after shifting by 32 | 612 | The first omitted term exceeds \(2^{13}\) raw ticks at slope six |

The cutoff 16 remains the documented experimental choice. **321** preserves the one-raw-tick statement. **612** preserves the original proof budget for the shifted midpoint guard, with a weaker raw-tail statement. Neither ceiling establishes the largest possible safe route under other proofs. The script tests the exact inequalities at the edges and the integer weight and division identities for every positive magnitude through 612. Sign reversal only reorders bins. Zero stays on the original route.

For every such magnitude the slope-one raw tail is below one. With \(W_1=Kq+r\), integrality gives \(r\le K-1\), hence \(q\le S\exp(|T|/A)<q+1\). The documented allowance of two upper ticks is conservative. A one-tick version would be a separate change.

## Widths and nearest rounding

All numbers here are magnitude widths. Add one bit for signed storage. Monotonicity bounds the raw weights by \(W_6(612)\). Every Horner partial and intermediate product is bounded by the final positive result for that slope, since the argument is at least one. For \(U=2^{133}\), total mass at most \(2^{160}\) and maximum denominator bound \(D_*=2^{160+32}W_6(612)\), the largest adjacent sum including the exterior sentinel is \(m_*=257\cdot2^{126}\).

| Quantity | Bits at most |
|---|---:|
| Raw weight | 1,970 |
| Shifted weight | 2,002 |
| Denominator bound \(D_*\) | 2,162 |
| BF16 rounding divisor \(2^{126}D_*\) | 2,288 |
| Coordinate numerator \(UD_*\) | 2,295 |
| Midpoint product \(m_*D_*\) | 2,296 |
| Conservative absolute slack \((2U+m_*)D_*\) | 2,297 |

These fit the proposed 2,048-bit weight and 2,304-bit contraction storage. The translated polynomial uses the original grid and its unchanged 2,560-bit lane proof. The true shifted slack differs from the calculated one by less than \((2U+m_*)2^{160+45}<2^{342}\). The outer sentinel is only a boundary check. Neither exterior word can be selected.

A separate sorted-grid search checks all 32,513 signed legal values with canonical zero, all 32,512 adjacent ties and 65,024 strict probes. Even signed rank agrees with even significand at exponent transitions because each binade starts at a multiple of 128. At the two zero-adjacent ties this selects canonical zero.

For the five published analytic exponents and both coordinate patterns, the script reconstructs the signed digits with legal masses and verifies \(-0.01<d<0\) by a separate degree-16 exponential interval. Every perturbed first coordinate rounds to zero and has a 360-bit guard slack. The other exact halves have zero numerical slack, with the midpoint identity checked separately in each slope. This is a rounding audit, with no inference about the frequency of hard requests or the completeness of any panel.
