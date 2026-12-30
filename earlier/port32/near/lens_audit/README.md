# Lens32 independent scalar audit

`lens_ref.py` checks protocol 1 against `../paired/LENS.md`. Its only code
dependency is the prior independent scalar checker in
`../finite_audit/verify.py`. There is no dependency on the encoder under
review. Tests construct their own packets from synthetic rows.

* `verify_rom(rom)` checks all 69,649 bytes. The existing 69,410-byte
  prefix is followed by a 61-byte increment and 178 zeros.
* `layout(raw, packet, rom)` validates all inputs and returns one
  `(centers, F, radius, mask)` per query, in protocol order.
* `vote(*box)` returns a proposed BF16 tuple and the prior scalar verdict.
  Only `YES` certifies the words. `IMPOSSIBLE` certifies infeasibility.
  `HOLD` leaves the decision open.

## Serialization and numerical bounds

For a active lanes, the ordinary stride J is 0, 3, 5, 8 or 10 bytes.
The compact fields use increasing physical lane order with the first
field in the low bits. All unused high bits must vanish. There are 35
header bytes. The defined W guarantees
\(35+(32-n)J+anW\le512\). If n is positive then a is positive and
\(3\le W\le42\). Empty records are valid for an entirely masked input.
Every remaining byte through byte 15,871 must vanish.

For the new ROM constant the checker builds the exact rational sum
\(a/d=\sum_{j=0}^{39}1/(512^j j!)\) with \(d=512^{39}39!\).
The omitted tail is strictly smaller than \(1/d\) by geometric comparison.
The floors of \(2^{480}a/d\) and \(2^{480}(a+1)/d\) agree. This certifies
the specified increment. The Q250 prefix uses the independent Taylor
enclosures in [the scalar proof](../finite_audit/README.md).

Write \(S=2^{480}\). In real units the increment is in
\([1,e^{1/512}]\) and loses less than \(1/S\) relatively. Each step
multiplication loses at most that much from the increment and another
\(1/S\) from flooring, since the exact target is at least 1. Products of
factors with nonnegative relative deficits have total deficit at most
their sum. Thus the computed step loses less than \(2|q|/S\).
Starting with 1 at the lowest projected key and crossing every intervening
integer gives a relative weight error below
\(256(2|q|+1)/S\le8448/S\). The case of no gaps is exact.
The common factor removed by selecting the origin cancels in the ratio.

For a weighted mean, subtract its approximate value from each tick
when bounding the difference of exact and approximate means. Every
difference is at most 256, so the unscaled coordinate error in least
BF16 units is below \(2^{134}8448/S\). At scale \(2^F\), denote the
error bound by \(\epsilon\).

| Marked branch | F range | Upper bound on the scaled error before flooring |
| --- | --- | --- |
| W up to 13, Q250 | 19 through 99 | \(2^{F-110}\le2^{-11}\) |
| W at least 14, Q480 | 106 through 330 | \(8448\,2^{F-346}\le33/256\) |

Signed flooring introduces less than one additional scaled unit. Hence
radius 2 suffices. The mask and ordinary gate follow the
[adaptive proof](../finite_audit/ADAPTIVE.md) after restoring exact zeros.
The Q250 marking gate uses \(1/4\le m<16\). Its upper bound permits the
most negative signed floor on the low branch. On the high branch the
two approximations differ by less than \(2^{-110}+8448\,2^{-346}<1\)
before scaling, so each absolute magnitude is below 17. The extra
high-branch bit leaves room for 32 scaled units of real magnitude.

The [scalar conditional separation](../finite_audit/README.md) for H = 0
uses only the error bound and radius. Writing \(E\) for optimal relative
error and \(A=2(3+\epsilon)\), any marked `HOLD` satisfies

\[
 |E-0.1| < \frac{1.1A}{(10/11)2^F-A}.
\]

Over all geometries this is below \(1.385\times10^{-5}\). At W = 22
it is below \(4.852\times10^{-51}\). At W = 42 it is below
\(3.462\times10^{-99}\). A nonzero margin remains essential.

## Integer size review

All sizes below are magnitude bits, with shifts and divisions treated
as primitive integer operations. The upper bounds use \(e^8<2^{12}\)
and \(e^{16/512}<2\). The largest possible absolute grouped tick sum
is \(2048\cdot128=2^{18}\).

| Quantity | Bits at most |
| --- | ---: |
| Q480 increment and step | 481 |
| Q480 weight | 492 |
| Q480 mass | 503 |
| Absolute weighted signed sum, including partial sums | 510 |
| Increment times previous step | 962 |
| Weight times step before truncation | 973 |
| Absolute weighted signed sum shifted by at most 456 | 966 |
| Exact Taylor verifier numerator after its Q480 shift | 985 |

Q250 uses weights below \(2^{256}\), masses below \(2^{267}\), and
absolute sums below \(2^{274}\). Ordinary jamming uses at most 126 shift
bits in value, encoded by seven bits. Marked centers have magnitude below
\(2^{335}\), and a nearest grid point has magnitude below \(2^{336}\).
The 100-fold squared-error comparison, including the four-term sum,
therefore fits comfortably under 690 bits. The direct BF16 binary search
can inspect a scaled finite endpoint of up to 591 bits using shifts.
These bounds keep products within 511-bit inputs and operations within
1,023-bit results. The checker uses explicit limits for grouped arithmetic
and the Q480 increment. The Decimal and Fraction fixture generators are
offline cross-checks outside that model.

## Collision and limits

The previously sealed synthetic pair is distinguished at W = 42.
The new pair in [lens_edge.py](lens_edge.py) has four active lanes, marks
at −1 and 1, W = 22 and F = 170. The two entire packets compare equal.
All 31 other queries certify `YES`. At q = 1 the proposal is word 1 in
the first lane and zeros elsewhere, with verdict `HOLD` for both cases.

The construction uses integer coefficient polynomials. Let \(P_j\) be
the product of the first j factors \((z^f-1)\) in `FACTORS`.
The leading polynomial begins with \(103z^{54}P_{18}\). Add
\(b(z^a-z^d)P_j\) for each stored triple \((a,d,b)\). The final triple
uses a = 2 or 1 according to case. The other three columns use
\(P_{36}\). Coefficient i is the sum of eight ticks at key i − 128.
Integer quotient and remainder split each sum among those rows.
The scripts `explore.py` and `seek_pair.py` preserve the optional
development search. The proof uses fixed constants and no search.

To decide the true sides, the offline certificate encloses the same
coordinates with the verified Q480 weights at F = 200. Put
\(U=2^{200}\), denote the first center by c and let
\(T=\sum_{i=1}^3(|c_i|+2)^2\). The exact intervals imply that
\((U,0,0,0)\) is uniquely nearest. The script checks these inequalities.

| Case | \(11c-10U\) | Certified inequality | Result |
| --- | ---: | --- | --- |
| 0 | −54,990,363 | \(100(U-c-2)^2>(c+2)^2+T\) | Infeasible |
| 1 | 395,220,046 | \(100((U-c+2)^2+T)\le(c-2)^2\) | Feasible |

This disproves universal packet-only feasibility classification in
Lens32. It leaves open whether a rule could always answer correctly on
feasible inputs alone. No inference about scores or frequencies follows.

## Reproduction

```sh
taskset --cpu-list 2 nice --adjustment=19 python3 -B test_lens.py
taskset --cpu-list 2 nice --adjustment=19 python3 -B lens_edge.py
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS
```

Tests use all 133 arithmetic geometries, all 16 masks, all 4,096 nonzero
absolute-query/gap combinations against 220-digit Decimal, signed endpoints,
invalid fields and synthetic legal complete packets on both branches.
A geometry check alone makes no claim about whether that geometry occurs.
