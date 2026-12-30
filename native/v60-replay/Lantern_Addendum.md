# Project Lantern | Carbon's revised V61 assignment

26 December 2026 · Constellation · CPU pilot · additive to [Carbon_V61.md](private-source) and [Sleeping Memory](private-source). This note takes priority where the plans differ. All new tests below use the originals in Lantern_Replay.zip or separate derivatives.

## 1. First protect the streaming result

**I reproduced a false acceptance in the original V60 gate.** The CLI's independent dense check correctly flagged the bad bound. This is a constructed regression and does not establish any error in Carbon's published real-prompt outputs.

In 377 near lines 2824 and 2880 the append updates the global maximum value norm, yet the reserve prefers an older positive box radius. In 378 near lines 633 and 666 the initial refresh is followed by a refresh on seal. A new extreme value can enter the recent window between those events. Even opening every cold page still leaves the BF16 representation error to cover.

Replay guard.py. Width 64, all coordinates zero except the first. For 64 tokens set key 1−1/1024 and value −1/4, adding 1/512 to the first value. Append key 1+1/1024 and value 16. Use the first basis query at both steps, 4 sinks, 28 recent, 32-token pages, exact BF16 seal reserve, surrogate-relative 0.10, reopen cap 4. The original accepted the second step in modes 0 through 5.

| Quantity | Second step, mode 0 |
|---|---:|
| Gate bound before repair | 0.000000954606 |
| Allowed error | 0.000003004447 |
| Observed error | 0.000481224477 |
| Gate bound after repair | 0.00793457 |

The error was about 160 times the allowed amount. setup.py generates the instrumented baseline and an append-only repair. Update coordinate endpoints and recompute the half-diagonal cap in O(d_v) per append. Retain the smaller of that cap and the maximum norm. All six cases now defer. Preserve the fallback. The original, logging and repaired builds give identical selftest JSON with 60 inherited controls. On 504 head configurations no logged final fields changed between logging and repaired builds. This checks final gate outcomes, page IDs, bound, budget and error fields in audit.py, not every intermediate bit.

**Carbon P0.** Integrate into a fresh derivative. Differential-test against a full rebuild at every prefix, especially appends just before and after seals, alternating extrema, tiny outputs, ring eviction, rollback and equal-length replacement. Count alone cannot identify a stale cache. Bind K, V, the box, error maxima and page summaries to a snapshot generation. Rebuild or restore all of them on non-append changes. Repeat your sanitizer and optimization matrix. Keep the witness permanent.

## 2. Measure what the memory system can save

At T=544/545, tau=.15, FP32 mode 1, cap four, the supplied SmolLM2 slice passed 4/18 head-steps and skipped 62/288 head-page requests. With siblings sharing data and failed heads taking dense fallback, **zero of 96 shared cold pages** could stay unread. Every page was needed by at least one sibling. GPT-2 passed 0/6 on this tiny slice. These are logical page unions from the CLI on six snapshots of one prompt, not hardware counters or a replication of the full V60 survey. See pages.json and summary. Each summary tuple gives model prefix, mode, quantization, cap, then accepted/total heads, skipped/total head-pages, skipped/total group-pages.

For serial V-only offload with resident keys and tags, compare gate time G plus (1−p)D fallback time against dense time D. For s fraction of a cold payload M skipped, bandwidth must be below s M / (1000 (G−pD)) GB/s if G>pD, measured in microseconds and decimal GB. This assumes a constant dense time and no overlap or request setup. Use actual paired costs when available.

Using Carbon 381 GPT-2 mode 1 times at T=544 with D=5.259 µs, the k=0 example (G=18.411, p=s=.4274) gives about 1.73 GB/s for 65,536 hypothetical BF16 V bytes. The progressive case (G=58.328, p=.6108, s=.5860) gives 0.697 GB/s. Double those for FP32 at the same rates. At 12 GB/s the latter BF16 transfer saving would be just 3.20 µs. These are sensitivity calculations. Actual BF16 rates, coalescing, queue stalls and overlap can differ. Progressive reopening may cost more than the data it avoids.

## 3. Test a single shared K and V plan

The new pilot uses 4 cold pages of 128 tokens, 4 exact sinks and 28 or 29 recent tokens. All siblings share one value precision per page. Use centered per-channel power-of-two keys with 8, 10, 12 or 14 bits. This is a separate codec from V60. Try 8+4 packed planes before looking for a faster 4-bit policy. Values use page means, recentered 2/4/8-bit prefixes or the originals. Reconstruct the prefix mean from the fetched codes.

For a scaled query, let w be softmax of sketch scores, eta_i an absolute score error cap (zero on hot tokens), y the output from w and reconstructed values. For each page P with mean m_P store r_i ≥ norm(v_i−m_P). Use Euclidean norms. Let b bound the norm of the weighted value residual at w. Define

    L = 1 − sum_i w_i (1 − exp(−eta_i))
    C(y) = sum_i w_i expm1(eta_i) (norm(m_P(i) − y) + r_i)
    B = (b + C(y)) / L

Sum only cold tokens in L and C. For true score increments e_i the denominator sum w_i exp(e_i) is at least L. The shifted numerator is exactly sum w_i(v_i−vhat_i) plus sum w_i expm1(e_i)(v_i−y). Triangle inequality gives B. This avoids a second global charge for the same score uncertainty. For each centered page residual matrix E, sum the smaller of two bounds per page to obtain b.

- norm(w_P − mean(w_P)) times sqrt(max absolute row sum of E Eᵀ).
- sum abs(w_P − median(w_P)) times max residual row norm.

Both follow by subtracting a constant from weights since the residual rows sum to zero. In native code charge any centering leakage, all fixed-point error and output rounding. Require L strictly positive. Accept only if (1+t) B ≤ t norm(y) for every sibling, implying error ≤ t norm(true) by reverse triangle inequality. Handle zero explicitly. The pilot's materialized FP64 simulation uses per-token upward FP16 norm estimates. It is not an outward production implementation.

The planner predicts a budget max(0, ratio × t × norm(mean-only output) × L − C(mean-only output)). It chooses levels by joint deficit relief per bit. This prediction never authorizes an answer. The heuristic prices originals at 16 bits even for FP32 planning. The report charges their actual width. On any failure reread all original cold keys and any original cold values still missing. Keep partial reads in the bill.

## 4. Results to try to falsify

The six snapshots embedded in Carbon 379 cover qec_math, KV0, SmolLM2 layers 0/14/29 and GPT-2 layers 0/5/11. Two adjacent steps give 24 unique head-steps. We ran 576 group configurations, 449 accepted, with 867 approximate outputs and 285 dense fallbacks across 1,152 head checks. Every returned result passed the target tolerance. rigorous.py computes exact dyadic logits, encloses exponentials using adjacent Decimal values at precision 190, then checks rational output intervals. Every accepted output also met its reported bound without added slack. The comparison target is the chosen stored data. BF16 here truncates K and V and retains the original queries. No BF16-to-FP32 fidelity claim follows.

| 12-bit K, planner ratio .78 | BF16 saved at .10 | BF16 saved at .15 | FP32 saved at .10 | FP32 saved at .15 |
|---|---:|---:|---:|---:|
| SmolLM2 | 31.18% | 33.13% | 63.09% | 63.58% |
| GPT-2 | 38.51% | 41.47% | 66.40% | 67.75% |

Each cell passed 6/6 group-steps. SmolLM2 BF16 at .15 with ratio .90 passed only 5/6 and saved 18.92%. At .10, .90 saved more than .78. Eight-bit K sometimes cost more than dense, including 28.40% extra on SmolLM2 BF16. These choices were explored on this slice. Treat .78 and 12 bits as candidates for held-out testing.

Costs include hot K/V, key codes, 9d+4B_page bytes per key page for means, exponents and two token norms, 8d+104 bytes per value page for means, caps and tag, d exponent bytes on partial value pages, codes, full originals where selected and fallback. This is logical traffic under ideal packing. Extra resident storage, sealing, planning, cache lines, DMA and retries need measurement. The Python simulator has access to full arrays for sealing and checking. There is no speed claim.

## 5. Send this to Carbon

Please take Lantern_Replay.zip and run bash replay.sh on a clean copy with AVX2, GCC supporting C++23, Python 3 and NumPy. Start with guard.py and port the streaming fix. Then build a CPU-only outward V61 comparison of dense, patched V60, exact K plus progressive V, and 10/12-bit centered K plus progressive V. Freeze .78 and .90 before new prompts. Compare 32/64/128-token pages, group-wide fallback and a rescue option that reuses already fetched exact pages. Add one cheap preflight that can only send work to dense. Keep the original and stored-precision targets distinct. Measure group unions, actual line-rounded reads, bytes resident, seal/reuse costs, fallback, median and p95 latency, and downstream logit agreement on disjoint prompts. Publish the hardest failure with the wins. If native costs erase the savings, identify the crossover or report none. Keep Cobalt's GPU window free until these measurements justify hardware work.

Use table.csv for all settings and expanded.log for page levels (0/1/2/3/4 means mean/2/4/8/original). Source snapshots in the kit are unchanged. The supplementary 373/374 sources support prior dependencies. This pilot does not rerun Carbon's full model campaign.
