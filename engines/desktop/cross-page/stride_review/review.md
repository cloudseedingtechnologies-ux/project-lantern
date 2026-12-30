# Stride reader audit

## Scope and use

`audit.verify(t, tree, buf, q, event, cap=24576, stats=None)` returns True or raises ValueError. Use the actual budget for interrupted queries. Pass `stats=True` when telemetry is required. With the default, a pair of zero widths is also accepted for timing-only calls. Queries are integer tuples and events can be returned dictionaries or JSON-decoded dictionaries.

This check assumes a valid seal and table, including the stream binding, exact factor identities, moment construction, zero flags and certified weight intervals. It checks the numerical reader and tariff. It does not prove those upstream assumptions. Host object storage, execution time and construction costs are outside the query tariff.

* `audit.py` decodes packed groups, validates volumes and segment envelopes, replays list products, mass reconstruction, clipping and intersection, and computes per-category totals in closed form. Fallback uses the independent Ladder replay plus one dispatch comparison. BF16 proposals use a grid search, with the gate evaluated at all corners via `plane_math/audit.py`.
* `prefix.py` issues arithmetic in evaluation order using independent Python operations. Each payment precedes its operation, including any second payment for a wide operand. An interruption can therefore charge an operation without recording its result. A gate attempt begins before its first payment. A trace entry is added only after the gate completes. The budget verifier checks the exact denial, prefix traffic, record visits, widths, attempts, trace and absence of delivery.
* Both implementations are independent of the reader AST. `checks.py` imports the actual reader only to exercise it. The arithmetic dependencies use small in-memory adapters for grouped synthetic rows, public interpolation grids and direction order. No panel or experiment module is needed.

## Credits

Write m for the number of listed points, k for the number of segments and g for the number of groups. One exponential costs 23, including the wide multiplication and right-shift supplements. Accumulating its four output coordinates adds 12. A four-corner outward product costs at most 44, including 14 possible wide supplements. Each segment therefore costs at most 23+3+44 = 70. Per group, interval radii cost 24, four applications of the factor cost at most 176, and the eight running sums cost eight. This gives the sealed quote

    35m + 70k + 208g ≤ 16,000.

The dispatcher costs one comparison on either route. The zero lookup costs six. Its positive-zero certificate ends at 50 credits. A nonzero stride route forms powers once for 91. At degree d, F=(d+1)(d+2)/2 fields cost

    4(d+4) + (d+1) + 15F + 6.

The terms are coefficient reads, the i+1 loop bounds, the field contractions, and the final radius and endpoints. This is 1,063 for d=10 and 4,273 for d=22. Each clipping costs 13 and the second stage intersects for ten more. The rectangle gate costs at most 429. This includes three initial operations, up to 63 per coordinate, 106 basic endpoint operations and 34 wide supplements of two credits each. A tiny check costs at most 20 and the strict exclusion at most 249. The latter includes five shared credits and up to 37 basic credits, ten lift credits and seven wide supplements per coordinate. These upper bounds also cover paths with fewer attempts.

| Methods | Mode 4 credits | Ladder fallback credits | Maximum ROM bytes |
|---|---:|---:|---:|
| Wide, Multi, Lines | 21,082 | 18,191 | 38,581 |
| Early | 22,597 | 18,191 | 39,395 |

These are safe upper bounds. No simultaneous attainability is assumed. The fallback bound adds one to the existing Ladder ceiling in `oblique_review/review.md`. All routes therefore finish within 24,576 credits, three attempts and 15 record visits for valid packets.

Mass fields require 510 or 2,610 bytes. In mode 4, g≥1 gives m+2k≤451 by credits and 13m+2k≤5,023 by storage. Eleven times the first plus the second gives 24(m+k)≤9,984, hence at most 416 exponentials. The arithmetic constraints admit g=1, m=381 and k=35 at exactly 7,680 bytes. This is a layout witness only. ROM traffic is bounded by one direction byte, 88 per exponential and 44(d+4)+3F for each degree read. The fallback ceiling is 16,787 bytes.

## Widths and exclusions

Set Q=2^344. For a signed segment (u,v), put x=(au+bv)/512. The outward interval has magnitude at most |1−exp(x)|+58/Q ≤ exp(|x|) in real units. The segment envelopes imply ∑|x|≤256(|a|+|b|)/512≤8. Each outward rescaling adds at most one integer unit. Induction gives a magnitude at most (Q+i)exp(∑|x|) through factor i. Using exp(4)<55 and i≤48, all products after rescaling fit

    F₀ = 3025(Q+48), at most 356 magnitude bits.

The listed sums fit H=262144(55Q+58). After rescaling and accumulation the magnitude is at most 64 ceil(F₀H/Q), or 386 bits. Products before rescaling are also below the result-lane limit.

The 48 public coefficient panels have ∑|cᵢ|(128h)^i≤64Q at norm h. The rounded moment error weighted by |cᵢ|h^i is below 0.00347 times the allowance 2^286. Every shifted mass field stays within 2048·128^i, since the extreme entries are exact multiples of the quantization unit. The binomial theorem gives the corresponding weighted bound on all partial sums. For stride and fallback, the largest mass radius is below 0.407Q. Thus the true positive mass and every enclosed mass differ by less than Q, giving lower endpoint above (2048/55−1)Q and upper endpoint below D=(55·2048+1)Q.

After clipping, use N=128D, C=2^126, U=2^133. The gate residual is bounded by 99CN+100UD and the strict midpoint discrepancy by 2CN+2UD. The floor-division numerator for the strict loss is bounded by (4CN+2UD)Q, since the denominator span is below Q. Its quotient remains narrow. Bounding four squared terms and their accumulations as in `bounds` gives 502 magnitude bits for multiplication operands and 1,005 for operation results. The limits are 511 and 1,023.

The tiny certificate verifies 2C|n|≤D_low at both endpoints in every coordinate. In units of the smallest positive BF16 this bounds each true coordinate by one half in magnitude. Zero is then a nearest vector, even at equality. For a separately confirmed nonzero target the best relative error is one. Strict exclusions also pass the independent BF16 distance test in `oblique_review/audit.py`, which relaxes the common mass to independent per-coordinate masses.

## Controlled replay

The CPU 3 run used CPython 3.12.14 on Linux. Each of 34 hand-constructed row sets ran through four methods and eight queries. All 1,088 complete events and 1,167 gates matched both checks. There were 1,035 deliveries, 14 inconclusive boxes and 39 exclusions, including 12 tiny cases. All five packet modes occurred.

The 15-group controls hit quotes 15,965, 16,000 and 16,035, with the last forcing fallback. Another 16,000 case reaches the second Early gate before an exclusion. Two weighted copies of (1−z)(1−z^200)+(1−z²) force a split fallback, since the stride-two quotient is dense while the primitive quotient is 2+z−z^200. These are public branch tests with no held-out interpretation.

The largest observed bill was 20,796. The maximum input and result widths observed were 498 and 997 bits. Forty exact budgets reproduced the unrestricted events. All 1,648 shortened budgets held safely, covering denials in all 15 active tariff categories including 174 wide supplements. The suite rejected 356 altered events and checked 40 timing-only replays. The pilot and first-pass files preserve earlier control sets.

Run from the project root. The retained results include reader dependency hashes and a table digest.

```sh
umask 077
export TMPDIR="$PWD/stride_review"
taskset -c 3 python3 -IBS stride_review/checks.py > "$TMPDIR/replay.json"
cmp stride_review/results.json "$TMPDIR/replay.json"
(cd stride_review && sha256sum -c SHA256SUMS)
```
