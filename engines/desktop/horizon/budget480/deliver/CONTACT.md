# A common score shift can reverse two rounded answers

**Finding.** On the numerical test the true first BF16 word is always 3f00. On the separate sign test the two tiny lanes must round to 8000 and 0000 in that order. Both numerical proposals are strictly within 1/256 relative error in every case. They can disagree on the final rounding, or agree on the wrong side. All eight wires use the same legal query (15,1), 732 sites, 732 occupied scores and 2,048 rows. They encode two mathematical targets.

| Lowest score | Low first word | Medium first word | Medium residual | Signed nearest for low / medium |
|---:|---:|---:|---:|---|
| −2016 | 3f00 | 3f01 | +70 | yes / no |
| −2048 | 3f01 | 3f01 | +3,207 | no / no |
| −2047 | 3f01 | 3f00 | −3,176 | no / yes |
| −2042 | 3f00 | 3f00 | −1,913 | yes / yes |

The low formula multiplies Q243 floors without truncation to produce Q486 weights and uses F105. The medium formula multiplies Q496 floors and shifts by 506 to produce Q486 weights with F348. The same pattern holds for the sign test, in which an erroneous pair has the two signs reversed. Every tested center sits one grid step from the relevant boundary. Formula replay is independent of the actual Horizon dispatch, price and capacity. Use a candidate's actual route when reporting deliveries.

### Physical generation

~~~python
import runpy
c = runpy.run_path("contact.py")
for sign in (False, True):
    for start in c["STARTS"]:
        rows = c["rows"](start, sign_probe=sign)
        wire = c["wire"](rows)
        a, b = c["QUERY"]
        certificate = c["sign_witness"](c["group"](rows), sign)
~~~

Let T = exp(1/512). Fix the 77 integers u in FACTORS. Their product polynomial ∏(1−T^u) has degree 738, 732 nonzero terms, coefficient absolute sum 183,420 and largest magnitude 1,570. The factors were found by a development search that greedily minimized the next absolute coefficient sum over 1 ≤ u ≤ 25, with smaller u first on a tie. Several limits, orders and translations were explored. The retained four translations were selected for their contrasting outcomes. Treat them as regression controls.

For each nonzero coefficient p at exponent i, assign score s = start+i. In the first test choose the smallest positive c allowing 4V−257c = p with integer |V|≤128c. This uses 2,044 rows. Add four counts and 257 to the value sum at the first site, preserving its residual. In the second test put the four sums at (64c,p,−p,0), using c≥ceil(|p|/128) with the remaining counts on the first site. In both tests use integer quotient and remainder to distribute all values into valid rows. Map s to legal coordinates via x = clamp(floor(s/15),−128,128) and y = s−15x. Every translation multiplies all true weights by the same positive scalar, which cancels from the ratio.

### Independent certificate without the factor list

Start only from the physical counts and sums grouped by score. In increasing score order form a polynomial R of the residual 4V−257c for the first test, or of the second lane for the sign test, inserting zeros at gaps. Shift the lowest occupied exponent to zero. Whenever the sum of its coefficients is zero, replace it by the sequence of prefix sums with the final zero removed. This is exact division by (1−T). On these wires 77 such divisions leave a degree-661 quotient S with nonnegative coefficients and positive sum.

For T>1 this proves R(T)<0. Since T−1 < 1/511, T^661 < 9 and the shifted denominator D(T) ≥ 2,048,

    0 < τ = −R(T)/D(T) < 9 S(1)/(2,048 · 511^77) < 2^−482.

The first target is (257−τ)/512 in lane zero. The neighboring words 3f00 and 3f01 represent 256/512 and 258/512. The former is strictly nearest and even the latter has relative error (1+τ)/(257−τ) < 1/256. The other target is (1/2,−τ/128,τ/128,0) using its own denominator. Strictly negative and positive underflows force opposite signs. All candidate formulas pass a second directed Taylor interval comparison. The integer prefix certificate requires 54,639 prefix additions and reaches 219 bits, exceeding an online 24,576-credit cap even before other operations.

### Handling a contact

Keep an accurate delivery when the gate succeeds. If a center in the final stage lies within one integer quantum of a midpoint or zero, emit a separate unresolved-nearest flag unless another proof settles it. A strict radius of less than two quanta and integral boundary positions justify this guard. Leave exact projected-zero and exactly proportional lanes eligible for their own direct proofs. An offline pass can repair these examples using only the prefix certificate, then verify the changed word and keep both versions with separate receipts.

A narrowly scoped alternate check could generate the 739 signed coefficients at startup and verify the entire translated residual on a contact. The factor recurrence takes 27,677 coefficient subtractions and the resulting signed table occupies 1,478 bytes. Match the support count, span and each nonzero coefficient, using the exact occupied score and its shifted index. This is a proposed family-specific control. It would require its own metered implementation and validation on unseen data. A matching request identifier, agreement of two finite approximations or the request's provenance cannot substitute for the mathematical test.

