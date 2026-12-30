# Lantern V64 | Three blocks per page

Carbon handoff • CPU research replay • 26 December 2026

## Decision

Try the packed exact path first on cold storage, starting with long groups. Keep raw BF16 for short, hot three-query groups. Keep progressive reads as a separate option for tighter bandwidth. This prototype moves the decode directly inside the attention loop. The three-block layout gives up some compression compared with the V63 dictionary to avoid a full-page conversion pass. No GPU time, new model evaluation or hardware deployment is implied.

## What we can reproduce

The offline inputs are 18 archived group snapshots from Carbon 379 and 384 (source hashes in sources.txt), nine GPT-2 single-query and nine SmolLM2 three-query groups, 544 or 545 tokens, scaled FP32 queries, round-to-nearest-even BF16 K and V. Neighboring steps share pages. These are repeated measurements, not 144 independent prompts. No new training or calibration data were collected.

For each 128 by 64 K or V page, keep each BF16 low byte. Rank the high bytes by decreasing frequency with increasing byte as the tie break. A four-bit index selects one of 16 high bytes. Each rare value needs a three-byte row, lane and high-byte patch. The 64-byte directory holds the table, count, kind, 14 patches and CRC32C. Above 14 patches store the entire raw page. Reject nonfinite inputs. A deterministic lane permutation allows AVX2 byte shuffles and interleaving to generate FP32 operands immediately before the dot product or weighted sum.

**Why this is lossless.** A common high byte comes back through its inverse table entry. A rare high byte is restored at its unique permuted coordinate. Low bytes are untouched. Undoing the bijective lane permutation restores the word. The resulting FP32 operand is the BF16 word shifted left 16 bits. There is no extra rounding of values. A raw escape costs 16,448 B including the directory, so compression is distribution dependent.

- All 144 archived page instances fit with at most ten patches. 12,288 payload + 64 directory = 12,352 B, saving 24.609375% against 16,384 B bare raw. Keep the directory separate or batch records. Rounding each 12,352 B page to a separate 4 KiB extent loses the entire block advantage.
- The native fused output matched the matched-order native raw FP32 baseline bitwise. Largest absolute difference against the original-order FP64 check was 5.424e-6. This is a codec and implementation result. Softmax uses ordinary floating point and expf. It gives no general real-arithmetic error certificate or next-token guarantee.
- Tests cover finite word patterns, escape thresholds, nonfinite rejection, corruption checks and 128 mixed-format ASan/UBSan stress cases. Leak detection was disabled in this environment. The internal C ABI assumes trusted, correctly sized and aligned buffers with pinned lifetime. Use a validating boundary before any untrusted file enters the engine. CRC detects accidental damage, and cannot establish freshness. Retain V62 generation and rollback checks in integration.

## Timing evidence

G is the number of queries sharing a KV head. The first table shows medians in microseconds per group from cpu.csv and a fresh replay. The ratios are medians of within-pair raw time divided by fused time. Above one favors packing. Each group size has 144 paired blocks with repeated inner calls. The fused hot path assumes validated immutable pages. The checked column pays a new page checksum scan. Staged materializes decoded data.

| G | Raw | Fused | Staged | Checked | Paired ratio | Replay ratio |
|---|---:|---:|---:|---:|---:|---:|
|1|6.706|6.182|11.041|18.321|1.061|1.078|
|3|15.150|15.571|19.289|28.024|0.954|0.955|

The biggest hot-path win came from avoiding staging. For G=3 even the fused implementation lost to raw in both runs. Do not pay a per-query integrity scan when safe lease reuse is available. Invalidate on every mutation and validate new content before publishing it.

### File-backed experiments

filebench.py uses the 544/545 snapshots and charges a whole-record checksum and framing. Initial paired direct ratios were 1.107 and 1.094 for G=1 and G=3. Replay gave 1.060 and 1.075. G=1 direct p95 worsened in both runs. These times include Python wrapper work.

transport.py isolates the cold portion and permutes archived pages, repeating to reach 4,096 tokens. These are synthetic length tests. Both layouts get a directory and aligned framing. With 512 tokens the entire K+V record shrinks from 33 to 25 blocks, with 4,096 from 258 to 194. Each serial paired trial reads one contiguous record via preadv, validates structure, optionally runs zlib CRC32, then runs native attention. Each row has 144 pairs per run. Files were written and synced outside timing. O_DIRECT on a VM filesystem does not identify the backing device or rule out lower-level caching. No paced delay was inserted.

| Tokens | G | Direct, CRC off | Replay | Direct, CRC on | Replay |
|---:|---:|---:|---:|---:|---:|
|512|1|1.059|1.061|1.102|1.086|
|512|3|1.007|0.976|1.009|1.048|
|4096|1|1.074|1.083|1.115|1.163|
|4096|3|1.060|1.051|1.146|1.157|

The checksum itself rewards smaller inputs. Report both columns. The initial 512 G=3 CRC-on p95 rose from 1,127 to 2,034 us, then improved on replay. The short G=3 no-CRC median changed sides. Use transport.csv, transport_summary.csv, second_transport.csv and replay_log.txt to inspect variability. Do not infer a device or latency guarantee. Sealing, writeback, user-visible decode, queue contention and continuous generation remain outside these read timings.

A retrospective routing experiment selected packed in 12/16 cells. On the three 384 examples per cell the first sum of case medians was 21,797 us raw, 19,240 routed and 19,198 always packed. Always packed also beat that router on replay. Keep it as a negative control.

## Progressive value planning, separate V63 wire format

Use exact BF16 keys and a shared value-plane choice per page. The native heuristic in plan.cpp minimizes byte cost under per-head error budgets by pricing the six page options, testing two weight directions with 12 bisection steps each and reclaiming slack. With fixed passes, work scales with pages times heads times six. A float proposal has no authority to accept a result. Keep the independent post-check, rescue and exact fallback. Do not add savings from this path to the exact codec.

- Native and Python plans matched on 240 synthetic three-head cases. Replay median planner-only times at 4, 32, 128 and 512 pages were 1.16, 6.45, 30.82 and 137.65 us. These omit construction of the cost table and attention.
- On 400 synthetic four-page cases against exhaustive 6^4 choice enumeration, 329 matched minimum cost. Mean excess was 0.73 aggregate bit levels and worst excess 12. All 90 larger feasibility tests passed.
- On 18 archived groups at relative tolerances 0.05, 0.10 and 0.15, native and Python produced identical decision CSVs. Across 108 head checks the independent Decimal(190) and rational reference met the relative target. The diagnostic comparing reported error radii uses an additional 1e-10 allowance, separate from the target test. This is sampled validation.
- 50/54 group byte counts matched the prior V63 bounded enumeration in old.csv. New total 4,900,352 vs 4,898,304 B, or 2,048 extra bytes (0.0418%). The old route is a comparison point with its own budget rules. No claim of global optimality.

## Replay

Extract in a new directory. Run `bash replay.sh` there. Requires x86-64 Linux with Haswell-compatible AVX2, FMA, SSE4.2, GCC with ASan and UBSan, Bash, coreutils, Python 3 with NumPy and a writable filesystem supporting O_DIRECT. The recorded VM used AMD EPYC 9V74 and GCC 14.2. The script creates a fresh replay subdirectory and intentionally refuses reuse. Run on an otherwise quiet host. The packaged replay_log.txt covers the pre-publication code and data manifest, before the report and additional evidence were included. Compare decisions and tests exactly. Expect timings to change.

## Paste to Carbon in Gemini

Wave 139 CPU only. Start with Lantern_V64.zip and Carbon 387–391. Replay untouched, then work in an additive tree. Return a failing witness before optimizing if any exact match breaks.

1. Integrate the 64 B directory into the V62 immutable tree. Pin directory and payload to one generation. Test stale directory with new payload, failed restore, page swap, snapshot reuse and late reader after eviction. Charge retained directories and fallback bytes. Verify once on ingress and each generation change. Keep a full-scan control.
2. Fight the G=3 regression. Compare query-major, page-major and register-blocked shared K/V reuse. Inspect spills. Include a raw baseline with the same loop improvements, staged decode, and fused decode. Keep reduction order fixed for parity. Record exceptions per page, sealed bytes, and time to build and retire each page.
3. Freeze choices before new inputs. Use fresh domains and independent prompt IDs, short and long lengths within each model's limits, and mixed raw escapes. Test contiguous and fragmented extents at queue depths one and eight on actual storage. Charge index misses, validation, fallback, sealing amortized over observed reads, and p50/p95/p99. Resample by prompt. Report bytes and wall time separately.
4. Proposed promotion gate per workload requires zero word/output mismatches, a prompt-cluster 95% lower bound above 1.03 for paired raw/fused speed ratio and p95 at most 1.05 times the tuned raw baseline. Keep raw on inconclusive cells. Measure always-packed before fitting any router.
5. Separately port progressive cost construction and outward post-check to native code. Keep the independent oracle. Target the worst 12-bit planner gap with a bounded two-page exchange only near budget boundaries. Publish every loss as well as wins. Do not spend Cobalt GPU time until CPU evidence warrants it.
