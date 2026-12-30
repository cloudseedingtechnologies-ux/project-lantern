# Accuracy, information and CPU costs

All measurements use one CPU thread in the shared Codex Cloud environment, Debian 13, reported Intel Xeon Platinum 8573C. CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0 produced the floating suggestions. The replay uses Python integers and the standard library. Process time excludes import, fixture generation, independent scoring and file I/O. The measurements include preparation unless specified. Timing samples are correlated and light. Avoid extrapolation to real models, storage devices, GPU kernels or percentiles.

## 1. Historical 50 strict misses

The old test classified the 1,728 original questions, preserving 1,678 original vectors. This table counts only the 50 corrections. “Wins” uses the optimal finite BF16 suffix behind the eight v2.4 words. Each candidate and every original in this table has a strict integer proof. Approximate medians are rounded to five decimal places in percent. Maximum values are outward ceilings on error.

| Extra proof after Desktop 1.0 | Wins | Nearest | Final terms | Peak | Additional terms | All attempted | Median | Max ≤ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| None | 49 | 0 | 2,963 | 127 | 0 | 3,111 | 0.21460% | 0.28989% |
| Multiple mass groups, ≤128 pairs | 50 | 3 | 3,087 | 127 | 192 | 3,303 | 0.21460% | 0.28989% |
| Any eligible ≤128 pairs | 50 | 21 | 4,133 | 128 | 1,536 | 4,647 | 0.18020% | 0.23840% |
| Any eligible ≤256 pairs | 50 | 50 | 8,960 | 256 | 8,960 | 12,071 | 0.15861% | 0.19597% |

These are alternative policies, each starting from the same 1.0 answers. A small additional rule closed the gap on this sample. It was motivated by line 1644, hence it is retrospective. The policies use only the original status, number of pairs and multiple mass groups. No archived prefix enters a fit or stopping rule. The exact first solver’s 32 rejected attempts survive in `trial01`. They are a separate development trial. Adding its cost to the QR policy would describe a different execution. The number of coefficients is a measure of proof length. It excludes reading the available features, forming the fitting matrix, QR, queries, seals and grading. [Per-row evidence](matched.csv) and [aggregate](comparison.json).

## 2. Frozen follow-up under the existing moment-table restriction

24 new value streams, 12 questions per stream with gain 16. All 288 inputs are distinct. A second order gives 576 physical calls. No previous answer or substitute was credited when assessing the new rule. Both rules kept 188 original vectors, replaced 100 and returned zero HOLDs. All 100 new corrections were closer and nearest. Median correction error fell from about 0.21745% to 0.16835%. Maximum correction error was bounded by 0.33028% for the previous policy and 0.22460% for this one. These numbers do not describe the errors of the 188 preserved answers. The wider 1.0 rule tried 7,255 terms and returned 6,551. The new rule tried and returned 43,008, including all original decisions. Previous peak 128, current peak 256.

One order only, three rotations, medians of total process time in seconds. Each size covers eight streams and 96 questions. The previous and new rules rebuild and seal the same stored bank. New preparation includes one QR per stream. All 216 stream and method results are tied by digest to the saved decisions and words. The full raw comparator uses the 1.0 accuracy check and matches the nearest words. Its timed path lacks the additional rounding-cell test. Sections 3 and 4 charge this check in every arm.

| Rows | Direct 1.0 | Wider 1.0 | Nearest 1.1 |
|---|---:|---:|---:|
| 128 | 0.172 | 2.572 | 3.700 |
| 256 | 0.325 | 4.636 | 5.626 |
| 512 | 0.626 | 9.555 | 8.128 |
| All | 1.142 | 16.138 | 17.409 |

The stored method is useful when the sealed bank already exists and a query cannot reread raw values. The base bank alone takes 6,748,560 bytes per stream before keys, codes and geometry. The largest floating QR input has 256 × 6,489 binary64 entries, another 13,289,472 bytes, plus libraries, factors and workspaces. The new proof uses the existing sum symbols and no extra value moments. There is no demonstrated compression from using this bank. Base release `rankcheck/README.md` documents recovery of value totals on observed inputs. [Benchmark](bench.py), [all samples](timing.json) and the [first nonrotated sweep](fresh/times.json).

## 3. Full-information scans with the same rounding proof

These scans consume every representative twice per query, once for the polynomial numerator and once for D64. Both use integer arithmetic. The ordinary LF33 frame keeps the full 41-byte base-33 value for every row. MW33 allows all masses, a complete partition with one representative per pair, one signed-unit symbol, and the physical ordinal for every key. For positive or signed weights $w$ the exact contraction is

$$
 m_i w_i V_i+m_j w_j V_j=(m_i w_i-m_j w_j)V_i + m_j w_j \delta_k.
$$

All masses are applied before differencing. A bound of $16\sum m_i|w_i|$ covers each packed representative lane before adding the signed correction. The signed width is checked using the scalar tables. The corrected output is checked by clearing the denominator, with the $16nE$ numerator radius and $nE$ denominator allowance. The same endpoint rounding test applies. Unmatched streams use ordinary frames. MW33 is a separate format. A reader that assumes equal within-pair mass cannot decode it safely without implementing this formula.

| Stream type | Ordinary bytes | Weighted bytes | Saving |
|---|---:|---:|---:|
| 128 paired rows | 6,056 | 3,624 | 40.16% |
| 256 paired rows | 12,072 | 7,208 | 40.29% |
| 512 paired rows | 24,104 | 14,376 | 40.36% |
| 24 original streams, mixed families | 316,800 | 274,240 | 13.43% |
| All 48 follow-up presentations | 675,712 | 403,328 | 40.31% |

Bytes include the 8-byte header, 32-byte digest, keys, masses, order, symbols and value packets. They exclude code, decoded memory, questions, results and filesystem overhead. The exact sizes are $40+47N$ for $N$ ordinary rows, and $40+28N$ for fully paired rows. Physical reversal was checked outside timing on 144 serialized representations. The two formats and the direct route agreed on all original and follow-up words. Nine malformed controls were rejected. All 129 symbol controls at masses 2 and 1,022 passed. An all-zero one-row input conservatively returned HOLD. The scan’s current interval cannot prove an exactly zero target under all uncertainties.

Same 288 questions as section 2, one order. Six method rotations including setup and common result digest. The cold table total charges fresh integer exponent and tangent grids once per pass. The preliminary warm result benefited from cached grid entries. Both are retained.

| Method | Cold setup s | Cold answers s | Cold total s | Warm total s |
|---|---:|---:|---:|---:|
| Direct memory | 0.264 | 0.442 | 0.708 | 0.675 |
| Ordinary LF33 | 0.442 | 0.467 | 0.929 | 0.830 |
| Paired MW33 | 0.440 | 0.360 | 0.822 | 0.760 |

Each column is a separate median. Encoding, hashing and verified decoding are included for LF33 and MW33. MW33 took 11.52% less total CPU time than LF33, and 16.02% more than direct memory, with cold scalar tables. The first attempt to select original inputs failed the population check because the label “first” also included 2,304 extension calls. Restricting to initial, plain and two_cell, then demanding 1,728 unique keys and an exact join, corrected that selection. No numerical code changed. [All results](scan_results.json), [cold](scan_cold.json), [warm](scan_timing.json).

## 4. More queries per prepared stream

The same 24 original-order streams got 72 new queries each, including all gains. The 1,728 calls correspond to **1,698 distinct numerical inputs**. Repetition is possible when the gain is zero. None matched the 288 high-gain inputs of section 2. Counted by call, 1,623 originals were retained and 105 corrected, all at gain 16. Every correction was independently nearest with maximum error below 0.20245%. There were no lost deliveries or refusals. This tests the full-information routes only. The row seeds were reused. Keep this cohort separate from Astra’s 1,728.

Median process seconds over four balanced rotations, all 24 streams together. Each prefix includes cold grid construction, state setup, packet work where applicable and all earlier answers. In-memory pairing sorts and pairs rows with no serialization. The method preserves access to all the values. These prefixes are nested, so they are statistically dependent.

| Queries per stream | Direct memory | Paired memory | Ordinary LF33 | Paired MW33 |
|---|---:|---:|---:|---:|
| 12 | 0.6537 | 0.6065 | 0.8012 | 0.7081 |
| 24 | 1.0338 | 0.8898 | 1.1806 | 0.9772 |
| 36 | 1.4047 | 1.1684 | 1.5568 | 1.2516 |
| 48 | 1.7845 | 1.4453 | 1.9151 | 1.5580 |
| 60 | 2.1632 | 1.7293 | 2.2940 | 1.8460 |
| 72 | 2.5268 | 2.0084 | 2.7338 | 2.1292 |

Paired memory took less time than direct memory in all four rotations at every sampled prefix. At 72 questions the reduction in median time was 20.51%. For the serialized MW33 route relative to direct memory the direction reversed between the 12- and 24-query samples in each rotation. Only these sample points were tested. [New questions and answers](reuse_pass/records.jsonl.gz), [independent grades](reuse_grades.json), [individual times](reuse_timing.json).

To repeat timings from the extracted supplement use new paths. The first requires NumPy and SciPy. The others use the standard library.

```bash
python3 -IB bench.py "$base" "$scratch/moment.json"
python3 -IBS scan_test.py "$base" --cold "$scratch/cold.json"
python3 -IBS reuse.py "$base" reuse_pass --time "$scratch/reuse.json"
```

All timings are specific to the interpreter, prepared inputs and shared processor. A single measured crossover cannot justify a production routing threshold. Keep the direct fallback and benchmark on new stream shapes before any integration.
