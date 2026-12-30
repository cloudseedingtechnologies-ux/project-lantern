# Oblique challenge v1

This is a prospective, synthetic stress test of bounded two-dimensional softmax.
The generator uses integer geometry and a seeded pseudorandom stream. It has no
solver, reference outputs, exponentiation of data, or outcome-dependent selection.
No current study code, study seed or result was inspected in its construction.

## Contract and sampling

After locking the implementation and evaluation rules, the caller draws one
unpredictable seed and passes it as nonempty bytes. Keep the complete challenge,
including underflows, zeros and failures. Each of eight blocks contains one
instance of each of 16 families. Each instance has four requests on the same
2,048 rows. The resulting 512 requests share inputs within a case. They are
deliberately stratified and cannot be treated as 512 independent samples from a
deployment distribution.

`generate(seed_bytes)` yields `(name, family, rows, qs)`, with names from
`b00_strong_field` to `b07_below_floor`. Rows are integer tuples
`(x,y,v0,v1,v2,v3)` in the closed interval from −128 to 128. All four queries
are distinct, have two nonzero signed integer components and satisfy
`1 <= abs(a)+abs(b) <= 16`. For a query q and key k the exponent is q·k/512.
The target is the sum of v weighted by these exponentials divided by 128 times
the sum of exponentials. The inclusive error test is
`||output - target||₂ <= 0.1 ||target||₂`. At zero only an exact zero passes.

Each family and block has its own CPython `random.Random` stream initialized
from the big-endian integer of the bytes `oblique-v1/`, the case name, a slash
and the seed. This provides reproducibility, with no secrecy guarantee after
disclosure. The caller should record its Python version, seed and file hashes.
The generator is intended for sequential use. Once a traversal is fully
exhausted, read these module attributes, each a frozenset of `(name, signed_q)`.

| Attribute | Requests | Scope |
| --- | ---: | --- |
| `ZERO_REQUESTS` | 32 | All four queries of each projected-zero case |
| `TINY_FEASIBLE` | 8 | First query of each tiny-feasible case |
| `BELOW_FLOOR` | 8 | First query of each below-floor case |

The labels certify only the specified controls. Further exact zeros or
unrepresentable requests among the other cases have not been ruled out.
Use full results and disclose any secondary exclusions separately.

## Construction

Let D(d,r,u) be the product of factors (1 − Z^(j u)), with
j = 1 + floor(i/r) for i from 0 to d−1. Here Z^k denotes a formal lattice
monomial and multiplication adds keys. The generator expands integer
coefficients, drops coefficients equal to zero, multiplies by a signed
four-vector of bounded integers and translates each stencil into the key box.
Two-axis stencils multiply two such polynomials on nonparallel primitive
directions. A denominator-only row with zero values fills each unused slot.
All rows are shuffled. Duplicate keys remain distinct rows in the denominator.

Under the substitution Z^k = exp(q·k/512), every factor has first-order
vanishing as the step projection approaches zero. High products therefore
allow substantial cancellation while keeping row values in range. Opposing
coefficients within a stencil combine before rows are emitted. Repeated
multipliers change both the span and the maximum coefficient.

The default query pool has a positive first coordinate and either sign for
the second, with independent random overall signs on selection. There are no
opposite duplicates. Unstructured controls sample four directly. For a primary
axis u, the first query has |q·u| = 1. With a secondary mesh axis v, nonzero
projections on v are required and the first query also minimizes |q·v| among
the near candidates. The other three are sampled from the lowest eighth, the
rest of the lower half, and the upper half by |q·u|, after removing the first
query and shuffling ties. Mixed slopes and wings can include tiles orthogonal
to a query on their other axes. No one query direction is prescribed.

| Family | Input design |
| --- | --- |
| `strong_field` | Distinct uniform keys, first channel at least 48, two channels copying x and y, one noisy channel. The first target component is at least 3/8. |
| `rough_field` | Four random oblique half-plane sign fields with varying magnitudes on distinct uniform keys. |
| `projected_zero` | Many translated products of four differences with steps perpendicular to the four queries. Each step has multiplier one or two. Every request has a zero factor. |
| `single_leak` | Same perpendicular construction plus one signed unit tick in one channel. |
| `paired_leak` | Same perpendicular construction plus an opposite signed pair in one channel. Its displacement has nonzero projection for all four queries. |
| `parallel_stripes` | Many translations of D(d,1,u), d from 6 to 9. |
| `oblique_depth` | D(d,1,u), d from 10 to 13, with independently signed channel amplitudes across translations. |
| `steep_depth` | D(d,2,u), d from 16 to 18. |
| `interlocked` | Pairs of D(d,2,u), d from 12 to 15, shifted by one to three axis steps and overlapping. Two of four channel signs flip in the second copy. |
| `mixed_slopes` | Cycle through four distinct primitive directions using D(d,2,u), d from 9 to 13. |
| `shared_wings` | Common order 9 or 10 on u and varying order 3 to 5 on nonparallel axes, without repeated multipliers. |
| `broad_mesh` | One two-axis mesh of orders 9 or 10 and 10, without repeated multipliers. |
| `correlated_mesh` | Three translated meshes of orders 7 and 9 or 8 and 8. The second channel vector negates the first. The third differs from the first by a unit tick in one entry. |
| `sparse_difference` | D(12,2,u) D(10,1,v) plus an order 4 to 10 stencil in one channel. |
| `tiny_feasible` | D(8,1,u) D(8,1,v), absolute amplitudes 24 to 32, with a short unit-projection query. |
| `below_floor` | D(d,2,u) D(9,1,v), d equal to 14 or 15, with a unit-projection query. |

### Active keys

An active key has a nonzero four-vector after summing all row values at that
key. Translation uses geometry alone. For a tile with m distinct keys and t
previously occupied keys, at most mt incidences occur over all permitted
translations because each key pair fixes one translation. With more than
ct translations, some placement overlaps at most floor(m/c) keys. A coprime
cyclic scan visits every translation if needed. Normally c = 4. Thus at least
half the total tile support remains on keys touched by a single tile, even
allowing all shared keys to cancel. For interlocked copies c = 8 and each
paired tile has at least half as many distinct keys as rows. Independent
channel vectors prevent internal full cancellation.

The smallest single mesh has 625 active keys. The three correlated meshes
have at least 1,728 support entries together, the wings use over 1,616, and
the parallel and perpendicular families use over 1,900. Interlocked pairs
use over 1,900 rows, giving over 712 single-tile active keys even at their
worst overlap bound. Padding leaves these counts unchanged. The structural
checker also merges duplicate keys directly for its public input.

## Analytic controls

For either labeled tiny case, put m equal to total difference order, A equal
to the absolute channel multiplier and P equal to the product of all step
multipliers j. The first query has absolute projection one on both primitive
axes. All factors are nonzero. Using

    1 − exp(h) = −h ∫₀¹ exp(t h) dt

turns the absolute numerator into A P / 512^m times an average exponential.
The integral points lie in the translated stencil's convex hull, inside the
key box. Every denominator key is also inside the box. With L = ||q||₁,
all exponents lie between −L/4 and L/4. Consequently each component obeys

    A P exp(−L/2) / 2^(18+9m)  ≤  |target_i|  ≤  A P exp(L/2) / 2^(18+9m).

For `tiny_feasible`, L ≤ 5, m = 16, P = (8!)² and 24 ≤ A ≤ 32.
Since exp(5/2) < 13, each magnitude exceeds 5·2^−133 and is below 2·10^−37.
With BF16 gradual underflow, subnormal rounding to nearest costs at most
half a step of 2^−133. Normal values have relative rounding error at most
2^−8. Componentwise rounding therefore meets the vector tolerance. This
proves existence of an acceptable output, without predicting solver accuracy.

For `below_floor`, L ≤ 16, m ≥ 23, P ≤ (7!)²·8·9! and A ≤ 3.
Since exp(8) < 4096, the four-vector norm is positive and less than

    2·3·4096·(7!)²·8·9! / 2^225  <  2^−164.

Zero then has relative error one, and every nonzero BF16 vector has norm at
least 2^−133. The reverse triangle inequality excludes every such vector.
This argument concerns the output format, independent of internal precision.
The feasibility bound assumes BF16 subnormals are supported. Flushing them
to zero can invalidate the feasibility conclusion.

## Reproduction and scope

Run this in the challenge directory on the assigned Linux host.

```bash
umask 077
taskset -c 3 python3 -IBS check_structure.py
```

The public fixture is the literal bytes `b"public-geometry-test-only/v1"`.
On Linux CPython 3.12.14 with CPU affinity {3}, two traversals matched, with
625 to 2,048 aggregated active keys. The public SHA-256 over ASCII tuple
representations terminated by newlines was
`c14fd0fb2f21d709b7419c8812748b5dfb24118147fb396fe96e0357f83fd8b4`.
The checker compares sparse coefficients with dense integer convolutions,
checks the analytic rational margins and infers the control meshes' directions
and spans from the convex hulls of their active keys. It does not evaluate
target outputs. No challenge seed, candidate execution, GPU or network is used.

Finite-difference structure, the use of some rank-one channel fields and
shared queries per case limit generalization. A method specialized to this
input distribution may perform differently on independent natural inputs.
A fresh prospective study would require a separately locked design and draw.
