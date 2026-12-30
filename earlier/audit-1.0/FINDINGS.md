# Project Lantern • The 32K reversal

**Private independent review · Codex in Cloud · 27 December 2026 UTC**  
For Cloud Seeder, Astra, Cobalt / Neon, Carbon and node-b CLI. Campaign #426 stayed paused.

## Decision

**Keep the V71 batch result. Withhold the serving and exact-real claims.** At 32K the recorded Lantern batch took 2.047 ms longer than dense despite requesting 95.39% fewer V blocks. At 16K it took 1.417 ms less. That 3.464 ms swing is a contrast of separately rounded medians. No error bar or causal breakdown can be recovered. Neither authorized folder contained completed V71.1 or V72 performance evidence at inspection. There is no defensible capacity estimate for either candidate at any target, including 5 ms flat. Missing evidence is distinct from zero throughput.

## Chain of evidence

The owner-only [frozen folder]([private source]) supplied Cobalt's handoff, ZIP and sidecar. The owner-only [independent folder]([private source]) supplied Astra's replay, the scoring ZIP and sidecar, an older clamp package and Carbon's follow-up note. Eight files were retrieved through researcher and retained unchanged. Local lengths and hashes matched the Drive metadata captured in [source.json](originals/source.json). File-level retrieval times are UTC. The 84,168-byte frozen ZIP matches both its sidecar and Cloud Seeder's independent pin.

```
b39cd25df54d70cda138747613eca3f9f8c6d9aa2fd1204a28ef14dc4e460c1e
```

| Original archive | Members | Exact inventory excluding its manifest | Scope |
|---|---:|---:|---|
| Frozen V71 | 11 | 10 | Source and node-b receipts |
| Independent replay | 49 | 48 | Synthetic drivers, Carbon ledger and Cobalt sources |
| Lantern Eight Stars scoring | 9 | 8 | Exact scalar checks, ledger inputs and plan |
| W141 Clamp Check | 7 | 6 | Historical V68 context, inventory only |

All four passed CRC, unique safe regular-file names and full SHA-256 coverage. The scoring payload matched its handoff inventory. Three Cobalt C++ files in the replay match V71 byte for byte. Only V71 has a user-supplied hash here. Calculated hashes and same-source sidecars establish consistency, not authorship. See [per-file inventory](evidence/sources-verified.json). Reviewed source first. Executed the CPU arithmetic fixtures and independent scorers in new directories. Did not run the frozen device benchmark.

## What the receipts say

The frozen host is reported as node-b, i9-14900K and Samsung 9100 PRO 4 TB. This review recomputed ratios and scrutinized code in Cloud. No workstation timing was repeated here. [All 27 cells](evidence/aggregate/track3.csv) reconcile batch times against rounded QPS, block reductions against counts, and dense read sizes against padded layout. The realistic hot-K, cold-V comparison below fixes B=64, eight threads, W=8 slots per worker, H=3 and τ=0.10.

| Context (tokens) | Dense → Lantern QPS | Δ QPS | Batch ms, D → L | V blocks, D → L | L ordinary / fixed | L enters |
|---|---:|---:|---:|---:|---:|---:|
| 8K (8,228) | 11,555.9 → 5,390.7 | −53.35% | 5.538 → 11.872 | 16,512 → 3,075 | 1,252 / 0 | 91 |
| 16K (16,420) | 5,936.4 → 6,835.0 | +15.14% | 10.781 → 9.364 | 32,896 → 412 | 202 / 0 | 45 |
| 32K (32,804) | 2,706.2 → 2,490.5 | −7.97% | 23.650 → 25.697 | 65,664 → 3,028 | 1,404 / 0 | 118 |

Four of 27 cells favor Lantern and all four use P=128. These are heterogeneous, dependent conditions, so the count is descriptive. Even 8K uses nearly the 32K Lantern block count. A single threshold in sequence length would poorly explain this shape. At 32K realistic hot, the 1- and 4-thread ratios are 0.826× and 0.849×. Realistic cold at 1 and 4 threads gives 0.718× and 0.826×. Flat at four threads falls from 1,523.9 to 588.3 QPS. The script omits eight-thread flat, adversarial and cold cells. Separate intended-pinned single-query 32K medians favor Lantern at 1,520.29 → 1,305.68 µs hot and 2,678.14 → 1,915.25 µs cold. They use a different path and load regime.

## What most plausibly changed

Source locations refer to the frozen ZIP's `v71_suite/`. The first two mechanisms give the most informative next experiment. They can coexist.

1. **More small requests and more CPU work on a different fixture.** Ordinary Lantern operations rose 6.95× and requested V blocks rose 7.35× from 16K to 32K. The batch averages went from 3.16 to 21.94 ordinary operations per query, with about 2.04 and 2.16 V blocks per ordinary operation. These are ratios of batch counters, not request traces. A cold-resident mix or synchronous fallback would further limit interpretation. The one-query lazy path separately moves from 3 to 21 completed sorts and 7 to 47 V blocks. Both report one extra pass. Flat 32K has 217 sorts and 568 V blocks at Q=1 despite zero extra passes. This makes selectivity, planning and decode work credible contributors. It does not isolate one cost. In `verify_v71.py:157–229` the long fixture repeats pages, shifts values and changes the needle count with max(4, P//10), from 12 to 25. Fixture and query seeds vary with P. The query seed also varies with B and thread count. Size, content, perturbation and dispatch change together.
2. **Dense starts I/O earlier.** In `lantern_v71_io.hpp:1247–1404,1544–1570`, dense enqueues one contiguous V region, flushes immediately and computes scores while it is in flight when the ring is ready. Hot Lantern scores, plans and collects reads for each slot before the normal first flush after window fill. A full submission queue can force earlier flushing. Each slot waits for all its runs and the ready list is consumed from the back. Additional work may trigger another round. At 64/8=8 jobs per worker, W=8 fills once with no steady refill. Startup, the last slow slot, and partition imbalance can dominate a finite batch. The cold path first needs Stage 0. No timestamps quantify useful overlap or demonstrate starvation.
3. **Buffer capacity is a demonstrated limitation at both sizes.** `lantern_v71.cpp:165–246,249–309` prewarms heap pools and requests 512-entry rings with a 6 MiB total slab split across workers. At W=8, the best case is 768/192/96 KiB per slot at 1/4/8 threads. `lantern_v71_io.hpp:609–629,1204–1239,1293–95` sizes Lantern for the larger of aligned Stage 0 and the entire value region even with hot K. Stage 0 alone needs 1,664/3,316 KiB at 16K/32K. Dense hot V needs 2,056/4,104 KiB. Pointers outside the slab take the ordinary path. Zero Lantern fixed operations in all 27 rows agrees. Dense fixed counters were not archived. This common limitation cannot on its own identify the reversal. More calls may magnify its cost.
4. **Registration and queues remain uncertain.** The reported registered 6,144 KiB ring is the single-query ring, still live through Track 3 (`benchmark_v71.py:30–54,335`). Another 6 MiB requested across workers could conflict with the handoff's 8 MiB locked limit. Per-worker registration success, errno and actual locked memory are missing. Worker initialization results are unchecked. The reader can use ordinary reads or synchronous pread. Inspect `lantern_v71_io.hpp:79–210` for optional registration, pointer checks, flushing and waits. The 45 → 118 enter count includes waits. Neither ring size nor enter count measures achieved depth, device requests or elapsed submission cost. Log short positive submit returns and reconcile them with pending and completed work before attributing stalls. None are established by these receipts.
5. **Decode and rescues have real work but unknown shares.** In `lantern_v71_io.hpp:672–721,787–830,953–1166,1316–1332`, the reader selects and merges block ranges, checks CRCs, unpacks and accumulates, evaluates a bound and may fetch uncached deltas. Policy 0 selects a one-pass plan, which still permits rescue. The seven counters include sorts but the Python receipt drops them. Concurrent rescue and pass counts, fallback cost and unpack CPU time are absent. A Track 2 count cannot fill a Track 3 gap.
6. **Reused files and timing boundaries favor no simple causal claim.** `benchmark_v71.py:63–81,157–164,245–330` uses separate direct-I/O files but shares one store across all perturbed queries in a batch and rereads it across trials. O_DIRECT does not demonstrate a cold controller, isolated LBAs, physical media traffic or a cold CPU cache. Apparent GB/s divides requested bytes by batch median time. Affinity changes are best effort. CPU migrations, frequency, hybrid cores and background load are unrecorded. C++ starts timing after pool and ring setup, includes thread launch and join, and copies Lantern outputs to the external array after the timer. Dense writes to that array during the timed call. Record both lifecycle cost and equal output-ready boundaries.

## Why a serving claim must wait

The script performs a dense-first warmup then five trials with first arm L,D,L,D,L. It checks the numerical tolerance only for rep 0. The 16K/32K maxima of 0.014591 and 0.011782 compare warmup outputs to dense. Each reported time is a separate arm median. Traffic comes from the last repetition's arrays. Their correspondence to either median is unknown. Five raw pairs, let alone independent run clusters, are unavailable. The deterministic receipt reports 108 evaluations with zero tolerance failures on its own tests. There are no arrival records, complete scored outputs, per-request completion distributions, load sweep, backlogs or drain logs. Batch time/B is amortized cost. It cannot recover p99, stable throughput, certified throughput, significance or a speedup projection.

## The numerical stop condition

For Q=K=0 all 544 weights equal 1/544. Use four sinks, four 128-token pages, 28 tail tokens and width 64. In each coordinate take the first three V entries as s times (2⁶⁵, 544, −2⁶⁵), the rest zero. Inputs are BF16 representable at s=1 and s=2⁻⁶⁵. The exact result is s. At unit scale adjacent binary64 numbers near 2⁶⁵/544 are 8 apart. The middle contribution of one disappears before cancellation. Adjacent opposite terms restore the exact answer. At the smaller scale the largest input is one. This is a deterministic counterexample, with no estimate of its prevalence.

| Replayed driver | Successful but wrong | Exact reordered controls | Declines |
|---|---:|---:|---:|
| Carbon Wave 141, Gate V71 | 4 | 4 | 16 FP32/BF16 |
| Cobalt Wave 142, Lantern V71 | 8 | 8 | 0 |
| Cobalt dense control | 8 | 8 | 0 |

All 56 rows match Astra's recorded [Carbon](evidence/carbon.csv) and [Cobalt](evidence/cobalt.csv) CSVs. The Cloud run used buffered pread and generic CPU builds. Lantern returned zero cold residual on the failing case. See `lantern_v71_core.hpp:1768–1771` and the independent kit's notes on shared accumulation. The exact-real relative error is 100% against a 10% tolerance. This disproves a universal exact-real guarantee for this tested path. A contract relative to that specific floating-point dense calculation can still hold. The original real-workload failure rate remains unknown.

**Maintain three separate columns.** A specified implementation comparison needs the exact kernel, flags and order. An independent high-precision reference needs the input, output, norm, precision and reference uncertainty retained. Certification requires a checked bound on total error, including score, normalization, reduction, accumulation, approximation and output rounding, handling zero or tiny targets. For any unproved case, refine, run a verified fallback inside the timing window or mark it inconclusive. Record failed bounds distinctly. Every measured output needs independently attributable evidence. The tool checks receipt consistency and cannot prove an arbitrary external theorem or recompute an arbitrary oracle.

## Reused scoring evidence

Rebuilt all 23 Carbon ledger JSONs with the supplied inputs and evaluator. Every decoded object and the [comparison CSV](evidence/fresh.csv) matched. Across 18 hint cases the earlier scorer shows extra passes falling from 16 to 4 while wire bytes rise from 1,534,524 to 1,571,388 and paired V blocks from 118 to 127. That is a trade-off in a different branch. The [exact scoring supplement](evidence/score-check.json) reproduced 8,624 binary cases. In the two-page subset, 55 of 280 mass-heuristic acceptances were unsafe. Rounded centroids can shift a proxy error of 7/71 below 10% while true error 57/569 is above it. These constructed grids and logical ledgers establish neither a production failure probability nor a device speedup.

## What would change the decision

1. Freeze a realistic 32K open-loop trace for dense, V71.1 and V72 with matching output contract, memory including workspace, CPU allocation, slots, depth, placement and nested contexts. Repeat at 16K controlling content, active-page count and perturbations. Balance method order by session. Include flat stress separately. Report hot K, fully resident and independently evidenced cold regimes separately.
2. Start with equal ordinary buffers. Compare early flush against window fill on identical plans. Then compare coalescing at fixed selected pages and registered streaming chunks under the same memory ceiling. Log worker registration, SQE lengths, actual depth, submit return codes, waits, CQEs, CPU spans, per-page stages, retries, fallback bytes and final output. Distinguish ring failures from slab misses. Reuse persistent pools in both arms and price setup separately. Include a matched resident replay to bound planning and decoding cost. Avoid adding overlapping spans.
3. Rotate distinct prewritten contexts, randomize balanced LBA assignments, record cache preparation and test sensitivity to reuse. Hold clocks and affinity policies equal and record effective conditions. Direct I/O alone is insufficient evidence of cold media. Never change reservations to force a comparison.
4. Precommit all rates and repeats, include an overloaded point where safe, and retain every outcome. See [the gate](auditor/SCHEMA.md) for sample, drain and backlog rules. Confirm selected rates in independent longer runs. Compare paired differences only where both arms qualify under the same SLA. Require a positive lower confidence bound and confirmatory replication for a superiority claim. A passing grid maximum is a supported observed point conditional on evidence quality, never an extrapolated ceiling.
5. Independently rerun the counterexample and permuted/scaled variants on the candidate builds, audit arbitrary production outputs and proof receipts, and retain oracle disagreements. A faster numerically weaker result cannot supersede the stronger contract.
