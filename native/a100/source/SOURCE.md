# Mission 5 provenance and timing review

**Keep Split-K. Prioritize repeated page selection and full-batch verification.** The timings support a resident attention microbenchmark. The recorded accuracy observations concern 840 individual heads from single-sequence prechecks. This review executed no notebooks, native builds or GPU workloads. Real V72 stays HOLD, 407 quarantined and #426 paused.

## What actually ran

Line references below use **C** for the swarm archive's `gpu_v72_11/lantern_v72_11_d128_gpu.cu` and **N** for the sync addendum's `colab_mission5/make_colab_v72_11_mission5_notebook.py`. They identify the **input** code before notebook edits.

- The regenerated original notebook matches the supplied pin `f23c6dd02f941adba39e3d5b5339d8c81963668d4fb9858b0dee6f521a0c95bf`. All seven cell sources match the later saved notebook after stripping outer whitespace. Only cell 2 differs from the older swarm template. Outputs and notebook metadata belong to the saved version.
- N 215–230 and 1398–1408 report the CUDA **input** hash `18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9`. N 314–352 and 403–724 change the Split-K tile mapping, the G1 case 10 policy, and the reduction kernel launch bounds during recompilation. Attribute the 25 zero-spill kernel listings to the resulting variant. The reduction bounds moved from (128, 4) via (128, 2) to (128). Using the reported edits, I predict 390,175 bytes and SHA-256 `0f5382a5dbcb9dabae392f73cf9bc2f340ac815d12880dff500de1071d96e42c` for the compiled source text. This reconstruction is conditional. Ask Cobalt to compare the original file if retained, and archive final CUDA, exact compiler flags, binary hash and a separate G1 policy digest next time.
- N 908–963 captures one scaled BF16 query per head for each chosen layer and length. The prompt already contains the entire question, then decodes the question's last token again. Confirm this repetition is intended. The attention-output cross-check targets layer 0. N 995–1014 and 1112–1116 retain capture descriptors and remove the large RKV files. Without the inputs, the archive cannot independently regenerate exact reference targets for all 840 rows.

## What the numbers can establish

| Observation | Scope |
|---|---|
| Matching B=1 and batched digests | C 6925–7069 copies and scores the **original single-sequence** results before batching. C 7077–7110 allocates separate copies of identical Q/K/V. C 7111–7141 compares dense outputs, on the first sequence only, then times five methods without copying the timed candidate outputs. N 1080–1110 compares **two prechecks**. Capture every lane's delivered words, route, mask and proof on a mixed batch, then match each to its own B=1 input. |
| Reported maximum errors | C 6448–6464 and 7022–7055 use FP64 dots, exponentials, normalizer and squared norms with compensated final column summation. The test uses the correct factor 100 with finite arithmetic. Exact-real accuracy and bound validity require additional evidence. No wrong native answer follows from this limitation. |
| Reported speed ratios | C 443–450 and 7124–7152 measure whole-batch CUDA events after three warmups in fixed order, excluding sealing, capture, allocation, transfers and host verification. N 1083–1084 uses 10 samples at 128K and 15 elsewhere. The p50 is the upper middle and p99 the maximum here. Stage medians come from five different samples. N 1166–1209 aggregates layer medians. Measure randomized paired trials, full pipeline costs and per-sequence cache reuse separately. |
| Matched dense comparator | C 2276–2365 shares BF16 K/V across seven queries with FP32 arithmetic and fast exponentials. Dense GQA is the closer *layout* comparator. The kernel does not supply Lantern's proof. Neither dense comparator represents an entire inference stack. |
| L14 sealing above 1,500× | N 1059–1064 and C 6552–6618 compare one CPU seal of 82,495.1 ms with a GPU median of 54.0529 ms or 111.029 ms including host-to-device transfer. M4/M5 GPU fingerprints agree on this capture. M5 compares 4,092 matching centroids numerically, but **24,105 of 16,760,832 packed K8 words differ between GPU and CPU**. Fingerprints do not establish equality of all captures or delivered vectors. |

## Two more decision points

**Split G1 policy from numerical feasibility.** C 6728–6792, 6818–6859 and N 672–684 count refusals as passes. For four controls the harness requires refusal. Case 6 is nonfinite. Cases 3, 13 and 19 have finite solutions. The saved G1 digest covers status, tier and active count. Establishing which word or route case 10 produced requires per-case evidence. Each example below satisfies \(100\|y-z\|^2\le\|y\|^2\) exactly with remaining coordinates zero. These are constructed witnesses, not observed deliveries.

| G1 | True nontrivial coordinate | BF16 example | Relative error |
|---|---:|---:|---:|
| 3 | 0 | 0 | Exact zero |
| 10 | 2⁻⁵⁴/260 | 63 × 2⁻⁶⁸ | 1/4,096 |
| 13 | 256/33 | 31/4 | 1/1,024 |
| 19 | 64/641 | 51/512 | 77/32,768 |

**Charge repeated work.** C 6869–6883 and 6972–6984 form a preliminary union of masks. The rescue-aware untouched count removes entire KV groups affected by Tier 1.5, Tier 2 or refusal. Even that count excludes shadow and metadata traffic. C 4441–4489 handles at most four active queries per Stage 1 tranche. From the saved masks at 128K, before rescue, assuming healthy pages and heads, the following counts apply per sequence.

| Layer | Active KV pages | Four-head tranches | Untouched after rescue | Most picks in one head |
|---|---:|---:|---:|---:|
| 00 | 2,343 | 2,768 | 0 | 657 |
| 07 | 769 | 769 | 3,323 | 438 |
| 14 | 3,243 | 3,868 | 187 | 771 |
| 21 | 2,331 | 2,592 | 1,761 | 536 |
| 27 | 2,146 | 3,597 | 566 | 635 |

For L07 at B=8, one dense BF16 KV pass is 2,147,549,184 bytes. Lantern's K8 and selected cold KV payloads alone are 536,346,624 and 403,177,472 bytes. These logical sizes omit metadata, hot tokens, caches, intermediate buffers and transaction effects. Physical HBM bytes and a claimed threefold reduction need hardware counters.

## Proposed V72.12 experiment

1. **Measure three selector subphases.** C 4214–4259 and 4375–4394 contain serial page sums. C 4343–4365 already uses parallel argmax but rescans all pages per pick, with two block barriers per successful pick. The 438-pick L07 head implies 876 barriers inside that loop alone. First A/B a single cost ordering followed by the original FP32 subtraction order. For equal positive finite costs, use ascending (warp, reversed five lane bits, page index divided by 128 rounded down). In the current shuffle, page 16 beats page 1. Preserve the budget boundary and recheck every mask. Cap or resize the 1,040-page arrays at C 4048 before extending context.
2. **Then isolate Stage 0.** C 5382–5652 contains 4 + 7 × (4 + 5) = 67 dynamic block barriers on the normal seven-query path. This is a source count. Obtain stall counters before attributing time. Test a lower-barrier schedule with the current K8 first, then change compression separately.
3. **Keep the exact 1/10 gate.** Use mixed, permuted batches with heterogeneous rescue routes. Verify the timed batch outputs against independently bound inputs outside the timing window. Charge fallback, transfers, sealing and readback independently. Publish full trial records. Distinguish the best single layer from the full five-layer result.

Reproduce the exact G1 arithmetic, shuffle order, mask table and logical payloads with `python3 -IBS sourcecheck.py /path/to/M5.zip` from this folder. The script checks the original ZIP digest and reads it as data only. To predict the three modified source hashes, run `python3 -IBS transforms.py /path/to/lantern_v72_11_d128_gpu.cu /path/to/pinned.ipynb`. It processes text only, using the original notebook digest above.
