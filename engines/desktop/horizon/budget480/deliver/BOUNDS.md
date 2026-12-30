# Compact one-stage certificate

## Arithmetic model

The raw planar contract has 2,048 rows, with two key ticks and four value ticks in [−128,128]. For the signed query (a,b) with 1 ≤ |a|+|b| ≤ 16, project each of the J occupied key pairs onto s = ax + by. Combine equal s by exact summation of counts and all four values. Retain denominator-only buckets. Let P be the resulting score count, c the count in one bucket, and V the signed sums there. In least-subnormal BF16 units the exact coordinate is

    X = 2^126 Σ V exp(s/512) / Σ c exp(s/512).

Form h = s >> 6 and t = s mod 64. Take A and B as floors of 2^R times exp(64h/512) and exp(t/512). The retained weight is (A B) >> (2R−Q). The 129 fields include zero twice. Q480 at R=480 takes the upper 61 bytes of each verified Q672 field. R=496 takes the upper 63 bytes. The checks use the actual pinned Q672 bank, verifying floors again by a Taylor interval for exp(s/8192) followed by four outward squarings. The tail after degree 135 is bounded by twice the first omitted magnitude. All 4,097 scores are checked.

Write the retained weight after unscaling as (1−δ) exp(s/512). It is strictly positive. Replacing each factor by a floor followed by one final floor gives

    0 ≤ 2^Q δ < (exp(4)+1) / 2^(R−Q) + exp(4).

Use 111 on the right if R=Q and 56 if R≥Q+8. Under the true distribution, the standard deviation of the individual scaled tick is ≤2^133 and that of δ is at most half its range ρ. The covariance identity for perturbing a ratio then gives coordinate error ≤2^132 ρ/(1−ρ). The rows below all put this error strictly below 2^−F.

| R | Q | F tested or supported | Worst upper bound on 2^Q δ, rounded up | Highest product width |
|---:|---:|---:|---:|---:|
| 480 | 480 | 340, 341 | 80 | 966 |
| 486 | 486 | 347 | 67 | 978 |
| 488 | 480 | 342 | 51 | 982 |
| 494 | 486 | 348 | 51 | 994 |
| 496 | 487 | 349 | 50 | 998 |

For K = 2^F, divide each retained signed numerator shifted by 126+F by the common denominator using floor division. Preserve an exact quotient. Otherwise increment an even quotient by one to select the odd neighbor. The resulting center μ has |μ−KX| < 2. This preserves rounding of the retained ratio because every midpoint and zero boundary is even on this grid. The retained ratio can still round differently from X. [The contacts](CONTACT.md) demonstrate that distinction.

For Q≤487 the denominator is below 2^(Q+17), the absolute numerator below 2^(Q+24), and the largest shifted dividend below 2^986. Since |N|≤128D, the floor quotient has magnitude at most 2^(133+F). Its product with D is below the same 2^986 bound. All multipliers take inputs of at most 511 bits. The weight times a 19-bit absolute coefficient has summed operand lengths ≤511 when Q≤486. At Q487 only |V|=262,144 can exceed this sum, forcing P=1. The four possible wide surcharges then cost at most eight, covered by unused public-load credits.

## Gate

Use the original grouped Orbit precision-independent gate with a single-width square and the positive comparison shifted by 2F. An all-zero projected numerator vector gives four exact positive zeros. Otherwise the true target is nonzero by transcendence of exp(1/512) and the nonzero integer Laurent polynomial in at least one lane.

- Below the tiny threshold max |μ| + 2 ≤ K/2, the nearest vector is zero and every nonzero target fails.
- With p = max |μ|/K ≥ 15, nearest rounding of the center gives a relative error bounded by (max(1,p/128)+4/K)/(p−2/K) < 0.1. The componentwise rounding radius is at most max(1/2,p/256).
- For the remaining subnormal lattice, put x=|μ| and k=nearest-even(x/K). Accept if Σ(|99x−100kK|+198)² ≤ 100 K² Σ k². This completes the square on the entire radius-two box. Exclude only if Σ[10 max(0,|x−kK|−2)]² > Σ(x+2)², using the 1-Lipschitz distance to the integer lattice. Otherwise retain HOLD.

The largest squared argument is below 66K in the small branch. F≤349 leaves its multiplier and result inside the allowed widths. A positive result certifies the actual words. No general theorem of nearestness, coverage or dominance over a finer precision gate follows.

## Credit bound under the pinned tariff

| Operation | Upper credits |
|---|---:|
| Two products, score add, presence test, five additions on repeats | 11J−5P |
| 129 public reads at four each, no cross-query reuse | 516 |
| Two index operations, wide product, wide right shift | 9P |
| Denominator and four dots, with first nonzero checks | 15P+4 |
| Four ratios and retained remainders | 88 |
| Signed rounding, optional contact detector and all gate tests | 245 |
| Spare for dispatch | 6 |
| Total | **11J+19P+859** |

Each leading zero costs one comparison and displaces a product and add. A first nonzero can cost one extra per lane. Testing all four numerators every time changes the ceiling to 11J+23P+855. With direct projection and P=J, the respective limits are 790 and 697. At 558 sites the maximum bills are 17,599 and 19,827. The worst gate estimate is attained on an arithmetic probe. The absolute values, peak and threshold checks cost at most 10. Each small lane needs 15 for signed rounding and contact, one for kK, eight for the residual argument, seven for a wide square and addition, and five for the right side. Charge four for the positive comparison, 21 per lane for the negative test and three for the final comparison. This gives 10 + 4·36 + 4 + 4·21 + 3 = 245. For a large magnitude 22 per lane suffices. Each jam uses a shift at one, division at ten, product at four, subtraction at three and four parity credits.

One alternative generates all integer products for each coordinate with 128 additions and 128 subtractions from zero. Another pays 8,192 additions at startup for the 32 nonzero coefficient rows and keeps zero as a zero-filled row. Read the two required 514-byte rows in seven loads each. Public size is 16,962 bytes for 33 rows plus 8,127 for the Q496 factors. Including the inherited complete 7,122 startup and three new thresholds, this second design charges 15,317. Use fixed signed 16-bit fields. Release the two rows after projection. The direct price replaces 4J by 512 or 56, giving **7J+19P+1,371** or **7J+19P+915**. Both models use direct grouping and first-nonzero checks. At J=P=910 the public version has only one credit left after its six-credit dispatch reserve. Extra selection, zero or certificate work needs its own margin.

## Packets and storage

Store J in 16 bits. Each site uses two signed 9-bit keys and a 4-bit layout tag t=floor(log₂ c). Four signed (9+t)-bit sums cover both endpoints because 128c < 2^(8+t). Store either a 12-bit count or its full t+1 bits including the leading one. The tag selects one of twelve fixed record layouts. Compute t explicitly during preparation and bind the layout to the trusted construction. No numerical reconstruction of c is required on read. For validation, reject impossible counts, inconsistent width tags, noncanonical packing and raw mismatches. Only structural field selection, fixed-layout decoding and indexing are outside the numerical price. A dynamic implementation doing arithmetic to recover a width must separately reprice it.

Since t≤c/2, Σt≤1,024. The exact maximum is Jk + floor(2048/2^k) − J for k=floor(log₂(2048/J)). Each increment to t costs successive powers of two in c. Paying the cheapest increments first attains that envelope. The two layouts need 16+70J+4Σt and 16+59J+5Σt bits. Round to bytes and then to visits of 512. The 15-visit capacities are 818 and 954 respectively.

| J | P | Second layout, worst bytes | Project by additions | Project by public rows |
|---:|---:|---:|---:|---:|
| 558 | 558 | 4,758 | 15,879 | 15,423 |
| 818 | 818 | 6,675 | 22,639 | 22,183 |
| 892 | 892 | 7,221 | 24,563 | 24,107 |
| 910 | 910 | 7,354 | 25,031 | 24,575 |
| 954 | 954 | 7,678 | 26,175 | 25,719 |

At 954 sites an implementation can use 4,097 packed 12-byte slots, 1,908 live-score bytes, 8,127 cached public bytes and 4,096 temporary bytes within 63,295 logical scratch bytes. Axis rows can reuse the public-cache space. Preparation, slot initialization, scratch clearing, byte traffic, terminal corrections and timing require independent accounting. The credit counts describe a single stage and include no earlier failed stage. Dense 918 exhausted all three metered routes in trial02. A 954-site projection with P=100 completed in 9,020 public-path credits. A 790-site projection testing every numerator could deny despite enough space. These failures are preserved in the receipts.

