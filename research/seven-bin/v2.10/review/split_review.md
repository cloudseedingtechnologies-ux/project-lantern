# Static check of the post-study split reader

This check derives bounds from `split210.py` and the shared arithmetic. It uses no study results. Zero and magnitudes above \(2^{60}\) go directly to the wide arm, so costs are maxima across branches.

## Why one adjacent correction suffices

Put \(F=27!\), \(S=2^{2366}\), \(J=FS\), \(R=2^{224}\) and \(r=j|T|/2^{149}<2^{-86}\). Without floors the reverse-factorial Horner recurrence gives the degree-27 Taylor sum at scale \(J\). All floors act downward. Their combined deficit is below \(1/(1-r)\). The first omitted term is \(Sr^{28}/28\), and every later ratio is below one half. Consequently

\[
0\le J e^r-W_j < \frac1{1-r}+\frac{2Sr^{28}}{28}<\frac98.
\]

Thus \(x=\lfloor W_1/F\rfloor\) satisfies \(x\le S\exp(|T|/2^{149})<x+2\). Write \(W_j=RH_j+L_j\) with \(0\le L_j<R\). The high approximation has deficit below \(1+9/(8R)<9/8\) at scale \(J/R\).

For any adjacent sum \(m\), including the exterior sentinel, let \(c_j=2N_j-mD_j\) in the oriented coordinate and \(C(X)=\sum c_jX^j\). Since \(|m|\le257\cdot2^{126}\),

\[
\sum|c_j|\le(4+1/128)2^{293},\qquad
\tfrac98\sum|c_j|<2^{296}.
\]

The same gate therefore covers both the high and the full weighted slacks, each at its own scale. Let \(D_H=\sum D_jH_j>2^{2200}\).

1. The larger high slack is at least \(D_H\) because adjacent scaled words are spaced by at least one. That boundary is safe. A smaller slack above the gate is also safe. If every \(c_j=0\), the exact boundary tie retains the high quotient's even rank.
2. Otherwise, for a smaller gap within the gate, the signed full slack equals \(R(\pm\mathrm{gap})+\sum_{j=1}^6 c_jL_j\). The high contribution uses plus on the left and minus on the right, including a possible zero gap. The omitted constant term has \(L_0=0\). An absolute slack within the gate forces HOLD. A strict opposite sign moves one rank toward that edge.
3. The next boundary in that direction changes the adjacent sum by at least two. Its high slack magnitude is at least \(2D_H-2^{296}\), still safely above the error. No second step can be needed. Positive weights keep the true coordinate in range, so it cannot cross the exterior sentinel.

The optional square test uses only a nonzero boundary polynomial with a proved strict value when the whole vector is certified. Even following a flip, that same boundary retains its strict value. The first nonzero coefficient of \(V=C^2\) is positive. The 13 cross-products on each side prove \(f=\lambda V\) with \(\lambda<0\), so the margin is strictly negative at the true argument. This justifies NO even when the upper interval bound alone is inconclusive.

## Logical worst-case cost

| Stage | Products | Adds or subtracts |
|---|---:|---:|
| Factorial chain, six slope arguments and six 27-step recurrences | 195 | 162 |
| High contractions, midpoint terms, Gram sums and coefficients | 3,440 | 3,501 |
| 64 active low corrections, six terms each plus signed high term | 384 | 384 |
| Translation and directed endpoints | 174 | 176 |
| Square convolution and 13 cross-comparisons | 54 | 28 |
| **Upper bound** | **4,247** | **4,251** |

The wide branch costs 3,830 products and 3,853 additions. Charging up to 64 rank changes separately raises the split sum to 4,315 additions. As in the wide accounting, dot sums start from their first term. Doubling uses a shift. Even charging 448 literal doublings as products gives 4,695 products. The arithmetic limits are 5,158 and 4,522. Masks, shifts, comparisons, rounding and indexing are separate. The code has bounded data-dependent work.

**Division contract.** The split branch uses 64 BF16 divmods **plus one 2,460-by-94-bit divmod** for the local argument. A cap of 64 total divmods would exclude this version. Low extraction modulo \(2^{224}\) and parity modulo two are masks. A single final vector enters the polynomial.

## Width and storage

All widths here are magnitude bits. The signed lane allows 2,559 such bits.

- \(W_j\) and every Horner partial are bounded by \(J/(1-2^{-86})<2^{2460}\). Multiplication before the 149-bit shift fits 2,522 bits using \(6\cdot2^{60}\) as the largest argument. The high weights use 2,236 bits, denominator 2,396, numerator 2,529, midpoint product 2,530 and absolute slack 2,531. These bounds use the exact factorial above. Only a gap at most \(2^{296}\) is shifted left 224 bits. The full correction fits 521 bits.
- The square coefficients have total magnitude below \(2^{592}\). Cross-products fit 1,193 bits by the \(2^{601}\) margin coefficient bound. Translation remains below \(2^{2541}\) by the majorant \(2^{601}(3\cdot2^{160})^{12}\). With the local argument below \(1+2^{-2205}\), all directed states fit 2,542 bits. For the final split \(k=1103\), high-part magnitudes are at most \(2^{1439}\) and \(2^{1103}\). The cross sum is below \(2^{2542}+2^{2206}+2^{1103}<2^{2543}\).
- One implementation keeps the wide 8,096-byte image and stores the five additional parameters as 1, 2, 1, 1 and 2 bytes using exponents for the two powers of two. This gives 8,103 bytes. In the 50-slot, 320-byte-per-slot schedule, 27 factorial coefficients occupy two packed slots during generation. During contraction reserve 13 packed slots for Gram terms, projections, norm and margin coefficients, seven for high weights, one packed slot for all low parts, one each for denominator and local argument, two packed slots for current and retained boundary vectors and one for the best gap. This uses 26 slots, leaving 24 for temporaries. Reuse released slots for translation and square verification. With 512 bytes for output and control fields the logical scratch remains 16,512 bytes. The bank adds 16,727 bytes for **41,342 bytes** total. This models a sequential allocation. Native memory use remains unmeasured.
