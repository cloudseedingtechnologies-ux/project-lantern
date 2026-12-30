# Cobalt’s V71.1 and V72 · what to test next

**Decision.** Keep V71.1_D as the hot-key candidate and V72 shadow keys as the cold-key candidate. Keep Dense as the flat-case control. The transcript identifies promising operating points. It does not by itself qualify sustained correct throughput or the compiled certificate.

## What changed about V71

I inspected the previously checked V71 archive and handoff from Lantern Audit v1.0.0. The frozen 32K, eight-thread realistic batch still shows 2,706.2 → 2,490.5 QPS. The older handoff explicitly calls /tmp ext4 (line 27). Cobalt now reports /tmp was tmpfs. The original code makes the newer explanation plausible but cannot establish the historical mount.

- benchmark_v71.py lines 60–79 put all three files under /tmp and test two status bits. Line 339 hardcodes the NVMe host label.
- lantern_v71.cpp lines 67–68 read back those two status bits. lantern_v71_io.hpp lines 303–324 write through an ordinary descriptor and probe an O_DIRECT read-only descriptor with a 4 KiB read. This is not a receipt for the backing device.
- Keep the old medium marked unresolved unless a contemporaneous mount record survives. For new runs, record each live file descriptor’s mount ID, filesystem type, device ID, path, direct-I/O status, aligned lengths, I/O counters and time window. Reconcile application bytes with separate block-device counters. Distinguish file length, requests and bytes reaching the device.

## Displayed rates and qualifications

The values below are calculations on the supplied text. The archive referenced by Cobalt is local to node-b. None of its 39 internal records, executable builds, traces or Lean claims are authenticated here.

| Context and deadline | Candidate / baseline QPS | Ratio | Interpretation |
| --- | ---: | ---: | --- |
| 16K cold, 5 ms | 4,190.6 / 1,113.3 | 3.764× | Shadow metadata resident |
| 16K cold, 5 ms | 2,408.8 / 1,113.3 | 2.164× | ColdAll |
| 32K cold, 10 ms | 1,745.3 / 541.0 | 3.226× | Shadow metadata resident |
| 32K cold, 10 ms | 907.7 / 541.0 | 1.678× | ColdAll |
| 16K hot, 2 ms | 4,838 / 2,015 | 2.401× | V71.1_D final summary |
| 16K hot, 2 ms | 4,553 / 1,480 | 3.076× | V71.1_D progress report |
| 32K hot, 5 ms | 2,511 / 1,208 | 2.079× | V71.1_D |
| 32K hot, 5 ms | 1,966 / 1,208 | 1.627× | V72 |

Reconcile the two 16K results by run ID and selection rule. The 3.08× claim agrees with the earlier pair only. The V72 figure of 1,480 KiB per context means 5,920 KiB of persistent shadows across four contexts. A zero entry for persistent exact K or V excludes transient pages, queues and process memory. Report both persistent and peak memory. Identify whether the 0% exact-K savings for flat attention refers to the benchmark oracle's specific bound or a stronger impossibility claim. Only the first is supported by the description.

### The 10 ms accounting question

The transcript announces 550, 900 and 1,750 QPS at 32K (line 149). **If** these exact loads produced the final numbers **and** these are complete, drain-inclusive rates under the old v1 definitions, the table requires reconciliation.

| Arm | Offered | Displayed | Fraction of offer | Under v1 accounting |
| --- | ---: | ---: | ---: | --- |
| Dense cold | 550 | 541.0 | 98.364% | Below the 99% cutoff |
| ColdAll | 900 | 907.7 | 100.856% | Above the offer |
| Shadow | 1,750 | 1,745.3 | 99.731% | Inside the range only |

For a fully correct v1 pass, n jobs in T scheduled seconds finish by time E with T ≤ E ≤ T/0.99. Hence n/E lies in [0.99 n/T, n/T]. A random arrival count, a different end time, changed selected load or an active-service denominator could break the mapping from the reported numbers. Retrieve the actual numerator, scheduled duration, end-of-drain time and per-run aggregation before interpreting the discrepancy. The computed ratios are candidate rates at a common deadline, not equal-load paired effects.

The v1 auditor defines 1 and 2 ms for realistic streams. Cobalt's 5 and 10 ms data require additional named endpoints. The 10 ms confirmation follows inspection of the 32K scout curve. Treat it as exploratory until separately confirmed. Stage 1b reports five runs, fewer than the six clusters required by v1. Stage 4c replication is unspecified. Do not infer independence from rotated files. If 10,000 arrivals are split evenly over five runs, each 2,000-query window at 4,553 QPS lasts only about 0.44 s, below the 1 s minimum. Also, precisely 10,000 jobs at any of 550, 900 or 1,750 QPS cannot satisfy v1's exact integer-nanosecond window equation. Whole-second windows with variable counts resolve the arithmetic without rounding planned arrivals. References in auditor/lantern.py include lines 98, 125, 274–299 and 313–341.

## Highest-value next checks

1. **Preserve the evidence before running another benchmark.** Obtain Lantern_V71_1_V72_Local_Handoff_2026-12-26.zip (reported 306,709 bytes, SHA-256 57e64c1d8b7c5f7d76ac6858afe6e69080246ead863495aa461ee593818fe816). Request the complete scheduling, timing, result and observer receipts separately if absent. At 10,000 trials, 64 raw binary64 elements per single-head output alone would occupy 5,120,000 uncompressed bytes. Verify build identity across the AVX2 edits and the stage4b field-mapping edit. Record which earlier runs need recomputation.
2. **Resolve the tight 32K deadline first.** At the reported 250 QPS, Dense clears 5 ms at 4.75 ms. Shadow misses at 5.54 ms. It needs at least 540 µs off that quantile. Even a uniform 593 µs improvement would leave only 53 µs margin at that load. Subtracting component quantiles is invalid. Compare iterative promotion with a batched first read and a bounded extra pass using the same shadow scores, deadlines, inputs, resource cap and final proof. Preserve each query’s promotion rounds, time waiting for dependent reads, extra pages and decision. Include the cost of every retry and fallback.
3. **Test the independent flat-path decision.** Cold flat issued 2,607 versus 2,051 blocks, a 556-block or 27.11% penalty. Compare the current detector with a detector before promotion, on flat and borderline nonflat inputs. Record false routing and verify the eventual fallback numerically. A scheduling heuristic may decide what to read. It cannot certify a return.
4. **Separate the serving studies.** Use contiguous versus balanced query assignment and fixed versus migratory worker placement as diagnostic contrasts. For a future authorized confirmation, choose common loads, predeclared 1/2/5/10 ms endpoints, identical rotated requests and cache policies, and at least six independent paired sessions, with longer follow-up at borderline loads. A first 20 s interval gives 11,000 / 18,000 / 35,000 arrivals at the example rates. Compare latency at shared loads, then report each method’s own highest confirmed passing rate across the same grid. Preserve overload cells. Distinguish measured terminal responses from simulated arithmetic, and vector error from retrieval.
5. **Defer nibble tuning.** At a 4.4% CPU share, even accelerating all unpacking by 870/645 gives about 1.0115× by a serial CPU model. The separate 8-bit path takes 1,414 versus 1,077 µs. No wall-time gain follows without an overlap measurement.

## Reproduce the reconciliation

Run from this directory. Both Python 3.12 and 3.13 produced the same JSON.

    python3 -IBS reconcile.py | cmp - display.json

To check the exact versions inspected, supply the pasted transcript and the extracted original Lantern Audit v1.0.0 directory. The script checks the four file digests and reads the frozen V71 source in memory without executing it.

    python3 -IBS reconcile.py "$TRANSCRIPT" "$AUDIT_ROOT" | cmp - display.json

The script records transcribed inputs explicitly. It performs arithmetic and source checks only. The V72 handoff and raw traces remain necessary for independent measurement verification.
