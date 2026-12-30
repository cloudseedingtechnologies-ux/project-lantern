# Independent Lantern panel | EE3.2

The 96 streams are designed scalar attention tests. One stream contains 2,048 little-endian signed rows of the form (k,v₁,v₂,v₃,v₄), each field between −128 and 128 inclusive. Every stream has all 32 nonzero signed integer queries from −16 to 16, each once in a shuffled base order. Repeated requests, if used in a cache experiment, are a separate schedule.

The public generate.py function streams(seed) accepts exactly 32 bytes. It derives separate random streams for row content, shuffle order and query permutation. The all-zero development seed only checks generation. The scored draw has no filtering by outcome or seed search.

| Family | Construction and intended check |
|---|---|
| broad | All 257 keys, varying counts and four random signed lanes |
| narrow | One to eight contiguous keys |
| rim | Support around 64 keys, alternating scattered and contiguous sets |
| unique | Distinct first-lane signed totals at each key to challenge coefficient reuse |
| shared | The same signed totals repeat across keys with unequal counts |
| reversal | Four reflected key pairs. Their exact targets match under query negation |
| tie | Exact quarter-tick means at each key. In ordinary output units each coordinate is odd/512 between 1/2 and 1 in magnitude, exactly halfway between consecutive BF16 values |
| null | Signed pairs cancel on every key in all four or the first three lanes |
| threshold | A thirteenth difference in the numerator and varying mass at a distant key |
| underflow | Products of 13 to 20 finite differences, sometimes alongside a constant fourth lane |
| mixed | Mixed-length differences with spare rows at several keys |
| near_tie | A high-order nonzero displacement on both sides of a midpoint plus a small signed lane |

These are deliberately related trials. The physical digest distinguishes byte streams. The grouped comparison ignores row order and splitting while preserving exact counts and lane sums at every key. The symmetry comparison additionally canonicalizes common key translation, key reflection, coordinate permutations and sign flips. The whole-grid comparison matches both verdict and all words at each signed query irrespective of presentation order. These comparisons detect specific dependencies. They do not establish statistical independence.

## Why two checks

For each query q the weights are proportional to exp(qk/512) and the values are v/128. The unmodified EE3.1 readers process raw bytes independently. The first brackets the negative exponential increment by alternating Taylor sums and propagates interval powers. It proposes the nearest-even BF16 word in every lane, preserving the sign of a nonzero quantity that rounds to zero and returning positive zero for exact cancellation. It tests the squared margin with integers. The second uses positive-exponent Horner intervals at 960 fractional bits, verifies the proposed rounding cell on both faces, and checks the completed square. For true numerator N, denominator D > 0 and actual rounded vector z in matching units the checks use the equivalent inequalities

    100 ‖N − Dz‖² ≤ ‖N‖²
    ‖99N − 100Dz‖² ≤ 100 D² ‖z‖²

Equality passes, including exact zero. Strict failure of a coordinatewise nearest vector excludes every finite BF16 vector under this norm. IMPOSSIBLE retains diagnostic nearest words. HOLD withholds the vector and preserves the issue. Oracle and verifier share the model, arithmetic runtime and source bytes. They do not share proposal code.

For the threshold family set X = exp(q/512), let s index the 14 finite-difference coefficients, take nₛ = ceil(4 binom(13,s)/128), and write h for the distant offset. Then D after removing the common shift is Σ nₛ Xˢ + (2048 − Σ nₛ) Xʰ. Every active lane has magnitude 2¹²⁸ |X−1|¹³ / D in least-positive BF16 units. When the nearest magnitude is one such unit, exact acceptance requires this ratio in [10/11, 10/9]. No floating threshold enters the test.

## Files

- prior.txt contains sorted unique raw digests from the Strand parent catalogs and earlier EE3.1 panels. It can be regenerated with `python3 -IBS prior.py PATH_TO_STRAND_ZIP PATH_TO_EE31_ROOT`. The reader also checks against every all-zero-development input.
- metadata.json records physical names, query order, family, digest and key count. truth.csv binds each physical digest and query to a verdict and four words. enclosures.csv records the first reader's precision and outward bounds on its unnormalized squared margin. A compact endpoint m p e means m times 2^e.
- summary.json records counts, issues, overlaps and file hashes. cpu.json is a single process-time observation. Grouping and numerical checks are separate for each reader. Generation time excludes module loading and the development draw. Bookkeeping and report formatting lie outside those spans.
