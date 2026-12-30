# Cost, failure modes and what to use

The programs ran in Codex Cloud on Debian 13 with single-threaded numerical libraries, CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0. Checkers also ran under CPython 3.13.5. The CPU allocation was shared. Process times are local measurements with no model, GPU, disk-I/O or deployment claim. A selected term is a coefficient in a final proof. Attempts sum the lengths of every tried prefix. Neither metric counts the full cost of finding those coefficients.

## Repaired receivers on exactly the four difficult streams

The same four original physical orders, each with 512 rows and 72 questions, were rotated four times. Full CPU times include preparing each stream, proof search when used, the receiver and hashing the common results. Primary proof methods also build a state seal. Input generation, file writes and global lookup tables are measured separately or excluded. The dense reference for checking the raw comparator is evaluated outside timing. All 64 words were rechecked against the corresponding recorded results in each rotation.

| Route | Median preparation, s | Median calls, s | Median total, s | Range of totals, s | Delivered / 288 |
|---|---:|---:|---:|---:|---:|
| Original equal-mass policy with ordinary fallback | 1.346 | 9.800 | 11.147 | 10.352–13.836 | 265 |
| Unequal pairs, sum bytes | 1.174 | 8.045 | 9.192 | 8.296–10.798 | 288 |
| Unequal pairs, sum bytes and four-bit coordinates | 1.371 | 5.021 | 6.393 | 6.025–7.492 | 288 |
| Complete raw values, retain accurate originals | 0.089 | 0.913 | 1.003 | 0.870–1.342 | 288 |

Separate table builds took 37.10 ms shared, 5.83 ms for the prior decoder and 0.21 ms for the four-bit decoder. Component medians need not add to the total median. Digest time is included in the total. The coded receiver used 42.65% less CPU time than the prior policy on these four streams. The raw baseline was about 6.4 times faster than the coded receiver. It can be the better engineering choice when every raw value can be scanned cheaply. Four repeats on the same cases do not support tail-percentile or general speed claims. See [measurements](weighted/timing.json) and [benchmark](weighted/benchmark.py).

## Which part helped on the 24 newly seeded streams

All four weighted methods kept 1,632 originals, corrected 96 and answered all 1,728 distinct case IDs. Every one of the 1,728 reordered queries matched within each arm. We withheld the challenge from numerical scoring until all decisions were written.

| Stored representation | Project known total | Final and attempted terms | Peak | Zero terms | Max changed error, outward | Max Gram bytes |
|---|---|---:|---:|---:|---:|---:|
| Sum byte only | No | 23,811 | 196 | 1,368 | 0.28161% | 8,320 |
| Sum byte only | Yes | 23,534 | 197 | 1,427 | 0.30632% | 16,640 |
| Plus four-bit coordinates | No | 7,106 | 147 | 1,607 | 0.31296% | 4,160 |
| Plus four-bit coordinates | Yes | 7,037 | 143 | 1,614 | 0.31466% | 8,320 |

With the projection on, the sum-only path reduced support on 178 IDs and raised it on 76. The four-bit path reduced it on 54 and raised it on 29. Projection saved 1.16% and 0.97% in aggregate and doubled the maximum serialized Gram width. On 52 and 37 queries respectively, it returned an answer with higher error. Different certified stopping points change the result. Even a mathematically smaller uncertainty region need not yield a closer rounded answer. No additional success on this panel can be attributed solely to projection. The old 23 refusals were repaired by the new weighted route as a whole. See [matched comparisons](weightedcheck/receipt.json).

## First panel and alternatives

The earlier timing suite covers six 512-row development streams, 432 calls per rotation with three rotations. A single lookup build cost about 34.70 ms shared, plus 3.32 ms for Quick and 5.69 ms for the half-bin decoder. The measurements include building the table for each stream, search, calls and common result hash. The timing harness omits full proof-file serialization and the independent state fingerprint. The four-stream measurements above use a separate harness. Compare within a table.

| Policy | Median total CPU seconds | What it does |
|---|---:|---|
| Primary | 9.278 | Sum symbols, 0.5% for replacements |
| Precision | 5.486 | Coded residuals, 1% for replacements |
| Keep | 4.457 | Coded residuals, 10% for replacements |
| Quick | 3.499 | No feature search, can replace undecided originals |
| Full raw, preserve | 1.282 | Scan all values, keep accurate originals |
| Full raw, recompute | 0.627 | Scan all values, omit original adjudication |

Quick changed 66 accurate originals across the full first panel. The recompute baseline solves a less demanding task. [Benchmark data](timing/benchmark.json) and [the script](study/bench.py) give all stream measurements. The separate [lossless experiment](folded/README.md) retains full raw information, checks exact reconstruction and includes table setup. Its 512-row paired packet needs 14,376 bytes against 24,104 for the ordinary packed representation. In six rotations the screened paired implementation took 838.56 ms versus 997.53 ms for the optimized ordinary implementation on the paired-heavy 432 calls. It was about 1.9% slower on the two unpaired streams. Working memory exceeds packet size.

## Storage and access

The defining constraint is what is read **after** sealing. Each measured D64 bank uses 6,489 original moment vectors with 65 lanes of 16 bytes, or 6,748,560 bytes. The indexed scalar keys remain available, including repeated physical rows. The receiver also needs pair indices, the aggregate, caps, a covariance representation and any codes. A qualifying 512-row stream adds 256 sum bytes in the primary. Four-bit first-member codes add 8,192 bytes to those 256. With no usable pairs the ordinary three-bit table can cost 12,288 bytes. Matrix size and extra controls are separate. The largest complete serialized component count in the integrated run was 6,778,072 bytes per stream. This counts the instruments in `integration/run/states.jsonl`. It excludes packaging metadata, scratch arrays and code.

No extra mixed moments are required by the integrated design. If the bank is absent, building it for these small streams is expensive. The full input values must be available at sealing. All scalar keys are evaluated, and the fitter can touch many more features than the proof retains. An expanded four-bit table costs up to 256 × 1,024 logical lane bytes for the packed first members. Sparse dictionary, orthogonalization, temporary Python objects, storage of full outputs and replay costs are additional. Individual proposal logs and timings remain in the archive. Their CPU budgets should not be inferred from a final prefix count.

## Independent systems findings

[Page audit](review/README.md) derives 3,843–3,892 untouched group-pages for V72.3, 4,331–4,390 for V72.4, and 5,004–5,028 for V72.4.1 out of 10,656 under the stated full-group assumptions. That supports a conditional difference of 1,112–1,185. Subtracting the old lower bounds to get 1,184 did not identify a unique gain. On L07 a repeated historical mask would mean 413 cold requests for 315 distinct pages, including 98 repeats. A deterministic read planner passed 6,138 tiny exhaustive controls. The device timings and energy measurements are Cobalt's. The available digests alone cannot exclude the same refusal on both sides. At 21 samples the reported nearest-rank p99 is the sample maximum. No GPU evidence was generated in this study.

[Generic BF16 tail](tail/README.md) is separate from the compact integer fixture. Both checked CPU paths gave 32 accurate deliveries and nine safe holds across 41 synthetic controls. For seven 8,196-row calls sharing five groups, rebuilding once per group reduced median CPU timing from 60.7424 ms to 47.5952 ms, including lookup. This is an isolated fallback experiment. Its workload and denominator cannot be combined with the L07 device timings.

**Next systems decision.** Retain the raw implementation as a comparator. Only advance the coded path when a reuse count, input-access restriction or storage budget makes the existing bank worthwhile. Log every real head's outcome, requested page mask, actual transfer union, fallback route and complete output before claiming a real saving. Continue to hold real V72.
