# Adaptive packet audit

`adaptive.layout(raw, packet, rom)` validates the new packet and returns the
same query dictionary as the fixed checker. `adaptive.vote(*box)` is the
original `verify.vote`. See [the scalar proof](README.md) for the exact
zero mask, ROM verification, BF16 projection and classification semantics.

## Capacity and layout

For query q let D denote its positive Q250 weight mass, V its vector of
signed weighted tick sums, and \(B=2^{126}V/D\) its approximate output
in least BF16 units. Write \(m=\max_i|B_i|\). Two exact integer comparisons
mark a query when \(1/4\le m<16\). The 35-byte header stores the number n
of marks, their width W, the four-bit global zero mask and 32 ordinal tags.
Each subsequence is numbered from zero in query order, with 32 added to
the marked tags. All ordinary records precede all marked records.

The used length is \(35+10(32-n)+4nW=355-10n+4nW\) bytes. When n is
positive, \(W=\min(14,\lfloor(157+10n)/(4n)\rfloor)\) makes this at most
512. When n is zero W is zero. Every remaining byte to 15,872 must be zero.

| n | W | Marked F |
| --- | --- | --- |
| 0 | 0 | unused |
| 1–3 | 14 | 102 |
| 4 | 12 | 91 |
| 5 | 10 | 75 |
| 6 | 9 | 67 |
| 7 | 8 | 59 |
| 8 | 7 | 51 |
| 9–11 | 6 | 43 |
| 12–15 | 5 | 35 |
| 16–26 | 4 | 27 |
| 27–32 | 3 | 19 |

Each marked coordinate stores \(\lfloor2^F B_i\rfloor\) with
\(F=\min(102,8W-5)\). Since \(|B_i|<16\), this integer fits in a signed
W-byte field, including the most negative floor. The flooring error is
less than 1 and the exponential-table error is less than
\(\epsilon=2^{F-110}\), so radius 2 suffices. The H = 0 proof from the
original audit applies directly. For \(A=2(3+\epsilon)\), a marked
`HOLD` implies

\[
 |E-0.1| < \frac{1.1A}{(10/11)2^F-A}.
\]

The bound is below \(1.385\times10^{-5}\) for every positive count and
below \(1.434\times10^{-30}\) for one to three marks. This leaves an
unresolved band for marked queries.

## Ordinary queries always decide

Each ordinary record has four 20-bit fields, least significant first.
A field contains a 12-bit jammed magnitude, seven shift bits and a sign
bit, with zero in every bit of a masked field. The scaled value before
jamming is \(16B_i\). Its magnitude is at most \(2^{137}\), so even
the largest shift, 126, fits. As in the fixed proof, put \(s=2^H\)
for the largest active shift H. Radius \(r=2s\) contains all active
coordinates since the jamming error is less than s and the table
error is less than \(2^{-106}\) at scale 16.

For \(m<1/4\), every pre-jam magnitude is below 4. Its integer part
is at most 3 and setting the low bit cannot make it exceed 3.
Every shift is zero. Thus \(|C_i|+r\le5<8\), half the scaled least
quantum. If the mask is full the checker returns `YES` for zero.
Otherwise the known-nonzero exclusion returns `IMPOSSIBLE`.

For \(m\ge16\) and H = 0, some integer part is at least 256.
For positive H, a lane with that shift has magnitude at least
\(2^{11}s\) after jamming. Either way \(L=\|C\|_2\ge256s\).

In scaled units, spacing 16 has rounding error at most 8. At larger
spacings, each binade starts at 128 times its spacing, so rounding
error is at most \(|C_i|/256\). All centers lie within the finite
range. With K the nearest vector this gives
\(\|C-K\|_2\le16+L/256\). Any corner U satisfies
\(\|U-C\|_2\le 2r=4s\). Consequently

\[
 \frac{\|U-K\|_2}{\|U\|_2}
 \le \frac{16+L/256+4s}{L-4s}
 \le \frac{20+256/256}{256-4}=\frac1{12}<\frac1{10}.
\]

The last inequality uses \(s\ge1\) and the decrease of
\((20+x/256)/(x-4)\) for \(x=L/s\ge256\). Every corner therefore
passes and high ordinary queries return `YES`.

## Independent checks

```sh
taskset --cpu-list 2 nice --adjustment=19 python3 -B test_adaptive.py
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS.adaptive
```

The fixture generator uses row-wise sums and rational arithmetic. On
synthetic physical inputs the tests exercise mark counts 0, 1 and 2,
including the two boundary controls documented in the scalar proof.
At q = 1 both controls receive W = 14. The adaptive packet certifies
`YES` with 252 raised filler keys and `IMPOSSIBLE` with 253. Separate
arithmetic tests cover capacity for counts 0 through 32, both strict
and inclusive threshold endpoints, every possible field width, signed
flooring and ordinary magnitudes through \(2^{133}\). These arithmetic
tests do not assert that every mark count is realized by legal rows.
