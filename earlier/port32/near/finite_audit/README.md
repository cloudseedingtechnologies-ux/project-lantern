# Independent scalar attention audit

`verify.py` needs Python 3.10 or newer and only the standard library. Its three
entry points accept in-memory inputs. Validation raises `ValueError` on a byte
mismatch. An inconclusive Taylor enclosure would raise `ArithmeticError`.

* `verify_rom(rom)` returns `True` after checking all 69,649 bytes, including the
  4,097 ranks, 1,913 directed exponential floors and 239 zero padding bytes.
* `layout(raw, packet, rom, w)` checks the ROM, the 2,048 little-endian
  signed `<5h` rows, and the entire 15,872-byte padded packet. It returns a
  dictionary in order −16 through −1, then 1 through 16. Each value is
  `(centers, F, radius, mask)`. Bit i marks an exactly zero lane i. Its
  individual radius is zero even when the shared radius field is positive.
  Four contiguous lanes per query use 512 total bytes for w = 4 or 2,048
  bytes for w = 16. Each shift byte follows its little-endian sign-magnitude.
* `vote(*box)` returns four unsigned BF16 words in a tuple and a verdict.
  Use the words only on `YES`. On `IMPOSSIBLE`, no finite BF16 vector passes
  the relative error requirement. On `HOLD`, neither conclusion is certified.
  These guarantees require the exact inputs and metadata validated by `layout`.

## Why the box contains the truth

Write X for the four true outputs in units of \(2^{-133}\). Thus for one lane

\[
X=2^{126}\frac{\sum_i e^{qk_i/512}v_i}{\sum_i e^{qk_i/512}}.
\]

For a fixed nonzero query, put \(z=e^{q/512}\). This number is transcendental
by the Hermite–Lindemann theorem. Multiplying the numerator by \(z^{128}\)
gives a polynomial in z with integer coefficients, one per distinct key.
It vanishes exactly when all coefficients vanish. This proves both the
zero mask and the known-nonzero premise used below.

For each attainable product t the checker sums through degree 112 in the
Taylor series for \(e^{t/512}\). It bounds absolute terms scaled by \(2^{320}\)
through floor and ceiling division by \(512j\) after multiplication by
\(|t|\). Negative terms reverse the bounds. The absolute omitted tail is
at most twice the outward upper bound on term 113 since later ratios are
at most \(4/114\). Agreement of the two floors after division by \(2^{70}\)
certifies the table entry. The case t = 0 is exact.

Set \(Z=2^F X\), and let B denote the same scaled vector using weights
\(W_i=\lfloor 2^{250} e^{qk_i/512}\rfloor\). Every true scaled weight
exceeds \(2^{244}\) because \(e^4<64\). Each flooring loses less than one.
The tick average using W is within [−128,128]. Subtract that average from
each tick when expressing the difference between the two weighted means.
The absolute discrepancy in each coordinate is therefore less than

\[
\epsilon = 2^{126+F}\,256 / 2^{244}=2^{F-110}.
\]

Let \(p=8w-9\), and H be the largest active shift, defaulting to zero.
For each lane, the encoder truncates \(|B_i|/2^{h_i}\) to an integer and
sets its low bit on any discarded remainder. The result is either exact
or within one such unit, regardless of sign. The shift never exceeds
130 for w = 4 or 117 for w = 16 since \(|B_i|\le 2^{133+F}\).
With centers C and common radius \(r=2^{H+1}\), every active coordinate
satisfies \(|Z_i-C_i|<(1+\epsilon)2^H<r\).

## Soundness and conditional separation

Use scaled units throughout. A binary search over nonnegative finite BF16
words compares exact distances, preferring the even low bit on ties. Sign
is applied afterwards, with canonical zero. Write K for the resulting
vector of scaled values nearest C. Let \(D(U)\) be the distance to the
finite BF16 grid at the same scale. For \(Z\ne0\), let
\(E=D(Z)/\|Z\|_2\). Including the all-zero candidate in the minimum
cannot create an acceptance for a nonzero vector, since its error is 1.

The corner test is sufficient because
\(100\|U-K\|_2^2-\|U\|_2^2\) is convex in every coordinate.
For exclusion, \(\max(|C_i-K_i|-r,0)\) lower bounds the distance of
the true coordinate to **every** possible word, even if the nearest
word changes. The upper bound on the true magnitude is \(|C_i|+r\).
The norm comparison for exclusion is strict. A nonzero vector contained
in the half-quantum cube also fails, since zero is a nearest vector
throughout that cube. All masked lanes are fixed to zero. An entirely
masked query returns `YES` with four zero words.

Here is a uniform bound on when the tests might leave a query undecided.
Write \(A=2(3+\epsilon)\) and \(s=2^H\). The norm distance from C to Z
is less than \(2(1+\epsilon)s\) and the norm of any box perturbation is
at most \(2r=4s\). Their sum is less than \(As\). Thus at every corner U,

\[
\|U-K\|_2\le D(C)+2r < D(Z)+As,
\qquad \|U\|_2 > \|Z\|_2-As.
\]

Failure of the corner test gives \(D(Z)>0.1\|Z\|_2-1.1As\).
Failure of the distance exclusion gives
\(D(C)\le 0.1\|C\|_2+1.1(2r)\) by the triangle inequality.
Hence \(D(Z)<0.1\|Z\|_2+1.1As\).

* If H is positive, some lane has \(|B_i|\ge2^{p-1}s\) by the shift
  rule, so \(\|Z\|_2/s>2^{p-1}-\epsilon\).
* If H is zero and K is zero, the failed distance exclusion implies
  \(\|C\|_2\le44/9\), which triggers the half-quantum exclusion.
  Therefore on `HOLD`, \(\|K\|_2\ge2^F\). Since
  \(\|K\|_2\le\|C\|_2+D(C)\), the preceding inequalities imply
  \(\|Z\|_2>(10/11)2^F-A\).

So `HOLD` implies the strict bound

\[
|E-0.1| <
\frac{1.1 A}{\min\{2^{p-1}-\epsilon,\ (10/11)2^F-A\}}.
\]

| Lane bytes | F | p | Upper bound rounded outward |
| --- | --- | --- | --- |
| 4 | 19 | 23 | \(1.385\times10^{-5}\) |
| 16 | 102 | 119 | \(1.434\times10^{-30}\) |

An optimum below the corresponding band forces `YES`. An optimum above
it forces `IMPOSSIBLE`. Inside the band, either result may still be proved
by the actual tests. These implications give no unconditional decision
guarantee for all input streams.

## Evidence and limits

Reproduce from this directory on a Linux host providing CPU 2.

```sh
taskset --cpu-list 2 nice --adjustment=19 python3 -B test_verify.py
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS
```

The tests cover every attainable product against a separate 160-digit
Decimal calculation, all 32,639 adjacent nonnegative finite BF16 midpoints
and their immediate neighbors at both signs, malformed bytes, masks,
large shifts, cancellation, and the rational constants in the bound.
The Decimal comparisons are numerical cross-checks. The Taylor test and
box checks use integer inequalities.

Two synthetic cases use a first-lane numerator \(4(e^{q/512}-1)^{13}\).
Split each signed binomial coefficient into ticks of magnitude at most
128, using 264 rows. Of the remaining 1,784 zero-value rows, put 252 or
253 at key 63 and the rest at key 62. At q = 1 both small packets give
`HOLD`. The wider packet certifies `YES` for 252 and `IMPOSSIBLE` for 253.
These examples demonstrate the value of extra precision. The test suite
also checks artificial boxes straddling the boundary at both widths.

This audit concerns the specified scalar layout and mathematical model.
It uses generated examples only. It establishes no run time, resource
budget, task score, or performance result for any deployed implementation.
