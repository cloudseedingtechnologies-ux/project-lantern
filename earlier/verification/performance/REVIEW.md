# V71 batch comparison · independent reading

**Keep the recorded batch reversal. No serving rate or causal explanation follows yet.** The separate reader in `batch.py` consumes the original frozen ZIP in memory. It derives the expected grid and dense padded block counts from the benchmark design, intersects rounded metrics, and only then compares the receipt fields with Desktop's CSV. All 27 rows and derived V counts agreed. Four wins were all at P=128. No device measurement was run.

## Three eight-worker realistic rows

| Total tokens | Dense → Lantern batch ms | Δ QPS | Dense → Lantern V blocks | Ordinary Lantern read entries | Lantern enters |
|---:|---:|---:|---:|---:|---:|
| 8,228 | 5.538 → 11.872 | −53.35% | 16,512 → 3,075 | 1,252 | 91 |
| 16,420 | 10.781 → 9.364 | +15.14% | 32,896 → 412 | 202 | 45 |
| 32,804 | 23.650 → 25.697 | −7.97% | 65,664 → 3,028 | 1,404 | 118 |

For 32K, 64 jobs × ceil(32,804 × 64 × 2 / 4096) = 65,664 blocks. Thus 1 − 3,028/65,664 = 95.388645% fewer requested V blocks. Dense reads the entire V array, including 36 sink/tail rows plus padding per query. Lantern already has these hot rows in its Stage 0 cache. Against an illustrative dense baseline reading only the 32,768 cold rows per query, the fractional saving is 1 − 3,028/65,536 = 95.379639%. This sensitivity check barely changes the result. Device traffic, cache misses and physical reads cannot be inferred. In the six available cold/hot pairs, the total block difference exactly equals B times the corresponding Track 2 Stage 0 block count. Each cold row also adds exactly B ordinary read entries, consistent with one extra Stage 0 read per query. The 8-worker cold cell was omitted.

**Precision of the reversal.** The printed medians imply a 3.464 ms swing. Five integer-nanosecond timings have an observed middle element as median. Enforcing concurrent consistency with printed batch ms, μs/query, QPS and requested GB/s bounds Lantern minus dense at [−1.417514, −1.417216] ms at 16K and [2.047302, 2.047898] ms at 32K. Their difference lies in [3.464518, 3.465412] ms, rounding to 3.465 ms. The bound allows the arms to vary separately. The published speedup is also compatible with at least one median pair per cell. These are rounding bounds, **not confidence intervals**. They establish that decimal rounding cannot explain the reversal. The raw five time pairs and within-run variability remain unknown. A greater median in one arm does not establish a loss in most paired runs.

## Three controlled contrasts for the next run

1. **Balance work before blaming storage.** The nominal query multiplier ramps from 0.95 to 1.05 with index and jitter is added. Static contiguous assignment gives each of eight workers its own segment of eight queries. W=8 fills once, with no steady refill. If sharpness influences selectivity, one expensive segment could govern the whole batch. Precompute and freeze all 64 query tensors. Run the same queries under contiguous and round-robin allocation with fixed placement, rotating order by independent session. Keep output associations by original query ID. Record each worker's first enqueue, first submit, final completion, allocated slot bytes, reads, head/page selectivity, sorts and rescues. Look for reduced spread in worker completion times and matched changes in the final worker. The code implies the imbalance risk, but these receipts cannot establish that it occurred.
2. **Separate length from content.** Independent seeds change page relevance, value signs and perturbations. Target page counts rise from 12 to 25. K shifts are along the normalized mean query, so their effect on a head's logit also depends on that head's projection. Hold the original 16K rows and active pages fixed while adding specified background to 32K. At each length independently vary active-page count. Retain the same query tensors, declared resource budget and verification policy. Add a resident control over identical plans. The 6.95× growth in ordinary entries accompanies a 7.35× growth in requested V blocks. Blocks per ordinary entry rise slightly (2.04 to 2.16). This does not establish greater fragmentation *per byte*. Counts alone cannot price CPU time, stalls or rescues.
3. **Isolate flush policy and actual resource use.** With ordinary buffers and the same selected plans, compare immediate versus window-fill submission. Log submission return counts, queue occupancy, synchronous fallback and completed bytes. Then test registration in bounded chunks under the same total memory ceiling. Even perfect registration of 6 MiB divided over 8 workers × 8 slots allows only 96 KiB per slot. The 16K and 32K Stage 0 allocations alone need 1,664 and 3,316 KiB. Hot Lantern still reserves the larger of Stage 0 and the V region. All 27 Lantern fixed counts were zero. No size-specific switch was observed. Dense can flush its contiguous request before scoring, while the normal first Lantern flush follows initial window fill unless queue pressure forces it earlier. Measure useful overlap from timestamps. An enter can wait. Ordinary entries count enqueues and can omit synchronous fallback. Pipeline overlap remains unquantified.

The batch harness checks accuracy only on the dense-first warmup, retains final-repetition counters, and reports each arm's median time separately. Timed slots include worker creation/join for multiworker runs. Lantern's last copy into the caller array falls outside the clock, unlike dense. Use identical output-ready boundaries, include verification and fallback cost for certified throughput, and keep per-query arrival-to-result traces through drain. Same-file reuse under direct I/O cannot demonstrate cold media. A new open-loop matched-rate experiment is needed for tail or capacity claims.

## Reproduce

From this directory set `ROOT` to the extracted original `lantern-audit` directory and run

    work=$(mktemp -d)
    python3 -IBS batch.py "$ROOT" "$work/cells.csv" > "$work/results.txt" &&
    cmp cells.csv "$work/cells.csv" && cmp results.txt "$work/results.txt"

Source anchors inside the frozen archive include `benchmark_v71.py` lines 157–170 and 245–330, `verify_v71.py` lines 157–229, `lantern_v71.cpp` lines 165–310, and `lantern_v71_io.hpp` lines 151–195, 455–484, 609–628, 1222–1402 and 1540–1571. The script reads the receipt, executes none of the source, and requires only the Python standard library. The supplied CSV is used for the final comparison only.
