# Independent Trim32S review

The [proposed sparse encoding](../trim_s/SPEC.md) is invertible to the previous Trim32 packet. Under the stated full-budget rules the guarded schedule preserves every conclusive earlier vote and each actual delivered word. I built an independent validator and row-wise fixtures from the contracts and previous offline checks, without reading the new producer's code or scores.

## Reproduction

From this directory on the recorded Linux x86-64 host with CPython 3.12.14, run

    taskset -c 0 nice -n 19 python3 -IBS check.py --full

The core command without --full verifies the nested manifests and regenerates [the physical checks](physical.json) and [the separate precision proof](extra_first.json). The full run adds all ten regression groups. One CPU was used, with no GPU or external calls. Host timings are diagnostic only.

[slim_ref.py](slim_ref.py) exposes layout(raw, packet, rom), original(packet), verify_rom(rom), unpaired(rom), vote(*box) and guard(boxes). The layout maps each query to its sequence of boxes in increasing precision. The first is the Port32 box, with all applicable refinements in order and no duplicates. Guard returns the first index for the guarded schedule. Only a YES vote delivers words. A budget stop must be enforced by the metered caller.

Both supplied ROM formats are validated. For the paired format the checker recovers each positive and negative floor from the sum and difference by exact division by two. It checks the full index, order, padding and increment, reconstructs the ordinary rank table with its exact zero exponent and checks all entries with the prior integer reference. Use the actual ROM identifier and digest for transport and binding.

## Inverse and decisions

In sparse mode the two maps consume \(\lceil U/8\rceil\) bytes each. The count of omitted unit magnitudes determines the exact length of the remaining 17-bit fields. There is one sign for each original code, including codes with unit magnitude. The decoder checks unused bits and rejects an explicitly stored unit magnitude. It interleaves the recovered fields by active lane and restores the former byte padding per ordinary address. In ordinary mode it counts the unit magnitudes to recompute the hypothetical sparse length.

For each layout compute the largest admissible gain by trying 15 down to 1 and pricing the actual lengths including the length table. The sparse flag must equal the strict comparison of the two gains. On a tie including zero the original packet is mandatory. If the sparse mode wins, signed floor division by \(256^{d_1-d_0}\) recovers the previous integer at every marked lane. Reconstitute the previous length table or the full-width field when \(d_0=0\). The old [Trim32 checker](../trim_safety/trim_ref.py) then validates that complete packet against the raw data. The sparse extension is checked using an independent recomputation of the direct floor. All precisions remain within the [Trim32 arithmetic bounds](../trim_safety/README.md).

Write \(x=X/2^F\), \(x'=X'/2^{F+h}\) for a coarse and finer center. Matching prefixes imply \(0\le x'-x\le(1-2^{-h})2^{-F}\). Put \(r=2^{1-F}\) and \(r'=r2^{-h}\). Then \(|x'-x|\le r-r'\) in each active lane. The fine box is a subset. Masked lanes remain exact zeros.

All possible midpoints on the marked range are half-integers in least BF16 units. A coarse center that is not a midpoint cannot reach or cross one through refinement, because that midpoint lies on the coarse grid and \(x'<x+2^{-F}\). If no lane is at a midpoint the rounded vector stays fixed. A positive test on all coarse corners passes throughout the coarse box by coordinatewise convexity, hence on the fine corners. Distance to a fixed grid is 1-Lipschitz. Subtracting the smaller radius therefore cannot decrease the lower distance estimate. The coordinate magnitude bound cannot increase. Both exclusion rules survive.

A base midpoint can matter. At \((2.5,10,0,0)\) nearest-even picks the first-coordinate word 2. A strictly positive extra digit near this center gives word 3. Both can easily pass the norm gate. Skipping the original decisive vote would still change delivered data. The specified guard uses the sequential path for either midpoint parity. The proof concerns a full arithmetic budget. Additional guard arithmetic can change outcomes when the caller caps a query earlier.

## Evidence

Each of 23 selected physical controls was scored at all 32 queries. Thirteen streams used the sparse wire. Both ROM types gave identical boxes. Exact outward Taylor intervals checked 852 available boxes and 3,408 coordinates. The sequential and guarded schedules both gave 569 deliveries, 167 strict exclusions and no remaining holds. They made 738 and 736 gate calls respectively. These counts exclude the cost of checking the guard itself. This is a control suite with earlier witnesses and masked variants. No population frequency or speed claim follows.

[test_slim.py](test_slim.py) checks all 133 structural geometries and all possible unit counts with two synthetic marked patterns, signed examples, both ROMs, lengths, forbidden flag choices, midpoint preservation, threshold cases and corrupted inputs. Every one of the 4,096 individual bit flips of the first collision record was rejected. The [initial test](test_initial.py) and [failure log](first.log) preserve an assumption error in my test. It expected unused magnitude bits on a byte-aligned example. The corrected test checks that alignment, then uses the collision's 969 magnitude bits to exercise the seven unused bits. [All ten corrected groups passed](corrected.log). The reader code did not change.

See [the separate extra-byte note](EXTRA_BYTE.md) for a possible later precision extension. No extra byte is used by this Trim32S reader.
