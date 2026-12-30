# How to interpret the new panels

Run `python3 -IBS replay.py` from this directory with CPython 3.12. This verifies both the v3.4 and new code manifests, then recomputes all three panels from the recorded draws in order. Each must match the four output files and the combined summary byte for byte. The release does not require GPU resources, archived inputs outside this package, network access or another draw.

## Which identities are new

The addresses in each panel are the position in costs.csv multiplied by 32, plus the position of the signed query in the ordered sequence −16 to −1, 1 to 16, both zero-based. The call rows themselves follow randomized generation order. Compare a request by panel, ordered input index, raw digest and signed query. An equal signed vector alone cannot identify either the stream or the decision. Frame inputs bind method, raw bytes and packet digest.

Two separate overlap counts use different baselines. The physical comparison covers the stored raw digest catalog and regenerated v3.2, v3.3, development and v3.4 panels. The symbolic comparison covers only streams for which the raw inputs can be regenerated. Each panel extends both catalogs before the next panel, preserving all rows regardless of overlap. Within each panel the first occurrence of a previously unseen normalized response supplies the distinct subset. A fresh draw does not make these families an unseen distribution.

For the symbolic comparison write a coordinate as A(X)/B(X) in tick units using the key shifted by 128 as exponent, with B the sum of key multiplicities and A the sum of signed values at each key. The scorer evaluates at X = 2³¹ with exact integers. It removes independent output coordinate sign and permutation by sorting the absolute rational values. It also takes the smaller of the two sorted tuples for the original and reversed key direction. This detects exact equality up to the stated symmetries. In fact, any matched coordinate satisfies a polynomial of the form AB′ ± A′B at the integer base. Each coefficient in that polynomial has absolute value at most 2 × 128 × 2,048² = 2³⁰. If the evaluation is zero, reduction modulo 2³¹ forces the constant term to vanish. Divide by the indeterminate and repeat. Thus the full polynomial vanishes and the two matched rational functions agree. Conversely equality of those functions gives the same tuple. This argument concerns exact functions. Distinct functions can agree at a finite grid of rounded observations.

## Accuracy and costs

Both integer readers must agree on every query. The first reader computes signed nearest words using two truncations of the alternating series and compares the direct squared residual. The second uses positive Horner bounds, verifies both rounding faces of each supplied word and tests the completed square with outward enclosures. A zero target requires zero output. Ties go to even. A strict exclusion stores diagnostic words. The exact inclusive tolerance is fixed at 1/10.

The producer is v3.4 paired.batch. Its sole override changes which previous inputs count for novelty. The full-grid ledgers include setup, calls, the prior packet controls, and four lossless decision formats. CPU time, display tables and working memory of an offline referee remain distinct from the service model. See the parent paired readme for the tariff.
