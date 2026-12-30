# Arithmetic and scratch for the 4,800-bit design

These are fixed logical upper bounds following the v2.9 arithmetic convention. A sum of $k$ supplied terms counts $k-1$ additions. Explicit Gram accumulations from zero and band updates from zero are charged. Constant multipliers count, while powers of two use shifts. The tally includes the longest geometry path, irrespective of short-circuit behavior.

| Online arithmetic | Products | Additions and subtractions |
|---|---:|---:|
| Restore coefficients and evaluate reduced exponential | 506 | 632 |
| 32 squares and 11 further powers | 688 | 645 |
| 65 contractions and signed normalizations | 1,170 | 1,170 |
| Preliminary side, midpoint and slack | 256 | 384 |
| Exact midpoint identities | 448 | 0 |
| Pack and accumulate ten Gram blocks | 640 | 896 |
| Unpack lower Gram triangle | 0 | 46 |
| Polar matrix and 13 bands | 105 | 91 |
| Sign dot, absolute sum, two endpoints | 36 | 52 |
| Shifted coefficient signs | 0 | 78 |
| Row sums | 0 | 42 |
| Four possible dominance checks | 0 | 82 |
| Up to three polar pivots | 169 | 101 |
| Mass sum and encoding the negative penalty | 0 | 7 |
| **Total** | **4,018** | **4,226** |
| Budget | 5,158 | 4,522 |
| Remaining | 1,140 | 296 |

In addition, 64 rounding divmods, 64 preliminary side comparisons and 448 signed identity comparisons are explicit. The ledger excludes scalar exponent and index arithmetic, shifts, masking, OR, absolute value, bit lengths, sign handling, comparisons, conditional branches, BF16 coding logic, movement, address calculations, input validation and offline provisioning. For example `i+side` is an index change. The signed comparison `nh >= z*dh` uses one charged product, with no explicit subtraction. A device that realizes a comparison via a subtraction still incurs physical work. Counts alone give no latency or speed claim.

## Derivation

* Each of 126 noninitial coefficient steps uses two coefficient products, two query products and five additions including carries. The implicit constant adds two products and two additions. A four-digit convolution costs 16 products, nine within-position sums and six carry additions.
* The seven-bin raw dot costs 18 products and $1+5\cdot3$ additions. Its first two lower limbs start directly with the second bin's terms. Two more additions normalize it. A midpoint uses one addition for the adjacent sum, three slack subtractions and two carry additions. The same midpoint feeds the exact identities.
* Four packed sums are formed per coordinate. Sign replication builds their widened versions by shifts and OR. Ten updates per coordinate use one product and one addition each. Ten biases and 36 center removals recover the Gram entries.
* The seven auxiliary terms and 28 triangular entries use three products each. The auxiliary terms use one subtraction each, matrix entries use two, and 28 band updates use one each.
* For 13 sign coefficients the dot takes 36 products and 34 additions. Add 12 for the norm sum, two for radius adjustments and four to normalize both endpoints.
* Two direct pivots update 21 and 15 distinct entries with two products and one subtraction each. The third uses 18 products and nine subtractions for the adjugate, three products and two sums for its determinant, 36 products and 24 sums for the left factor, and 40 products and 30 additions or subtractions for the lower final block. Dominance costs at most $\sum_{k=4}^7k(k-2)=82$ additions.

## One possible logical scratch schedule

The storage below is an implementation schedule using compact slot sizes and symmetry. The Python reference materializes additional objects and may retain references longer. No peak RAM measurement or existing in-place implementation is claimed. The bank and ROM are separate. Each phase reserves 1,024 bytes for scalar control, output words, short arrays and the small fixed metadata. A temporary lane is 320 bytes. Dead storage may be reused between phases.

| Phase | Live blocks in addition to 1,024 B | Total B |
|---|---|---:|
| Weight creation | 39 × 208 B digits, 20 temporary lanes | 15,536 |
| Proposal and Gram | 39 × 208 B digits, ten 320 B blocks, eight 40 B inputs, six 240 B contracted digits, four 128 B and four 192 B packed operands, 20 temporary lanes | 21,776 |
| Gram decoding and bands | 39 × 208 B digits, ten 320 B blocks, 36 × 80 B Gram entries, seven 80 B auxiliaries, 28 × 80 B polar entries, 13 × 80 B bands, 12 temporary lanes | **22,896** |
| Interval | 39 × 208 B digits, 28 × 80 B polar entries, 13 × 80 B bands, six endpoint lanes, 20 temporary lanes | 20,736 |
| First two pivots | 28 × 80 B polar entries, 13 × 80 B bands, six endpoint lanes, 21 × 160 B and 15 × 320 B reduced entries, 20 temporary lanes | 20,784 |
| Third pivot | 28 × 80 B polar entries, 13 × 80 B bands, six endpoint lanes, nine 160 B adjugate entries, 12 × 240 B left products, ten 320 B final entries, 20 temporary lanes | 20,144 |

For the power phase, four source parts, eight split digits, a carry, position sum, partial product and retained low part fit within 20 temporary lanes. Coefficient restoration is complete before the power products begin. During rounding the two contracted triples have separate slots. The proxy index and signed midpoint fit the control allocation. A Gram product can use a single additional lane. During decoding, unpack one block at a time before forming the seven auxiliaries. Subsequent polar and band entries use individual multiply-add temporaries. The interval uses three accumulated limbs and independent normalization temporaries. Shifted-sign work can reuse 13 temporary lanes after the endpoints are formed. Retain the original bands for the nonzero test. Release all weights before pivots. Store symmetric matrices by lower triangle, discard the first two reduced matrices after selecting the third pivot, and index the original matrix to form the adjugate entries. The 3×3 source block may be referenced directly.

The 208-byte weight slots accommodate an upper third of up to 1,618 bits. The 240-byte contracted slots fit the less than 1,905-bit magnitude bound with sign room. The 80-byte entries fit 613 magnitude bits. The 160-byte and 240-byte slots suffice for 1,203 and 1,806 magnitude bits respectively. The primary arithmetic and temporary lanes remain 2,560 bits each.

With the 16,727-byte byte-aligned bank, 651-byte image and 22,896-byte scratch reservation, this schedule totals **40,274 logical bytes**. Reserving the entire allowed 24,576-byte scratch instead would give 41,954 bytes. Neither choice charges executable code or optional offline diagnostics.
