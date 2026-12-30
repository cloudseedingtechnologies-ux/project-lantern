# Numerical basis of the scalar study

## Input and decisions

Every stream contains 2,048 rows with a scalar key and four signed integer values in [−128,128]. The wire is little-endian <5h. The public grid is ±1 through ±16. A method sees the stream, never its future query choices, when it constructs the summary. No pass/fail scores, output words or target labels are stored in that construction. Let d_k count rows and V_k sum their signed values. Summing over each identical key before bounding removes the uncertainty of cross-page cancellation. In the smallest positive BF16 unit the desired vector is

\[
Y=2^{126}\frac{\sum_k e^{qk/512}V_k}{\sum_k e^{qk/512}d_k}.
\]

Only numerical zero is acceptable for a zero target. For q nonzero the base exp(q/512) is transcendental. A component polynomial with integer coefficients vanishes there exactly when all its coefficients vanish. This gives the exact per-key zero mask without a stochastic test.

Let K be the actual proposed four-vector in these units. The inclusive test is equivalent to

\[
100\|Y-K\|^2\le \|Y\|^2 \iff \|99Y-100K\|^2 \le 100\|K\|^2.
\]

Both squared sides can be multiplied by the same power of four. For each active coordinate replace the left absolute difference by its absolute value at the center plus 99 times its radius. This takes the worst corner exactly. For a strict negative result, coordinatewise distance to the BF16 set is 1-Lipschitz. Lower-bound each such distance by its center distance less the radius, clipped at zero. Compare 100 times the sum of squares strictly to the sum of squared upper bounds on coordinate magnitudes. If zero is nearest throughout and the target is known nonzero, every vector fails. When both tests are inconclusive, return HOLD. A denial is also a nondelivery. A proxy or a claim of nearest rounding alone cannot establish a pass.

## The storage trade

* Port32 uses a compact ordinary encoding and reserves marked fields where the largest Q250 component lies in [1/4,16) least BF16 units. The key proofs of ordinary coverage, jamming, strict margins, ties and an explicit non-nearest witness are in near/port_audit/README.md. The ordinary accuracy guarantee permits a non-nearest delivery.
* Pair the sums for ±q and ±k. Use the sum and difference of the two actual integer exponential floors. Adding and subtracting the even and odd sums gives twice the original mass and numerator. Both factors of two cancel before every ratio comparison. The lookup reconstructs both original floors including asymmetric errors. A single table plus 4,096 index bytes occupies 65,280 bytes before the step constants. See near/mirror and controls/mirror-*.json.
* The simpler sign-extension removal in near/trim/SPEC.md and the bitmaps in near/trim_s/SPEC.md recover earlier prefixes exactly. Under the guarded schedule the finest available nested interval can go first if no base center lies on a half integer. If that condition fails, use the original order. Do not use this shortcut for the separate signed correction, which can cross a prior floor.
* For relative weight losses in [0,D], the change in a coordinate is the absolute covariance of the physical coordinate with the loss, divided by one minus mean loss. The ranges of these variables give an upper bound of 2^132 D/(1−D). For Extra338 the span is at most 256, the absolute marked query is at most two and D ≤ 1023/2^480. The error is strictly less than one F338 unit. The floor adds less than another unit. See near/trim_s_review/EXTRA_BYTE.md.
* Reserve installs 16 direct 560-fractional-bit increments using 1,136 existing padding bytes. With direct steps D ≤ 511/2^560. Each available signed residual uses r bytes, 1 ≤ r ≤ 10, at f = 328 + 8r. Both normalized estimates are accurate enough that the floor at f less the earlier integer shifted from f = 330 fits a signed r-byte field. The full two-sided proof, width analysis, raw counterexamples and independent proofs of the table entries are in near/reserve_review. The corrected radius is two scaled units. All prior conclusive Guarded results return first. The remaining extension is attempted only if the complete initial vote is inconclusive, never after a denied operation.
* All refinements come from rational sums before floor division. Extra digits cannot be fabricated by shifting an already rounded parent center. A corrected interval is validated against the physical target. The signed refinement need not be nested in the earlier one.

## Budget and offline checks

The logical allocation is 69,649 bytes of public tables, 15,872 reserved for summaries, 20,480 raw, 65,536 workspace and 128 descriptors. This sums to 171,665. Per query allow at most 24,576 numerical credits, 15 record visits, two raw pages and ten attempts. Charge denied work and all unsuccessful prior stages. The corrected operation schedule uses 1,023 magnitude bits with multiplier inputs limited to 511 on the new paths. Offline reference scripts use arbitrary precision.

The old direct public-table construction forms intermediates up to 3,185 bits. near/price_audit/bounded_rom.py gives bounded directed alternatives producing the same original constants. In the independent trial review the maximum input to multiplication there has 508 bits and the maximum product 519. Reserve also uses split products and a directed enclosure. These are software checks, without compiled fixed-width or hardware verification.

The online kernel assumes a correctly sealed record. The replay checks that premise, binding raw input, query, packet, decoded fields, exact budget and delivered words. near/price_audit/run.py recovers the separate original-trial debit study via isolated imports. The reference programs in referee, near/price_audit, near/scalar_trial and the packet reviews have deliberately different scopes. See near/reserve/grade_last.py for the cross-checks on the last four arms. The optional independent Reserve review reads four late streams directly, checks 128 requests per method and adds 1,664 generated calls per extension, which are kept outside the main counts.
