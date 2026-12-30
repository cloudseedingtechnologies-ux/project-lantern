# Independent Branch102 and Line102 review

**Both proposed schedules reproduce every required Q250 floor.** Recomputed centers matched all 224 addresses in seven earlier Factor controls. No candidate or new challenge was consulted. These checks cover the proposed representations and selected controls. The answer oracle, online tariff, actual visit log and resource enforcement remain separate checks.

## Interface and replay

Call assess(raw, branch_packet, line_packet) in ref.py on three immutable byte strings. It returns a mapping from signed query q to (tuple_of_centers, fraction_bits, zero_mask). The function rejects an input mismatch, a false power identity or a failed interval check. Compare the returned fields to the reader's actual trace. Only ref.py and the standard library are needed. The separate test script has no data dependencies. The optional prior comparison takes the extracted Desktop Factor v1.0.0 package root.

    sha256sum -c SHA256SUMS
    python3 -IBS test_ref.py | cmp - first.json
    python3 -IBS prior.py FACTOR_ROOT | cmp - prior.json

CPython 3.12.14 and 3.13.5 produced identical receipts on Linux, Codex Cloud, single low-priority CPU 3. Offline reference products and caches use an independent verification budget.

## Physical binding

1. Require 2,048 little-endian rows of five signed 16-bit ticks in [−128,128]. Recompute counts and signed lane sums. A proportional lane satisfies 2,048 times its sum at every key equal to its overall sum times that key's count. This is equivalent to checking against the first occupied key. The zero mask is a subset of the proportional mask.
2. Recursively expand required targets into their floor and ceiling halves, stopping at 1. This gives the unique minimal closed set for each sign. Check schedule counts, ascending triples, both children and negative-first orientation. Require no triples for Line.
3. Check each key and field through a 14-byte sliding bit window. A key offset fits 9 bits, a count including 2,048 fits 12, and a sum in [−262,144,262,144] fits 20 signed bits. Require zero partial-byte tails and zero unused packet bytes.
4. The dense control attains both upper bounds. Line uses 6 + ceil(257 × 101/8) = **3,251 bytes**, or seven 512-byte records. Branch adds 254 triples to reach **4,013 bytes**, or eight records. A fully masked query requires just the first record under the authenticated-seal premise. Rechecking an untrusted archive must cover the entire representation.

## Finite power proof

Let E(t) be the floor of 2^656 exp(t/512) at a signed product with |t| ≤ 2,048. At scale 2^704 start with one and evaluate h = 1 + t h / (512 j) from j = 192 down to 1. Reverse interval endpoints when t < 0. Round integer lows down and highs up. The absolute Taylor tail is at most 2 × 4^193 / 193! < 2^−704 because the first omitted term is followed by ratios at most 4/194. Widen the final interval by one scaled unit per side. Both endpoints force the same Q656 floor on every one of 1,913 distinct signed products. E(0) is direct.

For each magnitude m from 1 to 16 the positive Q274 root is E(m) >> 382, and the negative root is floor(2^548 / (positive root + 1)). Compute Line by multiplying the preceding value by the root. Compute Branch at k from its two balanced halves. Discard 274 low bits after every product. At every requested node discard 24 more. Every comparison to E(±mk) shifted right by 406 succeeds. Including the central zero key gives **4,112 grid entries**, reused under reversal for the 8,224 signed query and key pairs. The two schedules may differ in discarded bits. Induction along the closed subgraph gives identical retained values for every occupied-key pattern.

## Center and containment checks

The single-sign totals are exactly half the paired totals of Factor. Ratios, marking comparisons and signed floors are unchanged. An integer z exceeds floor(d/2^j) exactly when 2^j z > d, so doubling preserves the predicate. For high precision start at 2^656, walk all 256 transitions even through gaps and reverse for a negative query. Use direct arbitrary integer products and direct signed division as an alternative to the reader's split implementation.

For ordinary F102 fields, use bisection into the list of all adjacent BF16 midpoints from zero to one. Apply the ordinary and high-side bounds and then the near-zero sign correction. A zero Q250 gap and a proportional lane force the exact same rational midpoint at every occupied key. Conversely, that signed per-key equality implies proportionality. A rejected sign proof retains the previous center.

An independent containment check uses E(qk) directly at each occupied key, separately from the walked powers. Let D,N be the count and lane sums evaluated using E. The true scaled mass lies in [D,D+2048]. Each scaled numerator lies in [N + sum of negative lane sums, N + sum of positive lane sums]. Divide by the outward mass endpoint selected by the numerator sign and scale by 2^(126+F). Compare both ends to center ±2 using integer cross-products. For each proportional lane also verify the center as its signed total shifted left by 115+F bits.

## Width and packed workspace

The following bounds describe an implementation using Factor's limb splits. The offline audit deliberately takes direct products.

- Each Q274 power fits 280 bits and its parent product 560. Q250 terms fit 256 bits. Low weighted counts and values fit 267 and 274 bits respectively. The 228-bit shift fits 502.
- Walked weights are below 2^668 since exp(8) < 4096. Split into a 340-bit high and a 328-bit low limb. For limbs a,b and c,d the update is ac + floor((ad + bc + floor(bd/2^328))/2^328). The inner remainder is below one and cannot change the outer quotient. Each partial sum fits 681 bits.
- Recombined counts and lane sums fit 679 and 686 bits respectively. Prior to recombination high and low lane sums fit 358 and 346 bits. A high midpoint test uses t < 2^134. Multiply t by each limb of the mass and recombine. Both sides fit 813 bits. Shift the denominator right in online small-gap tests.
- A mark implies an absolute walked numerator below 17D/2^126. The Q250 relative loss is at most 64/2^250 and the walked loss is below 512/2^656. Renormalizing weighted values in [−2^133,2^133] moves their mean by at most 2^134 times relative loss divided by one minus the loss. The two shifts together are below one. Hence the marked numerator fits 558 bits. The first 312-bit shift fits 870 and the quotient 191. Multiply that quotient by split mass limbs. The nonnegative remainder is below the mass, so its final 312-bit shift fits 991. The center fits 503 magnitude bits. The unchanged Factor gate has its separate 506-bit multiplier and 1,014-bit result ceilings.
- A packed query can keep 4,096 input bytes, 4,112 decoded bytes at 16 bytes per item, 762 bytes of triples, 9,030 for two Q274 branches, 8,224 for Q250 weights, 21,588 for 257 high powers at 43 + 41 bytes each, 83 for the step and 64 slots of 128 bytes each. This totals **56,087 bytes**. The 64 slots permit 10 precision totals, 10 limb sums, four centers, four words, eight gate-term fields and 28 temporaries. Sealing can instead hold two full 15,872-byte packets, the decoded items and triples, two 129-byte dependency maps and 64 scratch slots in **45,068 bytes**. Both fit the 65,536-byte allocation. The total reservation including 15,872 summary bytes, 20,480 raw bytes, 69,649 shared bytes and 128 descriptor bytes stays 171,665. These are feasible packed allocations, with no claim about Python heap size or throughput.

## Controls and limitations

All 99 malformed cases were rejected. Fixed controls cover complete cancellation, dense occupancy, reversed rows, ties, extreme signed fields and order-13 cancellation. Three synthetic arithmetic probes exercise the high-side, low-side and uncertain branches separately. All 896 signed centers, precisions and masks from seven earlier Factor sample streams matched the original Zero102 packets over all 32 queries. The optional test reads only static sample bytes, indices and packets.

The first synthetic low-side probe failed its own expected comparison. With D = 2^260, a one-unit perturbation gives a gap of 2^127 below D >> 109 = 2^151. The corrected synthetic perturbation of 2^26 gives 2^153 and stays within the one-quantum contact window. The pilot folder retains that test and failure. The independent reader did not change.

A center enclosure alone cannot establish signed nearestness, a successful 10% decision or the exact price. The floor proof is restricted to this finite scalar grid.
