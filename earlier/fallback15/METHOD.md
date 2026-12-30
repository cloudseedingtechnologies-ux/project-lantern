# Evidence and method

## Original observation limits

The original V72.3 ZIP has SHA-256 `66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90`. The later V72.4.1 ZIP has SHA-256 `34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c`. The four source ZIPs check against Drive metadata, sidecars, member CRCs and all 414 top-level manifest entries combined. We also verified the 11 and 13 nested checkpoint lists in the original and audit ZIPs. All 68 common checkpoint members match. The original 000011 checkpoint remains intact.

The four versions contained no member named as an RKV capture, starting with the RKV1 magic, or matching any of the 44 exact capture SHA-256 values. The indexed Drive query missed a known ZIP while returning its checksum. We therefore relied on direct, paginated folder listings for the private handoff tree and relevant source directories. The search covered 53 folder listings and 812 child entries, including adjacent historical directories. Only the four relevant releases were inspected as archive content in the new Drive search. The local historical fixture bank was checked separately. The search establishes a scoped absence. Files outside those listings, unindexed archives, or workstation-only logs could still exist.

The old `results/{jag,cth}_real_llm_eval.{json,log}` tables describe 626 calls per device. The secondary 32K energy tables repeat one Qwen T2 count without recording its return. Offload timings provide no final fallback status. In `gpu_v72_3/lantern_v72_3_gpu.cu`, lines 2237–2261, the final accounting for a GPU decline is

| Fast CPU accepted | Refinement accepted | Count | Summary token | Output error included |
|---|---|---|---|---|
| Yes | Skipped | T2 | 0xFF02 | Yes |
| No | Yes | T3 | 0xFF03 | Yes |
| No | No | T2 | 0xFF02 | No |

The report shows T3=0. Under this code, accepted refinements are ruled out. Failed attempts remain unknown. The T2 total alone permits 0 to 15 fast returns. At lines 2226 and 2261 the real-mode summary mixes a GPU tier/page count or a CPU class token. It includes **zero output words**, despite the later report's reference to some output words. The G1 path uses different accounting. A forward evaluation over the ordered replay records reproduces `70d176984e8be4be` for both devices.

To challenge the apparent match, `scripts/results.py` holds the 15 replay identities fixed and enumerates all 32,768 success/refusal assignments per device. Every affected file had at least one GPU acceptance. A synthetic accepted GPU error equal to that file's displayed maximum, plus errors of 0.001 on fast returns and no error samples on refusals, leaves the same maximum and violation count. Each choice yields the same T2 category, per-file counts and summary tokens. All other fields can be held fixed at the accounting layer. This test proves an ambiguity in the recorded fields. It offers no probability estimate or demonstration that the same fixed executable could realize every pattern.

## Matching later records

The audit source `audit_src/v72_3_perhead_auditor.cu` explicitly adds `--dump-perhead`. Lines 2284–2329 retain the fast return, refinement attempts, final status and vectors. The old benchmark batch sizes of 16 and 8 become zero. The 44 non-benchmark file rows match after excluding the batch, seal time and three HBM fields. The complete printed summaries agree. Three CPU call argument lists match between the original and audit sources. V72.2, V72.4 and V72.4.1 contain a byte-identical Build 5 header, SHA-256 `4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997`. The original driver references the V72.2 header externally. Original executable equivalence has not been established.

The two JSONL streams in `audit_results/` cover every expected file, layer and query exactly once. Their only differing field is the device string. They agree on all 40,064 delivered words including the 960 fallback coordinates. The 15-row complete extract is a filtered copy of the enriched Jag table. The 626 Jag referee records add input hashes, output hashes and verdicts. The two raw logs carry no direct input hash, executable hash or original run ID. Cth's linkage to the capture hashes is indirect through its paired Jag records. Neither an exact hash of an interval nor a stored PASS label supplies its numeric endpoints. On GPU returns the auditor copies the delivered vector to the nominal field. Only CPU fallbacks support the nominal conversion test here.

## Numerical checks and limits

Every recorded V72.3 GPU threshold was recomputed. The right side is already binary32. Comparing the exact product `11 E` to that endpoint is equivalent to rounding the product up to binary32 and comparing. All 611 accepts and 15 declines agree on both devices. The GPU norm field belongs to its own candidate. It never bounds the replacement CPU output.

For each sampled CPU nominal vector `h` and its BF16 return `z`, the checker verifies representability, sign, both exact adjacent-cell midpoints, and ties-to-even. Direct dyadic checks give `||h-z||² ≤ b_output²` and `121(b_weight + b_arith + b_output)² ≤ ||z||²`. The two omitted terms are zero at the call site. The [second method](checks/second/README.md) reconstructs directed operations and output charges. The largest observed conversion movement is 0.223853671% of the returned norm, at SmolLM2 T8196 L00 head 3.

The independent checks confirm conversions and arithmetic conditional on the recorded charges. If those charges truly bound attention error, the exact inequality `(4009 E)² < 81 ||z||²` implies `E/(||z||−E) < 9/4000` for all 15. This conditional bound of 0.225% is separate from observed conversion movement. Neither establishes true attention error without the missing reference data.

## Numerical check for the capture holder

`verify_five.py` accepts only the five manifest-pinned RKV1 inputs, a total of 118,844 query-token pairs for these 15 heads. The query is pre-scaled. The 32-byte little-endian header gives the token count, query and KV head counts, dimension 64, layer, sink count 4 and cold page count. The remaining contiguous BF16 arrays are Q, K and V in head-major order. The exact query-to-KV mapping follows original lines 2182 and 2201.

`scripts/five.py` decodes each BF16 scalar as an integer in units of 2⁻¹³³. Subtracting the largest dot product leaves nonpositive scores in units of 2⁻²⁶⁶. For a nonnegative gap `x`, enclose `exp(−x)` at p = 96, 192 or 384 bits. The maximum-score term weighs one. For `x ≥ p` use `[0, 2⁻ᵖ]` since e exceeds two. Otherwise divide the gap by a power of two to below 1/16, use the alternating Taylor odd lower sum and preceding even upper sum with 32 guard bits, then square outward. All decision operations use integers and exact fractions.

Signed weighted sums and a positive normalizer give rational intervals for each target coordinate. Intersect with each value column's minimum and maximum. A one-sided, nonzero column certifies a strictly nonzero target coordinate since every true weight is positive. Constant columns are exact. Compare `100 ||z-y||² ≤ ||y||²` by lower and upper bounds. Only an exact zero delivery is valid for an exact zero target. Also compare the nominal error to the sum of the reported weight and arithmetic charges, and the final error to all three charges combined. Each is a separate claim. The method does not establish individual internal bounds or historical execution.

## Controls and provenance

- `independent/verify.py` rejects seven altered joins or outputs. `checks/second/test_budget.py` includes ten independent budget and rounding tests.
- `scripts/trial.py` creates five separate synthetic captures with exactly the target geometries. All 960 target coordinates enclose independently computed analytic answers. A positive-term exponential series with a geometric remainder checks 42 exponential intervals. Deliberate changes cover the last coordinate, false claims, missing or altered files and invalid input pairing.
- `checks/fixture_bank/` contains 21 prior synthetic controls from Desktop Exact Referee.1, ZIP SHA-256 `6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34`. The first method agreed on 19, holding a tiny positive tail and a constant-column exact boundary. See `development/` for the preserved initial method and output. Strict sign and coordinate hull checks resolve both. The final 11 passes and 10 expected failures all agree with the earlier classifications.
- V72.3 Reporting Fix.1, SHA-256 `c7027726dbd69f3bf19bb1d8a6bebfb79e01d045c81929f310c56d67bb8a69a1`, supplies the unchanged prior CSV. All additions here are separate. The 864-error reporting controls and the 15 historical outcomes remain distinct investigations.
