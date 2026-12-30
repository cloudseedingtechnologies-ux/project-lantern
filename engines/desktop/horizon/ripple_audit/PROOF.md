# Ripple • independent 64-residue audit

**Finding.** The signed-error bounds, fixed-lane handling and scheduling reserves are sufficient on the stated synthetic domain. A compact scratch schedule matters. Keeping all five accumulator fields, the full score map and all high factors live together exceeds the 65,536-byte allowance on a reachable input. Three concrete storage schedules fit. The audit leaves the reader unchanged.

## Factors and provenance

The integer score \(s=ax+by\) lies in \([-2048,2048]\). Use signed floor decomposition \(s=64j+i\), with \(0\le i<64\) and \(-32\le j\le32\). There are up to **65** occupied macro blocks. One group floor is charged to each occupied block, including a block whose numerator is negative.

The pinned wave64 builder starts with the two Q960 exponential seeds, constructs 64 residues and 65 macros and shifts away 144 bits. Its Q816 ROM stores residue \(i\) at \(i\) and macro \(j\) at \(j+96\). It occupies 13,287 bytes split into 129 low bodies and 33 shared remainder blocks. Ripple's Q488 reader instead consumes the inherited spectrum Q496 bank obtained from the Orbit Q672 factors. Macro \(j\) is at \(j+32\) and residue \(i\) at \(i+65\). Reading the final 62 little-endian bytes drops eight fractional bits. The Q488 reader never needs the high ROM in this plan.

For an independent check, the script bounds \(e^{s/2^{21}}\) by a degree-108 rational Taylor sum with twice the absolute first omitted term as padding. The argument has magnitude at most \(1/1024\). It squares outward 12 times on a 1,024-fractional-bit grid. The two endpoints give identical floors at all 129 addresses for Q816, Q496 and Q488. After permuting addresses, the medium values also equal the Q816 floors shifted down 328 bits. Negative scores use arithmetic right shift and nonnegative residue throughout.

Both builders fit 54,490 public bytes in total with the existing constants. Startup is 33,251 credits including the 8,134-credit increment. The exhaustive score checks bound relative loss before the group floors by 19 Q488 ticks, and absolute loss by 49 Q816 ticks. The largest evaluated upper bounds occur at \(-1910\) and \(1992\), respectively. All 4,097 integer scores are covered. Digests and measured widths are in receipt.json.

## Signed floors and acceptance

Let \(d=\sum_s c_s e^{s/512}\), \(v=\sum_s v_s e^{s/512}\), with positive projected counts \(c_s\), \(\sum c_s=2048\), and signed lane totals \(|v_s|\le128c_s\). The target \(X=U v/d\) uses \(U=2^{126}\) and least-subnormal units \(2^{-133}\). Here \(d>37\), \(|X|\le2^{133}\). For precision \(f\), compute \(D_f,V_f\) by accumulating the corresponding field against the integer residue factors, multiplying by the integer macro factor, then flooring after division by \(2^f\) once per block. This cost and error are incurred per field. Taking absolute values before the block floor is unsound.

**Q488.** With \(Q=2^{488}\), the two floor factors incur relative loss below \(B/Q\), where \(B=56\) follows from \(1+e^4<56\). The exact score check gives \(B=19\) for the pinned bytes. Then

\[
 |D_{488}-Qd|<Bd+65,\qquad |V_{488}-Qv|<128Bd+65.
\]

These bounds use the absolute weighted tick mass and survive cancellation. Consequently

\[
 \left|U V_{488}/D_{488}-X\right|
 < 2^{133}\frac{2B+65/d+65/(128d)}{Q-B-65/d}
 < 2^{133}\frac{2B+2}{Q-B-2}.
\]

For \(B=56\) this is below \(2^{-348}\). For \(B=19\) it is below \(2^{-349}\). The F348 center rounds to odd with error strictly below one grid tick, including negative ratios. Thus the center differs from \(2^{348}X\) by less than two ticks. Arithmetic right shift on a negative aggregate is essential. The inner dot needs at most 507 bits, the macro factor at most 494, and their product at most 1,001. A folded numerator can and did need 512 bits. It enters a shift, while the divide-remainder multipliers need at most 482 and 505 bits.

**Q816.** Put \(S=2^{816}\). Even if each factor misses by two ticks, the composed absolute error before the block floor is below \(2(55+2)+4/S<115\) Q816 ticks. Therefore

\[
 e_d=115\cdot2048+65,\quad e_v=115\cdot262144+65,\quad
 2^{821}<D_{816}<2^{833},\quad
 |X D_{816}-U V_{816}|\le U(128e_d+e_v)<2^{152}.
\]

The source uses \(E=2^{154}\). With signed unnormalized limbs \(K=2^{408}\), the product floor is exactly

\[
\left\lfloor (Kh+l)(Ka+b)/K^2\right\rfloor
=ha+\left\lfloor(hb+la+\lfloor lb/K\rfloor)/K\right\rfloor.
\]

The discarded remainder is less than one inner grid step, so it cannot carry across the second floor. The high and low signed accumulators require at most 427 and 426 magnitude bits. Outer multipliers take at most 427 bits and small-gate multipliers at most 430. Intermediates and shifted coordinates stay below \(2^{969}\) in the live high branch. The original tariff permits 511-bit multiplier inputs and 1,023-bit arithmetic results.

For a small center peak below 15, write \(D=D_{816}\), \(u=U|V_{816}|\). The center residual to its nearest word is at most \(D/2\). Both the distance to this fixed word and the distance to the **whole** BF16 set are 1-Lipschitz. A displacement bounded by \(E\) changes each squared signed gate by at most \(130DE+101E^2\), including a minimizing-word change. Four signed floors and scaling by \(S\) give total uncertainty below

\[
(520DE+404E^2)/S+4<2^{181}.
\]

The pinned guard \(2^{194}\) therefore suffices for delivery and strict impossibility. Substituting 49 for 115 gives the stronger source-specific \(2^{177}\) bound with the correspondingly smaller radial error. At large peaks \(m\ge15\), half-spacing gives error at most \(\max(1,m/128)+2E/D\) while the true norm is at least \(m-E/D\). This passes strictly. At true peak at most half a unit, zero minimizes the error. It fails for any nonzero target.

## Fixed coordinates and contacts

A nonempty projected lane polynomial cannot vanish at \(e^{1/512}\), which is transcendental. Exact zero is therefore determined by projected coefficients. A tiny computed numerator alone never proves zero. Equal ratios at all occupied sites, or a successful projected ratio check, imply \(X=2^{115}\sum_i v_i\), an integer multiple of \(2^{115}\). For those lanes only, snapping a valid F348 center to integer subnormal units recovers the exact coordinate. For Q816, a fixed nonzero lane whose doubled midpoint gap is at most \(2E\) must be exactly at that midpoint by the same spacing. The even endpoint is correct. Nonfixed contacts require a witness, a ratio check or an explicit uncertainty flag.

For the inherited small F348 gate, the identity \(\|99X-100Z\|\le10\|Z\|\) is equivalent to the inclusive 10% criterion. Adding 198 to each absolute scaled comparison residual covers two center ticks. A strict impossibility uses the nearest-distance lower bound reduced by two ticks and a target upper bound increased by two. Signed and numeric nearestness remain distinct. The current synthetic fixtures do not demonstrate universal completeness.

## Credits

Let \(J\le1024\) be occupied sites, \(P\le J\) projected scores, \(a\le5\) evaluated fields including the count and \(h\le65\) occupied high blocks. Projection costs at most \(7J-5P+57\). The probe runs only through \(P=800\), at \(2P+h\) plus fixed selection costs. Address offsets are structural. On the Q816 path the inner term is at most \((2+6a)P+(a-1)\), the outer term at most \(34ah\), and complete ROM loading costs 648. The decision costs at most 602 credits from a six-credit split, four lanes of at most 76 plus three peak credits, two nine-credit tests, four 64-credit gate terms and two final comparisons. Including prefix, live fields, projection overhead, selection, classes, leading checks and ROM gives a fixed upper bound of 1,462. Thus the declared

\[
7J+(6a-1)P+(34a+1)h+1900
\]

is conservative. An optional F105 stage adds at most \((4+3a)P+597\) against a 900 constant allowance. Projected equality tests there add at most \(20P\).

The Q488 inner charge is at most \((2+3a)P+(a-1)\), the outer at most \(10ah\). The fixed part excluding the probe is bounded by \(101+4+57+17+17+4+516+3250+96+12+245=4319\). This includes the prior direct miss, active fields, projection overhead, selection, classes, leading checks, all medium loads, all outer groups, center division, snapping and the ordinary gate. The declared initial medium reserve

\[
7J+12P+4700+\mathbf{1}_{P\le800}(2P+65)
\]

peaks at 24,156, below the 24,576 cap. Above 800 scores the medium choice is unconditional, even when a high plan might fit. The extra directional window and final ratio scans are separately guarded. Up to 16 witnesses costing at most 16 each, plus four 72-credit matches and the initial guard, require at most 545. A projected scan costs at most \(5P\), with the explicit 120-credit margin covering checking, snapping and rounding. The arithmetic reserve does not imply physical speed.

## Scratch and caveat

Use 14-byte projected records with a 13-bit signed score, 12-bit count and four signed 20-bit sums. A 4,097-entry 16-bit address map costs 8,194 bytes. Keep 512 bytes for occupancy, order, load flags and structural state, and 3,072 bytes for arithmetic staging. This allows 24 slots of 128 bytes, with reuse for products and shifts. During folding five running outputs and fewer than ten temporary arithmetic values suffice. After folding the accumulator area is free for the decision. The axis rows and previous F105 cache are dead before high folding. Factor bytes are viewed in place rather than duplicated as decoded objects.

| Schedule | Bytes |
|---|---:|
| Q488 with 1,024 records, map, 65 × 5 × 64-byte accumulator values and all 129 × 63-byte factors | 55,041 |
| Q816 with 800 records, map, 65 × 5 × 2 × 54-byte accumulators and all factors | **71,365** |
| Q816 with the map released after projection | 63,171 |
| Q816 retaining the map, reusing one factor buffer across inner and outer phases | 64,773 |
| Q816 retaining the map and factors, allocating only active fields | 64,659 maximum |

The 71,365-byte schedule exceeds the scratch allowance. This case is reachable with 800 scores, 65 blocks and two active fields if five pairs of slots per block are reserved. The independent scratch probe measures 162 ROM loads, all 13,287 bytes, and 19,071 credits on that input.

For a phase-reused factor buffer, the 64 inner entries and 65 outer entries occupy disjoint four-entry tail groups, so a single 6,695-byte area suffices without additional loads. Alternatively, allocating only active axes obeys \((6a+6)P+(34a+1)h+1900\le24576\) since \(J\ge P\). The script maximizes the compact layout over those constraints. Its largest bound occurs at 321 scores, 65 blocks and five active axes. These are explicit logical packing schedules, not measurements of Python object memory or a native allocator. The reference dictionaries do not demonstrate any of these compact lifetimes themselves.

