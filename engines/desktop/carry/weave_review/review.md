# Independent grouped-frame review

## What the grouped input determines

Fix the count and four signed sums at every key, including keys whose four sums vanish. All four grouped policies then produce identical packets across physical repartitions and row permutations, for a fixed policy. Sums determine the active polynomial P. Counts determine the mass field, key cutoff and the multiplicities used by direct fallback. Ordering of arithmetic summands is irrelevant for exact integers. The hull, candidate strides, sorted factor tuples, score tie order, point serialization and frequency tie order depend on these grouped values alone.

There is one subtle order issue. The list of projected line sums can arrive in any order. The independent witness rows retained by elimination can change, but span the same subspace. Extending with coordinate axes in a fixed order selects the same additional axes. For each added axis the covector vanishing on the original span and the other added axes has a unique rational direction. Taking a primitive representative with positive first nonzero entry removes scale and sign. Thus the normals, ranking and final synthesis frame do not depend on those witness rows. The elimination scan must skip zero vectors, as its production callers do.

The 400-key control redistributes every vector over two physical rows and reverses order. The full packets and counters agree for each grouped policy. The earlier physical-color Early builder switches between modes 4 and 3 on this pair. Moving zero rows to distinct keys preserves the signed polynomial and changes a separate grouped example from mode 1 to 4. Count invariance matters.

## Coordinates, divisibility and limitations

For a nonsingular synthesis matrix F with rows vᵢ, let uᵢ be the primitive cofactor row. Cofactor expansion gives uᵢ·vⱼ=0 for i≠j and dᵢ=uᵢ·vᵢ≠0. Every rational row z has the unique decomposition Σᵢ vᵢ(uᵢ·z)/dᵢ. The code requires exact integer quotients and a per-slab volume bound. Orthogonality of the vᵢ is unnecessary. A nonsingular frame need not represent all integer vectors with integral coordinates.

For a primitive displacement (u,v), keys on an integer line uy−vx=t differ by integer multiples of (u,v). A projected scalar polynomial has zero sum on each line precisely when it is divisible by 1−X^u Y^v over integer Laurent polynomials. Prefix sums along each line construct the quotient. A covector from the projected nullspace therefore gives a divisible scalar. If the selected frame is admitted, its corresponding integral coordinate inherits zero line sums. This conclusion does not guarantee the quotient meets the size or volume limits. For a nonprimitive step, every residue class must pass separately. The complete query zero mask is computed on P, preserving cancellations across slabs. It is separate from the twelve directions used to propose frames.

Hand-constructed controls establish the following limits.

* The nonorthogonal pair (1,1), (1,3), completed by the other axes, has absolute determinant two. Projected second differences separate exactly. An extra mixed difference multiplied by (1,0) leaves the null frame unchanged and introduces coordinates 3/2 and −1/2. The integral test refuses it.
* The two quotient volumes 200,005 and 200,005 each pass. Their common horizontal factor merges them to volume 400,010 in the first channel. Reconstruction at every key is exact, but the merged packet correctly fails admission.
* The 2,200 early cutoff selects quote 1,958 while an available grouped candidate costs 1,326. A 576-key second-difference example succeeds via the null frame at 7,672 bytes and quote 14,136. The 432-key first-difference variant fails the preliminary first-moment screen and uses Ladder. Directly exercising its existing null frame yields exact reconstruction at 7,358 bytes and quote 13,226. These are component quotes. They measure neither final query charges nor run time.

## Logical packed sealing schedule

The demonstration assumes the stated separately resident 20,480-byte source, 31 mutable 512-byte packet slots and read-only ROM. It reads source rows once, forms 14-byte grouped bins, then uses only the bins. It replays the winning recipe internally before committing the packet. No query or ROM lookup is needed during this arithmetic. The accounting concerns a packed implementation. The Python reference and the test harness allocate interpreter objects and snapshots outside this model.

| Mutable scratch | Bytes | Use |
|---|---:|---|
| Grouped bins | 28,672 | 2,048 × 14 bytes with two 9-bit key coordinates, 12-bit count and four signed 20-bit sums |
| Work array | 28,672 | Occupied points and in-place division, reused for direction counts, line sums, moments and merged output |
| Auxiliary array | 8,192 | Hull edges, index stack, factor list, direction labels, run pointers and arithmetic |
| Total | 65,536 | Plus 15,872 bytes of mutable packet space |

In the auxiliary array 3,072 bytes hold 1,024 raw hull edges. A disjoint 2,050 bytes suffice for the monotone chain and then 512 paired directions. The convex lattice perimeter in coordinate steps is at most twice the two widths added together, hence at most 1,024. A single monotone chain is monotone in x and has at most two monotone y pieces. Its stack fits even with an extra point. Factor steps occupy 96 bytes, color labels 960 and run pointers 384. The first 6,564 bytes include alignment. The remaining 1,628 suffice for the current and winning frames, at most three small seen frames, scalar products, running signed sums and sort temporaries. Large matrix arithmetic is a different phase that can reuse the hull region. A frequency row table takes at most 24,576 work bytes. The projected-line phase needs 1,025 × 10 plus 36 × 33 bytes, with small fixed index lists.

Each retained rank-one run stores its primitive channel direction once and a signed 20-bit scalar with an 18-bit point in five bytes. Prefix division preserves the primitive integer multiple. Among color groups the count of points plus twice the number of segments never exceeds 2,048, by the strict saving test. Thus 96 headers of 13 bytes plus the scalar terms and segments fit in 11,488 packet bytes. This maximum occurred on the public 2,048-key control. A frame has at most four runs. At any given factor tuple, distinct frame rows are linearly independent. A nonzero scalar at a point in one run cannot disappear during merging. Consequently any retained run exceeding 386 points proves the packet cannot fit, by 32+2610+15+13m≤7680. Remaining reductions can still be counted. Four surviving runs with 48 segments each use at most 4(13+96+5·386)=8,156 packet bytes. This argument does not apply to arbitrary color groups, so their full runs are preserved.

Merge sorted runs by factor tuple and point, combining the signed values before testing volume. A canceled group contributes no header. The free work array receives up to 5,038 payload bytes. Record only the best recipe and score. Recompute that recipe once, write the final header and payload, reuse the work array for exact mass moments, and clear the packet tail. Whole-vector mode can stream directly into the packet. Fallback reuses the same bins and division array, with one degree of rounded moment fields at a time. Its candidate search uses all necessary hull directions, extending the primitive range only when an early nonzero homogeneous moment exists.

### Width checks

* Put B=2^18. Signed 20 bits cover ±B. A mixed-radix line sum of four channels has absolute value below 2^79. A merged coefficient from 96 groups has absolute value ≤96B<2^25. Test it before packing. Signed 32 bits cover intermediate support products and first moments.
* Projected line sums have entries bounded by B. Each normal obtained from the completed line basis is bounded by 6B³<2^57, by the three-row cofactor formula. The next frame's raw cofactors are below 2^174 and determinant below 2^233. During elimination, a bound L grows to at most 2L² before normalization at each pivot. Starting from 2^57 gives exponents 115, 231 and 463 in the three possible elimination steps. Signed 512-bit arithmetic suffices. A synthesized row beyond B is refused before any further use. Even the provisional quotient-volume product for an accepted-size frame fits 128 signed bits.
* A total-degree-22 mass moment is bounded by 2^165, and a value moment by 2^172. Signed 176-bit fields suffice. The grouped mass pass keeps 276 fields, or 6,072 bytes. The fallback pass keeps at most 115 fields, or 2,530 bytes. All shifts follow exact summation. Byte-array sorting requires copying the saved record. A view into overwritten bytes would corrupt the sort.

## Replay

The controls ran on Linux CPU 3 using isolated CPython 3.12.14. The independent packed path reproduced all 15,872 bytes for whole, grouped, null and screened fallback controls, including selection counts. Each of the four underlying Ladder modes was also checked directly. The synthetic harness uses the published arithmetic adapters and replaces the experiment entry point before importing the builder. No scored data is used.

```sh
umask 077
export TMPDIR="$PWD/weave_review"
taskset -c 3 python3 -IBS weave_review/checks.py > "$TMPDIR/replay.json"
cmp weave_review/results.json "$TMPDIR/replay.json"
(cd weave_review && sha256sum -c SHA256SUMS)
```
