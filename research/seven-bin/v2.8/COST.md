# What the budget comparison counts

Both designs start with a validated seven-bin bank. They are separate policies. They never run back to back or use a referee to choose which output to send. The Python drivers also build the tables, run independent mathematical checks and record every proposal for offline analysis. That work is outside the per-query model.

## Primary test • Atlas

The comparison is to the projective reader in parent/checks/PROJECTIVE.md, with the original narrow arithmetic slot convention. The resource ceilings are shared. Actual amounts used need not be identical. Neither the variable-precision judge nor the optional polynomial factoring engine runs inside the verifier.

| Item | Allocation or work |
| --- | --- |
| Exact stream state | 7 × (21 + 64 × 37) + 4 = 16,727 bytes |
| ROM | 23 + 4 × 4 × 21 + 326 × 24 = 8,183 bytes |
| Scratch including control | 21,952 bytes, details in checks/PACKED.md |
| Total logical data | 46,862 of 49,495 bytes |
| Anchor dispatch and load | One selector plus at most two 192-bit word reads per field = 9 slots |
| Ordinary nonzero argument | Selector plus original 11 arithmetic slots = 12 slots |
| Conversion | Zero at pins and at zero. Else at most 699 Euclidean iterations plus at most three terminal divisions and parent scalar comparisons |
| Dense arithmetic | 5,154 products, 4,522 additions, 4 more order-validation products |
| Candidate and check | 64 nearest-even divmods, seven exact signed margins, no retry |
| Width | 2,560 bits signed, at most 2,549 magnitude bits required |

The quarter selector tests the low 147 bits of the absolute tick. The next bits select a record. The zero case is exact. The address, orientation, bit shifts and masks use fixed control logic. The slot metric counts arithmetic and the stated selector and anchor loads, with the parent table addressing and preload convention on the ordinary route. A memory port can align the 24-byte coefficient region independently of the byte-packed header and records. Even one extra physical byte before the 8,183-byte image to put offset 359 on a 24-byte boundary would fit the policy limit. The logical image itself has no such byte. Width checks, scalar order checks, carry and sign logic, divmod rounding and address calculations are real work outside the dense multiply and add counts.

The narrower standalone question about a single affine threshold uses two cross-products. It explains why the endpoints suffice. The actual scored policy always applies all seven controls to the bank. The impossibility proof for the second request is a mathematical result about the nearest word. A failed control alone only withholds delivery.

## Exploratory polynomial verifier • separate accounting

The proof implementation starts at predicate.certify. It uses the same state, a 7,680-byte image (128 header plus 59 × 128), and a logical 21,952-byte scratch ceiling. Total 46,359 bytes. Coefficient traffic alone is 7,552 bytes per full lookup. It replaces narrow exponential evaluation with wider work in the verifier. Do not score this as a 12-slot narrow comparison. The product count is an algorithmic count and does not equate long and short products in time.

| Operation | Integer products | Adds or subtracts |
| --- | ---: | ---: |
| 58 Horner steps, 12 squares, five powers | 75 | 58 |
| 65 seven-term sums for the sole BF16 proposal | 455 | 390 |
| 28 triangular inner products, 64 terms | 1,792 | 1,792 |
| Seven cross terms with the output | 448 | 448 |
| Squared norm of the output | 64 | 64 |
| Seven auxiliary scalars | 21 | 7 |
| Complete 28 Gram entries | 84 | 56 |
| Collect 13 bands and shift polynomial by one | 0 | 106 |
| Weighted prefixes | 0 | 13 |
| Matrix-vector product and final dot | 56 | 48 |
| Six displacements by powers of two | 0 | 12 |
| Maximum in this schedule | 2,995 | 2,994 |

The count includes accumulation into zero for the vector products. Use shifts for factors of two and the known power-of-two simplex radius. The prefix test costs 13 additional bitwise ORs and a signed branch. A successful prefix can also be classified as identity by a zero test. Otherwise use seven simplex margins on the same proposal. There are still 64 rounding divmods. This extra scalar work and the wider lookup are disclosed separately. No claim of equal memory traffic, instruction count, wall time or physical RAM applies.

A possible scratch schedule reserves 1,024 bytes for control and output, 16 × 48 for scalar scratch, 7 × 128 for lower weights, 28 × 80 for the symmetric triangle, 13 × 80 for bands overwritten by prefixes, 7 × 80 for output cross terms, 7 × 200 for the matrix product, and 13 × 320 for wide temporaries and margins. These consume 12,088 bytes of the 21,952 available. Stream each column once. Store the triangular entries only once. The same wide registers suffice for power generation, conversion, norm and Gram arithmetic in successive phases. This is a proposed layout for the polynomial method. Python allocates additional objects.

The coefficient mass bound is 401 × 2^592 < 2^601, including both halves of the symmetric matrix. The 13 prefixes have magnitude below 2^621 by the weighted binomial bound 3^12 × 2^601. Base powers multiply in fewer than 1,937 bits. Matrix-vector entries fit in 1,574 magnitude bits and final margins within 2,549. See the proof in Lantern_v2_8.pdf and the absolute-value checks in gram.py and predicate.py. The ROMs are compiled and verified once offline. Interpreter memory, code storage, compiler work, fixture generation, proof inspection and scientific replay are separate from the logical online budgets.
