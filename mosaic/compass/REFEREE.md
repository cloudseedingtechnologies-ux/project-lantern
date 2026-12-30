# Independent Breakwater referee

This is an offline integer check of the 384 committed addresses. It uses the standard library and imports no Desktop program. Its shared assumptions are the physical wire layout, the query and scale conventions, the archived order, CPython integers and the Euclidean error criterion. It checks numerical claims, not the original programs' internal proofs, cost model, device measurements or custody.

## Reproduction

    python3 -IBS referee.py /path/to/extracted/Horizon /path/to/absent/output
    python3 -IBS sensitivity.py /path/to/extracted/Horizon /path/to/absent/output.csv

Supply a root containing controls and records. The first command produces oracle.csv, withheld.csv, pairs.json and summary.json. The second is optional and uses the already seen addresses. A digest, query and one-based ordinal bind every oracle record to a full 20,480-byte physical wire. The code also checks 2,048 physical rows per stream, zero padding, legal tick ranges and nonrepeated addresses.

## Why the enclosures hold

Fix p fractional bits and M = 2^p. For x = 1/512, the inequalities log(1+y) ≤ y applied at ±x/M imply

    (1+x/M)^M ≤ exp(x) ≤ (1−x/M)^(-M).

Start with the rational factors 1+x/M and 1/(1−x/M). Round them outward on a 2p+32 fractional-bit grid. Square p times with directed integer arithmetic, then round outward to p fractional bits. Repeated outward multiplication by this positive interval yields bounds for all 4,097 nonnegative powers, including one at exponent zero. The high working width is an offline cost. Conservatism only causes a retry or unresolved exception, never a positive verdict by default.

For each query, collect physical token counts and four signed value sums by integral projection ax+by. Subtract the least projection from every exponent. The common positive scale cancels. Each shifted exponent lies in [0,4096]. Multiply projected sums by the corresponding power bounds, exchanging endpoints for negative coefficients. This gives an interval for N, the signed numerator, and a positive interval for D, 128 times the denominator. The target is N/D.

The normalized value lies in [−1,1] in every lane. Represent BF16 magnitudes as integers in units 2^-133. Binary search the sorted nonnegative lattice by cross multiplication, compare to both neighbors and break ties to even. Restore the original sign, including for a nonzero negative target rounding to zero. Exact zero gives positive zero. Monotonicity permits a nearest-word proof whenever both rational endpoints round to the same signed word. A weighted ratio constant on every projected class may be evaluated as a rational identity. For arbitrary other unresolved ties, the program retries at greater precision or stops. All 32,512 signed adjacent midpoints in the stated range are checked separately.

For a delivered integer tick vector W and U = 2^133 define T = UN and R = UN − DW. The positive denominator cancels. Compute squared-norm bounds using zero as the lower endpoint for squared intervals crossing the origin. A sufficient pass is 100 upper(||R||²) ≤ lower(||T||²). Strict failure requires 100 lower(||R||²) > upper(||T||²). The nearest vector minimizes squared Euclidean distance coordinate by coordinate. Therefore its strict failure excludes every finite BF16 completion. A successful delivery is separately checked against the actual returned vector. Signed rounding evidence and mathematical accuracy remain distinct.

The optional displayed gaps enclose 10^210 times (||R||/||T|| − 1/10), with outward integer square roots. A zero target is handled before computing the gap. No square root or gap estimate participates in a verdict.

## Findings

All 384 signed nearest vectors agreed, including 110 negative-zero words. Physical feasibility was 313 possible and 71 impossible. All 2,688 records in the seven-reader table agreed on relevant accuracy, exclusions and positive nearest-word claims. Harbor withheld 24 possible and 36 impossible requests. Of 289 Harbor deliveries, 228 matched the nearest signed vector, of which 224 carried a proof. The three opposite-feasibility pairs matched all six original gap intervals in units 10^-210. In both paired wires, 1,024 rows moved by exactly one negative y tick. The other rows and all values were unchanged.

The optional sensitivity comparison tests 14 scales using this specific scheme. All 60 held cases were resolved with 768 fractional bits, and none was resolved at 640. Across all requests 768 and 816 settled 378 addresses, with six Soundings addresses left. All 384 were settled at 1,024 and at 1,280. This is a diagnostic of one enclosure method. It establishes no minimum precision, online credit eligibility or accuracy claim for an untested reader.
