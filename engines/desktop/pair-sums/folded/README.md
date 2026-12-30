# Lossless paired comparator for the synthetic mixed study

**Exploratory, after release of all extension streams. Real V72 stays on HOLD.** This is a fully reversible representation. The query engine has the information content of every raw value. It reads the entire decoded representative set twice per retained-original query, once for the T30 numerator and once for the old D64 proposal. It scans the keys and corrections as well. Use it as a competitive raw-access baseline wherever complete input access is allowed.

## Result

All four paths reproduced the supplied `direct/raw_keep.jsonl` byte for byte after closing, rereading and hashing the generated records. The 2,381,208 bytes include the query key, all 64 original BF16 words, original decision, and all 64 delivered BF16 words. SHA-256 is `8e7fcb0f0c3169e0fe06ee04669c94a5d5619adcc1292eb9cfb78a9f795c39a1`. The 4,032 order-specific calls retained 3,844 original PASS results and replaced 188 original MISS results. No delivery was lost. All 4,032 also matched after reversing the input rows and reversing query order. Physical reconstruction preserved row order and multiplicity exactly.

The 56 streams include 24 with complete pair coverage, 32 ordinary, and multiple presentations of the same data. Counts of order-specific calls should never be interpreted as independent replications. This verifies equivalence to the Desktop baseline. The arithmetic gates are shared with that baseline. Independent attention truth is a separate test.

## At rest versus decoded

| Physical packet | Header + digest | Keys, masses and order | Values + correction bytes | Total |
|---|---:|---:|---:|---:|
| 512 ordinary rows | 40 B | 3,072 B | 20,992 B | 24,104 B |
| 512 rows, 256 pairs | 40 B | 3,584 B | 10,752 B | 14,376 B |
| All 56 packets, ordinary | 2,240 B | 138,624 B | 947,264 B | 1,088,128 B |
| All 56 with pairing | 2,240 B | 149,056 B | 738,624 B | 889,920 B |

The paired 512-row record saves 40.36% against the same radix-33 ordinary representation. The total saves 18.22% across the actual stream mix including repeated presentations. The base contains 23,104 physical rows with total mass 26,164. There are 5,216 folded pairs, 3,801 with nonzero corrections. Sizes include an external 32-byte SHA-256 pin per packet and exclude shared code, polynomial constants, query inputs, results and filesystem overhead. They are actual serialized packet lengths plus the pins.

The Python query engine decodes once, discards ordinal information and uses wide signed integers. For paired seed 23301 in original order the decoded value lanes alone occupy 212,992 logical bytes. The measured CPython object graph rooted at that query state was about 423,350 B, versus 634,406 B for ordinary radix and 926,063 B for `direct.Raw`. These approximate sizes deduplicate reachable objects within one state and exclude the shared tables. The extra shared table and combinatorial basis graphs measured 91,681 and 17,312 B. Counts exclude working temporaries, object allocator overhead, raw input and the original serialized frame. Keeping a packet for reversal requires retaining it separately. These figures measure retained Python objects only.

## Encoding and exact weighted sums

`fold33.py` encodes a little-endian `LF33` header with 16-bit row count n and 16-bit pair count p. Input has 1–512 integer rows and total mass 1–1,024. There are n key records, p sum bytes and n−p base-33 values. The first 2p keys are contiguous physical pairs. The remaining keys are singles. There is no separate pair-index table.

- Each small value coordinate in [−16,16] contributes one digit v+16, coordinate zero least significant. Since (33^64−1) has 323 bits, one representative uses 41 bytes. Reject a larger rank.
- Each axis triple in [−8,8] uses radix 17. For the 61-vector with L1 norm ≤4 encode each occurrence of coordinate j as 1+2j for a positive unit or 2+2j for a negative unit. Sort, pad on the left with zeros, and rank the four nondecreasing tokens t_i via Σ C(t_i+i,i+1) for i=0…3. Adding i makes the tokens strictly increasing in [0,125]. Thus there are at most C(126,4)=10,009,125 combinations. Reject conflicting signs at one coordinate. Combine this rank with the triple and (mass−1) in 46 bits. In pair mode include a nine-bit physical ordinal, yielding 55 bits. The two formats use six and seven bytes respectively. Ordinary mode preserves input order directly.
- Canonically sort by value, full key and mass, then use the same equal-mass pairing rule as Desktop's `scripts/bank.py`. Accept only pairs i,j with δ=V_i+V_j equal to zero or ±a coordinate unit. The correction byte is zero or 1…64 positive or 65…128 negative. Validate the inferred partner's changed coordinate. Distinct physical rows with equal keys remain distinct.
- The optional screen checks two disjoint six-coordinate windows for a complementary earlier window of the same mass. A valid δ changes at most one coordinate, so at least one entire window cancels. Failure to find any such window excludes all qualifying pairs. A hit only starts canonical matching. The screen avoided 32 searches and preserved every packet digest. Its separate false-positive control still triggered exact rejection.

For a pair of common mass m the contribution is exactly m(w_i−w_j)V_i + m w_j δ. The first term is accumulated into packed signed lanes and the second is added as a scalar correction after unpacking. Since |V|≤16, the packed per-coordinate absolute sum is bounded by 16 Σ m_i |w_i|. For the synthetic D64 query family, |u·a|≤32t and |8u·a+g d·b|≤768. The tables include every allowed T30 weight and base-polynomial projection. The old proposal's axis multiplier is bounded by 4(64·2^15)+8 max|tangent|. Let B be the resulting common maximum scalar magnitude. For total mass M the lane width is 1+bit_length(16 M B), at most 105 bits here. The run checks both signed sums against their lane limits before either contraction. All arithmetic uses Python integers. The main gate and strict 1/200 replacement gate use the existing Desktop routines in `scripts/compact.py` and `scripts/pair_sum.py`.

## Timings

Measurements ran on one CPU thread in the Cloud workspace. Sorted JSON lines include the entire old and new result. Setup charges input checks, optional screen, canonical sorting and pairing where attempted, packet encoding and hashing, verified decode and query-state preparation. `direct.Raw` uses its original in-memory setup without a serialization requirement. Import, synthetic generation, input-independent source inspection, temporary result file I/O, regression controls and comparison to the recorded answers are outside the timed sections. All attempts including any refusal would be counted. No in-corpus call was refused. A separate all-zero control reproduces the raw routine's conservative HOLD.

| Path | 56 streams, one CPU pass before shared setup | Shared setup | 432-call median with setup | Four paired streams with setup | Two ordinary streams with setup |
|---|---:|---:|---:|---:|---:|
| Original direct.Raw | 9.834 s | 36.21 ms | 1,230.56 ms | 842.81 ms | 435.19 ms |
| Ordinary radix | 7.747 s | 36.83 ms | 997.53 ms | 685.97 ms | 351.40 ms |
| Folded radix | 7.068 s | 36.83 ms | 842.43 ms | 522.54 ms | 365.82 ms |
| Screened folded radix | 6.916 s | 36.83 ms | 838.56 ms | 522.90 ms | 357.97 ms |

The six repeated runs rotate path order across the same six 72-call streams as `study/bench.py`. No warmups were discarded. Each med_total_plus_tables includes the separately measured common setup once, plus extra lookup preparation for radix arms. The repeated-series common setup was 47.39 ms, with 1.17 ms extra for radix paths. Each subgroup column charges its own standalone setup. Do not sum those columns. The script records per-phase CPU time and end-to-end wall time separately.

The fairest estimate of folding uses the equally optimized ordinary radix path, since both precompute scalar polynomial lookups, reuse old-output conversion, collapse sparse axis terms and use bounded lanes. Screened folding lowered the 432-call median with setup by **15.9%** on that paired-heavy selection. It cost **1.9% more** on the two unpaired streams. The small difference between the two folding variants is subject to shared-machine variability. Wider deployment should compare against a tuned native implementation and realistic access patterns. For partial pairs the extra ordinal byte per physical row can exceed value savings if n > 40p. The measured streams were all fully paired or entirely ordinary.

## Replay

The scripts use the Python standard library and the parent package's Desktop study modules. They read the pinned V2.2 polynomial file as data. No archived producer code or GPU is needed. From the package root use a fresh unused output directory and run

```bash
set -eo pipefail
python3 -IBS folded/controls.py | cmp - folded/controls.json
python3 -IBS folded/evaluation.py new-folded-run
cmp new-folded-run/qualification.json folded/qualification.json
python3 -IBS folded/repeat.py
```

The default paths are `sources/v22/poly.json`, `receipts/extension.json` and `direct/raw_keep.jsonl`. To point to another extracted source tree, give `controls.py` and `repeat.py` its path as the first argument. The evaluation script takes `--source`, `--seeds` and `--reference`. It requires a fresh destination and retains all generated records on discrepancy. The historical timing files are `timing_all.json` and `timing_six.json`. Only the functional receipts are deterministic.

`controls.json` covers 4,913 small axis triples, every sum byte, 387 direct integer endpoint comparisons, partial pairing, unequal-mass fallback, a failed screen candidate, the conservative refusal and 22 malformed cases. The deterministic controls and complete qualification reproduced byte for byte on CPython 3.12.14 and 3.13.5.

