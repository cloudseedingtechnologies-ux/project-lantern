# Summit • independent raw-wire referee

All 294 addresses across 24 distinct wires agree with the physical ledger. The exact 10% condition admits a BF16 vector on 214 addresses and excludes every BF16 vector on 80. There are 12 exact midpoint coordinates, four exact zeros and 208 negative values that round to signed zero. These are stress cases in a bounded synthetic model. The grader reads the physical rows, addresses and output files. It imports no candidate code and uses no challenge family labels.

| Reader | Accurate | Strict exclusions | HOLD | Exact signed vector | Claimed nearest | Different value | Sign only |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arc12 | 191 | 40 | 63 | 159 | 137 | 11 | 21 |
| Shore | 214 | 80 | 0 | 197 | 190 | 1 | 16 |
| Ripple | 214 | 80 | 0 | 197 | 191 | 0 | 17 |

Seven Shore matches and six Ripple matches retain at least one uncertainty flag. Every claimed nearest vector was correct. Every differing word in an arm that reports uncertainty was covered by its risk mask. The full receipt records 14 arms and the 47 flagged Shore or Ripple deliveries. Each flagged entry gives the reader, wire ID, address, independently derived nearest words, returned words and risk mask in that order. A HOLD contains no words.

Compared with Arc12, Shore lost signed nearestness at sky19 (−15,−1) and (13,−1). Ripple lost it at sky18 (−2,1) and sky19 (10,−1) and (13,−1). All five were zero sign changes on previously unproved results. Neither reader lost an accurate delivery.

## Why the signed midpoint matters

For sky00 at (−4,1) the target's first coordinate lies strictly below the midpoint 257/512. Its difference from that midpoint is in

    [−3999795248, −3999795247] × 2^−870.

The nearest words are 3f00 8000 8000 bf02. Shore returned 3f01 8000 8000 bf02. Ripple matched all four. Both passed the vector test and flagged the first coordinate as uncertain. Agreement with the reference after the fact cannot turn that flag into a certificate.

Here is a second way to settle all four directions on that address. Set T = exp(1/512), take scores s = −4x + y and use contact ticks t = (257, 0, 0, −259). For each lane, collect the integer polynomial

    P(T) = sum over rows of (4v − t) T^(s+166).

Its sign equals the sign of the deviation from t/512. Exact running sums divide P by 1−T until the coefficient sum is nonzero. The four multiplicities are 24, 14, 10 and 14. They are even. Outward Horner evaluation of the quotients on a grid of step 2^−680 gives strictly negative upper endpoints for all four. The first quotient is enclosed by

    [−912683070458869477244412, −359170679350556745955999] × 2^−680.

The largest absolute stored Horner endpoint on this check occupies 753 bits. The demonstration uses Python integers and larger intermediate products. It supplies no priced integration claim. Targets and address were inspected before this diagnostic.

## Independent arithmetic

1. Decode six biased signed fields of nine bits from each seven-byte row. Reject nonzero padding, an invalid field, a duplicate physical address or disagreement between the four pinned inputs. Group by score after subtracting the minimum. This removes a common positive exponential. Exponents in T run from 0 through at most 4,096.
2. Sum the first 181 terms of exp(1/512) exactly by factorial recurrence. Twice the first omitted term dominates the tail since successive ratios are below 1/2. Enclose T and its powers by repeated outward interval multiplication at scale 2^2048. Count and signed value sums are exact before multiplying by interval endpoints.
3. In units of the least BF16 subnormal the target is X/D, with X equal to 2^126 times the signed totals and D the count total. Determine each sign and locate the two bracketing finite BF16 magnitudes by binary search. Compare 2X against the midpoint tick times D. A straddling comparison must be an exact coefficientwise polynomial identity or the audit fails. Select even on ties, positive zero for an exactly zero target lane and negative zero for negative underflow.
4. For integer grid words Z, enclose 100 sum (X − ZD)^2 − sum X^2. Accept an upper bound of zero. A positive lower bound for the nearest vector excludes every other vector by separability of squared distance. Require a decisive interval. Independently test every actual delivery as well as each nearest vector.
5. Recompute word differences, mask coverage, claims, losses and counts against the physical results. The receipt's independent digest commits to a compact JSON list, in input order, of raw SHA-256, the two query coordinates, verdict, nearest words, tie mask and zero mask. The script checks outcomes with potentially large integers. It does not revalidate the implementation's operation prices, memory or derivation of the logged proofs.

## Reproduce

Run from the research root. The four directory arguments may point to other copies of the same pinned inputs. The standard library is sufficient.

~~~sh
(cd sky_referee && sha256sum -c SHA256SUMS)
python3 -IBS sky_referee/controls.py
python3 -IBS sky_referee/verify.py work/fsky work/zsky work/qsky work/rvsky | cmp - sky_referee/receipt.json
~~~

The package retains the charged readers and physical inputs separately. The controls include exact equality at 10%, the zero rule, signed underflow, ties and deliberate false claims. V72 remains on HOLD, 407 quarantined and #426 paused.
