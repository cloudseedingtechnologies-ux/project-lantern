# A bounded verifier for one rational bracket

Use `verify(bank,T,lower,center,upper)` from `checks/packed.py`. The bank is the original 7 by 65 integer array. Before a negative query the reader changes the row addresses to reverse the bin order. Input pairs are (numerator, denominator), in increasing rational order, with arguments in [1,3] and denominators at most 2^160. They need not be reduced. The upstream reader must independently establish that the true exponential belongs to the bracket. An arbitrary sorted triplet does not suffice.

The return value contains the 64 nearest-even BF16 proposal words, a Boolean, the seven signed margins in order from degree 0 through 6, and a work record. A negative margin means this certificate cannot deliver the proposed answer. It does not prove infeasibility. A zero margin passes. No other candidate, oracle or retry enters the decision.

## Derivation

Write lower, center and upper as a/b, p/q and c/d. Define L(w) = a + c w and H(w) = b + d w. The ratio L/H covers the bracket as w runs from 0 to infinity, taking the endpoint at infinity by a limit. For input slope j, its contribution in corner k is the coefficient of w^k in L^j H^(6−j). Since every scalar is positive, the mass D_k in every corner is positive for a nonempty bank. The output for any bracket point is a convex combination of these seven corner ratios. In minimum BF16 units, a returned vector Z is accepted if

    for k = 0,…,6       M_k = ‖N_k‖² − 100‖N_k − D_k Z‖² ≥ 0.

This is a convex ball in target space by the identity

    99 M_k = 100‖D_k Z‖² − ‖99 N_k − 100 D_k Z‖².

The actual proposal is obtained from the central column p^j q^(6−j) before checking the seven margins. Rounding uses one integer divmod per coordinate. In subnormal units the spacing is 1 through magnitude 255. From 256 onward the spacing doubles at each binary binade. The implementation uses bit lengths with one downward adjustment, then rounds the quotient using the remainder and its parity. The carry from mantissa 255 to 256 changes the exponent automatically through the raw code. Both signed zeros map to positive zero.

## Tight logical allocation

All end addresses below are exclusive, in bytes. The 21,952-byte logical verifier includes scratch for the scalar phase. The 16,727-byte bank and the policy image of at most 8,192 bytes are separate. Their combined peak is at most 46,871 bytes against the 49,495-byte limit. If the front end uses more than its scalar reservation, it can borrow the unused coefficient region before the eight columns are built, provided its own liveness fits the shared 24,576-byte arena. Do not add another full working arena to these counts.

| Range | Bytes | Purpose |
|---|---:|---|
| 0–1024 | 1,024 | Output words, signed 19-byte T, row buffer, flags, address and count registers |
| 1024–1792 | 768 | Six rational coordinates and scalar scratch, in 16 lanes of 48 bytes |
| 1792–8960 | 7,168 | 56 coefficient slots of 128 bytes, one center and seven corners |
| 8960–15872 | 6,912 | 54 slots of 128 bytes for the two power tables, reused by the center |
| 15872–17792 | 1,920 | 12 lanes of 160 bytes for seven latched weights, mass, running value, product, difference or quotient and rounding scratch |
| 17792–21952 | 4,160 | 13 lanes of 320 bytes for seven recorded margins and six temporary lanes |

Count and ordering checks finish before contractions begin. The power phase can use the free latches. Each contraction streams the mass and the 64 coordinates. The seven latched coefficients persist for one row. A 160-byte auxiliary lane suffices for each bin product. After summation, the product lane can hold a shifted divisor or the scaled BF16 value for checking. The 320-byte scratch lanes can hold both square sums, an intermediate square and the scaled sum and can provide additional division workspace. One scalar input row and seven bank offsets use less than the remaining control region.

The implementation allocates a bytearray of exactly this size. Input pairs, T, coefficients, powers, output and margins are actually packed into it. Python integers model the latched registers and temporary lanes. Their slots are reserved in the bytearray. Python objects, code, instrumentation and copies returned for offline scoring are outside the logical budget. This is a constructive packed-layout model, not a peak RSS or device-memory measurement.

## Integer widths

Let Q=2^160. Nonnegative coefficients at any intermediate degree m ≤ 6 are bounded by binom(m,k)(3Q)^m ≤ 20·3^6·Q^6 < 2^974. The same bound applies to the center. With total input mass at most 2^160, every contracted mass is below 2^1134, and every signed numerator or scaled BF16 value has magnitude below 2^1267. This holds for partial sums by absolute bounds. Differences have magnitude below 2^1268. Each side of the final comparison is below 100·64·2^2536 < 2^2549. Their signed difference therefore fits 2,550 bits including the sign. The 2,560-bit comparison limit holds with room to spare.

## Dense work per accepted input shape

| Step | Products including squares | Adds including subtractions |
|---|---:|---:|
| Powers of both linear factors for degrees 2 through 6 | 80 | 30 |
| Mixed powers for slopes 1 through 5 | 70 | 35 |
| Center via degree 2, selected degree 4, then degree 6 | 13 | 0 |
| Eight contractions of 65 columns by seven bins | 3,640 | 3,120 |
| Residuals in seven 64-vectors | 448 | 448 |
| Two sets of 64 squares per corner, with reductions | 896 | 882 |
| Scale by 100 and form seven signed margins | 7 | 7 |
| **Dense total** | **5,154** | **4,522** |

There are 64 rounded divmods and seven final comparisons. Count the four scalar rational order products separately, giving 5,158 products including that validation. The engine always charges full dense arithmetic, including zero entries. On the earlier v2.7 cost basis, the corner and center construction together used 294+15 products and 105 additions. Here that part costs 150+13 products and 65 additions. The remaining dense work is unchanged. The savings even cover the four validation products if one earlier arm omitted them. The scalar front end, ROM preparation, exponent containment proof and request binding are distinct from the dense verifier. Structural validation, index logic, shifts, sign/width comparisons, rounding-bit operations and register movement are not charged as dense products or adds.

For the count, constructing the two power tables by recurrence costs two times the sum of 2m for m=2,…,6 products. The seven coefficients at slopes 0 and 6 are already available. Each of the five mixed slopes j needs (j+1)(7−j) products and seven fewer additions. The center uses three degree-2 products, three squares of those entries and seven degree-4 by degree-2 products. No endpoint specialization or repeated-coordinate memoization is required.

## Reproducibility

From the kit root run

    python3 -IBS checks/packed.py

The controls include 65,026 signed round-trip and midpoint comparisons, 256 dense trials with a separate binomial formula and expanded-ball checker, a saturated bank reaching 974 coefficient bits, exact zero, tests just below, on and above an exact 10% threshold and six invalid inputs. One analytic counterexample has D=1+X+X² and N=D+(X−1)(X−3) in a single subnormal coordinate. Both endpoints on [1,3] equal one, but X=2 gives 6/7. The internal check must refuse that proposal. These tests examine the verifier kernel, with synthetic rational intervals supplied directly.
