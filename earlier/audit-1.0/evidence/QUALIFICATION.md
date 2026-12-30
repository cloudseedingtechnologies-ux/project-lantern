# Qualification receipt

**Environment** — Solo Codex in Cloud, x86-64 Linux, Debian 13, CPU only. No node-b measurements. Retained original inputs and replay results separately. Rehearsal logs are scratch-path-normalized records of working copies before documentation and snapshot additions. Their inventory counts describe those copies only. Verify the final package with its own SHA256SUMS.

| Check | Result |
|---|---|
| Drive downloads, 8 local files, 4 ZIPs | All 72 payload digests plus four exact inventories matched. Two sidecars checked. |
| Frozen Track 3 | All 27 rows matched reported timing/throughput rounding and block counts. |
| C++ cancellation replay | 56/56 CSV rows reproduced, including 20 incorrect successes. No device timing. |
| Scalar grid and Carbon ledger | 8,624 binary rows, signed variants and rounded-centroid result reproduced. 23 rebuilt ledgers equal to saved JSON values. Comparison CSV byte-identical. |
| CPython 3.12.14 | [Full rehearsal](rehearsal-py312.log) with --arithmetic --ledger. g++ 14.2.0, NumPy 2.3.5, long double nmant=63. |
| CPython 3.13.5 | [Standard-library rehearsal](rehearsal-py313.log) with dashboard regeneration. |
| Dashboard | Headless Chromium with GPU disabled and offline HTML in memory. Validated widths 320, 375, 600, 970 and 1200 px and opened the 27-row disclosure. Direct file navigation was blocked by the Cloud browser, so the test used the HTML string. |
| Separate fixture checks | [Closed-form checks](../research/check_decisions.py) recompute synthetic QPS, latencies, drain, deadline and outcome tests without importing the auditor. |

## Synthetic evidence only

All 52 test folders have valid transport checksums. Five are positive or informational controls covering a full flat profile, resident and hybrid regimes and distinct FP and high-precision gates. The latter four are intentionally small. In the main control, six sessions each offer 1,000 queries per second for one second to each of three fictional arms, with seeds 200–205. The exact audit rule was chosen for this review. It is not an industry standard.

| Fictional arm | Latency | Drain | Correct QPS | Passing p99 targets |
|---|---:|---:|---:|---|
| Dense | 1.6 ms | 0.6 ms | 999.400 | 2, 5 ms |
| V71.1 | 0.8 ms | 0 | 1000.000 | 1, 2, 5 ms |
| V72 | 3.1 ms | 2.1 ms | 997.904 | 5 ms |

Each fictional arm records 18 fallback requests per run, 0.9 ms total fallback time, 8,192,000 storage bytes, 250 ms summed per-query busy unions and 150 ms of overlapping excess. Results are contrived to exercise thresholds. A separate ranker unit test compares three artificial grid points. No measured performance inference follows.

The [47 negative cases](../fixtures/test-report.json) include 40 structural rejections, six holds and one false acceptance. Held cases are insufficient samples, honest failures, inconclusive certification, failed certification, FP agreement contradicted by an exact reference, and growing backlog. Honest failures include one failure, one drop and one unfinished query, with three misses or noncompletions under 2 ms. All individual verdicts and failed inputs are preserved. A separate transport-corruption test mutates only a scratch export and returns rejection.

**Known false acceptance** — In colluding_observer, one output digest changes and the supposedly independent witness also changes. A newly trusted pair of pins is substituted. The proof flag and reference claims are left in place, and the submitted data pass. In observer_changed, the original observer hash remains independently pinned, so the change is rejected. This distinction matters. Insist on real observer custody and independent proof replay. No checksum verifies a scientific claim.

**Development corrections** — The initial hand-written checker treated decimal display strings as exact rationals before restoring the binary64 value. It now checks the represented value. The first fixture generator omitted cpu_budget_milli and a positive-control assertion exposed the configuration failure. The corrected generator adds explicit CPU and peak budget fields. Initial small-screen overflow was corrected. The versioned checkpoints preserve the milestones. No original file was edited.
