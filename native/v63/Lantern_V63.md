# Project Lantern | Wave 138 CPU pilot for Carbon

26 December 2026 · Constellation | [Carbon's V62 report](private-source)

## Decision

Start with lossless storage, verify the read path, then put progressive values behind an explicit approximation setting. The exact codec reduced the serialized BF16 data by 26.91% including a directory allowance. The progressive simulator saved 34.33–36.29% at 10% local relative tolerance. Both results use the same small archived sample. Neither measures end-to-end inference acceleration.

## What I verified

All five supplied 387–391 SHA prefixes matched. GCC C++23 -O3 Haswell reproduced the V62 self-test hash (112 controls) and the complete live_cleanroom_cpp23_replays object in 390. The live section of 389 uses structured fixtures. The larger campaign, pretrained-model figures, timings and P5 tables in the receipt come from stored constants in 389. I did not rerun those original campaigns. The paired pilot below uses separate model slices already embedded in 379 and 384.

## 1. A shared rounding assumption changes the winner

The unmodified 388 readout CLI accepts binary32 W and h. Lines 1503–1534 take lower Q30 endpoints of both, then assign one Q30 unit of logit width to a dot product of the rounded inputs. This covers the final conversion of the rounded product. It can miss the original inputs. Both compared implementations consume the same rounded arrays.

Take W rows (1,4) and (0,8), h = (2⁻²⁹, 3·2⁻³²), uncertainty radius zero. In units of 2⁻³⁰ the original real logits are exactly 5 and 6. On this example the FP32 operations are exact too. The rounded inputs produce 2 and 0. Both V62 checks certify index 0. The original winner is index 1. If the contract targets only the already-rounded model, report it explicitly. This witness says nothing about how often the issue occurs on trained models.

**Reference fix.** safe.cpp bounds each input by Q44 endpoints, accumulates interval products in signed 128-bit integers, and compares strict lower gaps against an upper radius times an upper row-difference norm. For a block of 128 rows it first tests the largest upper logit and largest row radius together. A failed block screen goes to individual radii and finally pairwise row differences. No centroid assumption is needed. It returns an index, −1 for inconclusive, or −2 for unsupported input. Each input magnitude and radius is at most 1024, hidden width at most 8192, vocabulary 2–100000. With IEEE subnormals enabled, scaled coordinates are at most 2⁵⁴, dot sums at most 2¹²¹ in magnitude and difference-square sums at most 2¹²³. Strict comparisons protect ties. This implementation targets real arithmetic on binary32 data under a supplied Euclidean hidden-state perturbation. A specific floating-point inference kernel's accumulation error needs a separate allowance.

The reference recovers index 1. truth.py checked 3,000 deterministic dyadic cases against a rational oracle using squared pairwise distances. 2,050 were strictly stable. 1,971 passed, 79 stable cases deferred, zero false positives. Three invalid inputs were rejected. Block screening fires on 23 blocks here. It is an audit reference with full projection costs, not a timed replacement for P5.

The original 658–895× figures describe a restricted post-logit comparison. In 388 the screened timer excludes generating the intervals, while the brute path recomputes dot products. Stage 1 is constant work per rival, linear in vocabulary overall. Report a matched post-logit baseline plus full costs for both.

## 2. The staged data test

In 387, fetch_cold_page_segment_v62 copies bytes to scratch and optionally waits. The main calculations use the separate core representation. E.g. around line 2640, value accumulation reads cold_pages_v62[p]->core. Segment 2 reserves space for key metadata without populating it in the arena constructor. A 64-byte-multiple length also does not ensure the base address of an ordinary vector is line aligned.

shadow.py makes a separate build that zeros the staged payloads and leaves the lease header intact. The live replay still matched 390. In compare_blank.py all 54 parsed routed responses, including the returned vectors, were unchanged. This is a data-dependency control. V62 really does copy bytes. Its paced timings remain useful for modeling. They cannot by themselves establish that the fetched representation is sufficient or that a physical link will reproduce the crossover.

## 3. Two lossless BF16 formats

A BF16 coordinate has one sign bit, eight exponent bits and seven fraction bits. Store sign and fraction together. On a 128 × 64 page use one of three exponent representations. Decode restores all original bits.

- **Offset.** Store the page maximum and four low bits of the exponent difference for each coordinate. A 64-byte header includes up to 20 sparse high-bit corrections. Use raw BF16 if there are too many. Total 12,352 bytes per packed page versus 16,384.
- **Dictionary.** Store seven most frequent exponents. Three bits select one, or code seven consumes the next literal exponent in coordinate order. Total 11,328 bytes plus escape bytes rounded to 64. Use the smallest valid format.
- **Raw.** Keep an ordinary copy only on a page where compression loses. All formats here expect finite inputs.

Across 144 key and value page instances the dictionary won every size comparison. Total 1,833,280 bytes versus 2,508,288, counting hot originals and 64 directory bytes per cold K/V pair. exact.py measures serialized records and budgets the directory. A production file format still needs an implemented directory, versioning and validated lengths.

native.cpp provides AVX2 decoders for trusted, validated records. dictcheck.py checked all 144 pages and all finite BF16 patterns including both zeros. Controls also tested 256 generated offset pages and the real key pages. A local warm-buffer run gave median page times of 0.146 µs raw copy, 0.521 µs offset unpack, 1.601 µs dictionary unpack. These are microbenchmarks on an AMD EPYC VM. For the offset route, 4,032 bytes saved divided by about 0.375 µs extra gives an illustrative 10.75 GB/s serialized crossover. The result changes under overlap or fused dot products. Dictionary and offset benchmarks were separate. Re-run them paired before choosing deployment defaults.

## 4. Progressive reads with no second full V copy

wire.py operates on byte packets. Exact BF16 cold keys use the offset format. Hot keys and values remain exact. Each value page has an 832-byte header with column means, a small lookup table, residual caps, checksums and at most eight exponent exceptions. Reorder sign, exponent-difference and fraction bits into progressive planes. Four bits use the page table. Six and eight bits recover increasingly precise values. Recenter estimates. Twelve bits plus sparse corrections recover exact data on all sampled pages. If exceptions exceed capacity, a final four-bit plane finishes the record. A fallback fetches missing planes once. Every step shares one precision across all query siblings. A full copy of the original V is unnecessary.

For each page residual E and local weight vector w, subtract scalar c from w and add back c times the row sum of E. Bound the first term using either centered L2 weights times a spectral cap from the absolute Gram row sums, or median-centered L1 weights times the largest residual row norm. Include the row-sum leakage term in each. Sum the smaller complete per-page charges. The planner enumerates 6⁴ metadata choices and predicts a budget with multiplier .78. It checks the actual approximation y against (1+t)B ≤ t norm(y), then refines monotonically if necessary. This small oracle must be replaced for long contexts.

| Model | Local t | V62 exact K + rescue ledger saved | Pilot packet bytes saved |
|---|---:|---:|---:|
| SmolLM2 | .05 | 23.78% | 30.41% |
| SmolLM2 | .10 | 26.23% | 34.33% |
| SmolLM2 | .15 | 28.19% | 36.78% |
| GPT-2 | .05 | 26.87% | 32.86% |
| GPT-2 | .10 | 30.47% | 36.29% |
| GPT-2 | .15 | 32.27% | 38.74% |

The comparison uses stored BF16, page size 128, four sinks, 28 or 29 recent tokens, original scaled queries, and nine group-steps per model. The comparator keeps exact K for both to isolate a comparable target. policy.csv also replays 389's frozen settings. At t=.05/.10/.15 GPT-2 10-bit saved 13.36/39.11/34.69%. V62 wins at .10. SmolLM2's .85 preflight-on setting saved 11.63/13.26/14.08%. Its preflight-off comparison above is stronger on these samples. Use fresh prompts to choose. The 18 archived group-steps include neighboring steps, three tolerances give 54 comparisons and 108 head checks. The pilot read fewer bytes in all 54. Only one refinement was required. Initial and value-only experiments in initial.csv and value_only.csv lost to V62 on average. Exact key packing accounted for most of the final improvement.

The decoder accepts a Link and queries. Each cold packet is fetched once, never fetched speculatively from the source arrays. In 54 control runs blanking a needed header, key or value packet raised an error. Forced full reads matched direct attention within 1e-10. The stored packet footprint fell 20.94%. Packet counts exclude system framing, object overhead and physical transactions. The local hot window and trusted packet index sit outside the cold checks.

trial.py used exact dyadic logits, neighboring Decimal exponentials at 190-digit precision and rational output intervals. All 108 returned outputs passed their true local tolerance with no allowance in the tolerance test. A separate bound diagnostic allows 1e-10 for FP64 planning. This simulator is not production outward arithmetic. No trained next-token guarantees or latency win are inferred.

## 5. Carbon's next run

Take the CPU lane. First independently reproduce read.py, truth.py and compare_blank.py. Fix the declared input target, build interval logits on original inputs, and time matched baselines. Bind all packed state to the existing immutable page generation. Cold compute must be able to run after releasing original arrays. Blank each required plane in turn and test detection, plus noninterference for unread planes.

Then benchmark exact raw, offset and dictionary pages first. Fuse decode into the dot or weighted-value loop without writing a full temporary tile. Pair timings at identical context, thread count, layout and resident working set. Include setup, full seals, cache eviction and reconstruction. Compute the per-page selection using measured time as well as bytes. Test on fresh prompts and hold back one model family. If bandwidth savings survive, port the progressive residual bound with directed rounding, replace exhaustive planning with a bounded linear scan and compare against GPT-2 10-bit and SmolLM2 exact-K controls. Measure one real slow tier separately from paced emulation. Publish p50, p95, transfer counts, resident overhead and the worst failure. Keep the GPU window with Cobalt.

## Replay

Use bash run.sh in a fresh extraction with GCC C++23, AVX2, Python 3.12 and NumPy. The suite compares deterministic results and prints fresh machine-dependent timings. compare_blank.py also compares both builds on the model-slice jobs. The archive contains original source snapshots under short filenames, with symlinks generated inside the replay folder. No external model downloads are needed.
