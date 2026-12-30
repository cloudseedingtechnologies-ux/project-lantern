# Independent reconstruction of the archived synthetic heads

**Historical v1.1 method.** All paths on this page refer to the preserved release in `inputs/Lantern-Evidence-Auditor-v1.1.0.zip`. Reproduce its arithmetic with `python3 -IBS replay.py --upstream` from the v1.2 root. For the additional independent 1.2 method and the order challenge, see [ARCHIVE32.md](ARCHIVE32.md).

The narrow receiver in `src/archived.py` reads two previously pinned, extracted archives. It imports no code from either archive and runs no engine. Its two input paths are the directories `Lantern_Total_Error` and `lantern-audit`, in that order. The enclosing replay verifies the archive pins. The receiver first computes the decisions for **both** datasets, then opens the recorded classifications to compare them. The original test recipes and frozen outputs are shared evidence.

## Findings

| Evidence | Within 10% | Outside 10% | Declined | Inconclusive |
|---|---:|---:|---:|---:|
| Astra, ten tokens × 64 coordinates, eight active | 38 | 22 | 0 | 0 |
| Carbon, uniform | 4 | 4 | 16 | 0 |
| Cobalt V71, uniform | 8 | 8 | 0 | 0 |
| Dense, uniform | 8 | 8 | 0 | 0 |

The candidate binary32 reduction matches the bytes for all 60 heads when the scheduled offsets are applied. The captured vectors at zero-based trials 0, 7, 14, 21, 28, 35, 42, 49 and 56 uniquely match the offset candidate. All nine fail. **Only seven change classification.** Trials 28 and 42 also fail with the offset removed. The modeled baseline yields 45 correct and 15 incorrect, with everything except the injection held fixed. This counterfactual replay establishes the difference between the two specified models. It cannot recover a historical producer's intent.

The 96-digit decimal point diagnostic agrees on all 60 decisions. Interval comparisons verify all 300 recorded ceilings, comprising four terms and their total for each head. The sufficient test using those totals certifies 21 heads. The other 17 correct outputs need a stronger test than those particular totals. The 22 failed heads include 13 without offsets. All 56 legacy classifications match the preserved CSV rows and Astra's stored per-condition receiver results. Declines have no delivered vector to judge. Each control and repeated condition is part of a finite census. Neither sample supports a production error-rate estimate.

## Direct proof, independent of the archived denominator test

The recipe regenerates exact integer scores and values in units of 1/64, plus the prescribed quantized alternatives. Hash checks bind each trial to its arrays in the original compact JSON order and to the exact 256-byte return. The input scores are already post-dot-product. The reference sees all ten tokens.

Let `x = gap / 64` for a nonnegative logit gap of at most 1024 integer units. Evaluate the positive series for exp(x) through degree 144 in integers. At degree j, the common denominator is `j! 64^j` and the numerator updates as `P ← 64 j P + gap^j`. The tail starting with term 145 has a ratio at most `x/146 < 1` from there onward. Thus

    partial ≤ exp(x) ≤ partial + term_145 / (1 - x/146).

Invert the positive endpoints and round outward onto the grid `1/S`, with `S = 2^224`. Each unnormalized weight is positive. Form an independent interval for the weighted numerator and total mass, using signed coefficient endpoints. Divide each numerator interval by the positive mass interval, rounding outward on the same grid. This encloses the normalized exact-real vector y. Dependence between coordinates can increase width and cannot exclude the true vector. All finite returned binary32 coordinates h fit the grid exactly.

A completed square reduces the sign test to one box norm calculation.

    99 (100 ||y - h||² - ||y||²) = ||99 y - 100 h||² - 100 ||h||².

The minimum squared coordinate is zero on a sign-straddling interval, otherwise the smaller squared endpoint. The maximum is the larger squared endpoint. Sum those bounds. Divide the pair of signed integers in `normalized_margin` by `99 S²` to obtain bounds on the original normalized test. Upper endpoint ≤ 0 accepts, lower endpoint > 0 rejects, and a straddling interval holds. The exact-zero reference therefore requires exact zero output. There is no tolerance fudge.

For the archived budget, build normalized boxes for the full reference, active reference, score-perturbed active mean, value-perturbed active mean and exact final bytes, in that order. The adjacent Euclidean distances correspond to omission, score, eta and rho. Identical intermediate inputs give exact zero. Rho covers the entire gap between the perturbed mathematical mean and delivered bytes, including any offset. Separately enclose the end-to-end distance. The five `component_upper_squared` values and `h_norm_squared` are in units of `1/S²`. Convert each nonnegative archived cap from units of 2⁻¹⁴⁹ exactly. Verify the inequalities and the sum, then test `121 E² ≤ ||h||²`. The archive-specific checker verifies these ceilings and direct classifications. It makes no claim to rederive every intermediate field or the conditional hidden-page gates.

## Separate evidence scopes

- **Exact real.** The sign proof above pertains to the finite score and value recipe and captured bytes.
- **Specified FP.** Construct nearest-even binary32 weights from the exponential interval endpoints. Require both endpoints to round identically. Use exact rationals rounded to nearest-even binary32 after each multiplication, each left-to-right addition, division and optional final +1/4. Compare the bytes of both candidates. This model supports zero and finite normal operations on this fixture. Agreement with the specified bits can coexist with exact-real failure.
- **High precision.** Use 96-digit decimal exponentials directly on the unshifted scores. These point evaluations are an empirical arithmetic check with a shared input recipe. The interval proof carries the guarantee.
- **Hidden completions.** The reference sees the two omitted values and their scores. A claim covering all possible unobserved completions remains HOLD absent a separately specified uncertainty set and a proof over it.
- **Custody.** Neither archive supplies independently attested run, build, attempt and measurement boundaries for a physical V72 experiment. Reconstructing numerical truth on the supplied data cannot establish historical authenticity.

## Earlier uniform captures

`continuity/capsule` supplies four 278,784-byte buffers and 56 records. Each registered condition selects a scale, order, path and mode. Validate the unique condition roster and recipe-derived input digest before reading that buffer. K and Q must be zero. Decode all 544 × 64 binary32 values into integer units of 2⁻¹⁴⁹, sum by coordinate, then divide exactly by 544. Compare the full 512-byte binary64 return, when present, using rational squared distances. Compare the resulting key, input and output digests, exact norms and decision with Astra's receiver results.

For the v1 summary cross-check the Carbon gram selectors 0 and 2 map to trailer sizes 0 and 174. The Cobalt dispatch flags 0 and 64 mean automatic and forced scalar. The CSVs preserve scalar values for these uniform vectors, with Cobalt values in shortest binary64 decimal form. The full vectors come from the capsule. Matching the summaries checks consistency across records without claiming an independent physical capture.

## Reproduction

Call `archived.evaluate(astra_dir, v1_dir)` with two `pathlib.Path` roots of the verified archives. The return object holds per-condition rows, aggregate counts and explicit comparisons. Its top-level `pass` reports reproduction of the expected outcomes, including the known failures. The separate `archived.tests()` returns 16 expected-versus-actual controls covering both analytic bounds and malformed evidence. No randomness, accelerators, network, package installation or system changes are involved.
