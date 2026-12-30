# Signed high-order rows | off-budget independent check

Run `python3 -IBS difference.py SEED` using the frozen text seed. JSON goes to stdout. The shared inputs are the challenge generator, scalar contract and exact threshold. This checker imports no reader, captured decision, reference evaluator or rounding routine from the benchmark. It checks the 32 high_order requests only, without selecting any outputs for the main run.

## A sufficient direct-box guarantee on 30 requests

Let t = |q|, r = exp(t/512) and p be the difference order. For negative q, negate the key before adding a common shift of 128. After this operation all keys h belong to [0,256]. The grouped numerator vector is exactly r^a (r−1)^p v for a nonzero integer vector v and some a ≥ 0. The sign reversal for odd p is absorbed into v. In the unshifted coordinates a would instead lie in [−128,128−p]. The denominator includes every zero-valued padding row. The script checks the signed binomial identity on the physical rows and verifies |v₁| = 25.

In unshifted coordinates each weight lies in [1/U,U] whenever exp(t/4) ≤ U. For L ≤ t, the ratio of the norm of the componentwise unsigned grouped numerator to that of the true numerator satisfies

    κ = ((r+1)/(r−1))^p ≤ (1+1024/L)^P = K,    p ≤ P.

Indeed, r ≥ 1+t/512. Neither the unsigned nor signed numerator changes under zero-valued padding. The denominator need not have the earlier unpadded binomial form. With 2,048 rows and value ticks scaled by 128,

    ||y|| ≥ 25 [L/(512+L)]^P / (2^18 U²) = Y.

Here the lower bound follows from r−1 ≥ t/512 ≥ L/(512+L). A direct Q128 exponential enclosure contributes at most d = U/2^128 relative error per term. A point in that numerator box is within d K times the numerator norm, and denominator error is at most d D. Each box quotient lies within η ||y|| of the true vector, where η = (K+1)d/(1−d).

The proposal uses the quotient of box midpoints, clipped componentwise to the unit cube and rounded to nearest BF16. Clipping cannot increase distance to the true target. The Euclidean rounding allowance is at most (1+η)||y||/256 + 2^−133, covering four subnormal half-ticks. The two displacements and the rounding allowance, divided by the smallest possible target norm in the box, give

    B = [2η + (1+η)/256 + 2^−133/Y] / (1−η).

| t | U | P | Strict upper bound for B |
|---|---|---:|---:|
| 1 | 4/3 | 12 | 0.01512 |
| 2 | 2 | 13 | 0.00601 |
| 3–16 | 55 | 13 | 0.00453 |

The source verifies every rational inequality and each exponential cap using a degree-25 Taylor sum with a geometric tail. This guarantees the direct gate under the stated assumptions. It says nothing about an earlier proposal by another method. The only two uncovered requests have p = 13 and t = 1.

## Best representable BF16 vector for each concrete case

The separate adjudicator computes the positive quantity s such that the true target in least-subnormal BF16 ticks equals s v. In shifted coordinates,

    s = 2^126 r^a (r−1)^p / Σ_h n_h r^h.

Use the positive Taylor series of r, bounding the tail from its first omitted term by a geometric series. Enclose r outward on a dyadic grid. Form r^h by directed integer recurrence, and take exact integer powers of the two scaled r−1 endpoints. Rather than subtracting nearly equal weighted sums, this calculation evaluates the positive increment explicitly. The script tries 192, 384, 768 and 1,536 fractional bits and returns UNRESOLVED if necessary. This supplementary arithmetic is outside the charged online reader.

Round both endpoints of each coordinate to the nearest finite BF16 magnitude by monotone binary search, including midpoint ties to even. Once both endpoints agree, the whole interval has the same closest word. Restore the sign, canonicalizing zero. The closest four-coordinate vector z minimizes Euclidean distance for every s in the interval because the squared distance separates by coordinate. In tick units its squared relative error is

    R(s) = 1 − 2J/(A s) + C/(A s²),
    A = v·v, J = v·z, C = z·z.

The extrema are the two endpoints and, if interior with J > 0, the critical point C/J. Use exact rational comparisons. FEASIBLE requires 100 max R ≤ 1. IMPOSSIBLE requires 100 min R > 1. Every other overlap triggers refinement, then abstention. Display-only error endpoints in trillionths round outward. The conclusion applies to all finite BF16 vectors, not merely the proposals made online.

The 82 signed controls include adjacent midpoint ties at zero, the subnormal-to-normal transition, binade changes and unit magnitude. They also cover both exact threshold contacts for the first positive BF16 tick, immediate inward and outward perturbations, and straddling intervals that must remain undecided.
