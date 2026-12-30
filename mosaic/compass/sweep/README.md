# Full Fold address sweep

The sweep directory contains two checks of eight existing Horizon Breakwater wires. The first starts the frozen Fold reader once per wire and calls its query path for every integer pair satisfying 1 ≤ |a| + |b| ≤ 16. The second searches the saved results for equal signed nearest vectors with different mathematical decisions and rechecks the adjacent pair against the raw rows.

## Reproduction

From the directory containing sweep.py, run with Python 3.11 or later, substituting the extracted, verified Desktop Horizon root for ../orig. The path ../kit must contain the pinned fold.py. The destination new must be absent.

    python3 -IBS sweep.py ../orig ../kit new --referee ../referee/referee.py
    python3 -IBS contrasts.py ../orig ../referee/referee.py new > new/contrasts.json
    cmp results/contrasts.json new/contrasts.json
    cmp results/summary.json new/summary.json

The summary commits to the uncompressed CSV so comparison is independent of zlib versions. Use --workers 1 to limit concurrency. No new seed or synthetic streams were introduced.

## Results

| Scope | Addresses | Accurate answers | Strict exclusions | Holds | Proved signed nearest |
|---|---:|---:|---:|---:|---:|
| Previously tested | 128 | 92 | 36 | 0 | 92 |
| Additional addresses on these wires | 4,224 | 4,188 | 36 | 0 | 4,188 |
| Total | 4,352 | 4,280 | 72 | 0 | 4,280 |

The referee recomputed the physical target intervals from the 2,048 rows of every wire separately for each query. It verified every returned BF16 vector with the inclusive squared-norm test and checked every exclusion against the best finite BF16 vector. All oracle calculations finished at 1,280 fractional bits. No assertion here depends on the estimated decimal distance to the threshold. The offline referee has a separate cost model.

Fold used 81,453,009 online query credits, peaking at 22,562 under a per-address cap of 24,576. Preparation added 230,736 credits. Charging the Fold standalone bank at 14,042 per wire gives 81,796,081 cold credits across all eight sweeps. A larger parent reader can have a different bank start, preparation or routing cost. Total logical reads were 107,610,185 bytes including 163,840 input bytes. Each visit counts a full 512-byte private record. ROM looks are counted by the reader. Packet lengths were 4,160 or 4,672 bytes. Host overhead, offline verification and physical traffic are separate from these charges.

## A limit on compressed evidence

One wire, break05, has identical signed nearest words 0000 0000 0004 0004 on two adjacent additional queries. The ratio of the nearest-vector error to the true norm differs from 1/10 by approximately −1.37813 × 10⁻¹⁵² at (−14, −1) and +3.84273 × 10⁻¹⁵³ at (−13, −1). The first is feasible and the second impossible. The exact endpoints in results/contrasts.json are integers in units of 10⁻²¹⁰.

On the additional addresses alone, eight groups keyed by wire and nearest signed words each include both outcomes. Any deterministic binary decision using only those keys has to misclassify at least 4 + 2 + 3 + 1 + 2 + 2 + 4 + 2 = 20 of the 52 members. Allowing abstention but requiring perfect soundness forces that key-only rule to abstain on all 52. This statement does not apply to a reader that also uses the address, a certified error margin or another witness.

All 72 exclusions were concentrated on one 31-address slice per Shoal wire. Every opposite query was feasible on the corresponding wire. All 2,176 Shelf addresses were feasible. These are post hoc properties of these eight streams. The sweep covers their complete finite query domains without establishing generalization to new wires.
