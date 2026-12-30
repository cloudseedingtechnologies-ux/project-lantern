# Independent challenge v1

## Scope and freeze

The generator targets a reader for bounded two-dimensional softmax under the public integer-tick contract. It can stress a claim of generalization. Its deliberately imbalanced family mix does not estimate the frequency of failures in a workload.

The SHA-256 of `generator.py` is `7694c13dd7f16abb28b2d8b3917a8281cbda2f8941f702559fa4dea42660f64b`. The author used only the public contract and a literal public structural seed. The author did not read the candidate, project data, reference implementation, secret seed or scored results. No request depends on a candidate output, a numerical reference result, or a search over a held-out seed. The two boundary counts below are chosen algebraically from the BF16 criterion.

Each block uses its own deterministic random stream derived from the common seed bytes and block index, a signed coordinate permutation applied jointly to keys and queries, and a signed permutation of the four payload lanes. Each physical list is shuffled. Canonical schedules appear in `_canonical`. A run has eight blocks of 12 inputs and 384 requests. Designs recur across blocks. Requests sharing an input and blocks sharing a construction are dependent. Some differences between blocks are exact symmetries. Treating 384 observations as independent trials would overstate evidence.

## What is exercised

| Family | Construction and reason |
| --- | --- |
| scatter | Independent integer keys and payloads across the entire box. A check on ordinary behavior. |
| nearby | 1,024 opposite-payload pairs at adjacent keys. The first lane of each displaced member is positive. Each canonical query gives all first-lane pair differences the same strict sign. |
| projection | Opposite payloads separated by a random positive multiple of (1,−1). Two tested directions give exact zeros by projected cancellation. The other two have strictly signed first-lane differences. |
| tiny | A centered sixteenth unit difference along one axis with equal-key canceling filler. The first two queries are below the feasible range. The other two probe much larger values at the same order. |
| lip_in, lip_out | A matched pair on opposite sides of the minimum-subnormal feasibility threshold. At the first query only the denominator differs, by moving one zero-payload key by one tick. |
| plain, split | Four order-37 stencils with independent directions and orthogonal payloads. Each key occurrence is split into two physical rows, first with a zero partner and then with a randomly chosen bounded decomposition. Both multiplicity and signed payload sums agree at every key. Truth is identical for every query. |
| weave | Four shifted, overlapping, perturbed order-20 tensor differences on the canonical axes, packed into common keys. One query annihilates all four lanes. |
| crossing | Two such tensors on the axes and two on diagonal coordinates, with independent shifts and last steps. No nonzero real query annihilates all four. Some queries annihilate exactly two lanes. |
| rational | A fourteenth difference on each axis times the factor 1025 − 1023 X. It is nonzero at X = 1 and unusually small near X = exp(1/512). This separates ordinary vanishing order from cancellation at nonzero argument. The two axes carry orthogonal payloads. |
| forty | Four overlapping directions with order-40 differences, perturbed step lists, shifted centers, orthogonal payloads and bounded row splitting. Queries reach the edge of the allowed diamond. |

The two equivalent decompositions are separate inputs. A discrepancy in outputs is interesting, even if both satisfy the error criterion. Exact equality between different acceptable BF16 vectors is not required by the contract.

## Algebra and limits

Write P(X) = product over h of (1 − X^h). A line stencil in direction u evaluates to a translated monomial times P(exp(q·u/512)). A tensor is a product of two such polynomials. Integer aggregation and splitting are exact. Multiplying several lists of steps 1 through m keeps the order high while controlling the signed coefficient mass.

The four lines in plain, split and forty point along (1,0), (0,1), (1,1) and (1,−1). They carry rows of a 4 by 4 Hadamard matrix. Orthogonality prevents cancellation between their directions in the vector norm. A nonzero real query cannot be perpendicular to both coordinate axes. In crossing, the zero directions of the axial tensors are the axes and the zero directions of the other two tensors are the diagonals. Their only common element is the zero query. These are construction arguments, independent of the sampled physical order.

For weave and crossing, each local axis has steps (1,2,3,4,5,1,2,3,4,h) with h a permutation of 1 through 4 across the lanes. Maximum coefficient magnitude per local polynomial is 10. Thus each product fits in one payload lane at a key. Shared-axis support fits a 42 by 42 square. For crossing, relative to its common origin, diagonal support obeys −32 ≤ x+y, x−y ≤ 30. With the parity restriction this gives at most 1,985 lattice points. Axis support lies in [−16,15] squared, adding at most one point to that bound. In forty the four stencils use at most 1,838 physical rows combined before padding. Every filler pair has opposite payloads at an identical key, so it contributes to the denominator while leaving the numerator unchanged.

## Control definitions

For completed traversal, `ZERO_REQUESTS` and `BELOW_FLOOR` are disjoint frozensets of (name, query). Read attributes on the imported module after exhausting the generator. It rebinds the sets and assumes a single traversal at a time. Each registry has 24 scheduled entries. These are controls by construction. The fully random scatter family is not rejection-sampled to eliminate accidental cancellations.

Assume finite BF16 with subnormals, minimum positive t = 2^−133. For any nonzero vector of norm less than t/1.1, zero has relative error one and any nonzero BF16 vector has relative error greater than 0.1 by the reverse triangle inequality. The label uses this *sufficient* impossibility condition. It is not a complete characterization of representability and differs from a test against t alone.

In tiny, for canonical a in {1,2} and b = 0, the unscaled numerator magnitude is exp(−8a/512) (exp(a/512)−1)^16. The unscaled weight sum is at least 2,048 exp(−128a/512). Including the payload scale of 1/128 gives norm below t/1.1 in each case.

For the first lip query put X = exp(1/512). The sole nonzero component has magnitude X^−8 (X−1)^12 (X^4−1) / (128 D). The 56 occupied rows have multiplicities 1,1,1,2,4,7,7,5 at x = −8 through −1, mirrored at positive x. For the remaining 1,992 rows, n sit at x = 51 and the rest at x = 50. D is the sum of X^x over all rows. Solving the linear equation in n for magnitude t/1.1 places the threshold strictly between 214 and 215. In units of t, the magnitudes are approximately 0.909091158 and 0.909090288. The nearest BF16 vector has respective relative errors approximately 0.099999699 and 0.100000751. These are near either side of the inclusive boundary. Neither is an exact tie. The interval check in `structural.py` uses rational Taylor remainders.

## Reproduce structural checks

In the local Linux workspace the author used Python 3.12.14, CPU 2, standard library only, no network, accelerator or installs. From this directory run

```sh
umask 077
taskset -c 2 python3 -IBS structural.py
```

The test uses only the literal bytes `public structural test only v1`. It verifies the shape and range contract, uniqueness, block and family counts, control bookkeeping, exact integer projected numerator cancellation and first nonvanishing moment order, equivalent-key decompositions, boundary multiplicities, rational intervals, and a second deterministic traversal. It neither scores a candidate nor certifies the behavior of an untested seed. The generator has no dependence on this test. No statement about reader accuracy, runtime or generalization follows from these structural checks alone.
