# Radial panel 1.0

Private, CPU-only synthetic Lantern controls for signed BF16 rounding and the exact 10% vector criterion. No real-model or hardware performance claim. V72 remains on HOLD. Archived 407 stays quarantined and #426 stays paused.

## Reproduction

Commit the algorithms, grade policy and this manifest before unsealing the generator or drawing a seed. Use one 32-byte seed and keep the original order. Do not redraw. The self-test seed is bytes(range(32)). No candidate reader was used in construction or self-test. On an authorized CPU, from this directory, use stock CPython 3.12.

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS selftest.py | cmp - expected.json
    python3 -IBS selftest.py --seed "$SEED_HEX"

Use runpy.run_path("generate.py")["cases"](seed_bytes) to iterate (name, family, rows, queries). There are 24 distinct wires, 558–1,024 distinct sites per wire and 260 requests. Ordered rows have six signed integer ticks. The original 20,480-byte planar wire and the ordered 16-bit row digest are recorded separately. The reader receives only the physical input and normal query arguments. Keep all construction metadata and checker outputs offline.

The seed randomizes wire order, row order, signed axis and lane permutations, and query order. Paired controls share transforms. The mathematical families and query orbits are fixed. This panel tests generalization to withheld constructions. Its draws do not estimate real frequencies or independent samples of numerical difficulty.

## Construction

On a primitive ray q write s = q · (x,y), T = exp(k/512) for signed integer k, and D(T) = Σ c_s T^s for projected row counts c. For tick sums V and center m/512 define R_s = 4V_s − m c_s. The physical mean is exactly m/512 + R(T)/(512D(T)). Odd m of 257 or 259 is a BF16 midpoint. Other centers are zero or a constant one-half. Projected integer sums are encoded with exact row divisions. Integer counts satisfy midpoint congruences before any ballast is added.

Let P_n be the product of n factors (1 − T^r) from fixed stride prefixes. E and D come from direction_draw/deliver/generate.py, SHA-256 2ae8a45e0a5e4b2218c9aa2b18b7f15f942e8c6232467a23023f03445c15bde9. Y comes from budget480/deliver/contact.py, SHA-256 7f53fcdf8e3028f0aa796b1f604c1c4f22d27c58a261afa5a07189c14c8aed3f. Neither prior file is required at run time. A common power of T translating the support never changes a sign.

* Switch and triple multiply the contact by (2 − T^178)(2 − T^119) and optionally (2 − T^89). Two or three sign changes occur at successive positive samples. A variant reverses the middle factor to 2T^119 − 1, moving a crossing to negative multiples.
* Echo uses A = P_n(1 + T^20 + T^25 − T^195 − T^249) and B = T^80 P_(n+5). The lanes A − B and A + B have identical polynomial moments through degree n+4 and opposite signs at k=1. Single uses this split across midpoint wires. Dual places A and −A ± 4B at two distinct midpoints on one physical wire.
* Fork puts two independent contacts on q = (4,1) and r = (4,−1). For each integer s set t = 8 floor(s/8) + ((−s) mod 8), x = (s+t)/8 and y = (s−t)/2. One lane has order 65 or 67 on q, the other on r. The complementary lane drops to order five or six. The projections are distinct and do not share one sign test.
* Edge keeps the projected residuals fixed at 558 and 559 sites. Wide uses 1,024 sites and moves denominator-only ballast between extremes. Exact pairs distinct physical keys at the same score to make strict zero and midpoint ties.
* ULP uses four wires in two pairs. One tick numerator is 4T^−7(1 − T)^13. The other is a much smaller signed contact. The partners differ only in denominator ballast by T^a(1 − T^b)^6. Counts and moments up to degree five agree. The sites were chosen by centering a seven-site ballast near each target, then adjusting integer finite differences of increasing degree until successive sixth differences bracketed it. The first pair straddles the 10/9 subnormal-unit boundary, the second straddles 10/11. At k=1 each pair contains one PASS and one mathematically impossible BF16 answer. No change in the two signed numerators is needed.

## Independent checks and scope

selftest.py reverses the lane transforms on physical rows and works from projected coefficients. It encloses exp(|k|/512) with 96 exact Taylor terms beyond the constant and a tail below twice the next term, since |k| ≤ 4. It evaluates with outward-rounded 720-bit integer Horner steps. Reversal for negative k cancels a positive common scale. The field order gives the multiplicity at T=1 by successive exact partial sums. A null value denotes the zero polynomial. Signs are those of the centered residual, before lane transforms. In below348, Y marks a proved nonzero deviation below 2^−348, 0 an exact zero residual and a dot an unmarked deviation. There are 108 Y entries across the axial checks, counted by lane and query.

For the four ULP decisions the tiny coordinate rounds to signed zero and the second magnitude rounds to one subnormal unit. If their true magnitudes in these units are u/D and v/D, the all-vector gate is exactly 100(v−D)^2 + 99u^2 ≤ v^2. The checker proves the side with directed integer bounds. Nearest coordinatewise minimizes Euclidean distance, so a strict failure excludes every BF16 answer.

The self-test checks 180 axial addresses and leaves 80 off-axis addresses for the independent grader. It certifies residual signs and the four specified ULP decisions. Independently grade full words, refusals, budgets and accuracy on all 260 requests. Never count witness checks as additional requests.
