# Duet

A separate synthetic panel for a bounded scalar-attention experiment. The design
used MISSION.md and the Strand interface and arithmetic as background. No reader
code, workload traces, competing results or scored seed were used. Paired cases
and query addresses are correlated by construction. This is a stress test, with
no claim about workload frequencies.

## Reproduction

Use standard Python 3.12 or 3.13. Keep this directory private until the reader,
scoring protocol, offline checks and generator have been frozen. Draw the
scored seed separately. Run from this directory with SEED_HEX set to 64 hex
digits and store generated outputs outside the release.

    sha256sum -c SHA256SUMS
    python3 -IBS verify.py --seed "$SEED_HEX"
    python3 -IBS verify.py --seed "$SEED_HEX" --targets

Omitting the seed selects 32 zero bytes for a public replay check. The compact
receipt gives the digest of the concatenated wires in stream order and of the
canonical targets output including its final newline. The targets JSON contains
seed and rows. Each row contains name, family, raw SHA-256, order and targets.
Each signed decimal query string maps to words, ties and decision.

generate.cases(seed) accepts exactly 32 bytes and yields 48 distinct tuples of
(name, family, raw, order). Each raw buffer contains 2,048 little-endian signed
<5h rows in [−128,128]. Each order permutes the 32 nonzero integers in [−16,16].
Independent labels separate row and query SHAKE-256 draws. Unsigned 32-bit
draws use rejection to remove modulo bias. Reader inputs are the authorized
stream data and the current address only. Labels, siblings, seed, construction,
future addresses and oracle state stay outside the reader.

## Controls

| Streams | Family | Construction and check |
| --- | --- | --- |
| 00–07 | nulls | Every physical vector has its opposite at the same key. A cyclic exchange in one coordinate preserves that coordinate's global multiset and the entire key order. It awakens just one lane. |
| 08–15 | ballast | Moving 1,600 counts preserves support and each signed numerator. At both unit queries the nearest vectors agree and feasibility reverses. One to four active lanes take the least subnormal magnitude. |
| 16–23 | mirrors | Counts and one midpoint lane start symmetric. Shifting 128 counts between endpoints preserves every signed sum. The midpoint lane changes word for every query. Both midpoint parities occur. |
| 24–31 | shadow | Three nonzero components disappear into signed zeros at both unit queries. Switching the fourth from exact zero to an ordinary constant changes the feasibility of that same underflow. |
| 32–39 | fragments | The signed sums up to sign repeat two vectors on an initial key range. Two additional vectors each displace one coordinate by one tick. The four directions have nonzero determinant. |
| 40–47 | dilation | Values stay fixed row by row as keys undergo k ↦ sk+t with s = ±2. A query q in the transformed stream has the same target as sq in its sibling whenever both are legal. |

The nulls exchange gives one negative key coefficient at the smallest key and
positive differences at the others, up to an overall sign. Its total is zero,
so strict monotonicity of the nonconstant weights rules out another exact zero.
All families use distinct support sizes across the individual constructions.
Paired siblings are separated by different sums, counts, or key ranges. The
generator and verifier also check bytewise uniqueness directly.

Write X = exp(q/512). Ballast uses products of thirteen factors X^j−1 for
j in {1,2} scaled so the product of strides times the multiplier is four.
The fourth pair uses fourteen factors with stride product 2,048. Translation
by a few keys gives the remaining active lanes. Before transferring mass, the
small-q scale in least subnormal units is about 2^115 times the product, near
one at unit magnitude. A distant concentration of counts changes that scale.
The verifier checks the threshold directly.

Shadow multiplies factors with several short strides. With P as the resulting
polynomial, the first three lanes use P, −X^d P and (1−X^g) P before a common
translation and signed permutation. The verifier checks their first nonzero
integer moments and the opposite signs of their rounded zeros. All raw rows
in these constructions are placed by integer quotient and remainder, so
negative totals are represented exactly.

## Offline arithmetic

The verifier shifts each exponent by four, giving the common interval [0,8].
It evaluates the full degree-208 Taylor polynomial with integer numerator
and denominator 208! × 512^208. Twice the first omitted term bounds the tail,
which is checked to lie below 2^−640. A floor and two upper units at that
precision enclose each weight. Signed interval sums and outward quotient
rounding enclose each weighted tick average times 2^126, measured in least
BF16 units with 400 further fractional bits. Exact proportionality to the
count vector resolves constant lanes including zero and exact ties.

The local BF16 spacing follows from the integer bit length. Nearest-even
rounding must agree at both endpoints with signed zero preserved. Interval
bounds on the squared norm and squared rounding error must prove acceptance
including equality or strict failure. The nearest vector minimizes squared
distance over the grid, so strict failure proves impossibility. Ambiguity
raises an error. This offline arithmetic is outside the online reader budget.

On the Codex Cloud CPU, Python 3.12.14 pinned to CPU 3 at nice 15, all target
fields agreed for three pilot seeds with the arithmetic in strand_panel/verify.py
(SHA-256 4108057db383c10af5be51093ba0d93bb9e2415b05185cc62c35b6e0f073b6e6).
That check used the zero bytes, bytes(range(32)) and the SHA-256 digest of the
ASCII string “CPU pilot only”. The comparison called Strand's aggregate,
intervals and certify functions directly on Duet wires. Twelve more deterministic
pilot seeds passed the internal checks. These are local development checks only.
