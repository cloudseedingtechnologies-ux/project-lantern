# Project Lantern · Adaptive discovery of 64-dimensional outputs

Independent investigation for Cloud Seeder, 26 December 2026 Pacific. Private crew research. The inputs are copies of previously archived head fixtures. No live Lantern, Antigravity or Codex job was changed.

**Decision** · Keep the inexpensive nominal and scaled proposals. An optimal BF16 search for the supplied uncertainty sets is useful as a reference oracle. On the observed groups it did not reduce reads beyond scaling. Try the coordinate test before spending a block when some components are particularly well known. Measure that path on new data before adding it to a hot loop.

## Quick start

From the extracted Lantern_64D directory, inspect the source and check the manifest. The mathematical controls and the small boundary replay use the Python standard library. The full replay uses NumPy. Tested on Linux with Python 3.12.16, NumPy 2.3.5 and GNU coreutils. No network, model download or GPU is needed.

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -BS geometry.py
    python3 -BS joint.py
    python3 -BS boundary.py

Run the whole replay as follows. It creates a new temporary directory, prints its path, checks each regenerated file and leaves the results intact. Output CSVs are deterministic in the tested environment. Differences in displayed floating-point decimals on another platform warrant separate review of the exact flags.

    sh replay.sh

To regenerate the four isolated boundary cases with the original group labels, use a fresh destination.

    work=$(mktemp -d)
    python3 -B boundary.py --extract inputs > "$work/boundary.json" &&
    cmp boundary.json "$work/boundary.json"

Read JOINT.md first for the derivation and proof, then BALL.md, INTERSECTION.md and FINITE.md for related results. STUDY.md, SECONDARY.md and PRECISION.md give the successive study designs. The latter two are exploratory. CLAIM.json records the scope. Python code is research reference code with arbitrary precision integers and rational numbers. No formal proof assistant, deployed arithmetic contract, independent lab replication or novelty claim is supplied.

## Results

Each cell counts modeled cold V payload blocks across a total of 22 groups × three target tolerances. The same headers, read order and masks apply to all candidates **within each row**. The first column is the nearest BF16 nominal vector. Global is BF16 rounding of (1−t²)c with an exact-decode safeguard in the joint experiment. The best BF16 column checks existence for that row's outer enclosure. The last column allows arbitrary real outputs.

| Experiment | Nominal | Global | Best BF16 | Real |
| --- | ---: | ---: | ---: | ---: |
| Coordinate box | 508 | 503 | 503 | 503 |
| Box with extra extrema | 495 | 490 | 490 | 487 |
| Residual ball and coordinate box | 441 | 431 | 431 | 428 |

The pure ball BF16 sweep alone also took 431 blocks on the joint path. Allowing each head its choice of nominal or global at each prefix matched the best BF16 first common passing prefix in every job in all three rows. The difference across rows includes different summaries and planning, so it cannot be credited to adaptive returns. Extrema cost 256 extra metadata bytes per page. Counting those uncached and unpadded on each replay gives 66 KiB of metadata to save 13 × 4 KiB = 52 KiB versus the original box. Actual aligned I/O depends on packing and caching.

| t | Nominal BF16 | Global BF16 | Best joint BF16 | FP16 scaled | FP32 scaled | Either recast to BF16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | 167 | 166 | 166 | 163 | 163 | 166 |
| 10% | 143 | 140 | 140 | 140 | 140 | 140 |
| 15% | 131 | 125 | 125 | 125 | 125 | 125 |

The three savings at 5% were one V block each in 384_smollm21 (7→6), 379_smol14_0 (9→8) and 379_gpt25_0 (8→7). At 10% one more head was sensitive to output precision but other heads needed additional blocks. All four states are in boundary.json as integer multiples of 2⁻¹³³. The BF16 solver fails for the full outer intersection there. That says nothing about tighter true attainable sets. These four cases are deliberately selected regression tests.

The alternate-format arm uses exact rounding of d c to IEEE binary16 or binary32, then checks the actual representable result against the sphere. The receiver must keep that format. For a 64-vector, FP16 and BF16 both occupy 128 bytes. FP32 uses 256 bytes, an additional 128 × 132 = 16,896 bytes if every output is materialized once. That already exceeds 12,288 bytes of saved V payload, though those bytes may traverse different devices. Neither traffic nor timing of the consumer was measured. The frozen Cobalt V71 function examined here returns FP64. None of this demonstrates a three-read defect in that implementation.

## What was replayed

- The original source for the pinned inputs is the private Eight Stars supplement, ledger_inputs. The two SHA-256 hashes in STUDY.md and fixtures.py are checked. The fixture reader loads the NPZ without pickle and parses one literal in the archived Python file using its syntax tree. The archived program is never executed.
- There are 18 archive groups plus four previously used secondary groups. The total is 44 query heads, each dimension 64, with full BF16 K and V and the supplied FP32 Q. Apply real softmax to dot products with no additional query scaling. Each group includes four exact sinks, four 128-row cold pages and an exact hot tail. All K are available. This does not measure key pruning.
- Re-encode BF16 V into sign, exponent-offset bits and mantissa. Revealing four more bits of 128×64 values costs one 4096-byte logical block. The fourth block is unnecessary on these inputs because sparse high offsets are present in the header. Steps per page are 0,4,8,12 bits here. A full encoded path uses 12 blocks per job, or 792 over 66 jobs. Counting uncompressed cold BF16 V would give 1,056. Neither includes K, hot rows, headers, retries, CPU time or physical I/O. No packed header size, throughput or p99 was measured.
- All arms within an experiment share the same path. The query group stops at the **first common prefix where all heads pass**. The program computes every prefix for counterfactual comparison. Only summarized metadata and the current prefix are supplied to online decisions, with no use of future truth to choose the next page. study.py selects the largest normalized coordinate width norm over heads. hybrid.py uses the largest normalized page radius over heads. Ties favor the lowest page index, with integer priority keys.
- The replay constructs all prefix enclosures and checks decisions with exact sign tests. The dense interval self-check shares the exponent and division kernels. Separately, dense_decimal.py uses Decimal with 110 significant digits, raw input floats and a different exponential implementation. All 23,980 shifted weights and 2,816 output coordinates landed inside the integer intervals. This is a numerical cross-check, not a formal proof of the exponential implementation. No out-of-enclosure dense result or accepted output failing the dense interval check was observed.
- The box replay contains 3,432 head-prefix-target records including two metadata choices. The joint replay contains 1,716. The precision experiment reuses the latter 1,716 states. They are repeated observations on the same 22 groups. They should not be interpreted as independent trials or generalized to unseen 32K sequences.

## Enclosure construction

Represent values on a 2⁻¹³³ grid and queries on a 2⁻¹⁴⁹ grid. Dot products are exact integers times 2⁻²⁸². Shift each logit by the maximum. For exp(−x) at x≥128, [0,2⁻¹⁰⁴] is safe by e>2. Otherwise reduce to x≤1/8 by powers of two, bracket by the alternating Taylor polynomials of degrees 25 and 26 with outward rounding at 164 bits, then square outward and convert to 104 bits. The maximum contributes 1, so the normalizer has a positive lower bound.

The value intervals follow from the known sign, high bits, exponent ceiling and any exception information. At level zero the coarse box uses the maximum exponent or, in the extra metadata arm, per-column extrema. Exact column sums constrain every page. The script verifies that the stored binary64 mean represents the sum exactly for each fixture. General data may require mean-error allowances. To extremize a weighted column at fixed sum, start at each entry's lower bound, allocate remaining slack in sorted weight order up to its capacity, and reverse the order for the other extremum. An exchange of mass from a smaller to a larger weight cannot decrease the result. Add weight-interval slack times an outward value bound and divide each signed numerator interval by the positive denominator interval with outward rounding.

For hybrid.py a four-bit lookup and coarser or finer reconstructions are recentered to preserve each column sum. The residual matrix E has zero column sums. The header carries upward caps for row length and the spectral norm, the latter via the eighth root of the maximum absolute row sum of (EᵀE)⁴. The spectral radius is bounded by that row sum, and integer square roots and Q40 encoding are rounded upward. For lower weights w per page, the norm of Eᵀw is bounded by both

    max_row_norm(E) × ‖w−median(w)‖₁
    spectral_cap(E) × ‖w−mean(w)‖₂.

Take the smaller per page, add across pages and divide by total lower mass L. If H is the total upper mass, the weight and normalization errors together are bounded by 2(H−L) Vmax/L for an upper bound Vmax on every row norm. This follows by adding and subtracting the lower-weight dense numerator divided by the true mass and applying the triangle inequality. Add eight grid units for flooring 64 center coordinates. Recenter the coordinate box at the resulting center c by taking the larger distance to each pair of endpoints. This is a conservative enlargement. It may hide useful asymmetry. Compute the exact intersection decision for the enlarged set. The mathematical guarantee assumes truthful page metadata and finite inputs.

## What to try next

1. Keep the observed BF16 null result as a regression. For coordinate caps r, record whether any rᵢ < t²|cᵢ| after recentering and use the effective radius min(R,‖r‖). When no coordinate clips, the continuous intersection feasibility threshold equals the corresponding effective ball threshold. This filter alone cannot rule out a rounding rescue.
2. At actual near-reopen prefixes, retain the **original asymmetric intervals** or small correlated alternatives if available. Compare their certificates with the concentric relaxation. Keep the query group, returned precision, headers and page order fixed. Log changed decisions before paying for a hardware benchmark.
3. For an alternate output contract test boundary.py first, then fresh held-out groups with downstream arithmetic, cost of format conversion and range checks. Use the original full read or explicit abstention whenever a fast certificate fails.

## Provenance

V66 geometry note SHA-256 24db24d13782b381acb464c80c6a1ddec8483b60e5e82ec079dac90d98563c6b. Frozen Cobalt V71 header SHA-256 88c8ba41b862c7c78f50feec895947f73809ec9c77577b6d842c3bf6e2de5fd0. These historical sources established the prior two-endpoint formula and the scaled FP64 candidate. Their programs are not needed for this reproduction. The question and data came from Cloud Seeder's Constellation Crew. This package is a separate offline analysis. It makes no claim that Cobalt, Carbon or either external Codex session performed the new experiments.
