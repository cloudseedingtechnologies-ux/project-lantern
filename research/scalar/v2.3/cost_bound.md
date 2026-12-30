# Numerical credit bound for v2.3

The corrected v2.2 arithmetic tariff suffices for the full P route on every correctly sealed 2,048-row instance of this contract. This includes a failed root gate followed by an occupied scan of all 257 keys and another gate. It does not imply that the second gate passes.

| Stage | Upper charge by source count | Rounded allowance |
|---|---:|---:|
| Newton preparation | 597 | 600 |
| Constant test and remaining root evaluation | 479 | 500 |
| One certification gate | 527 | 550 |
| One fine key including explicit occupancy | 44 | 45 |
| P with two gates and all 257 keys | 13,438 | **13,765** |
| X with one gate and all 257 keys | 11,835 | **12,115** |

The rounded P allowance leaves 10,811 of 24,576 credits. It uses at most nine record reads, two gate attempts and zero raw page opens. X uses eight reads and one gate. The bound covers only the numerical function bodies in old/numeric.py and fine.py under old/meter.py with the arity correction in old/regulated.py. It excludes decoding and traversal overhead, quota enforcement, construction, integrity checks and independent replay. This is a static bound in the agreed currency, not a timing estimate.

## Counting the executed source expressions

Multiplication costs 2, floor division 8, ROM fetch 4. Other relevant basic operations cost 1, including unary negatives, explicit comparisons, bit lengths, binary extrema and arithmetic inside array indices. Wide charges are addressed below. Argument unpacking, ordinary iteration and assignments have no separate price. Neither numerical path calls a square root.

- A scalar interval scale costs 5, a pair addition or subtraction 2, a lookup with a multiplied key 8, and one outward pair division 18. With the explicit test on stats[0], the fine kernel uses at most 1 + 8 + 5 × (5 + 2) = 44 per key. Empty bins cost just one comparison.
- At most eight knots give 28 + 24 for the two normalization products and 64 for the weights. Coefficient generation uses at most 8 × (13 + 5) plus 28 × 3 for the shrinking difference table including index subtractions. The two endpoint loops cost at most 1 + 2 × (80 + 2 + 15 + 7), including the unary negative on the first endpoint. Final rescaling and extrema cost 44. Total at most 597.
- The key-variance test costs 17. A constant result then adds 8 for division, 8 for lookup and 25 for scaling. Otherwise the moment path adds 2 + 5 × (56 + 16 + 20) = 462, including both residual bucket offsets, interval composition and outward rounding. Only one branch executes.
- A gate costs 1 for the mass check. The four nearest-word arguments cost 6 each. Each nearest-word body costs at most 38 by charging all short-circuit alternatives. Each lift and rescale costs at most 12. For two denominator endpoints the four coordinate loops cost 29 apiece before wide surcharges, plus one comparison per endpoint. The subtotal is 1 + 4 × (6 + 38 + 12) + 2 × (4 × 29 + 1) = 459. Add at most 2 × (8 × 4 + 2) = 68 for wide operations.

## Width guard

The absolute unscaled column sum is at most 2¹⁸, and each knot difference is less than 2⁸. Directed Q128 table entries are below 2¹³⁴, and forward differences are below 2¹⁴¹. R is below 2⁴⁸ and W below 2⁶⁴. Before the W rescaling the coefficient magnitudes are below 2¹⁸⁹. An endpoint evaluation of at most eight such terms with products of at most seven knot differences has magnitude below 2²⁴⁸. Allow 2²⁴⁹ for the endpoint residual coefficient. Ordinary rescaled products and sums are below 2³³⁰. The last product buckets are bounded by 2⁸² each. Both residual contributions and all partial sums fit below 2³³⁴. The positive common denominator can only shrink the outward integer magnitude. The direct histogram path fits the same bound.

Thus, through word generation and the arguments to the final squares, even a loose 500-bit envelope suffices. In particular, the lifted proposal uses at most 2¹³³ in magnitude, and the normalization shift is bounded by clipping the quotient to one. Before the final squares the largest products have operand bit lengths summing to less than 511. The only possible wide charges are the two squares and their two accumulator additions per coordinate and the two final comparisons. Four squares of values below 2⁵⁰⁰ and their sum fit the 1,024-bit lane. The fixed widths, field limits and lack of pathological records are premises. Recheck the source counts if the tariff, encoding, dimensions, grid or gate changes.
