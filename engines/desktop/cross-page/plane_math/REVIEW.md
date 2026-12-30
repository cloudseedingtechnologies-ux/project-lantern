# Planar arithmetic and resource review

## Scope

`audit.verify(event, policy, degree, q, tree, buf)` checks one full-budget event. It reads the packed tally and addressed direction data, derives radii, action, record visits, ROM traffic and exact operation counts, and validates proposals, corner tests, delivery and credits. Run it with a separately validated ROM, metadata and projection centers. It does not establish how the seal was produced or independently recompute the centers. `bounds.certify(buf,d)` checks a deployed ROM from `reader.make`, including its 16 cap levels at offset 8000. The base bank alone leaves that region blank.

The checks below use CPU 1, synthetic rows and fabricated gate boxes. There was no access to held-out generators, seeds, or evaluation results.

## Numerical checks

The independent ROM reconstruction uses exact rational Lagrange monomial coefficients from Padé-certified Q344 floors. The reader's expansion stores cᵢ₊ⱼ·binom(i+j,i). At degree 16, forward differences on consecutive central nodes give the change-of-basis matrix. The checker evaluates each basis identity on all 257 key ticks.

Integer bitsets exhaust 35,930,656 combinations of 544 queries and 257² keys. They contain 1,088,016 distinct query/logit pairs, all 4,097 integer logits, and every absolute displacement from 0 to 16. For each degree the checker recomputes the Q224 point error E and the 16 positive-gap bounds from 65,416 pairs, then verifies them against higher precision exponential brackets.

| Degree | E / 2²²⁴, approximate | Minimum (P−E) / 2²²⁴, approximate | Stored moments, bytes |
| --- | ---: | ---: | ---: |
| 10 | 1.98433 × 10⁻⁴ | 0.01822026 | 2,849 |
| 14 | 8.16174 × 10⁻⁸ | 0.01831561 | 6,538 |
| 16 | 1.17835 × 10⁻⁹ | 0.01831564 | 7,302 |

A point error bound times absolute raw ticks covers Raw. Summing signed ticks at equal keys before taking absolute values covers Group. For Pair, residual errors of matched opposite masses subtract. The four neighbor displacements incur gaps |a|, |b|, |a+b|, |a−b|. Each mass is used once. A zero radius implies exact cancellation because E and all positive-gap prices are positive. Rays can also take the minimum with E times a rounded-up projected absolute sum. Both signs and all multiples of a primitive ray give the same partition by equality of projected codes. A channel with zero projected absolute sum has zero polynomial and zero truth. The early-zero enclosure uses 32 ≤ D ≤ 131072, checked from the exponential endpoints.

For the converse zero test, a signed numerator is a finite Laurent polynomial in exp(1/512), with integer coefficients equal to the signed sums at each projected code. The base is transcendental because its 512th power is e. A nonzero polynomial therefore cannot vanish there. Exact projected cancellation is necessary and sufficient for a zero target. The zero bits and caps need independent validation against the data before use.

**Sieve caveat.** The at-most-r candidate count applies only if a first nonzero homogeneous polynomial of degree r exists. For degree 16 the first nonzero central-basis coefficients differ from the ordinary homogeneous coefficients by one common factorial because all lower moments vanish. When every stored moment vanishes yet individual key sums are nonzero, the method must consider all 160 rays. The order-17 finite difference on (0,0) through (17,0) triggered exactly this condition at all three degrees. It is nonzero for (1,0) and identically zero for (0,1). This distinguishes projected cancellation from disappearance of low moments.

## Gate, widths and accounting

The verifier searches the sorted BF16 grid through ±1 with ties to even and canonical positive zero. For a word vector Z in 2⁻¹³³ units it evaluates

    100 ‖2¹²⁶ N − DZ‖² ≤ ‖2¹²⁶ N‖²

directly at each relevant corner of the five-dimensional rectangle. The difference is convex in each coordinate separately, so a corner maximizes it. The credit calculation uses the gap and threshold magnitudes only to derive wide surcharges and the early exit.

The width audit bounds every partial sum using absolute terms and per-coefficient maxima over all queries. Price radii are bounded by E·262144 because a matched pair costs at most 2E. All integration partial sums fit 250 magnitude bits. Before gate squares, all results and each multiplicand fit 382 bits. Four gap squares and their accumulation fit 765 bits. Only squares, their additions and the two endpoint comparisons may incur wide charges. The upper limit is 34 such charges.

For T = (d+1)(d+2)/2 coefficients, preparing powers and scaling coefficients requires 2d+2T products. Degree 16 adds 2·binom(d+3,3) products and as many additions. Transpose uses (d+1)² comparisons. Integration uses T product-add pairs per active column. The following conservative credit ceilings permit branch maxima that may never coincide.

| Degree | Raw or Group | Pair | Sieve | Rays | Largest packet | Maximum ROM traffic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 2,141 | 2,215 | 2,223 | 2,251 | 3,217 B | 2,138 B |
| 14 | 3,503 | 3,577 | 3,585 | 3,613 | 6,906 B | 3,758 B |
| 16 | 10,760 | 10,834 | 10,842 | 10,870 | 7,670 B | 5,972 B |

### Logical scratch

The raw store uses seven bytes per six-tick row, or 14,336 data bytes plus 6,144 zero bytes. Summary storage remains 31 × 512 bytes. The largest polynomial ROM body ends at byte 7,425, and the level table ends at 8,048. Physical reservations still include the entire 69,649-byte ROM. Largest query traffic is 15 summary slots, no raw opens and 5,972 ROM bytes, with a single gate attempt.

The revised query keeps caps packed, constructs coefficients before decoding statistics and streams moment fields. Four triangular arrays, two power arrays, two row buffers and 64 scalar scratch/metadata slots need at most 744 wide slots. After releasing coefficient work arrays, the final coefficients, two copies of the 15-record packet and 96 other slots use at most 489. The gate can reuse that workspace, with two slots per wide result.

A feasible logical sealing schedule stores at most 2,048 unique keys with 18 key bits, 12 count bits and four 20-bit sums per key, using 28,672 packed bytes. A separate mutable sum copy for local pairing costs 20,480 bytes. Release the copy before the moment phase and process one column at a time. To group projected sums in bounded space, sort packed row indices by projected code and reduce neighbors, or reuse one 4,097-entry column. These are logical storage schedules. The implementation's Python dictionaries and list objects are not measured inside 64 KiB.

## Local replay

Run in this directory, sequentially, with the tested environment.

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS -O controls.py
taskset -c 1 python3 -IBS controls.py --full
```

The full replay passed 42,519 checks in 84.65 wall seconds. It compared all 8,160 combinations of 544 queries, three degrees and five policies on one extreme constant input. Another 225 synthetic events varied the cancellation structure, partial channels and zero shortcuts. The 8,189 separate gate cases include all signed adjacent BF16 midpoints through ±1, inclusive equality, both sides of the 10% threshold and wide-charge transitions. The checker also rejected 465 event mutations and 30 deployed ROM mutations. Observed maxima were 10,856 credits, 378-bit multiplication inputs and 757-bit results.

The shorter optimized replay took 6.20 wall seconds, using every 32nd legal query on the constant input and a subset of gate midpoints, with the same complete analytical ROM and width checks. One preliminary control overlooked that adjacent Pascal coefficients cancel fully in the perpendicular direction. Another checked a damaged price with the ROM decoder alone. The final tests use the correct Pair expectation and perform numerical residual validation after decoding prices.

