# Conditional record for exact physical values

**Post hoc diagnostic, additional to the frozen 64-byte experiment.** The 142 cases here were all visible before design. The previous [reserved result](../limits/final64/summary.json) remains 24 deliveries and 12 refusals on 36 calls. A different record can reuse information already present in the three- or four-bit coordinate table. On those same 36 calls it supported all 36 answers. There was no change to the main receiver, the 64-byte allowance, the old study or either tolerance.

| Seen cases | Earlier deliveries | Here | Extra bytes per stream here | Max error of changed vectors, upper |
|---|---:|---:|---:|---:|
| Original controls | 34 | 34 | 3–14 | 0.12951% |
| Varying width | 36 | 36 | 3–9 | 0.23855% |
| Several directions | 36 | 36 | 3–6 | 0.24551% |
| Former reserved test | 24 | 36 | 3–19 | 0.22495% |

All 130 prior deliveries match in all 64 words. Of 142 results, six accurate originals remained untouched and 136 strict misses were replaced. The twelve additional answers had at most **0.222300%** error. Independent scoring used the dense outward intervals in `independent/oracle.py`. New answers also matched the previous uncapped result. The normalized 10% test is unchanged and each replacement must pass the 0.5% test as well.

For the former reserved test the original required lengths were 8–170 bytes. The four oversized streams needed 82, 74, 114 and 170 bytes. They now use 9, 4, 11 and 19 bytes. The 12 streams already had 132–1,056 bytes each of representative codes and pair sums, in addition to keys, weights, covariance, the D64 bank and other metadata. The 77 extra bytes across those streams depend on all this state. This is full-information recovery, and a query may scan every decoded row. Never count this as a low-rank certificate.

## What the record stores

For each representative keep its existing 64 bin indices. Paired records store only the first member this way. Group identical code words in first-appearance order and sort their row indices. The original order of the sealed state is lexicographic by value, key and mass. Within each group equal exact vectors are therefore contiguous. Tag 5 denotes one vector per code. Tag 6 adds the count and locations of changes between vectors among the within-group gaps. These changes handle collisions of different values in the same bin.

With `b` bits, put `h = 32 >> b`. Every noncentral bin has exactly `h` possible signed values. The central bin holds zero and the integers from 1 to `h`. For one vector from each run, let `M` count the noncentral coordinates and `N` the central coordinates. If `k` central entries are positive, there are exactly

```
choose(N,k) × h^(M+k)
```

candidate assignments before order and sum checks. Store the count `k`, the rank of its subset, and the low digits of all nonzero entries. For increasing zero-based positions i₁,…,iₖ the rank is the sum of choose(iⱼ,j) for j from 1 through k. The largest position partitions the subsets into successive intervals of these ranks by Pascal’s identity. Repeatedly choosing the largest position whose term fits and subtracting that term inverts the map. The run-cut mask uses the same ranking. Exhaustive checks covered all 8,191 subsets up through 12 positions.

Counts use the existing minimal unsigned variable-length format. Each rank is fixed-width little endian using the smallest whole byte count for its range. The positive rank occupies the high part of the combined rank and digits. Thus all sizes include the tag, counts, ranks and padding. Reconstruct other members from their signed sum bytes and aggregate using the exact masses. The encoder checks equality to all original sorted physical values for the new formats. It selects the shorter eligible record, with ties going to the previous dictionary. The old dictionary won four cases, tag 5 won 62 and tag 6 won four. A single zero byte declares no capacity when neither representation fits. A 248-coordinate example took 64 bytes. Adding just one visible coordinate required 65 bytes and correctly disabled the option.

## Bind the source at preparation

**The state and a well-formed packet alone do not validate a declaration.** The true inputs must be available at trusted preparation. Recompute the base with `lantern.seal`, derive the frame with `reuse.seal` and bind the original input, base state, frame and version together. For a received frame, rerun `reuse.verify` against that source and state before use. The helper assumes a trusted base. Only after a prior HOLD should `reuse.answer` use this additional information. Keep HOLD if the preparation evidence is missing.

A final-bit change on each of the 70 packets was rejected by rederivation every time. In 33 examples a changed record would still parse with the same weighted total but different key totals. Another 330 malformed frames failed decoding. On the five [opposite pairs](../limitscheck/README.md), even the entire mathematical summary agrees. The two eight-byte records differ. Swapping them without source checks would produce **more than 200% error on all ten directed comparisons**. Source checks rejected all ten. See [the direct comparison](pairing.json).

## CPU cost and replay

The timings below are incremental process times in milliseconds on a shared Cloud CPU, CPython 3.12.14. The [balanced benchmark](bench.json) ran every order of the three methods twice per stream, with warm caches. Each round covered the same 70 streams and 142 calls. Preparation includes deriving the extra record or weighted key table, with representative validation when used. Calls include decoding when needed and the fallback decision. All approaches start from the same prepared base and prior decisions. These measurements exclude base preparation, original search, file writes and independent checking.

| Option | Prep median | Calls median | Total median | Range | Deliveries |
|---|---:|---:|---:|---:|---:|
| Earlier dictionary | 62.71 | 98.92 | 161.75 | 157.80–165.95 | 130 |
| Conditional plus dictionary | 89.12 | 123.27 | 211.22 | 208.46–217.73 | 142 |
| Complete weighted key totals | 14.24 | 85.85 | 100.11 | 98.29–102.57 | 142 |

The complete table was fastest. For a 16-bit signed integer per lane it would take 128 bytes per key, or 256–8,192 additional bytes per stream here. These sizes describe serialized information, excluding Python objects. The earlier two-method [pilot](timing.json) showed wider process-time variation and is retained separately. No GPU or deployment conclusion follows.

From the package root, using only the Python standard library, run

```sh
(cd condition && sha256sum -c --strict FROZEN.sha256)
python3 -IBS condition/audit.py
python3 -IBS condition/pairing.py | cmp - condition/pairing.json
```

CPython 3.12.14 and 3.13.5 agreed on these replays. Use `python3 -IBS condition/bench.py` for a new timing run. Timing values vary. [Individual outputs](rows.json), [stream packets](packets.json), [controls](controls.json) and [summary](summary.json) are included. Repeated query identifiers in the older controls require the stream index or the underlying input as well.
