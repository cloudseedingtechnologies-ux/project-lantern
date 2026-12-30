# Retrospective motif repair

The frozen arithmetic is sound on the stated inputs. The search is incomplete even for its own accepted stencils. These are exploratory public controls. No project draw or stored output enters the tests.

## Scope and invariants

The standalone helpers do not check the input mode. If this is exclusively a dense fallback repair, guard the calling path with `base[0] == 3` and retain the original policy on failure. Use the original grouped counts for the mass and P for the zero flags. Keep the final admission and identity checks. A moment root supplies a direction to try and does not establish exact cancellation of the full polynomial.

For a primitive ray (i,j), the prescribed tangent is (j,−i) when j>0 and (−j,i) otherwise. Its dot product with the ray is zero. It is strictly positive in lexicographic order in both cases, including the two axes. Write Z for the product of the binomials 1−X^uY^v. Since all the exponents (u,v) are lexicographically positive, the lowest and highest monomials are unique subset sums. Their exponents are (0,0) and Σ(u,v), with coefficients +1 and (−1)^r for r factors. Multiplying the anchor value by that endpoint coefficient is exact division. This sign matters for reverse scans of odd products.

Every shifted copy lies in the tested box, since its coordinates are bounded by the sums of positive and negative segment components. In particular the stored origin itself is a legal key. The dilation limit ensures the signed segment components fit one byte and the coordinate widths fit 256. The current origin and dilation are uniquely determined by the selected anchor. A peel removes the anchor exactly. Every other changed key lies strictly beyond it in the scan order, so a frozen residual point is never revisited and a fixed dilation cannot overwrite an earlier translation.

Maintain P = frozen residual + unvisited residual + sum of the recorded shifted copies. A failed placement merely transfers an unvisited point to the frozen part. Subtracting a winning copy from the unvisited part while recording it preserves the identity. If H points agree exactly and M are missing, support falls by H−M. Every mismatched occupied coefficient remains nonzero. Strict majority gives H−M≥2H−|Z|≥1. The early exit during counting only fires when even all remaining exact agreements cannot win. The volume counter tracks both residual parts, including points transferred to the frozen part. End-of-scan residual selection and merging equal factor tuples preserve the identity by linearity.

## Packed schedule and guards

The practical changes below apply to a bounded implementation. Python's unlimited integers and dictionaries already implement the post-update volume test safely.

1. Before modifying a stencil, compute all final channel volumes in signed 32-bit arithmetic. With B=2^18 and the stencil absolute sum ≤4,096, partial and final volumes are at most 4,097B<2^31. Check the completed volumes against B before packing updated values into signed 20-bit fields. A large intermediate running volume alone is insufficient for rejection, since later matched points can reduce it.
2. Remove matching points and replace mismatches before inserting missing points. A mask of 192 bits records the latter. A physical full-table control would require 2,066 live points in the sequential write order. The two-pass transaction ends at 2,046 and never exceeds 2,048. A second control would change the channel volume from 255,360 to 269,952. The packed front end rejects it without any coefficient change.
3. Reuse the 28,672-byte grouped array for a frozen prefix, the remaining points, a descending stack of undo records and the original count-only keys. A descriptor uses 18 origin bits, three dilation bits and four signed 20-bit values, hence 101 bits in one 14-byte slot. Strict support decrease pays for each pushed descriptor. Inverse replay pops the record first, restoring the previous valid support size and volume. Use sorted unary counts for all original keys, exactly 2,048 bits including one terminator per key. After undo, merge the sorted active and count-only keys to restore the exact grouped image. This also permits reverse trials or fallback without another source read.
4. The separate 28,672-byte division array and 8,192 auxiliary bytes remain available to the residual selector. While constructing the stencil, the previous 192 terms give at most 384 tentative terms before the cap check. Signed ten-bit coordinates suffice even for 22 segments of magnitude 16 and a signed 15-bit coefficient covers a tentative absolute sum of 8,192. Five bytes per term and 44 bytes for segments suffice. The previous and tentative arrays together take at most 2,924 auxiliary bytes.
5. In the 15,872-byte mutable packet, the prior grouped selector's rank-one runs occupy at most 11,488 bytes. Even retaining the 2,610-byte mass, 20-byte direction mask, 1,004-byte accepted stencil plus segments and 256-byte count stream brings the total to 15,378 bytes. For each of the at most eight dilations, the undo records already yield a translation-sorted sequence by reading in the appropriate order. Merge these with the selected residual payload in the released division array. Do the signed additions and final volume tests before packing. Compare candidates by score and replay the winner, keeping forward priority on ties. If needed the original grouped state can reconstruct the base after both trials.

`stack.py` implements the packed front end and undo on the previous grouped arena, using the same 65,536 logical scratch bytes. The tests exercise the residual whole-vector branch with the stack and counts live. The general residual merge and winner replay above are a storage schedule. The unbounded dictionary expansion in the reference guard does not establish a scratch bound. For bounded sealing, the sequential exact identities and reversible stack provide a construction proof. Independent complete re-expansion is appropriate as an offline audit. The Python harness makes snapshots outside logical memory and is not a process-memory benchmark.

## Explicit missed admissible packets

Use the six tangent vectors (0,1), (1,0), (9,−2), (9,−1), (9,1), (9,2). Let H be a sum of separated vertical translations with coefficients alternating 1 and 2. Put

    P = Z · (1+X+⋯+X^8) · H + X^54 Y^60 · (1−X^9 Y^5)^7.

All coefficients are in the first value channel. The horizontal factor of Z telescopes to 1−X^9 in the first term. Every active x is a multiple of nine. The initial homogeneous part has degree six with exactly the six expected roots, since H has positive sum and the added difference has higher order. The actual 40-point stencil has equal numbers of points with x residues zero and one modulo nine. A translation and any admitted dilation h from one through six leave two distinct, equally sized residue classes. At most half the points can agree. This persists after freezing any prefix, in either orientation.

The resulting 408-active-key mode-3 control misses all 902 forward and 1,411 reverse trials. Explicitly storing the original six-factor stencil at the overlapping translations and the small residual as a second product gives a verified 5,636-byte packet at component quote 9,236. Adding the tangent (9,4) and raising the perturbation order to eight gives a 401-key odd counterpart. That search also misses an admissible 4,353-byte packet at quote 5,911. The corresponding separated controls, including a dilation-two case, succeed in both orders. Subset expansion independently checked the small synthetic identities.

The obstruction is cancellation among neighboring copies. A possible later experiment is to recognize a short consecutive run along one tangent and try replacing just that factor by its longer stride. This control needs stride nine in one factor only. Merely switching scan order or lowering a global dilation cap cannot recover it.

## Replay

Run from the project root on one CPU. The original checks used isolated CPython 3.12.14 on Linux CPU 3. They matched all ten frozen forward/reverse scan counters and restored all original grouped records byte for byte.

```sh
umask 077
export TMPDIR="$PWD/stamp_review"
taskset -c 3 python3 -IBS stamp_review/checks.py > "$TMPDIR/replay.json"
cmp stamp_review/results.json "$TMPDIR/replay.json"
(cd stamp_review && sha256sum -c SHA256SUMS)
```
