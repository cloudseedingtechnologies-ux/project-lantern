# Independent audit of Beam32, Round32 and Shelf32

`beam_ref.py` checks the supplied Beam32 and Shelf32 specification plus
the Round32 rule below. It loads the prior independent Lens32 checker and
its scalar dependency by relative location. It has no dependency on the
encoder under review.

* `verify_rom(rom)` checks all Q250 weights and ranks, the Q480 increment
  and every padding byte.
* `layout(raw, packet, rom, label)` accepts `Beam32`, `Round32` or
  `Shelf32`. It checks the complete 15,872-byte packet and returns a
  query dictionary of `(centers, F, radius, mask)`.
* `vote(*box)` gives proposed BF16 words and an inclusive box verdict.
  Only `YES` certifies the words. `IMPOSSIBLE` proves infeasibility.
  `HOLD` leaves the decision open. The same bounded gate applies to
  existing Lens32 boxes. The earlier scalar proof establishes the
  zero mask and the nearest-point and corner arguments.

## Byte layout

For the two compact labels, count flags strictly before a query to
obtain its marked ordinal. Subtract that count from its query index for
the ordinary ordinal. With a active lanes, ordinary width is \(J=1+a\).
The chosen W gives \(7+(32-n)J+anW\le512\). W is zero with no marks
and otherwise lies in [3,42]. One or two marks receive W = 42 for
every positive a. The all-masked ordinary still carries a zero H byte.
Only active lanes appear on the wire, in increasing physical order.

Each Shelf32 slot holds two metadata bytes and four signed 42-byte
integers, including literal zeros for masked coordinates. Slots begin
at \(512\lfloor i/3\rfloor+170(i\bmod3)\). Each of the first ten records
has two padding bytes. The eleventh has 172 padding bytes. Every unused
byte of both packet layouts must vanish.

## Compact ordinary proof

Use B for the vector of Q250 weighted tick means multiplied by \(2^{126}\)
and use \(M_i=\lfloor16|B_i|\rfloor\). Set
\(H=\max(0,\max_i\operatorname{bitlength}(M_i)-7)\).
Each sign bit is one exactly when its signed numerator is negative,
including when the stored seven-bit magnitude vanishes. Output BF16
zero is always canonical.

For a tiny ordinary, \(\max |B_i|<1/4\) implies H = 0, \(M_i\le3\).
Both labels store these magnitudes directly, with radius 2 and F = 4.
The table error before flooring is below \(2^{-106}\) in these units.
An entirely masked query certifies zero. Every other such query fails
by the half-quantum exclusion since \(3+2<8\).

For a large ordinary, \(\max |B_i|\ge16\) implies \(2\le H\le131\).
Write \(s=2^H\), updating s if H changes.

* **Beam32** uses \(m_i=\lfloor M_i/s\rfloor\) and center magnitude
  \((m_i+1/2)s\). This midpoint is within \(s/2\) of \(16|B_i|\).
  It applies even to an active lane with zero stored magnitude.
* **Round32** uses \(m_i=\lfloor(M_i+s/2)/s\rfloor\). If any m equals
  128, increment H once and recompute every lane. Decode magnitude
  \(m_i s\). The intermediate floor forming M leaves the half-up result
  unchanged because all rounding thresholds are integers. The largest
  pre-carry magnitude lies in \([127.5s,128s)\), so doubling s yields a
  recomputed maximum of exactly 64. Carry can occur only for initial
  H at most 130. The final rounding error is at most \(s/2\).

The signed values thus have radius \(r=1+s/2\) after allowing for
the table error. If \(L=\|C\|_2\) is the center norm, both constructions
give \(L\ge64s\). In scaled units the least BF16 spacing is 16 and
larger binades begin at 128 times their local spacing. The Euclidean
nearest-point error at C is therefore at most \(16+L/256\).
For any corner U and the vector K nearest C,

\[
\frac{\|U-K\|_2}{\|U\|_2}
\le \frac{16+L/256+2r}{L-2r}
\le \frac{4+64/256+1.5}{64-1.5}
=\frac{23}{250}<\frac1{10}.
\]

The second inequality uses \(s\ge4\), \(2r/s\le1.5\) and monotone
decrease in \(L/s\). All large ordinary queries pass the corner gate.

## Shelf32 and marks

On Shelf32 ordinary slots, F = 102 and radius 2 cover the signed floor
and a Q250 table discrepancy below \(2^{-8}\) scaled units. Put
\(U=2^{102}\). Tiny absolute centers are at most \(U/4\), which leaves
ample room for the half-quantum exclusion. In the high case
\(L\ge16U-1\). The corner relative error is at most
\((U+L/256+4)/(L-4)<0.067\). All masked coordinates are exact zeros.

For all marks, the same [Lens32 bounds](../lens_audit/README.md) apply.
Q250 is used on the compact labels for W up to 13 with F = 8W − 5.
For larger W use \(F=\min(330,8W-6)\) and Q480. Shelf32 marks always
use F = 330 and Q480. Repeated multiplication of the floored increment
loses less than \(2|q|/2^{480}\) relatively. Iteration through at most
256 unit gaps, including the new flooring at each gap, loses less than
\(8448/2^{480}\). Subtracting the approximate mean from each tick bounds
the scaled coordinate discrepancy by \(8448\,2^{F-346}\le33/256\).
Signed flooring loses less than one more unit. Thus radius 2 suffices.
For W = 42, any undecided marked optimum lies within
\(3.462\times10^{-99}\) of relative error 0.1. This conditional result
does not guarantee completeness.

## Width and range findings

The Q480 step and weight use at most 481 and 492 magnitude bits.
Their product uses at most 973 bits. Mass, signed sum and shifted
numerator fit 503, 510 and 966 bits respectively. Q250 weights are
below \(2^{256}\) and absolute weighted sums below \(2^{274}\).
Compact ordinary M fits 138 bits, H fits a byte, and even the pre-carry
sum with a half step fits 138 bits. A seven-bit stored magnitude fits
after recomputation. The largest Shelf32 ordinary absolute center is
\(2^{235}\). Marked absolute magnitudes are below \(17\cdot2^{330}+1\)
on the high branch, within the 42-byte signed range. On the low branch
the strict Q250 mark bound of 16 permits the negative signed endpoint.

The independent gate computes \((10d)^2\) for each coordinate
residual d. Computing \(100\sum d^2\) literally can present a multiplier
with an operand longer than 511 bits at F = 330. The previous offline
Python oracle used that mathematically equivalent unrestricted expression.
This gate bounds each multiplication input by 511 bits and each result by
1,023 bits. With validated boxes, the factors in the squared comparisons
are below 342 bits and even their four-term sums fit below 690 bits.
The test suite compares both gates, including a case where the naive
squared operand exceeds 511 bits. Prior seals remain unchanged.

The following examples use the same key in all rows, so exact outputs
are simple averages. Each listed proposal passes the vector gate.

| Input tick averages shown for two positive lanes | True values | Beam32 | Round32 | Shelf32 |
| --- | --- | --- | --- | --- |
| 128 and 1 | 1 and 1/128 | 129/128 and 1/128 | 1 and 1/64 | 1 and 1/128 |
| 127.5 and 63 | 255/256 and 63/128 | 255/256 and 127/256 | 1 and 1/2 | 255/256 and 63/128 |

Each control includes the two opposite-signed lanes as well. Beam32
can exceed the physical output range of [−1,1]. At H = 131 and m = 64
its midpoint is \(129\cdot2^{130}\), corresponding to 129/128.
The box still contains the physical endpoint. Round32 keeps centers
in [−1,1] because the endpoint is itself a multiple of each allowable
step, but smaller lanes can differ from independently rounded BF16.
The second row triggers carry and full recomputation on Round32.

## Reproduction and limits

```sh
taskset --cpu-list 2 nice --adjustment=19 python3 -B test_beam.py
taskset --cpu-list 2 nice --adjustment=19 python3 -B pins.py | cmp - PINS.json
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS
```

The ten test groups cover geometry, record padding, masks, signed zero,
thresholds and carry for every large H, all corners of those examples,
synthetic input validation and both earlier ambiguity pairs. The latter
resolve correctly on all three labels, with one infeasible query for
each case 0 and all queries feasible for each case 1. The pin file covers
10 synthetic streams and 30 packet encodings with direct row-wise
rational fixtures. Counts 7 and 32 on the low branch were tested using
synthetic moments. Their realization by legal physical rows is unproved.
No new legal undecided pair was found in these checks. There is no
benchmark, cost, scored-trial or deployment conclusion here.
