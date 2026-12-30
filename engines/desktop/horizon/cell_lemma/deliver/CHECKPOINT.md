# Cell audit 1 • independent continuation note

**Completed in Codex Cloud, Linux x86-64.** This is an offline, single-CPU mathematical side study for Horizon. Neither held-out panel was consulted. The prior protocol, center decision code, numerics audit and referee example supplied the contract and starting points. The two-coordinate equality example is lifted to four coordinates with credit to the earlier Lantern referee. The proofs and finite checker in this directory are independent work.

## Replay

Use a POSIX shell in this directory. The checker itself needs only Python standard library support, tested on CPython 3.12.14 and 3.13.5. The commands below show the exact CPU placement and priority used on this executor.

~~~bash
set -eo pipefail
sha256sum -c SHA256SUMS
taskset -c 0 nice -n 19 python3 -IBS audit.py | cmp - receipt.json
taskset -c 0 nice -n 19 /usr/bin/python3.13 -IBS audit.py | cmp - receipt.json
~~~

All comparisons passed. The receipt has SHA-256 `0c4588da9b8e088968242de40803526c26170341f139963d1faa9fa557f0b2ef`. It records 21 distinct legal synthetic wire digests, 26 gate checks, both exact enclosure methods and cell counts. There is no randomness. Its coordinate boxes have denominator (2^{160}) and gate boxes have denominator (2^{320}). To materialize the synthetic inputs, add `--wires NEW_DIR` to the checker in a writable working copy. The destination must be fresh. The default replay works entirely in memory.

## Findings and cautions

* For nonzero targets in this model, nearest BF16 never lands exactly on the 10% relative boundary. Arbitrary deliveries can do so, even on varying inputs. Preserve inclusive acceptance.
* A signed word pattern by itself cannot settle any of the 91,664 nonzero mixed patterns. Both outcomes occur physically for every such pattern. This is a construction using 32 verified templates and independent lane choices.
* The five proposed peak regions have eight movable edges. Every edge has an exact physical counterexample one step out on both the 5-bit and 32-bit grids. The tail and tiny constants can be evaluated separately from the extra intervals. Center error, actual rounding, zero status and sign obligations remain independent prerequisites as explained in PROOF.md.
* During exploratory construction, a floating search used inconsistent summation orders when reconstructing one sparse shift tuple. Repeating the lookup with the same order recovered the tuple. The first underflow fixture reused a prior count table and failed the tick-range check at −500. The corrected fixture binds its own counts and checks the round trip. Only integer arithmetic and explicit final fixture coefficients enter the replay. No negative gate results were filtered out.

## Next test

Freeze a separately named reader before measuring any policy change. Compare replacing only the peak constants with adding the extra intervals. Charge every comparison and word operation, retain all prior deliveries and refusals per row, and distinguish true-nearest output, delivered accuracy and impossibility. The present result gives no throughput or model conclusion. Real V72 remains on HOLD.
