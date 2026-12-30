# Sparse planar attention with request-time projection

**Conditional design result.** A grouped-site packet supports all 544 Carry queries whenever the stream has at most 381 distinct key pairs. Its worst-case logical cost is 24,556 credits at that boundary and 17,116 at 257 sites. The same arithmetic supports larger structured sets described below. A Q672 product approximation, signed round-to-odd division and an F532 center suffice for all magnitudes. The proposed gate can certify the same conclusive feasibility outcomes as Carry and Split within this input subset. Nearest words and zero signs need not match those older readers.

These are mathematical and component-level checks, conditional on correct implementation, trusted physical sealing, the stated tariff and the cited earlier proofs. This directory contains no complete reader, packet builder, scored challenge streams or wall-time comparison. It makes no claim about broader inputs or production hardware.

## Contract and representation

Use the earlier planar wire in [plane/reader.py](../plane/reader.py). There are 2,048 seven-byte rows with six consecutive 9-bit fields for x, y and four v components, each encoded as tick + 128. Reject out-of-range ticks, nonzero unused high bits or a nonzero tail in the 20,480-byte raw store. The query is a nonzero integer pair with absolute sum at most 16. For projection s = ax + by, the physical target in BF16 least-subnormal units is X = 2^126 Σv exp(s/512) / Σexp(s/512).

At seal, sort by x and y and merge exact equal keys. Keep positive counts even if the four payload sums vanish. Use a little-endian 16-bit site count J followed by J fixed 110-bit records, each two signed 9-bit keys, a 12-bit count and four signed 20-bit sums. The signed key convention here is two's complement in the summary. Unused bits and bytes are zero. Bind the packet by construction or a complete rebuild from the physical input. Two stable counting sorts on 257 bins suffice in two 14,336-byte buffers plus counters. This setup needs separate accounting and no future query. Charge range tests, counts, histogram operations, prefix sums, grouping and any domain checks at setup. This review does not assign a measured seal cost.

Read the entire occupied prefix of the 15,872-byte packet, rounded up to 512-byte visits. No raw opens. Directly address a 4,097-slot score histogram with counts initialized to zero. For each grouped site compute s, test the prior count once, assign on first insertion and append that score to a live list. Otherwise add all five fields. Let P be the list length. The same score from different keys must be merged **before** deciding exact zero.

Reserve 12 bytes per projected slot for the 92 bits of count and sums, two bytes per live score, 10,965 bytes of cached public data, and 4,096 bytes for registers, temporary buffers and control. The peak bound uses J in place of P. The live numerical state fits the temporary allocation by streaming one group, one ratio and one square at a time. The final gate needs four centers, a running pair of limbs, up to four (x,z) pairs and a few temporaries. No arithmetic stage requires a second full packet copy or a second table cache. The standard 20,480 raw + 15,872 packet + 69,649 public + 65,536 scratch + 128 other bytes fit 171,665. These are logical bytes, with the interpreter's allocations excluded.

| J | P upper limit in this example | Used packet bytes | Visits | Scratch upper bound | Credits |
|---:|---:|---:|---:|---:|---:|
| 257 | 257 | 3,536 | 7 | 64,739 | 17,116 |
| 381 | 381 | 5,241 | 11 | 64,987 | 24,556 |
| 484 | 337 | 6,657 | 14 | 65,193 | 23,533 |
| 558 | 341 | 7,675 | 15 | 65,341 | 24,543 |

For larger sets one sufficient eligibility test is J ≤ 558 and 11J + 49P ≤ 22,880. At seal one can replace P by min(J, 1 + 16 max(Δx,Δy)) using the two key spans. Every set in a 22 by 22 consecutive lattice then qualifies. These sufficient limits do not assert optimality.

## Public constants and product approximation

Let M = 2^672. For h in [−32,32] and t in [0,63] store A = floor(M exp(64h/512)) and C = floor(M exp(t/512)). Include 0 twice to keep unlike field boundaries simple. Decompose A = a 2^424 + b and C = c 2^248 + d. The two unsigned limbs are fixed byte fields of 32 and 53 bytes or 54 and 31 bytes, respectively. Cache these bytes once per query with 129 reads of 83 bytes and four reads for the 258 missing low bytes, e.g. 66, 66, 66, 60. This is 532 credits. No single public read exceeds 83 bytes. Byte concatenation and fixed field extraction follow [demand6/SPEC.md](../demand6/SPEC.md). The arithmetic accumulation below charges every numerical shift and mask.

The public builder in [assess.py](assess.py) uses signed Q704 Horner steps, a short ladder and a final shift of 32. It charges 7,108 credits for the table and another ten for query masks and thresholds. The check against degree-208 rational Taylor enclosures establishes the actual 128 distinct floors. A floor comparison is necessary because a small approximation error alone does not prove exact floor equality. No large-degree oracle operation belongs to the bounded builder.

Compute h = s >> 6 and t = s & 63, using arithmetic right shift. Set B = 2^336 and form

    H = a c
    hi = H >> 336
    lo = (H & (B−1)) + ((a d) >> 248) + ((c b) >> 424)
    z = hi B + lo                 mathematical value only

The low limb need not be reduced modulo B. Maintain separate signed high and low dot accumulators for the count and all four sums. Merge each pair only at the end. The operand bit lengths a,b,c,d are at most 254,424,425,248. Thus a d is narrow by the summed-length rule. H uses at most 679 bits, c b at most 849. The high limb has at most 342 bits since H ≤ M exp(s/512) < 2^678. The low limb has at most 426 bits. Each dot operand from a slot uses at most 19 magnitude bits. Every partial signed low sum is bounded by 2^426 times the sum of absolute physical ticks, at most 2^18. The ten dot accumulators and all ten per-slot products are narrow. The final retained mass D is positive and below 2^689. Each signed N satisfies |N| ≤ 128D < 2^696.

Write u = exp(64h/512) and v = exp(t/512). Replacing the factors by floors loses less than u+v scaled units in the product. The omitted b d / M is below one and the two discarded fractions each below one. Hence

    0 ≤ 1 − z/(M u v) < (1/u + 1/v + 3/(u v)) / M ≤ (4 exp(4)+1)/M < 220/M.

The independent check over all 4,097 scores tightens this to at most 162/M. The analytical 220/M suffices. A direct Q656 downward method with ordinary unshifted exponents gives a weaker bound. The coarser analytical estimate by itself does not disprove F522 for any particular physical input.

## Enclosure, signs and exact contacts

Normalize the **true** weights to a probability law. For one lane let x = v_tick 2^126, δ = 1 − z/(M u v), and ρ = 220/M. With retained mean Y = 2^126 N/D,

    X − Y = Cov(x,δ)/(1−Eδ).

The absolute value of x is at most 2^133. The standard deviation of δ is at most ρ/2 by centering at ρ/2, so Cauchy–Schwarz gives |X−Y| ≤ 2^132 ρ/(1−ρ). This is less than 0.86/K for K = 2^532. The factor of one-half from the bounded one-sided loss matters here.

Compute the retained center by two signed Euclidean divisions. Split D once at 336 bits and multiply each quotient by D through those limbs when recovering the remainder.

    q, r = divmod(N << 327, D)
    l, s = divmod(r << 331, D)
    μ = (q << 331) + l
    if s != 0 and (l & 1) == 0, add 1 to μ

The two dividends fit 1,023 and 1,020 bits. The first quotient has magnitude at most 2^334 and the second is below 2^331. The higher split of D fits 353 bits. Recovery products and shifted recombinations fit the allowed widths, using |q|D ≤ |N|2^327 + D and the stronger |N| ≤ 128D, hence |q|D ≤ 2^334 D < 2^1023. The jammed center is exact on the K grid and otherwise the odd neighbor between the surrounding grid points. Its error relative to Y is strictly below 1/K. Therefore X lies strictly inside μ/K ± 2/K in every lane.

Every BF16 midpoint is an even integer on this very fine grid. An inexact μ cannot coincide with a midpoint or jump across one. The same argument works at zero, including tiny negative retained values. Round μ/K to nearest, ties to even, and attach the sign of μ even to a zero-magnitude word. This equals the signed nearest rounding of Y.

For any rational coordinate r, equality X = r implies all projected coefficients 2^126 v_sum − r count vanish. Indeed, z₀ = exp(1/512) is transcendental because z₀^512 = e. Clearing denominators and negative powers gives a polynomial in z₀. Thus every true midpoint or zero is reproduced exactly by any positive weight function of the projected score, including the retained one. The entire vector is zero exactly when all four projected sums vanish at each occupied score.

For the all-zero test, skip the two lane dots for each leading zero sum until encountering a nonzero sum. On the first nonzero sum start the normal dense dots and carry the Boolean witness through the remaining loops. If no witness exists, return four positive zeros. Each skipped term pays one comparison and saves six credits. Consequently this test adds at most one net credit. If a witness exists but all numerical centers vanish, the exact target is still nonzero and the tiny rule below applies.

True signed nearestness is guaranteed for exact midpoints and exact zero, and away from a rounding or sign boundary by more than the retained-weight error. The analysis does not promise every near-contact sign or word on arbitrary inputs. That distinction does not weaken the 10% accuracy test of the actual delivered vector.

## Gate and width bounds

Use the known-nonzero branch. Put m = ||X||₂ and η = dist(X,BF16⁴)/m. Work in least-subnormal units.

* If max |μ| ≥ 15K, deliver the signed nearest words of μ/K. At peak p = max|μ|/K the per-lane nearest error is at most max(1/2,p/256). Thus the relative error is at most (max(1,p/128)+4/K)/(p−2/K), strictly below 0.1.
* If max |μ|+2 ≤ K/2, exclude. Every coordinate is at most half a unit and the nearest-vector error is exactly m.
* Otherwise use the subnormal lattice. Put x = |μ| and k = nearest-even integer to x/K. Deliver when Σ(|99x−100kK|+198)² ≤ 100 K² Σ k². This is the endpoint maximum from completing the square in 100(y−k)²−y². Otherwise exclude only if Σ[10 max(0,|x−kK|−2)]² > Σ(x+2)². This lower-bounds distance to the entire lattice, even if a nearest word changes in the box. Return HOLD on the rest.

Accumulate each unsigned square as in [split/limbs.py](../split/limbs.py), with L = 2^266 and K = L². For x = a L + b form core = b² + ((a b) << 267) + old_lo. The new pair is old_hi + a² + (core >> 532), core & (K−1). Compare pairs lexicographically. The largest argument is below 66K as |x−kK| ≤ K/2 and x < 15K in the positive expression. Square multipliers fit 273 bits and the core fits 808 bits. Do not multiply a 532-bit center by a constant directly. Use shifts and additions for 99x and 10 times a wide value.

A HOLD implies |η−0.1| m ≤ 8.8/K. At the center the proposal is optimal. From the true target through the center to the interval endpoints, the Euclidean change in distance and norm is bounded by 8/K each. This applies also to the interval's lower distance and upper norm in the exclusion test. The tiny test gives m > 1/2−4/K on this branch. Therefore η < 1 and the nearest vector is nonzero. Then 1/m ≤ 1+η and the gap is at most 9.68/(K−8.8) < 10/K.

## Conditional comparison with the earlier gates

Use the assumptions and bounds of [Carry](../carry_math/REVIEW.md) and [Split](../split_review/REVIEW.md). For a flagged address let h = 2^(−F_old) and g = 1/K. At every flagged count h ≥ 1024g and the old center error is at most 1.125h. The old box has radius 2h. A new center has clearance at least 2h−1.125h−2g > h/2 to every old face. Nesting preserves the strict negative tests by monotonicity of interval distance and norm. If the new reader takes its large or tiny shortcut, its independently correct definitive outcome is already enough.

An old positive proposal still passes over the new box. If a numerical nearest word changes at the new small center y, then |y−k_old| ≥ 1/2 in a changed lane and |y| < 15. The derivative of 100(y−k_old)²−y² in that lane has magnitude at least 70. Move h/2 along its sign within the old box. Convexity gives a gain of at least 35h, so the old sum at the new center is at most −35h. Changing to the new nearest cannot increase it. For the new nearest each derivative has magnitude at most 130, and the entire new box costs at most 1040g+1584g² < 35h. Thus the positive gate still passes. A mere change of zero sign leaves the same represented word.

For unflagged low addresses the Carry screen gives max |X| below 1/2 plus the previously bounded tiny error, so the nearest residual fraction of a nonzero vector is far above 0.1. For unflagged high addresses m > 15 gives η ≤ 1/256 + 1/m, far below 0.1. Exact zeros are handled separately. These cases are outside the possible HOLD band. This argument concerns verdicts, with no claim of identical words, charges, preparation time or successful integration.

## Credit inventory

Use [demand6/charge_gate.py](../demand6/charge_gate.py). Charge arithmetic comparisons, products, shifts and masks, all attempted work and every public load. Keep structural byte packing, indices, iteration and routing outside these numerical credits as in that model. The proposal uses one attempt. Denials must suppress all words.

| Request work | Upper credits |
|---|---:|
| Project, inspect count, combine only repeats | 6J + 5(J−P) |
| Public reads and cache | 532 |
| Arithmetic h,t, high product, split, two cross terms and two narrow additions | (2+4+6+3+7+2)P |
| Ten dot products and adds, including the zero witness | 30P + 1 |
| Five merges, D split, four jammed ratios | 20 + 6 + 4·72 |
| Signed gate and all failed tests | 849 |
| **Total** | **11J + 49P + 1,696** |

A division digit costs at most 30 including the wide shifted dividend, division and two-limb remainder. Two digits plus center construction and the signed jam cost 60+4+8 = 72. For the gate, charge up to 30 for absolute values, max and thresholds. A full large nearest operation takes at most 32 per lane. Small rounding takes 23 plus one to form kK. The padded positive term takes 30, bound update five, and square addition 39, totaling 98 per lane. Charge ten for the positive comparison. The strict test takes 102 per lane and nine for the final comparison, giving 30+4·98+10+4·102+9 = 849.

A simpler exact split product that retains the low product fits at J = 257 as well. With two equal 336-bit limbs its arithmetic including the split costs 37 versus 22 here. The same bounds with the extra 15P credits permit J ≤ 305 when using the cache. This is an alternative mathematical estimate.

## Reproduction and limits

On Linux x86-64, CPython 3.12.14, one low-priority CPU 3, ordinary and optimized isolated runs agreed. [assess.json](assess.json) covers the public floors, the entire score grid, the layout arithmetic and 1,269 signed division probes. [gate_budget.json](gate_budget.json) covers 1,198 arithmetic probes, including deliberate threshold contacts, with an unrestricted endpoint oracle. Some probes intentionally need not be realizable by physical rows. [physical.json](physical.json) separately checks containment against direct rational intervals for four hand-constructed 2,048-row cases. These cover exact zero after collisions, projected proportional ties of both signs and parities, a nonempty denominator-only group and 381 distinct projected scores. They use legal row tuples without a serialized reader. These tests use the existing numerical meter with its missing FloorDiv operator supplied, as in the prior bill. The rational oracle, probe generator and exact comparison expressions use unrestricted integers. No stream generator or previously held-out data was used.

~~~sh
cd planar_budget
taskset -c 3 nice -n 15 python3 -IBS assess.py | cmp - assess.json
taskset -c 3 nice -n 15 python3 -IBS gate_budget.py | cmp - gate_budget.json
taskset -c 3 nice -n 15 python3 -IBS -O assess.py | cmp - assess.json
taskset -c 3 nice -n 15 python3 -IBS -O gate_budget.py | cmp - gate_budget.json
taskset -c 3 nice -n 15 python3 -IBS physical.py | cmp - physical.json
taskset -c 3 nice -n 15 python3 -IBS -O physical.py | cmp - physical.json
taskset -c 3 nice -n 15 sha256sum -c SHA256SUMS
~~~

The next independent work is to check a complete byte-level implementation against these assumptions, including malformed packets, physical containment, exact full and denied pricing, signs at contacts, raw sealing and setup costs. The limits above alone do not establish an end-to-end benchmark win.
