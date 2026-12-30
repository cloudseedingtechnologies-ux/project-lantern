# A legal pair with opposite feasibility and the same adaptive packet

These two 2,048-row inputs both give `HOLD` at q = 1 in all three audits.
The remaining 31 queries certify `YES` in each case. Yet the first stream
admits no valid BF16 answer at q = 1 and the second admits word 1 in lane
zero and zeros elsewhere.

| Format | q = 1 boxes equal | Full 15,872-byte packets equal |
| --- | --- | --- |
| Fixed 4-byte lanes | yes | yes |
| Fixed 16-byte lanes | yes | no |
| Adaptive | yes | yes |

The fixed 4-byte and adaptive packets therefore cannot determine exact
feasibility for every legal input. The fixed 16-byte result concerns the
q = 1 box. Other query boxes distinguish those two streams. The two cases
alone do not exclude a rule that only needs to answer feasible inputs
correctly.

## Constructing the cases

`edge_witness.witness(case)` returns the rows for case 0 or 1. Both have
eight copies of every key from −128 to 127, and three value columns of
zeros. For the first column, build a Laurent polynomial whose coefficient
at each key is the sum of the eight ticks. The basis begins with

\[
P(z)=\prod_{j=1}^5(z^j-1)^{6-j}.
\]

At \(z=e^{1/512}\), P is small. The base term is \(30z^{-49}P(z)\).
Add successive integer corrections \(b(z^a-z^{-128})P(z)\) using the
14 explicit pairs in the script. After each of the first 13 corrections
multiply P by \(z^j-1\), taking j from 6 down to 1 and then 7 down to 1.
Each multiplication reduces the scale of the next correction. Only the
last offset differs, −37 for case 0 and −36 for case 1. The calibrated
offsets are fixed constants in the reproducer. Their discovery used
numerical approximations, while verification requires no approximation
of the decision boundary.

Split each coefficient into eight integers differing by at most one
using Euclidean division. Absolute coefficients at most 1,024 ensure
all ticks lie in [−128,128]. The generated ROM fixture is checked by
the directed integer Taylor recurrence before its weights are used.

## Integer proof of the two answers

Let X be the true first coordinate in least BF16 units. Let B be its
Q250 weighted approximation before packet quantization. At q = 1 the
exponent has absolute value at most 1/4, so each true weight exceeds
\(2^{249}\) after scaling. The weighted-mean bound from the scalar audit
gives \(|X-B|<2^{126}256/2^{249}=2^{-115}\). Integer division on the
verified weights gives the following exact floors.

| Case | \(\lfloor 2^{115}(B-10/11)\rfloor\) | Certified side |
| --- | --- | --- |
| 0 | −9 | \(X<10/11\) |
| 1 | 49 | \(X>10/11\) |

Both X values are within 0.01 of \(10/11\), so 1 is uniquely nearest
in this coordinate and all other coordinates are exactly zero. The
inclusive criterion reduces to \(10(1-X)\le X\), or \(X\ge10/11\).
This proves infeasibility for case 0 and feasibility for case 1.

## Reproduction

```sh
taskset --cpu-list 2 nice --adjustment=19 python3 -B edge_witness.py
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS.adaptive
taskset --cpu-list 2 nice --adjustment=19 sha256sum --check SHA256SUMS.edge
```

The script checks full byte equality directly. It also prints input and
packet hashes for cross-implementation reproduction, the certified gap
floors and the list of differing query boxes. The decimal fixture is used
only to produce candidate table bytes. All decisive inequalities are
verified with integers or exact rational arithmetic.
