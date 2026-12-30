# Demand panel • low reuse and changing denominators

A standalone synthetic experiment by a challenge author on Codex Cloud. No candidate implementation was consulted. Earlier study descriptions and the scalar contract informed the design. This directory contains deterministic construction, two checks, development outputs and a failed pilot. It contains no results from a candidate algorithm. The operator chooses the scored draw separately.

## Replay

Use Python 3.12 or 3.13 with the standard library. No network or accelerator is used. Run from this directory.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS verify.py | cmp - pilot/verify1.log
    python3 -IBS obstruction.py | cmp - pilot/obstruction.log

Both comparisons passed on CPython 3.12.14 and 3.13.5, Linux x86-64 on one low-priority CPU. With no arguments the scripts use only 32 zero bytes. To check a separate recorded draw, supply --seed followed by the 64 hexadecimal characters of its 32-byte seed. Both print JSON to standard output. Save any new receipts outside this directory. Each raw field is the SHA-256 of all 20,480 bytes in physical order.

## Experiment

generate.py is the only generator input besides the seed. cases(seed_bytes) emits 64 tuples of name, family, raw bytes and a permutation of all 32 signed nonzero ticks of magnitude at most 16. Every stream holds 2,048 rows in little-endian signed five-int16 format, one key and four value ticks, each within [−128,128]. The seed affects indexing, orientation, ordering and group construction. Modulo sampling and correlated cases are intentional. No confidence interval or inference about natural frequencies is warranted.

For q and X = exp(q/512), the target in units of the least positive BF16 value is Y = 2^126 Σ X^k v / Σ X^k, where v contains the signed integer ticks. Test 100 times squared Euclidean error at most the squared target norm. Include zero and equality. The reader must test the words actually delivered. The verifier finds the *best* BF16 vector and distinguishes feasibility from impossibility.

Use the ordered prefixes of lengths 1, 2, 4, 8, 16 and 32 to compare preparation plus demand costs. They overlap. The first two digits following “demand” identify a stream, not a random replicate. Keep construction and proof overhead, all failed attempts and the query order visible. In particular, a high aggregate bill can result from touch order or from reuse.

| Indices | Family | Streams | Diagnostic |
|---|---|---:|---|
| 00–19 | mass | 20 | Ten pairs on opposite sides of 10%, changing only denominator statistics in grouped space |
| 20–27 | midpoint | 8 | Four signed pairs placing two ordinary lanes on opposite sides of their rounding midpoints |
| 28–31 | ties | 4 | Two pairs combining exact ties with signed underflow |
| 32–35 | vanishing | 4 | Tiny infeasible responses and exact-zero partners with identical key counts |
| 36–51 | ladder | 16 | Mixed signals spanning 1, 2, 4, 8, 15, 22, 23, 24, 30, 31, 32, 33, 64, 128, 256 and 257 occupied keys |
| 52–63 | contrast | 12 | Six physically distinct reflected streams with reversed access order and equivalent full answers |

## A concrete obstruction to discarding key counts

The mass pairs make a narrowly scoped information argument. At the designated query within each pair, a reader is given the occupied key set, *all* exact per-key signed sums and per-key sums of absolute values for each of four channels, and the raw key-count moments through degree five. Even the nearest four BF16 words agree. **These data are insufficient to decide feasibility.** One input can meet 10% and the other cannot. A sound deterministic reader given only those data and q must abstain on both members of each such pair. Seven pairs also match through degree six.

To see why, represent the count difference by a Laurent polynomial. For consecutive keys beginning at h, the coefficients are a times (−1)^j binomial(d,j), with |a| = 1 and d equal to six or seven. Thus the second denominator minus the first is

    a X^h (1 − X)^d .

Count moments are derivatives under X d/dX evaluated at X = 1. Every moment through d−1 agrees and the first nonzero difference is a (−1)^d d!. obstruction.py checks these identities, support, all signed and absolute channel sums, nearest words and strict opposite decisions directly from the physical rows. The result is about exactly that summary. It does not apply if per-key counts, richer nonlinear statistics, fresh reads or other distinguishing information are available. The matching moments are exact, so simply increasing arithmetic width on those same data cannot restore the missing distinction.

The mass construction first takes the same signed numerator on one to four active lanes, up to coordinate signs. Its coefficients are an integer multiple of a translated (X − 1)^r with r between 13 and 17. Blank rows set the total denominator near a desired boundary where the magnitude of an active lane is 10m/b for b equal to 9 or 11. A switch with stride s and index j changes only zero-value tokens in the construction. Its difference in mass before reflection is X^h (X − 1)^j (X^s − 1). Powers of two in s and successively larger j provide increasingly fine mass adjustments under a fixed row count. The final switch creates the pair. A dyadic recurrence is used only to select integer counts. The proof of opposite decisions is separate. Physical row realization redistributes integer sums at each key and preserves the one-sign property in each lane there.

## Other signed cases

The wave panels use the coefficients of a product of (X^d − 1) with d cycling from 1 through a fixed upper stride, giving 35 to 41 factors. Counts and lane sums are ordinary bounded integers. For the midpoint pairs, at each occupied key choose count n congruent to twice the coefficient p modulo four. The lane sums (257n ± 2p)/4 and (259n ∓ 2p)/4 are integers. Their constant parts lie halfway between consecutive BF16 values. Reversing p changes the side without spoiling the large channel that keeps both answers feasible. The next pairs use counts divisible by four to retain exact midpoints. Two other pairs compare a nonzero but tiny polynomial to its zero replacement at every key. The contrast streams use translated finite differences and deliberately reverse the order of physically equivalent requests. Shape checks run on the real rows for any supplied draw.

## Independent numerical check

For |q| ≤ 16 and |k| ≤ 128, translate the exponent to (128|q| + qk)/512 in [0,8]. This multiplies all weights by the same positive number. Evaluate the positive Taylor polynomial of degree 256 over the common integer denominator 256! 512^256. The ratio from the first omitted term to the next is at most 8/258 and decreases. The entire tail is smaller than 2 × 8^257 / 257!, checked by integers to be below 2^−768. Floor the polynomial on that binary grid and add two units for an upper endpoint. Signed numerator and positive denominator bounds yield outward dyadic enclosures with 512 fractional bits in least BF16 units. A channel whose sums are exactly proportional to counts is computed directly without enclosure widening.

Bisect the true BF16 lattice, use even parity for exact ties, preserve the minus sign on underflow and assign positive zero for true zero. Both endpoints must certify the same rounding decision. The squared-distance objective separates by coordinate, so an excluded nearest vector excludes all vectors. Lower and upper bounds on target energy minus 100 times the error energy must settle the comparison. The verifier stops on unresolved intervals. Its arbitrary-precision integers are offline audit work and exceed the bounded reader arithmetic.

For the development seed only, 1,889 of 2,048 calls were feasible and 159 were impossible. The verifier counted 64 exact zero vectors and 256 exactly tied components. It rejected nine malformed or deliberately inconsistent checks. The first construction failed because 127 was too high a bound for one midpoint perturbation per row. Using 126 makes 64.75 + 126/2 at most 128. The initial script and failure log are retained under pilot/. No candidate ran against that attempt.
