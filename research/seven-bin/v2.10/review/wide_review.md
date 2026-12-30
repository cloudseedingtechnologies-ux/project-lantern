# Independent arithmetic budget for the locked wide reader

This is a static review of `reader210.py` and the shared v2.9 integer routines. It covers the wide arm alone. It assumes a validated seven-bin bank, one live candidate and a sequential logical machine. No challenge data, score or timing enters the check.

## Work per query

| Stage | Products | Additions or subtractions |
|---|---:|---:|
| 56 Horner steps and 40 split products | 216 | 176 |
| Denominator and 64 numerator dots | 455 | 390 |
| Neighbor sums and two slacks per coordinate | 128 | 256 |
| Seven midpoint identity terms per coordinate | 448 | 448 |
| Seven projections, 28 Gram terms and norm per coordinate | 2,304 | 2,304 |
| Seven projections rescaled, 28 triangular coefficients and height check | 105 | 103 |
| Translation and local grid endpoints | 78 | 80 |
| 24 directed split products and endpoint additions | 96 | 96 |
| **Total** | **3,830** | **3,853** |
| Limit | 5,158 | 4,522 |

There are **64 BF16 rounding divmods**, one candidate and no additional grid divisions. A split product costs four products and three additions. The generator uses 35 squares and five power updates. Dot sums start at their first term. Counting all 66 implicit zero seeds in the Python sums would add 66 operations. As in v2.9, comparisons, shifts, decoding, rounding logic, 448 identity ORs and index arithmetic are separate. The 56 constants use 7,976 bytes, with an eight-byte header and 112 length bytes giving **8,096 bytes**. These figures cover one deployed arm. The experiment harness can hold other images too.

## Width proof

Let \(S=2^{2240}\), \(B=2^{160}\), \(U=2^{133}\). Widths below are magnitude bits. The signed lane permits magnitudes below \(2^{2559}\).

- Each intermediate reduced-exponential Horner state is below \(3S\) by the positive Taylor majorant. Its unshifted product with \(|T|\le2^{149}\) is below \(2^{2391}\). For powers the split uses \(k=1120\), with operands below \(729S\) and \(3S\). The high-half product is below \(2187S\), and the cross sum is below \(733S\). Both fit 2,252 bits. Stored weights require at most **2,250** bits.
- With total mass at most \(B\), the denominator is below \(729BS\) and the absolute numerator below \(729UBS\), giving **2,410** and **2,543** bits. The rounding divisor shifts by at most 126. The adjacent sum, including the outer sentinel, is at most \(257\cdot2^{126}\). Its denominator product fits 2,544 bits. Even the triangle bound on the slack is below \((4+1/128)729UBS<2^{2545}\). The wide route therefore needs larger slots than the tiny route.
- The integer tail test \(2S<57!\,2^{35\cdot57}\) holds. The first-power error bound \(3\cdot114\cdot2^{35}<2^{44}\) implies a power error below \(6\cdot3^5\cdot2^{44}+5\cdot3^4<2^{55}\). Thus the slack error is below \((4+1/128)UB2^{55}<2^{351}\), consistent with the new guard.
- For the local shift, \(a=\lfloor BL_1/S\rfloor\) satisfies \(a+1\le3B\). Running the same positive translation on absolute coefficients bounds all 78 partial updates and products by \(2^{601}(3B)^{12}<2^{2541}\). The upper argument is below \(1+2^{-2036}\), since the residual grid has 2,080 fractional bits. Including 12 outward rounds, every Horner state is below \((2^{2541}+12)(1+2^{-2036})^{12}<2^{2542}\) in magnitude.
- In the final split \(k=1040\). The signed high part has magnitude at most \(2^{1502}\), even with floor on negative inputs. The nonnegative argument high part is at most \(2^{1040}\). Both low parts are smaller than \(2^{1040}\). The cross sum is strictly below \(2^{2542}+2^{2080}+2^{1040}<2^{2543}\) in magnitude. The high product and final shifted sum also fit 2,543 bits. No full unsplit local product is needed.

## A feasible scratch allocation

Reserve 50 signed 320-byte slots plus 512 bytes for the 128-byte output and counters, totaling **16,512 bytes**. Read validated bank values in place. During contraction, seven weights and the denominator take eight full slots. Pack the 28 Gram sums, seven projections, one norm and 13 coefficients into 49 signed 80-byte cells across 13 more slots. Gram magnitudes are at most \(2^{592}\), rescaled projections below \(2^{440}\), and the coefficient majorant below \(2^{601}\). This leaves 29 full slots for the current numerator, rounding, gaps and temporaries. After contraction retain four packed coefficient slots and the first power. Expand the translated array into 13 full slots, leaving 32 for endpoints, high and low parts, products and temporaries. Generation uses fewer live slots. The logical total is **41,335 bytes** including 16,727 bank bytes and the wide image. This schedule assumes reuse and packed storage. It does not measure Python allocations or prove native register residency.
