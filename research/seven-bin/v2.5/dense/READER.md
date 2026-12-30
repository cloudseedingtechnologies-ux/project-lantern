# Lantern v2.5 • two distinct offline checks

From the directory containing these scripts, give both readers a path to the original frozen requests. Use two new output directories.

```sh
python3 -IBS dense25.py /path/to/requests.jsonl review
python3 -IBS retain25.py /path/to/requests.jsonl extra
for d in review extra; do
  for f in "$d"/*; do cmp "$f" "$(basename "$f")"; done
done
```

The scripts use standard Python 3.12. The second script shares the raw stream generator, key validation, BF16 decoder and Taylor table builder with the first. Neither imports the candidate or its moments. Both bind the complete keys and raw line hashes to the original ledger. All result files can be compared directly.

## Dense truth

The first reader rebuilds 11 prefix snapshots from three seeds, five anchor tilts and 14 queries for each. It checks the 770 original BF16 proposals, including 140 marked HOLD. The 630 primary PASS answers and the 140 withheld proposals all satisfy the error condition on this finite panel. The worst PASS has error at most 2.4146954080487%. The worst withheld proposal has error at most 6.6741090930547%. These grades alone do not change a routing decision.

At every row, form j = k[0], h = sum(k[1:])/2 and t = (R·k)/64. For transfer across multiple anchors, accumulate signed coordinates in bins of equal t, h and precision-retention mask, with integer weights 2^(60+j). For each anchor L multiply each bin by 2^(4+Lh). The resulting weights are exact at a common scale of 2^64. Sum all physical rows in the true target. On the proxy path only, omit p = 60 + 2|L| − j − Lh above the selected precision and apply the rational affine weight. Round every component by independent nearest-even BF16 comparisons. Across all 49,280 words, both the retained proxy and the untruncated affine baseline matched the recorded proposals byte for byte. The largest upper bound on relative change of the unrounded affine vector was 2.43225332 × 10⁻⁷. This agreement is empirical.

The truth reader brackets exp(t) at each of the 129 grid points using the Taylor polynomial through degree 128. On [−1,1] the Lagrange remainder is at most 3/129!. Round the two endpoints outward to multiples of 2⁻⁵¹² and use signed interval arithmetic. For the unnormalized true numerator N in value units of 1/16, denominator D, and actual BF16 answer Z/2^133, the exact comparison is

    100 ‖2^133 N − 16 D Z‖² ≤ ‖2^133 N‖².

A target proved zero requires a zero vector. An unresolved interval stops verification. The ppq unit is 10⁻¹⁵ relative. The reader tests 16 controls including exact equality on both signs, a discrepancy on coordinate 63, subnormals, tie parity and the full exponential grid.

## Optional proof preserving withheld output words

This retrospective method was developed on the same panel. All 140 HOLD cases have prefix length 1,024. A buffer of the 48 largest j values, retaining earlier rows on ties, is shared by every anchor. This extra state must be maintained during appends, or reconstructed for the offline audit. A direct layout takes 48 × 69 = 3,312 payload bytes plus one count byte. One signed byte encodes j, four signed nonzero 1-based axis indices encode the sparse tail and 64 signed bytes encode V = 16v. An ordered buffer needs no timestamps. Share the 129 × 4 = 516 byte exponential ROM globally. This is extra state beyond the original first moments and tail ledger. Python object sizes and scratch are excluded.

On each retained row use a = 2^(24−p) with p ≤ 24. Write Q = 2^20, t = r/64. Evaluate the chord in the existing moments, then replace the hot contributions by direct lookup. Specifically use

    P(t) = Q (324 + 301t)/256
    H(t) = floor(Q exp(t)).

The first is integral on the grid. The certified Taylor intervals determine every H exactly. Over the full grid, |Q exp(t) − P(t)| ≤ 293835 by direct interval checks. Hot rows get error at most one. For cold and hot retained masses m_c and m_h, let L_tail upper-bound the sum of 2^(48−p) over discarded rows. Use

    E = 293835 m_c + m_h + ceil(3 L_tail / 16).

The last term uses exp(t) < 3 and converts the discarded weight ledger to the same Q20 units. With D and N the computed unnormalized mass and integer-vector numerator, the true mass error is bounded by E. True numerator error has norm at most 128 E since ‖V‖ ≤ 128. Represent the original BF16 z exactly by Z = 2^16 z, failing closed if it is not on that grid.

For positive true mass the original condition is equivalent by completing the square to ‖99 y − 100 z‖ ≤ 10 ‖z‖. Triangle inequality after clearing the mass gives the following sufficient integer test.

    D > 11 E
    ceil ‖99 × 2^12 N − 100 D Z‖ + 99 × 8 × 2^16 E
       ≤ (10 D − 110 E) floor ‖Z‖.

The numerator charge uses 128 × 2^12 = 8 × 2^16. The denominator can affect both sides, hence the 110. The norm on the right is rounded downward only when its multiplier is positive. The implementation measures the scaled residual and checks finite bounds on D, N, E and the squared norm before awarding success. At the stated horizon m ≤ 2^40, the unnormalized Q20 weight per row is below 3 × 2^20 times its mass. A 128-bit signed accumulator suffices for sums and residual coordinates. The squared norm fits 192 unsigned bits. These are mathematical bounds with Python integer execution, not a compiled implementation.

| Shared rows | 0 | 8 | 16 | 24 | 32 | 40 | 48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Confirmed original HOLD vectors | 0 | 2 | 14 | 41 | 92 | 132 | 140 |

The largest ratio between the sufficient inequality's left and right sides was bounded by 0.774300. That ratio is not the observed relative error. The result certifies every proposed vector across the sampled panel with 630 primary and 140 supplemental proofs. It does not extend a failed whole-cell guarantee. No production timing or real model inference was tested.
