# Independent review of Cobalt / Neon's V2.4 and V72.4.1 evidence

**Keep real V72 on HOLD.** I checked the archived records, derived sharper page bounds and tested two small preprocessing and read-planning improvements. These checks run offline in the Cloud workspace on one CPU thread. They use no compiled producer code, CUDA, new model inputs or external services. Candidate error verification elsewhere in this package is separate from this audit of the archived claims.

## Reproduce

From the replay package root with the pinned ZIPs under `drive/`, run the commands below. The comparison commands leave the receipts unchanged. The first two scripts verify every member against SHA256SUMS in the ZIPs they use. The last two use synthetic inputs only.

```bash
set -eo pipefail
python3 -IBS review/audit_claims.py drive | cmp - review/claims.json
python3 -IBS review/audit_pages.py drive | cmp - review/pages.json
python3 -IBS review/fill_plan.py | cmp - review/fill.json
python3 -IB review/test_pair_index.py | cmp - review/matching.json
```

The first three use the standard library. The matcher requires NumPy. All four deterministic receipts matched byte for byte with CPython 3.12.14 and 3.13.5 in this environment, with NumPy 2.3.5 and 2.2.4 respectively. The optional timing command is `python3 -IB review/test_pair_index.py --benchmark`. The historical `timing.json` includes every measured sample, environment versions and failed fast paths. Its numbers vary with load.

## What the published replacement files establish

`claims.json` joins all 1,728 V2.3 keys and hashes of the full 64-word BF16 vectors between `independent/verdicts.jsonl` and `results/adapt/adaptive.jsonl`. It reconciles all 385 deferrals in `Lantern_v2_3_TwoWay.csv` with exact decimal conversions. The ledger has 1,343 immediate acceptances, 335 later positives and 50 strict misses. The V2.4 experiment B records match all 50 miss identities, old intervals and old eight-word prefixes. Their new prefixes all differ and every **reported** upper endpoint is below 10%.

| Quantity | Computation from B records | Implication |
|---|---|---|
| 128 / 160 selected columns | 49 / 50 certified | Line 1674 records rung 160, also the actual selected count. The coarser cap summary first reaches 50 at 192. |
| Standard median count | (64 + 96) / 2 = 80 | The report's 96 is the upper median. |
| Standard median of upper endpoints | (2.19564091814% + 2.3296260471333%) / 2 = 2.26263348263665% | Its 2.3296% corresponds to the upper median. |
| Largest recorded interval | [4.8815035765992%, 4.8815035765993%] on line 1200 | Use ≤4.88151% when rounding outward. Literal ≤4.8815% is too small. |

Here and below, A, B and B2 refer to the V2.4 scripts in `v24_experiments/`. The report is `deliverables/01_LANTERN_V2_4_ORDER_INDEPENDENT_50MISS_AND_TRUE_E2E_REPORT.md`, especially lines 16–19, 44–79 and 115–137.

- **B** (`expB_50_misses_replacement.py`, lines 42–59, 68–125, 139–167) reads the known miss IDs, loads saved witnesses, computes dense truth for the old candidate, then tries the fit. The replacement formula itself uses compressed moments. Verification reads raw value rows. The result file keeps 8 of 64 words per vector. Its total adds 1,678 as a constant. This is a targeted repair study. A live policy should decide which rows to repair from the proof results alone.
- **B2** (`expB2_288_sensitivity_replacement.py`, lines 49–99 and 105–161) computes dense labels in the same process. If the replacement succeeds it saves the first accepted vector, then sometimes continues searching for an old-vector proof according to `old_acc`. That branch changes measured work. I found no evidence it changes the already saved successful choice. The JSON contains summaries only, with 198 / 268 / 288 by caps 0 / 64 / 128 in both orders. Preserve all candidate words, coefficients, proof margins, first accepted rung, last attempted rung and failed attempts before the dense join. Use identical stopping rules for every label.
- **A** (`expA_order_independent_pairing.py`, lines 145–179, 293–349, 362–390) compares first successful column counts, including equality of two missing counts. The full arm has 253 successes by 320, so 35 of the reported 288 matches are shared non-deliveries. It checks the original D64 bytes against a common table. It does not test equality of all pivot paths. Pairing alone restores shuffled aggregate coverage from 225 to 243 at cap 128, yet only 281 of 288 first results match. The dictionary-only arm gives 224 shuffled. The combined arm also canonicalizes row insertion. Report the aggregate recovery and interaction, and independently vary insertion order, dictionary and pairing in a follow-up.
- B2 lines 73–92 and 110 apply the orientation to the response unconditionally and to the design only on the paired path. Use a single transform for both, including identity on the ordinary path. The published paired streams exercise the paired path. A's signed control (lines 388 onward) tests a separate driver.
- A line 325 adds one `n` to key visits regardless of work. Separate seal reads, candidate construction, residual scans, proof retries and dense checking. `REPLAY_V24_AND_TRUE_E2E.sh` lines 14–46 and 60–90 assert values in saved summaries and verify the latest checkpoint. Rerunning it alone does not regenerate the experiments.

## A faster exact match on the paired integer fixtures

A lines 48–119 canonicalize by (V,a,b), sort all edges for each sign by squared distance and indices, and choose the lower of two greedy costs with ties favoring antipodal. `pair_index.py` implements a shortcut for even, bounded, unit-mass integer rows. It uses V at preprocessing time.

1. If squared antipodal distance is ≤1, all but at most one integer coordinate cancel exactly. One 32-coordinate half must cancel completely. Retrieve candidates by both complementary half keys, deduplicate and check the exact full distance. Limit examined candidates to 8n.
2. Sort these edges by (distance²,i,j) and replay the same greedy rule. If every vertex is matched, no later edge of cost ≥2 could change the result.
3. A similarity match can have at most ∑ floor(multiplicity(V)/2) zero-cost edges. All others cost at least one. Accept the antipodal shortcut only when its cost is at most n/2 minus this sum. Otherwise return no shortcut and use the full matcher or ordinary proof. This proves equivalence to the specified greedy rule when the shortcut succeeds. It makes no claim of optimal matching.

The independent all-edge references use integer NumPy and an optimized shared double Gram. At |entry| ≤16 and 64 coordinates, every dot product, sum of absolute products and resulting squared distance fits exactly in binary64. One 512-row case and 145 accepted small multisets also match an all-Python-integer reference. On all four published seeds 23301–23304, eight planned additional seeds 24501–24508 and a separate duplicate-key challenge, the shortcut examines 256 candidates versus 261,632 two-sign distances per stream. Four shuffles per input preserve the accepted matches. The exact split limits computed from integer eighth powers agree with A's published LD and LT for all four original seeds and signed control 23399. The signed control correctly declines the shortcut.

**Repeated keys require care.** Seed 24516 is the first collision in a further scan starting at 24509. Physical rows 228 and 235 use one key. A's histogram collapses to 511 entries while its design still has width 512 (lines 164–179, 220–225, 260–275). The resulting broadcast failed in an isolated NumPy control. V2.3 `contrast.py` line 34 guards this case. Here `try_pair` rejects duplicate keys and `map_histogram` explicitly maps each physical edge to histogram indices. Build covariance over physical rows, expand the **unweighted** residual and feature values to edge endpoints, and count each edge once. Apply histogram multiplicities only in unsplit expressions. Tests compare the mapped and expanded split energy with unequal residuals and shuffles. General non-unit masses need their own treatment.

An exploratory generator drew the sparse increment before the index. I corrected the draw order to match V2.2 `fixtures.py` lines 13–34 and repeated the checks and timings. Seed 24502 has 512 distinct keys. An initial trace control produced an incomplete match, so I used [-2,-2,1,1] to isolate the trace rejection. The signed case retains coverage of incomplete matching. `matching.json` records the correction and the separate 24516 trial.

| CPU pairing path | Range of per-seed medians over four published streams | Signed control median |
|---|---:|---:|
| Two integer Grams, all edges | 86.70–98.60 ms | 128.40 ms |
| One shared double Gram, all edges | 70.29–80.17 ms | 111.47 ms |
| Dense double Gram, radius ≤1 | 9.53–10.39 ms | 114.44 ms |
| Complementary half index | 8.09–8.76 ms | 115.79 ms |

These are independent reimplementations in one Cloud process, one warmup then seven timed trials per seed with rotating order. All include validation and canonicalization. Both short paths charge a shared-Gram fallback on the signed control. Timing excludes query execution, dictionary construction, device work and I/O. The tightest comparator is the dense radius shortcut. A full pairing speedup cannot be extrapolated to query latency.

## Sharper physical-page intervals

`pages.json` checks 44 layers, 626 heads and both recorded devices in each revision of the earlier V72.4.1 audit package. The six tables agree across devices on all counts used. Count once per device. There are 10,656 non-sink group-pages, of which 118 are resident trailing pages in V72.4 and V72.4.1. They count as touched. The file's physical union U follows uniquely from its rounded skip percentage and page count. The script checks rounding within 0.000051 percentage point and totals against the global percentage.

For a group with P pages and per-head active counts m, its union lies in [max m, min(P, ∑m)]. Every integer u in this interval can be achieved by filling u slots cyclically with consecutive runs of lengths m, one run per head. A zero union uses empty masks. Split groups into free A and fallback B. Let L and H denote sums of group endpoints. The active union in A lies in

```
[max(L_A, U − H_B), min(H_A, U − L_B)].
```

Subtract from P times the number of free groups to obtain the untouched interval. The bounds are sharp for these counts alone. Engine structure could impose further constraints. Exhaustive enumeration of 8,464 tiny mask tuples and 9,772 conditioned states recovered the same attainable sets, with four infeasible controls rejected.

| Version | Prior lower bound | New interval after complete fallback groups | Fallback heads / groups |
|---|---:|---:|---:|
| V72.3 | 3,796 | 3,843–3,892 | 15 / 12 |
| V72.4 | 4,266 | 4,331–4,390 | 19 / 14 |
| V72.4.1 | 4,980 | 5,004–5,028 | 14 / 12 |

Thus V72.4.1 gains **1,112–1,185 untouched pages** over V72.3 (10.44–11.12 percentage points rounded). The earlier 1,184 was the difference of two lower bounds. Assuming the whole-group reread policy across all files, V72.4.1 would request 5,785 cold pages. Reusing completed host reads would reduce this to 5,510–5,534, saving 251–275 repeats. This models host requests and excludes resident hot data, metadata, seal costs and device caching.

Source locations in the V72.4.1 ZIP are `audit_src/v72_3_perhead_auditor.cu` lines 2212–2231, 2267, 2317, 2421, `audit_src/v72_4_perhead_auditor.cu` lines 2218–2232, 2251, 2288, 2352 and `gpu_v72_4_1/lantern_v72_4_1_gpu.cu` lines 2364–2378, 2400, 2438, 2493.

## What the end-to-end timers include

All locations here refer to V2.4 `true_e2e_bench/lantern_v72_4_1_interleaved_odirect.cu`.

- Lines 2520–2588 prepare the pool and resident reference. Lines 2612–2664 mix a fixed sentinel on unsuccessful CPU B5. The resident reference uses the same routine. A repeated refusal could match 21/21 times. This is a scope limitation. In the **separate** V72.4.1 per-head records, all seven L07 fallback heads have status TIER2_CPU_B5_CERT, and all 626 delivered 64-word hashes match their prior reported PASS records. The B5 header is identical. The benchmark JSON lacks per-iteration statuses, head identities, input hashes and output words needed to bind the two runs.
- Lines 2685–2704 and 2861–2869 report the last PCIe mask counts and resident fallback count. Lines 2792–2848 first read GPU-active pages, then fetch every cold page of each affected group. If L07 repeats the earlier groups (heads 0,4,6,7,9,12,14 across all five groups), the reported 68.89% GPU skip corresponds to **zero cold pages untouched**. There are 98 + 315 = 413 pages requested versus 315 unique. The 98 redundant requests in page units cost 3,211,264 bytes.
- Lines 2741–2755 enforce O_DIRECT on measured disk paths. Two warmup lengths and fsync status are unchecked. Timed preads count short reads. Lines 2783–2786, 2820–2821 and 2844–2848 time dense without its digest, Lantern including its digest and a second device-to-host copy. Line 2888 can return success without a disk run. host-b logs 0/0 disk matches, so its four records establish PCIe measurements only.
- Lines 162–169 make p99 the sample maximum for 21 runs. Preserve raw paired timings and alternate method order in the next test. Lines 1990 and 2207 define and launch the GPU FP64 fallback in a different test. The suggested 0.15 ms has no such measurement in the disk path.

| host-a interleaved | Dense p50 ms | Lantern p50 ms | Ratio | Calls to amortize seal |
|---|---:|---:|---:|---:|
| SmolLM2 L15 | 2.0978 | 0.513902 | 4.082× | 62 |
| Qwen L16 | 3.38901 | 1.32228 | 2.563× | 87 |
| Qwen L00 | 3.38615 | 1.40905 | 2.403× | 81 |
| SmolLM2 L07 | 11.6042 | 164.181 | 0.071× | No crossover |

The illustrative crossover is ceil(seal / (dense − Lantern)) using printed p50 values, charging Lantern alone and holding per-call costs fixed. It excludes other setup and differences in reuse. On L07 the interleaved CPU phase median is 160.062 ms. Split layout logs 239.477 ms total and 231.841 ms in that phase. The two Qwen board-only energy ratios reproduce reductions of 51.19% and 52.28%. CPU, DRAM and disk energy remain outside those runs.

## Reuse verified host pages before a fallback

`fill_plan.py` minimizes a simple serial cost measured in pages plus λ per read call, independently for each group. Retain completed host pages from the same immutable input generation. Read each missing run. Bridge an internal covered gap exactly when its page count is ≤λ. Each merge pays the gap and saves one call, so the local choices minimize total cost. Check all I/O lengths and coverage before CPU use. Flush validity on each new object or generation. A failed read remains unavailable.

With M missing pages, S covered pages in R runs across G groups, the plan costs at most M + Gλ + ∑ min(λ, gap length). Distribute S over R runs as evenly as possible for the worst case by concavity. For L07's conditional counts S=98 and R=43, the bound uses 31 gaps of two pages and 12 of three. A synthetic arrangement attains it while satisfying the prior per-head counts. At λ=0 the fallback needs 217 pages. At λ=1, 2 and 2.5, modeled savings over full fallback are at least 55, 12 and 6 page equivalents respectively. At λ≥3 the counts alone guarantee no strictly positive gain. Tests exhaust 6,138 tiny mask/charge pairs against all reread subsets. Real latency depends on scheduling, storage and CPU costs. This planner cannot remove the dominant CPU phase on its own.

**Next test.** Record generation-bound read masks, verified byte counts and per-head outcomes under a fixed fallback policy. Commit proposed outputs before independent dense checks. Use the same timing envelope for both methods, include rejected attempts and seal amortization, and count a refusal separately from an accurate delivery.
