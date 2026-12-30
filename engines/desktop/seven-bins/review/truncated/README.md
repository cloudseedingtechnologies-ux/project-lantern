# Offline low-bit frame study

**Result.** Both new lossless layouts retain the existing **16,445-byte** size. The single-rank version reduces the largest rank from 69,434 to 3,916 bits. The split version reduces it to **2,187 bits**. Its largest offset chunk is 2,224 bits. Both preserve every mass, signed numerator, count and status in the validated algebraic envelope.

The [proof and wire layout](PROOF.md) explain the count cutovers, partial sums, rank bounds and scratch limitations. [The implementation](truncated.py) uses an external format contract. Neither new variant is interchangeable with Full, even though all three files have equal length. Preserve the variant name and verify an external digest. The codec cannot detect an alteration into another valid state.

## Cost on this Cloud executor

Process CPU milliseconds for a complete collection. Each entry sums the median of three measurements per state. Source validation and reconstruction of synthetic fixtures took place outside the timed calls. Both codec calls include their usual frame and envelope checks.

| Codec | Bytes | Pack 19 | Unpack 19 | Pack 31 | Unpack 31 |
|---|---:|---:|---:|---:|---:|
| Original Full composition | 16,445 | 6,070.83 | 9,990.97 | 10,947.47 | 17,913.16 |
| Single rank | 16,445 | 112.70 | 132.96 | 87.18 | 107.50 |
| Split ranks | 16,445 | 45.17 | 62.97 | 41.86 | 61.33 |
| Mixed | 16,457 | 8.41 | 12.34 | 10.36 | 14.86 |
| Shift | 16,505 | 6.22 | 8.05 | 8.43 | 10.62 |

For the 19 original frames, combined CPU time for Full divided by Split was **148.5**. On the 31 added examples it was **279.7**. The second collection emphasizes boundary cases with repeated high digits, a favorable case for the adjacent-binomial shortcut. Mixed and Shift were still much faster. Choose Split when whole-byte size is decisive. If 12 additional bytes per frame are acceptable, Mixed is the faster measured alternative at that size.

[All timings and allocation samples](timing.json) are from CPython 3.12.14, pinned to logical CPU 1, three batches with method order rotated per frame. This was a shared Cloud executor. The measurements concern serialization only. No model, query or throughput conclusion follows. The dense original frame at count 65,536 used peak traced allocations of 48,136 and 44,748 bytes for Split pack and unpack, compared with 122,380 and 135,716 for Full. These are warmed Python allocation samples, excluding existing input and including returned objects. They do not bound simultaneous working storage.

## Checks and replay

The original 19 frames reproduced the expected aggregate Full SHA-256 `8608616aeacd35c5a5740634a82460b3d0cfdfe280a8614d5bc7fa6d64548a84`. The [fixture builder](fixtures.py) uses the original deterministic recipe and a separate BF16 word reducer. It also adds 31 frames spanning both header cutovers, central and outer splits, mass residues, permutation extremes and signed offsets.

The [independent check](check.py) compares both new formats byte-for-byte against a direct specification using unrestricted integers. It checks all 65,537 count codes, 389,254 split points at the six class maxima, 3,424 small ranks, 3,632 search endpoints twice including deliberately poor hints, and 17 negative controls. Six cases additionally substitute an explicit bounded binomial recurrence. The [deterministic receipt](receipt.json) is independent of timing and host affinity.

From the package root with Python 3.12 or 3.13 and the standard library, run

```sh
python3 -IBS review/truncated/check.py
python3 -IBS review/truncated/measure.py
```

The second command repeats the slower Full baseline and prints variable samples. For a controlled trial, optionally prefix the command with `taskset -c` and a permitted CPU number on Linux. The runner observes affinity and never alters it. The recorded trial used the original core-1 runner. A subsequent portability edit removed that runner’s hardcoded affinity check and made the CPU field observational. The codec and timing loop are unchanged.

The proof bounds explicitly scheduled integer operations for Split. The standard library may allocate larger temporaries internally. No native fixed-width kernel, online update or in-place implementation was evaluated.
