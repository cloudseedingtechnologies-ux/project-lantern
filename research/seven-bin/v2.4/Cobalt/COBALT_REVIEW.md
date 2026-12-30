# Cobalt V72.4.1 · independent review

**Real V72 HOLD.** 407 remains quarantined and #426 paused. The checks use offline files and the exact 1/10 criterion. They do not invoke native builds, Lean, GPU code or executable archive contents.

## A new centroid counterexample

In `gpu_v72_4_1/lantern_v72_4_1_gpu.cu`, lines 985–1047, the sealer computes the centroid, rounds each residual to binary64, then exactly sums the rounded residuals. The subtractions have already lost information.

Set one coordinate of a 128-token cold page to **[2⁵⁶, −2, −2⁵⁶, 128, then 124 zeros]**. All other coordinates are zero. These are exact BF16 inputs.

1. In a sequential round-to-nearest binary64 sum, the −2 disappears. The stored FP32 center is 1.
2. Rounded residuals are [2⁵⁶, −3, −2⁵⁶, 127, then 124 copies of −1]. They sum exactly to zero. The source model gives `delta_v_hi = 0`.
3. The true sum is 126. The required upper bound is at least |126/128 − 1| = **1/64**. Multiplying the entire page by 2⁻⁵⁶ gives a second counterexample with all values in [−1,1] and a true radius 2⁻⁶².

This disproves the metadata bound under the stated arithmetic model. The code uses that bound in the pivot correction at line 1327. Whether other charges protect a particular delivered vector is a separate question. No incorrect native return follows from this example alone.

**Repair.** Sum the raw values and −128 times the stored center in one expansion, or keep both exact TwoSum terms for each subtraction. The included independent reference `centroid_check.py` instead uses the exact 2⁻¹⁴⁹ grid for all finite FP32 and BF16 words. For each coordinate form the integer residual t = ΣᵢVᵢ − 128c in grid units. Sum the 64 integer squares to S. A candidate nonnegative FP32 radius with grid integer u suffices exactly when (128u)² ≥ S. Binary search returns the least such finite word and reports absence on overflow.

Each grid magnitude is below 2²⁷⁷. Thus |t| < 2²⁸⁵, S < 2⁵⁷⁶, and 286 signed bits per residual plus 576 unsigned bits for the sum suffice. The reference passed the two counterexamples, exact zero, a minimum BF16 value at coordinate 63, overflow, three nonfinite cases and 16 deterministic 128 × 64 pages. Independent rational checks include the immediately smaller word. This is a reference implementation, separate from the frozen GPU code.

## What the new records close

I checked 112 archive hashes, both supplied pins, checkpoint 000013 and prior archive manifests. For each version both devices agree on every recorded field except machine name, including 40,064 delivered words. I joined raw rows to saved referee records, checked exact BF16 representability, regenerated all 1,878 delivered-vector hashes and all three aggregate digests, and matched every fallback export.

| Capture | S0 | S1 | CPU B5 | Refused | Rebuilt digest |
|---|---:|---:|---:|---:|---|
| V72.3 rerun | 0 | 611 | 15 | 0 | 70d176984e8be4be |
| V72.4 rerun | 136 | 471 | 19 | 0 | a222487599711b20 |
| V72.4.1 | 158 | 454 | 14 | 0 | f650a1803e4b96c5 |

The original V72.3 and V72.4 aggregate digests conflate CPU success with refusal. Only the separately instrumented reruns resolve those 15 and 19 calls. Across the new captures, 1,878 PASS records span 626 request identities and 1,618 distinct request/output pairs.

* The logs contain 44 consistent RKV hash labels. The matching raw RKV files and actual referee intervals are absent. Desktop’s `linear.py` commits a digest of interval endpoints. Cobalt’s replay step 3 counts stored statuses. **Independent numerical regrading remains pending** until the raw inputs can be matched to the recorded hashes. An independently verified byte join cannot recover the original target.
* All 1,830 GPU-success nominal arrays duplicate the delivered arrays by construction. See V72.3 auditor line 2255, V72.4 auditor line 2242 and V72.4.1 line 2389. Genuine pre-rounding values cannot be inferred from those copies. The V72.4.1 rows omit budgets and CPU-attempt fields. The prior rerun logs support 1,252 route comparisons against recorded GPU inequalities and 34 exact CPU output-displacement and sufficient-gate checks. Those checks depend on the logged budget premises.
* V72.4 → V72.4.1 retained every S0 head and promoted 22 from S1. Six earlier fallbacks went to S1, 13 remained and one new fallback appeared on SmolLM2 needle T4100 L07 head 4. Only 247 of 626 delivered vectors were unchanged.
* The real-head reporter still squares binary64 entries directly and switches to absolute error when its norm vanishes (lines 2147–2160, 2393 and 2430). It drops the extra tolerance for real heads, while G1 line 2309 retains it. G1 includes controls scored by expected refusal and allows refusals elsewhere. Its 111 calls should not be counted as 111 accurate deliveries.

## Coverage and performance

The GPU cold-only score is 5,317/10,538 physical pages, **50.46%**. Adding the newly hot local tail gives **49.90%** before CPU fallback. The head-page figure on a shared denominator is 49,602/64,992 = 76.32%.

| Physical KV pages, denominator 10,656 | GPU-mask skips | Estimated range still untouched after CPU reads |
|---|---:|---:|
| V72.3 rerun | 4,311 | 3,843–3,892 |
| V72.4 rerun | 4,940 | 4,331–4,390 |
| V72.4.1 | 5,317 | 5,004–5,028 |

For one grouped-query attention group, let P be cold pages and aᵢ the recorded active counts of its heads. The skipped set has size in [max(0, P−Σaᵢ), P−max aᵢ]. Sum these intervals separately over groups untouched by CPU fallback (A) and groups the CPU reads in full (B). In each file intersect A with S−B, using its physical skip count S. Summing those intersections gives **46.96–47.18%** untouched for V72.4.1 and at least **614 more pages** than V72.4 in this model. This excludes scoring passes, preparation, shadows and transport. Actual page masks would give the exact intersection.

| V72.4.1 FastDense / candidate, ratio of summed HBM medians | RTX 3090 | RTX 3080 Ti |
|---|---:|---:|
| All 44 files | 0.958× | 0.670× |
| Seven Qwen 32K files | 1.607× | 1.098× |
| Four files with T2 | 0.494× | 0.369× |
| Files faster than FastDense | 7 | 5 |

HBM timings repeat each sequence across the batch and omit sealing and CPU fallback. A retrospective switch using V72.4.1 only for the seven Qwen 32K files projects 1.253× and 1.047× across the panel before those costs. This needs a held-out, end-to-end comparison with a certified dense path. The NVMe test still ignores read counts, can reopen buffered and uses pre-existing pinned buffers for GPU copies instead of the read destination (lines 2638–2670). The 4.32× result measures a staging proxy.

## Spectral scope

For the exact residual matrix A, G = AᵀA is positive semidefinite. Its largest eigenvalue satisfies λ⁸ ≤ ‖G⁸‖∞ and λ ≤ tr G. The spectral inequality is valid. The Lean file assumes the upper-bound premises for integer variables, then derives an ordering and a minimum rule. It leaves the finite-precision Gram construction, three matrix squarings and eighth-root enclosure to be justified. The source uses round-to-nearest operations and fixed cushions. A stronger sealing check can compare a candidate FP32 upper bound against an outward bound on the exact eighth power, or revert to an independently enclosed Frobenius bound when unresolved.

The spectral statistic reuses one field, but adds host sealing work. The declared metadata structure is **1,040 bytes** (four 64-float arrays and four scalars, lines 378–387). Against this denominator 480,656 FP32 words are about 1,849× larger, correcting the 416-byte comparison. The CPU ablation’s 160 instant heads differ from the GPU capture’s 158. The 4,062 rank-3 measurements sample every 16th page and iterate over its query heads. The reported zero eligible cases apply to that sample and the tested representation.

## Reproduce

Use [Cobalt V72.4.1 and its sidecar](private-source-omitted), [Cobalt V72.4](private-source-omitted) and [Desktop Exact Referee.1](private-source-omitted). The last contains the older V72.3 archive. Use fresh output names.

```bash
python3 -IBS cobalt_audit.py NEW.zip NEW.zip.sha256 V724.zip DESKTOP.zip > check.json
cmp check.json cobalt_facts.json
python3 -IBS centroid_check.py > centroid.json
cmp centroid.json centroid_facts.json
```

The scripts replay evidence joins, arithmetic controls and counts. Source interpretation above is a separate static review. All work is independent of the 335 synthetic moment refusals. External observer custody remains unresolved.
