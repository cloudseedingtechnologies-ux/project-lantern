# Demand · independent resource audit

**23,705 credits cover every full-budget physical query** for Line102 and Branch102 in the signed scalar model. Safe102 uses exactly one of these. The ceiling leaves 871 of the 24,576 credits free. It covers one complete high-precision walk and the entire permitted gate, including failed numerical tests. The original 24,179 ceiling is also valid. The strongest observed request in this separate development audit used **23,550**. This result concerns logical operation counts and packed storage. It has no device performance implication.

## Reproduce

From this directory inside the extracted release, use standard Python 3.12 or 3.13.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS ceilings.py | cmp - receipt.json

The script reads the locked reader sources in the sibling demand6 directory and requires no challenge data. Verify the outer archive first. The lock and its checksums bind the reader sources. No installation or network is needed. Both comparisons passed on CPython 3.12.14 and 3.13.5, Linux x86-64, Codex Cloud, single CPU 2, nice 19.

I reconstructed charges from ordinary reader arithmetic with a separate Python syntax observer, including the original unsigned gates from kernels.py and arithmetic.py. I compared counts and widths with bill.py and charge_gate.py. The observations cover 11 constructed streams, all 32 signed queries per stream and both readers, for 704 comparisons. A separate set of 68 abstract boxes checked the phase maxima, and 68 more near 10/11 exercised 24 positive, 28 strict negative and 16 unresolved fallbacks. The abstract inputs test the arithmetic only. The inequalities below apply independently of that sample. This is a hand proof supported by executable checks.

## Assumptions

Apply SPEC.md and PROTOCOL.md. A correct seal fully validates the raw rows and binds the packet. A lower query budget can deny service. Charge each addition, subtraction, unary minus, shift, bit mask, absolute value, bit length and comparison one credit. A maximum of four charges three comparisons. Multiplication costs two, signed floor division eight and one public step read four. An operand above 511 magnitude bits or a product with summed input lengths above 511 adds two once per operation. Multiplication inputs individually fit 511 bits. Results fit 1,023 magnitude bits.

Fixed field packing and sign extension, page traversal, index and loop control, query validation, routing by type or status, interpreting code, archive comparisons and audit work fall outside this numerical tariff. I retain the conservative extra charge for negating a negative key when constructing the Branch schedule. The literal syntax meter treats it as indexing. A setup bill is separate from the per-query limit.

The frozen one-time initialization charge is 1,316. It covers the 1,309 step credits and seven binary scale and mask operations inherited from the compact relay. It assumes six additional constants in branch.py are compile-time literals. If the implementation constructs all six by their declared shifts at startup, charge **1,322** once instead. This sensitivity includes a repeated construction of the inverse scale. It changes no online fee.

## Setup, storage and widths

Let J count occupied signed keys, B count occupied negative keys and C count schedule products. Range and group cost 30,720, occupancy costs 257, the four zero tests and four proportionality tests together cost at most 24J, and eight flag updates cost at most 24. Each update computes the bit index, shifts and adds. Line setup therefore costs at most **37,169**. Branch adds J+B+254+2C, at most 1,147, giving **38,316**. Both bounds occur on the fully occupied all-zero control. Safe costs at most **37,170**. A complete mask incurs one decision. A partial mask saves at least one three-credit update and costs two decisions. Selected Branch streams have J ≤35 and remain far below this ceiling.

A row needs 9 bits of key, 12 bits of count, and four signed fields of 20 bits each. The negative endpoint −262,144 is valid. Decode at most 257 rows. One page covers a fully masked query. For an active query, 6 + 3C + ceil(101J/8) bytes require at most eight 512-byte records with Branch and seven without triples. A query takes at most two attempts, zero raw opens and one 83-byte public step.

A conservative packed workspace retains 4,096 input bytes, 257×16 bytes of decoded rows, 254×3 bytes of triples, two 129-entry banks of 35-byte low powers, a 257-entry reordered low copy and a 128-entry reverse temporary each at 35 bytes, 257×84 bytes of high limbs, 83 step bytes and 64 scratch slots of 128 bytes. This totals **61,338 bytes**. An implementation may release the low tables before the high walk. Packet concatenation temporaries are released before these powers. The scratch slots can hold ten low and high totals, ten split accumulators, four centers, four words, eight gate term fields and 28 other temporaries. Sealing can instead hold two full packets, 257 rows in both 14- and 16-byte layouts, all triples, two 129-byte dependency maps and the same 64 slots in **48,666 bytes**. Each fits 65,536 bytes. The allocation including 20,480 raw, 15,872 summary, 69,649 public and 128 descriptor bytes stays 171,665. Python heap size is outside this packed design.

Use units of the smallest positive BF16 for centers. A positive Taylor majorant proves exp(4) < 55 and exp(8) < 4,096. The Q274 banks stay below 2^280 and products below 2^560. The retained Q250 weights fit 256 bits, mass 267 and signed sums 274. The 228-bit numerator shift fits 502. The walked weights fit 668 bits, split at 328 with a 340-bit upper limb. Recombined high mass D and numerator N fit 679 and 686 bits. The midpoint test multiplies a value below 2^134 by each limb of the mass. Both sides of the difference are nonnegative and fit 813 bits.

Dropping at most a fraction δ of each weight changes the mean per component by at most 2^134 δ/(1−δ), by centering on the original mean. Use δ ≤64/2^250 for Q250 and δ ≤512/2^656 for the walk. The latter counts a step loss and a floor loss per transition since weights and steps are at least one in unscaled units. A low mark below 16 implies |N| < 17D/2^126 and after flooring the final center still has magnitude below 17·2^498. Hence N fits 558 bits, the first 312-bit shift fits 870 and its signed quotient r has |r| ≤17·2^186. The remainder lies in [0,D), so shifting it left 312 fits 991 bits. Recombination multiplies r only by split mass limbs.

For the marked gate put U = 2^498. Each absolute center x < 17U has nearest grid point z ≤17U and |x−z| ≤ U/2. Both short-test factors have magnitude below 22U. The fallback uses 10z ≤170U and |99x−100z|+198 ≤67U+198. The two inner products by 99 and 10 in the latter expression have summed input lengths at most 510. The negative test uses smaller factors. The gate therefore takes at most **506 multiplier bits** and **1,013 result bits** since 4·(171U)² < 2^1013. Ordinary F102 centers have magnitude at most 2^235+2 before applying their much smaller gate.

## Online bill

| Phase | Derivation | Upper credits |
|---|---|---:|
| Mask and public address | One mask test, absolute query, sign and read | 7 |
| Low | Two root operations and increment, 254 products and shifts, 257 five-field rows | 14 + 254×7 + 257×16 = 5,904 |
| Mark | Four absolutes, three max comparisons, three shifts and two tests | 12 |
| High if needed | Split, all transitions, two limbs over five fields, recombine | 6 + 256×37 + 257×30 + 20 = 17,208 |
| Common ceiling | Includes at most one high walk | **23,131** |
| Marked center | Two mass split operations, four ratios | 6 + 4×45 = 186 |
| Ordinary correction | Four contacts, peak, four sign tests | 4×78 + 8 + 4×24 = 416 |
| Marked gate | Short then positive then either negative or signed suffix | 106 + 189 + max(93,12) = 388 |
| Ordinary gate | Short and suffix | 93 + 12 = 105 |

Each high transition costs four wide products and seven wide additions, shifts or masks. The 45-credit signed ratio consists of the numerator shift and division (3+10), split recomposition and subtraction (4+3+4+3+3), and the two final shifts, quotient and addition (1+3+10+1). The last addition has narrow operands since the two terms fit 503 and 312 bits.

One ordinary lane allows 9 for center formation, 17 for contact recognition, 1 for its test, 5 for the low distance, 3 for its guard and 4 for a tie check. The high distance costs at most 23, its guard 9, the direction 3, and the adjusted center and sign 4. The high-distance products are narrow because 134+351 ≤511. A near-zero sign lane gets up to 5 for eligibility, 4 for the low test, 12 for the high test and 3 for the final sign. The same high walk serves all these branches. These lane bounds deliberately allow combinations of tests that cannot all be taken.

The short marked gate costs at most 10 fixed and 24 per active lane, ordinary 13 and 20. Below those maxima a masked lane costs two. The positive fallback costs 5 fixed and 46 per lane. Per active lane, allow 2 for the mask, 1 for magnitude, 4 for level, 1 for shift, 1 for the quotient, 3 for the doubled remainder, 1 for the step, 4 for compare and rounding, 2 for word assembly, 3 for sign, 1 for restoring the grid value, 2 for scaling, 7 for the padded distance and 14 for two wide square accumulations. The negative fallback costs 5 fixed and 22 per active lane. No negative test is run after a positive proof and no signed-success suffix is paid after a failed positive proof. The suffix costs at most 12.

For a physical unmarked address, before ordinary flooring the peak is either below 1/4 or at least 16. Flooring changes a lane by at most one F102 unit. A contact correction changes the floor by at most two, and the near-zero correction cannot change a lane of magnitude greater than one. Thus either the small test or the large test is conclusive, or the mask is complete. Ordinary fallback is unreachable on this domain.

Consequently 23,131 + max(186+388, 416+105) = **23,705**. Even permitting the full gate on the ordinary branch gives 23,935. The earlier conservative bound uses 648 for ordinary corrections and 400 for the gate, giving 24,179.

## Sharp schedule decision using only J

This is a post-study analytical improvement. It does not change the locked Safe102 rule. Assume an incomplete mask, H ≥1 full-budget requests, and two selection credits. The net savings over committing to Line are

    G = 7H(254−C) − (J+B+254+2C) − 2.

In each sign, no descendant of a magnitude at most 128 exceeds 64 unless it is itself the original occupied target. Thus C ≤126+J. Put Δ = 126+J−C and P = J−B, with P including zero. One side has at most 127 nodes, so Δ ≥ B−64. On the positive side, at most 31 nodes have magnitudes 2 through 32. Each occupied magnitude can produce at most three distinct nodes above 32, counting itself, because the second halving is already at most 32. That side costs at most 31+3P nodes, giving Δ ≥ 32−2P. Together these imply B ≤ min(64,J−16)+Δ. Therefore

    G ≥ 896H − 508 − (7H+3)J − min(64,J−16).

The lower bound is attained for every J from 32 through 128. Use B = min(64,J−16) negatives, all other keys positive. On each sign include the 16 targets 67, 71, …, 127. These generate 33 through 64 and then all nodes 2 through 32. Add any other distinct magnitudes 65 through 128 until each sign reaches its count. Then C = 126+J. For J ≥128 one can occupy all 128 targets above 64 across both signs, giving zero online savings. Every such set can be populated with 2,048 valid rows and a nonzero value.

The largest count threshold with guaranteed nonnegative net savings for H = 1 through 32 is therefore

    floor((896H−492)/(7H+4))    for H ≤2
    floor((896H−572)/(7H+3))    for H ≥3.

For H = 1 this is **36**. Net savings at J = 36 are at least eight, and J = 37 can lose three. At H = 2 the threshold is 72 and at H = 4 it is 97. This diagnostic presumes the threshold is already supplied. It does not make future usage available to a sealed reader. A complete mask bypasses the numerical queries and never justifies a branch schedule.

## A near-ceiling pair

Two extra controls exercise all four large negative BF16 midpoint corrections. At q = ±1 write X = exp(q/512). Keep all 257 keys and choose counts in multiples of four. Start each lane with mean tick −257/4 at every key. Add or subtract in each lane the coefficients of

    P(X) = X^−88 ∏[j=0..33] (X^(1+j mod 10) − 1).

The 34 factors have the same sign, hence P is strictly positive for either query. The true normalized scalar in each lane is −257/512 ± P(X)/(128D), where D is the true weighted count. For s from 1 to 10 the absolute factors lie between s/(512+s) and s/(512−s) by 1+t ≤ exp(t) ≤ 1/(1−t) and reciprocal bounds. Similarly 512/(512+88) ≤ X^−88 ≤ 512/(512−88) and 3/4 < D/2048 < 4/3. The checker uses the still weaker lower endpoint (512−88)/512 and multiplies rational bounds. It proves

    2^−256 < P(X)/(128D) < 2^−252.

The exact magnitudes fall on opposite sides of the midpoint between BF16 0.5 and 0.50390625. Both readers correctly return four copies of bf00 or four copies of bf01 according to side. Each of the eight combinations costs exactly 23,550. All accepted the exact cap, and all withheld every word when given zero or one credit less than required. These are separate post-study tests.

## Development history

The first local calculation undercounted eight mask index subtractions in the setup ceiling. The fully occupied all-zero example exposed the error. The second attempted mark used an order-13 amplitude that remained below the marked region. Doubling and quadrupling that amplitude exercised the intended branch. A one-off diagnostic also tried to read a field called route from the gate receipt, whose field is named reason. It was corrected for the exploratory check. The work directory retains the original pilot versions, failure outputs and successful receipts. These changes affected this independent checker only. The frozen reader, tariff and challenge draw remain unchanged.
