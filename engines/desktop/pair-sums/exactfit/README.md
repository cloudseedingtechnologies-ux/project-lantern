# Frozen D64 witness experiment

**Result.** On the 1,728 known cases, a directional adjustment to the fit preserved all original 64-word BF16 payloads, all 1,678 PASS and all 50 strict MISS. It reduced peak selected columns from 320 to 236. The nominal limit was 240. No unresolved call remains on this development set. The adjustment changes only proof coefficients. The 50 inaccurate outputs remain inaccurate.

The formula and assumptions are in [METHOD.md](METHOD.md). The original zero, positive and failed verifier paths are accounted for below. This experiment concerns synthetic frozen decisions. Real V72 stays on HOLD.

| Method | PASS | Strict MISS | HOLD | Peak | Final terms | Attempted terms | Exact calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Archived witnesses, original arithmetic | 1,678 | 50 | 0 | 320 | 14,134 | 44,380 | 3,170 |
| Fresh original-style search | 1,678 | 50 | 0 | 320 | 14,134 | 44,380 | 3,170 |
| Archived witnesses, sharper arithmetic | 1,678 | 50 | 0 | 320 | 13,811 | 43,419 | 3,142 |
| Centered orthogonal least squares, scalar trigger, cap 256 | 1,677 | 50 | 1 | 256 | 16,889 | 20,630 | 1,976 |
| Same search with different scalar trigger, cap 272 | 1,678 | 50 | 0 | 272 | 15,606 | 20,679 | 1,993 |
| Incremental moment trigger, cap 272 | 1,678 | 50 | 0 | 261 | 10,926 | 12,639 | 1,964 |
| Directional adjustment, plain matching pursuit, cap 240 | 1,675 | 50 | 3 | 240 | 10,643 | 10,643 | 1,931 |
| Directional adjustment, hybrid search, cap 240 | 1,678 | 50 | 0 | 236 | 10,419 | 10,419 | 1,931 |
| **Directional adjustment, orthogonal least squares, cap 240** | **1,678** | **50** | **0** | **236** | **9,976** | **9,976** | **1,931** |

Final terms sum the selected lengths at exit, including HOLD. Attempted terms sum every exact prefix tried. A zero prefix costs one exact call and no selected term. The chosen method decided 1,525 calls at zero. The remaining 203 each passed a decisive exact check on their first positive prefix, of which 103 used the directional adjustment. The incremental trigger alone incurred 33 nonterminal positive proof calls. Its paired proxy sometimes scheduled checks prematurely when the sum mode was absent. The final selector also disables that proxy branch, so this is a combined change. All cumulative-term totals, options and failures are in comparison.json.

There were 191 lower endpoint counts, 1,534 unchanged and three increases. The increases were plain/paired/128/5/1/16 from 8 to 11, plain/paired/512/0/1/16 from 96 to 97, and two_cell/paired/512/1/1/16 from 96 to 126. Across all attempts, 203 costs fell and none rose. Endpoint savings were 29.42%, cumulative proof-term savings 77.52%, and peak support savings 26.25%.

## Costs and limits

These counts do not imply a speedup. The new trigger also visited 9,976 selected moments, including 7,251 first decodes in per-bank caches. Charging all those visits as additional terms gives 19,952 versus 44,380 before common base work and search. The solver still visited 2,759,402,038 sparse entries across its matrix-vector products versus 2,661,890,872 in fresh original-style matching pursuit. There were 9,976 score updates, 9,976 denominator updates, 5,489 floating scheduling checks, 8,015 directional candidates and 203 triangular solves. QR projections, 34,165,376 moment projection products and 42,809,728 directional projection products are separate work. These operations differ in cost and cannot be collapsed into equal units.

Three fresh interleaved CPU runs per principal method included interpreter startup, setup, complete search, exact checks, and writing every outcome and proof in a new directory. One additional hybrid run is retained. They ran sequentially under CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0 on Codex Cloud Linux x86-64 with one numerical thread. The observed ranges overlap. A hardware or deployment performance claim would need further work.

| Median of three | Original-style search | Directional search |
|---|---:|---:|
| Process CPU seconds | 17.197 | 17.244 |
| CPU range, seconds | 16.803–17.599 | 17.125–17.891 |
| Elapsed seconds | 17.243 | 17.311 |
| Peak resident KiB | 200,412 | 189,356 |
| Moment bank and spectral caps, seconds | 5.037 | 5.826 |
| Query construction, seconds | 3.412 | 3.614 |
| Dictionary construction, seconds | 1.279 | 1.151 |
| Search, seconds | 4.015 | 5.180 |
| Zero-support proofs, seconds | 0.926 | 0.521 |
| Positive-support proofs, seconds | 1.746 | 0.324 |

The timing of each component is its own median. Complete run records are in bench/timings.json. The benchmark reuses eighth powers for both cap calculations and gives exactly the same proof stream as the separate-cap reference in tilt240. Historical per-run timing.json files report compute CPU excluding final serialization. Their raw tally combines block counters by addition, including block maxima. For peak memory use the process measurements in bench/timings.json. Timings from archived coefficient replay exclude search and cannot serve as the original search baseline.

## Replay

Use the containing handoff's verified source directory and keep the relative location of scripts and proof. Run these commands from exactfit. For the checks and comparison, the Python standard library suffices. Optional output names must be fresh.

```sh
sha256sum -c EXACTFIT.sha256
python3 -IBS replay.py ../sources tilt240
python3 -IBS independent.py ../sources tilt240
python3 -IBS controls.py ../sources tilt240
python3 -IBS report.py checked-comparison.json
cmp checked-comparison.json comparison.json
```

Both CPython 3.12.14 and 3.13.5 verified all 1,728 identities, words and decisions. The hard-case positive controls were a 236-term PASS and a 157-term strict MISS. Missing and all-zero proof attempts returned HOLD in both. Duplicate columns, invalid keys, unaccounted pivots, excess coefficients, wrong lengths, extra attempts and a changed BF16 word failed their checks. The changed-word control also recomputed the inconsistent record's digest.

The second arithmetic checker shares the deterministic fixture generator, moment bank and spectral cap. It imports neither the proposal code nor the first fit and guards. It decodes individual selected moments, reconstructs the center by a separate affine expression, and independently evaluates split and rational bounds. It obtained 1,627 directional PASS, 51 rational-resolvent PASS and 50 strict directional MISS. The release receipts are fresh312/receipt.json, fresh313/receipt.json, arithmetic.json and arithmetic313.json.

With NumPy and SciPy already available, the following optional commands regenerate the selected method and the original-style comparator. Floating selection may differ elsewhere. Trust only a verified integer proof. The last command repeats the full timing sequence.

```sh
python3 -IBS fixed.py ../sources archive-recheck legacy
python3 -IB propose.py ../sources fresh-fit tiltfused
python3 -IBS replay.py ../sources fresh-fit
python3 -IB propose.py ../sources fresh-original mirror
cmp legacy/decisions.jsonl fresh-original/decisions.jsonl
python3 -IB bench.py ../sources repeat-bench tiltfused mirror tiltfusedhybrid mirror tiltfused tiltfused mirror
```

The final proof digest covers the decompressed canonical JSON lines. No previously supplied decision enters the search. Only the verifier's final comparison opens the original verdict stream. The original archive replay reads adapt.gz and contrast.gz as inert proposed coefficients. All admissions use the pinned scalar polynomial and freshly constructed moment banks. historical.json.gz stores every additional development path and verdict as deltas against the unchanged key and BF16 stream. The report script reconstructs each full decision stream and checks its digest before comparison.

| Stream | SHA-256 |
|---|---|
| Original BF16 words | b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074 |
| Original comparison rows | b2b0b7d9ac25614a9caef1a564dca7f5effcc843b926cb7ed699e39110854259 |
| New decisions | 26b64fbcf216c9f3b54cf2cc550cf66c3b8d28c54f5922421f766f6760b63339 |
| New proof rows | 5093d5e792e6994235f64620be04bb32073e99e00dc6a7259e0cc09b75b754e0 |

## Resume

The selector has been tuned on this fixed cohort. Freeze a digest of the method before any new evaluation. A useful next qualification would compare it with the original on unseen query seeds, separately charging selector work, setup, failures, refusals and peak storage. Keep every original word pinned and retain HOLD on unsupported cases. No extension data, original archive programs, replacement deliveries, accelerator workloads or real V72 experiments were used here.
