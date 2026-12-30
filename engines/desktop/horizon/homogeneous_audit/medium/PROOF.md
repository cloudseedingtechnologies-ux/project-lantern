# Shore • independent Q488 review

**Verdict.** The medium fallback in the pinned source meets the two-tick enclosure for F348 under the signed Horizon contract. Its initial reserve fits through 1,024 sites and 1,024 scores. Additional evidence checks have a separate budget guard. A synthetic unaugmented packet retains one explicitly flagged ties-to-even discrepancy. Its signed directional preparation resolves the discrepancy. No test involved research or blind-panel data.

## 1. Factor coverage and weighted error

Set \(Q=2^{488}\), \(A=2^{348}\), \(U=2^{126}\), and split integer scores as \(s=256j+i\), \(0\le i<256\). The underlying four-dimensional physical target in least-subnormal units is \(X=U v/d\), where \(d=\sum_s c_s e^{s/512}\), \(v=\sum_s v_s e^{s/512}\), \(\sum_s c_s=2048\), \(|v_s|\le128c_s\) per coordinate. Always \(-2048\le s\le2048\) and \(d\ge2048e^{-4}>37\).

The medium reader extracts the high 62 bytes of each 103-byte Q816 entry, dropping 328 fractional bits. The low 83-byte body contributes its final 42 bytes and the shared remainder contributes 20. This is fixed byte selection. A floor followed by this truncation is the Q488 floor.

To verify all 273 medium factors independently, reduce \(e^{s/512}\) to \(e^{s/2^{21}}\), use the degree-60 Taylor sum plus or minus twice the absolute first omitted term, then square outward 12 times on a \(2^{640}\) grid. The reduced argument is at most \(1/1024\) in magnitude. Subsequent term ratios are bounded by \(1/(62\cdot1024)\). Both endpoints give the same Q488 floor for every stored address. The actual reader returns each of these integers, including the last short shared block, and repeat reads are stable.

Let \(a_i=\lfloor Qe^{i/512}\rfloor\), \(b_j=\lfloor Qe^{j/2}\rfloor\), and \(w_s=e^{s/512}\). Since the factors are at least 1 and \(e^{-4}\) before flooring,

\[
0\le Q\left(1-\frac{a_i b_j}{Q^2 w_s}\right)<1+e^4<56.
\]

Here \(a_i b_j\) is unshifted. The code applies the floor only after summing contributions to a macro block. The replayer also tests the displayed quantity by exact cross multiplication for each of the 4,097 integer scores. On this ROM the result is strictly **below 15**, with the largest computed upper enclosure at score \(-1526\). This is a source-specific improvement over the general estimate.

Let \(D'\) and \(V'\) be the sums of the 17 or fewer shifted block products, with signed floors for negative values. For either \(B=56\) or the verified \(B=15\),

\[
 |D'-Qd|< Bd+17,\qquad |V'-Qv|<128Bd+17.
\]

For the numerator the mass is \(\sum_s |v_s|w_s\le128d\), regardless of cancellation. Consequently

\[
\left|U\frac{V'}{D'}-X\right|
<2^{133}\frac{2B+17/d+17/(128d)}{Q-B-17/d}
<2^{133}\frac{2B+1}{Q-B-1}.
\]

With \(B=56\) this is strictly below \(2^{-348}\). With \(B=15\) it is strictly below \(2^{-350}\). These statements apply before integer center rounding. The sign of a tiny numerator still requires evidence.

## 2. Round to odd, fixed coordinates and the gate

For \(q=AU V'/D'\), the center stores \(\lfloor q\rfloor\) unless there is a remainder and that integer is even, in which case it stores \(\lfloor q\rfloor+1\). This gives absolute error below one tick, including negative inputs. The previous bound proves \(|c-AX|<2\). The source-specific version gives \(<5/4\).

If a ratio is constant at every sealed site, the coordinate is its unweighted mean and \(X=2^{115}\sum_i v_i\). It is thus an integer in least-subnormal units. The signed floor formula

\[
c_{\rm snap}=A\left\lfloor (c+A/2)/A\right\rfloor
\]

recovers \(AX\) exactly. A check after projection gives the same guarantee whenever a constant projected ratio is proved. Never apply this step to an unresolved arbitrary coordinate. The executable checks the two extreme integer displacements for every possible raw total from \(-262144\) to \(262144\). It separately exercises all 2,560 signed reachable nonzero midpoint values with center displacements \(-1,0,1\). Snapping returned the canonical ties-to-even word in all 7,680 tests. The uncorrected perturbed centers picked the other endpoint 2,560 times.

Every BF16 midpoint is an integer multiple of \(A/2\) on this center grid. With absolute center error strictly below 2, the only ambiguous integer distances from a midpoint or zero are 0 and 1. The code checks exactly that range. A different rounding boundary below a binade transition lies at least half a least-subnormal unit away and cannot be crossed unnoticed.

An empty projected numerator mask proves zero. A nonempty mask proves a nonzero target because \(e^{1/512}\) is transcendental and the nonzero integer Laurent polynomial for an active lane cannot vanish there. The existing strict tiny test therefore excludes zero output safely. For a center peak of 15 units or more, half-spacing yields vector error at most \(\max(1,m/128)+4/A\) and target norm at least \(m-2/A\), proving strict delivery accuracy.

For a small vector the equivalent acceptance test is \(\|99X-100Z\|\le10\|Z\|\). In grid units, adding 198 to each absolute center residual bounds the true residual. The separate strict exclusion uses the lower bound \(\max(0,|c_i-AZ_i|-2)\) on the distance to the entire nearest lattice, since that distance is 1-Lipschitz and \(Z_i\) was nearest to the center. The norm upper bound uses \(|c_i|+2\). Thus a strict exclusion remains valid even if the canonical word is ambiguous. A signed contact flag remains an independent obligation.

## 3. Exponents, widths and reserve

| Computation | Upper bound on magnitude bit length |
|---|---:|
| Inner and macro factors | 489 and 494 |
| Single aggregate tick total | 19 |
| Inner dot over one macro block | 507 |
| Inner dot times macro factor | 1,001 |
| Final denominator | 505 |
| Final signed numerator | 512 |
| Numerator shifted by 474 before division | 986 |
| Quotient and denominator inputs to remainder product | 482 and 505 |
| Remainder product | 987 |

The inner sum of absolute ticks is at most \(2^{18}\), even over a subset. Before the macro multiplication, this gives the 507-bit bound. The total magnitude of a signed numerator after shifting is below \(55\cdot2^{18}Q+17<2^{512}\). A 512-bit magnitude is actually attained in the positive-mass stress packet. This value only enters additions and a left shift, so it incurs wide debits without exceeding the 511-bit multiplier rule. All result magnitudes are below the 1,023-bit limit. No second ROM is needed. The full bank and previously charged constants still use 69,322 public bytes.

Write \(J\le1024\) for the sites, \(P\le J\) for the occupied projected scores and \(a\le5\) for active fields including the denominator. The medium branch costs at most

\[
(7J-5P+57)+(2+3a)P+(a-1)+10a\cdot17+1368
+101+4+13+17+96+12+245.
\]

The terms account for projection, score decoding with inner multiply/adds, first nonzero comparisons, outer groups, all ROM blocks, the direct miss prefix, active field tests, failed high selection, classes, centers, snaps and the gate. The inner product inputs have combined bit length at most 508. Outer group multiplication, right shift and accumulation cost at most 4, 3 and 3 credits. Centers cost at most 24 per lane, including the possible 512-bit input shift. The inherited gate ceiling is ten initial operations, at most 36 per small lane, four for the delivery comparison, 21 per fallback lane and three for the strict comparison. The large path is cheaper.

The displayed bound is at most \(7J+12P+2767\). The announced \(7J+12P+3300\) is therefore conservative and peaks at **22,756**. The optional direction and projected-ratio corrections are separate. A packet with pending corrections may spend more than the initial reserve, up to the 24,576 live cap. The reader explicitly switches its reserve to that cap when needed.

The medium route is selected when \(7J+(6a-3)P+2900+578a>24576\). Checking the two sides of this threshold and both legal extremes gave 10,031 selector tests. The first possible site counts are 553 with all five fields active, 692 with four fields, and 907 with three. It cannot be selected with only two active fields. These are schedule counts, not frequencies on a dataset.

## 4. Controls and a flagged discrepancy

All examples use legal synthetic rows, signed query \((15,1)\) and independently packed wire bytes. The test constructs the compact seal from the corresponding sorted sites. This bypasses the outer batch router. For each packet the checker also calls the medium arithmetic in isolation, verifies the full dot products including signed floors, bounds the target from independently computed weights, and checks the words against a BF16 codebook search. Six selected packets are separately passed through the pinned directional preparer. The complete returned dictionary from the normal and bulk grouping paths must agree at the full cap. Exact-cost replay must match it too. One credit short and zero must deny with no words.

| Selected bare packet | Sites / scores | Actual plan | Online credits | Observation |
|---|---:|---|---:|---|
| sweep552 | 552 / 552 | Q816 | 23,346 | Last high-only size in the full-field sweep |
| sweep553 | 553 / 553 | Q488 | 12,068 | First medium size |
| sweep1024 | 1,024 / 1,024 | Q488 | 21,763 | All 17 macro blocks |
| mass1 | 1,024 / 1,024 | Q488 | 21,225 | 512-bit numerator |
| allzero | 1,024 / 512 | Q488 | 10,635 | Exact projected cancellation |
| tiny3 | 960 / 480 | Q488 | 12,332 | Strict impossibility |
| tiny4 | 960 / 480 | Q488 | 12,245 | Small certified delivery |
| mid | 1,024 / 512 | Q488 | 22,908 | Last flag retained, canonical words |
| permuted | 1,024 / 512 | Q488 | 22,909 | Last flag retained, one odd endpoint |

In the last two packets, two sites of two rows each project to every score. Their four-row totals are \((257,259,-257,-259)\) or the same values with the last two interchanged. Every projected ratio is constant and at a true BF16 midpoint, yet individual site ratios are not constant. The original check costs five credits per score and can check only three lanes with the remaining budget. For the permutation the last issued word is **48897** versus ties-to-even **48896**. These are equally close, both accurate. The returned uncertainty mask is 8. There is no false nearest certificate.

On both packets, actual directional preparation spent 93,091 credits and produced four certificates. The direct path then returned the exact ties-to-even words with no uncertainty for 105 online credits. The bare-packet observation therefore does not demonstrate a failure of the prepared policy.

## 5. A separate four-credit alternative

For a trusted F348 center, a possible constant ratio has the only possible raw total

\[
t=\left\lfloor(c+2^{462})/2^{463}\right\rfloor.
\]

Check every occupied \(s\) by \(2^{11}v_s=c_s t\). If all pass, the exact center is \(2^{463}t\). Necessity follows from the two-tick enclosure and the spacing between possible unweighted totals. Sufficiency follows by summing the equalities with the exact exponential weights. Each check requires a shift, a narrow multiplication and a comparison, four credits. This calculation is confined to the separate test script.

For both midpoint fixtures the code recomputed the original prefix cost of 15,159 and reproduced the original branch's exact final prices before comparing the alternative. The proposed scan spent **23,446** credits total and resolved all four lanes. It costs more online in these examples because it completes one additional scan. Both final-row mutations were rejected. This is a counterfactual for an unaugmented packet and does not replace the original direction certificates or claim a general speedup.

## 6. Why the homogeneous tuple can still lose a side

There are \(128^{72}=2^{504}\) coefficient lists in \([0,127]^{72}\). They produce fewer than \(2^{503}\) different integer sums against the first 72 Q488 inner weights, since each weight is below \(2^{489}\). Two lists agree. Their signed difference \(b_i\) has a vanishing integer dot product and a nonzero true exponential dot product by transcendence.

Place these 72 scores inside a 512-score, 1,024-site setup with two sites per score, four rows total per score and baseline aggregate 257 ticks per score. For example, every integer score from \(-256\) to 255 can use the key pair \((\lfloor s/15\rfloor,s\bmod15)\) and its displacement \((1,-15)\), with query \((15,1)\). Vary the aggregate on the 72 selected scores by \(\pm b_i\). The resulting totals from 130 to 384 fit four legal rows. The changes cancel in the inner dot before the macro floor. Signed variants give the same Q488 tuple as the original midpoint but have strictly different true sides. Additional active lanes can be held fixed. Thus the canonical decisions cannot follow from the tuple alone. This is an existence proof, not a generated collision, and it does not rule out proof from the original projected bins or directional evidence.

