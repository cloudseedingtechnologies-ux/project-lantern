# Fresh challenge protection sets

Run `python3 -IBS new.py` here. Frozen v3.4 sources are read-only. This tests the historical scheduling policy on the new workloads before any comparison with the v3.5 candidate. The independent reconstruction uses the same admission and cache logic as replay.py. It first joins all 192 original rows by schedule, since their physical order differs from the independent emitter. The first preflight attempted an order-only join and stopped before touching any new panels. The corrected keyed comparison matches every original ledger, charge field included in new-bridges.csv and target membership.

There are 576 fresh policy evaluations, 48 policies × four traces × three new panels. Each CSV uses the column definitions in README.md. The filename fixes the panel. Source IDs, signed query order and identity tags are checked against the fresh sibling folder. Never supply these outputs as inputs to the candidate scheduler.

| Trace | Flat YES | Mixed YES | Both | Either | Push union | All policies | Feasible | Beyond all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Regular | 9,111 | 9,111 | 9,111 | 9,111 | 9,111 | 9,111 | 9,111 | 0 |
| Fast | 4,796 | 6,122 | 3,275 | 7,643 | 9,111 | 9,111 | 9,111 | 0 |
| Flood | 2,512 | 3,203 | 1,043 | 4,672 | 7,606 | 7,722 | 9,111 | 1,389 |
| Hot | 7,805 | 9,033 | 7,694 | 9,144 | 9,187 | 9,187 | 9,187 | 0 |

Only flood has a deficit beyond the full historical policy union. The three panels leave 518, 360 and 511 such feasible offers and 4, 2 and 5 exclusions. These are additional service opportunities under a new timing test. All underlying feasible answers are already covered by the regular traces. The original timing reference is kept for every offer. The four trace families reuse related inputs and do not supply independent statistical trials.
