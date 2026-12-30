# Strand • independent scalar challenge

This small synthetic challenge was authored on Codex Cloud without access to the competing readers or their scores. The earlier independent Fold generator supplied design context. These are different constructions. The public zero-seed controls are for checking the panel. Draw the scored seed separately only after freezing the algorithms, score policy and generator. The streams and addresses are correlated by design. They do not model a workload distribution.

From this directory with standard Python 3.12 or 3.13, run

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS selftest.py | cmp - check.json
    python3 -IBS verify.py | cmp - zero.json
    python3 -IBS verify.py --seed SEED_HEX
    python3 -IBS verify.py --seed SEED_HEX --targets

The default input is 32 zero bytes. The compact verifier receipt includes the digest of the exact targets output with its newline. The targets mode emits one JSON object with seed and rows. Each row provides name, family, raw digest, signed order and a map of signed tick strings to words, ties and decision. Save fresh outputs outside the release.

generate.py exports cases(seed) for 32 bytes. Its 48 tuples have the form (name, family, raw, order). Each raw stream holds 2,048 little-endian signed <5h tuples with a key and four value ticks in [−128,128]. Each order is a permutation of all signed nonzero ticks of magnitude at most 16. Domain-separated SHAKE-256 bytes drive scaled 32-bit draws with small finite biases. Neither labels, future addresses, generator details nor oracle state belong in the reader.

## Why the six families differ

| Indices | Construction | Required distinction |
|---|---|---|
| 00–07 | Coupling | Ordered keys and complete value-vector multisets agree. Matching vectors to reflected keys changes the answer. |
| 08–15 | Redistribution | Physical row multisets differ but all key counts and signed sums agree. All answers coincide. One pair cancels exactly. |
| 16–23 | Carries | Extreme signed totals, count-field transitions and both parities of an exact BF16 midpoint. |
| 24–31 | Pivot | The only physical edit is two ticks in one field of one zero-key row. It changes one nearest BF16 word by one at every address. |
| 32–39 | Offset | Two related streams have a common nearest vector at both designated query signs. Their feasibility decisions differ. |
| 40–47 | Tiny signs | Oppositely signed subnormal underflows accompany ordinary lanes on dense streams. |

In Coupling a signed coordinate equals the key on one side and its negation on the other. The support is paired symmetrically and contains both endpoints. In Redistribution every duplicate value is split into opposite deviations around the same center. Carries includes a single-key summary with physical extrema ±262,144 and two other streams with counts divisible by four. Pivot places an odd quarter value tick at each key in one lane. After dividing ticks by 128 this is a midpoint in the ordinary interval of magnitudes from one half to one. At least 256 zero-key rows bound each perturbation by 1/256 tick. The two values therefore round to adjacent words.

For Offset, let X = exp(q/512). Start with the coefficients of P = (X−1)^a (X²−1)^b. Place two copies L and R symmetrically with displacement g. The four signed sums are L, R, L−R and L+R, up to signed coordinate permutations. Increase g by two, preserving the center. Use at each key the least legal row count for those sums, placing every spare row at the center. A common translation cancels. Reflection reverses query sign. The sibling rows cross the relative threshold at magnitudes 1, 3, 6 and 7 respectively. The pilot calculation in pilot/angles.py proposed the spacings. Only the subsequent integer enclosures certify them.

The Tiny signs family uses three products of consecutive factors X^j−1. One signed sum uses the resulting polynomial, another its oppositely signed translate. At ±1 these two nonzero components have magnitude below 2^−110 in least BF16 units. One rounds to positive zero and the other to negative zero. Physical support is dense and the ordinary coordinates stay nonzero at those ticks.

Raw uniqueness is checked exactly. The key counts distinguish the six groups and each internal construction except for the paired controls and the dense groups. Paired controls are separately distinguished by their assignments, row multisets, single edits or changed support geometry. Among the 257-key streams, the first redistributed pair has zero output throughout. The eight tiny-sign streams have distinct absolute constant-lane tags and nonconstant remaining lanes.

## Numerical referee

verify.py reuses the independent directed-integer arithmetic from this author's Fold verifier, SHA-256 f57af74e7a4b1ed998cbf995284947d8715cc54d49ff667e3f8993914135ffc1. All required code is included. The structural checks and families are new.

The normalized target in the least BF16 units is 2^126 times the weighted value-tick sum divided by the weighted count. A common exponent shift of four puts every exponential argument in [0,8]. Degree-272 outward Horner rounding at 896 fractional bits encloses each positive weight after adding one upper unit for the tail. Twice the first omitted term suffices. Exact proportionality is detected per lane. The signed quotient intervals have 720 fractional bits in least BF16 units. The nearest-even BF16 vector Z is resolved from the endpoints, with signed zeros distinguished. Interval squared distances certify 100 ‖Y−Z‖² ≤ ‖Y‖² or the strict opposite. Failure of the nearest vector proves impossibility. The verifier raises if any bound or word remains ambiguous. This independent offline computation is outside online resource limits.

Development copies under pilot preserve an initial control design, additional exact ties and the final refinement that keeps the companion lane away from zero. The active files at this directory's top level supersede them.
