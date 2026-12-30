# Facet • a retained precision interval for the dense branch

The domain is 2,048 physical rows (x,y,v₀,v₁,v₂,v₃) with integer fields in [−128,128]. The 544 allowed queries have integer ticks (a,b) with 1 ≤ |a|+|b| ≤ 16. Put s = ax+by, T = exp(1/512), and define

    Xⱼ = 2^126 Σᵢ vᵢⱼ T^sᵢ / Σᵢ T^sᵢ        in least BF16 units
    Yⱼ = 16 Xⱼ                             in compact units.

A numerical delivery requires 100 ‖X−Z‖² ≤ ‖X‖², with equality allowed. Nearest signs, tie handling and proof of nearestness are scored separately. A signed word difference from the closest vector can still be an accurate delivery.

## Retain four independent scales

MirrorLive forms a mass d and signed numerators nⱼ by multiplying two positive Q234 floors and shifting the final sums down 124 bits. Work from those full integers before the shared 39-bit numerator scaling. Replacing its temporary record writer via a private view leaves the paired contractions intact. The published MirrorLive proof covers their exact integer action. For D and Nⱼ denoting the physical sums at scale 2^344,

    0 ≤ D−d < E_D = 56 · 2^11 · 2^110 + 1
    |Nⱼ−nⱼ| < E_N = 56 · 2^18 · 2^110 + 1.

Indeed the two true positive factors u,v obey u+v ≤ exp(4)+1 < 56 since the absolute exponents sum to at most four. Replacing each by its Q234 floor loses less than (u+v)·2^−234 in their product. Add one for the final floor, including for negative values. The true mass exceeds 37 · 2^344. The integer d exceeds 2^349. The exact perturbation obeys

    |d Yⱼ − 2^130 nⱼ| < 2^130 (E_N + 128 E_D) < L = 2^265.

Hence the pre-jam ratio is within 2^−84 in compact units. The bound applies also at the unit endpoints, where taking a truncated quotient first can needlessly suggest a tie.

For each unmasked lane use A = 2^130 |nⱼ|, u = floor(A/d), s = max(0, bit_length(u)−12), W = 2^s d. Form q = u >> s and r = A−qW. This is exactly one Euclidean division followed by truncation. If r ≠ 0 and q is even, increment q and replace r by r−W. This round-to-odd encoding ensures |r| < W. The signed center is sign(nⱼ) q 2^s in compact units. The sign lives in bit 19. The magnitude field is (s << 11) + q. When s > 0, q is at least 2,048. When s = 0, q may be smaller. In both cases q ≤ 4,095 and s ≤ 126. Consequently the existing packed scale reconstruction applies.

Call a lane tight if q ≠ 0, q mod 16 ≠ 8 and |r|+L < W. Then true signed magnitude is strictly within one mantissa unit of q with a fixed sign. The local BF16 step is 16 such units. All nearest midpoints in the binade occur at residues 8 modulo 16. Open endpoints suffice, even at distance exactly one. At the lower binade seam the first smaller midpoint is 4 mantissa units below 2,048. At the upper seam the next larger midpoint beyond 4,096 is 16 units away. For s = 0 the subnormal spacing continues down to zero. Thus rounding this center gives the physical nearest word, including signed underflow. In all cases, including loose lanes, distance to the signed center is less than (1+2^−84)·2^s compact units.

**Wide refinement.** If q ≥ 2 and |(q mod 16)−8| ≥ 2, the guaranteed open radius of two mantissa units also excludes zero and all midpoints. No signal-size test is needed. This second criterion resolves the specific false warnings close to saturation. It requires no new retained bits.

## Contacts and true zeros

The projected coefficients of a lane are its sums Vᵣ at each occupied score r. Let cᵣ be the corresponding count. A zero numerator is equivalent to all Vᵣ vanishing. The nontrivial direction follows by clearing the negative powers and using the transcendence of T, whose 512th power is e. Testing only when the unscaled absolute numerator is ≤ E_N cannot miss a true zero. MirrorLive already computes the exact projected zero mask there. Globally zero lanes from equal key pairs can use the original site's witness. All masked compact fields are forced to zero.

Any rational target mean requires the projected coefficients to be proportional to the counts by the same argument. The mean must equal the unweighted mean. For m = Σᵢ vᵢⱼ its exact compact coordinate would be m · 2^119. A nonzero BF16 midpoint of this form requires |m| = o · 2^e with o odd and 257 ≤ o ≤ 511. Its normalized scale is s = 116+e. The 12-bit mantissa is 8o. Such a value is at least eight mantissa units inside its binade. Thus even the loose error cannot change the candidate scale. Wide may omit the identity work when all remaining loose lanes have s < 116.

The reader's preparer verifies 2,048 Vᵣ = m cᵣ at every projected bin before assigning an exact contact cell. Where useful it first checks the stronger sitewise relationship. Multiplying a query by any nonzero scalar preserves its partition of the rows. This permits one identity check per primitive direction. The only replacement center is the exact signed dyadic coordinate m · 2^119. Its even midpoint remainder drives the normal ties-to-even rule. Any unproved lane keeps its precision warning. No nearest verdict or returned BF16 word appears in the packet.

## A direct accuracy and exclusion gate

For d and n denote t = bit_length(d)−40 and p = max(0, bit_length(max |nⱼ|)−39). As in Split, the high path receives the nonzero cells with −1 ≤ p−t+125 ≤ 4. If p−t+125 ≤ −2, then the peak pre-jam |X| is below 1/2. The compact integer magnitude is at most 8. If p−t+125 ≥ 5, then p > 0, and at least one pre-jam |X| exceeds 16. That largest lane cannot be masked by the numerical bound on zero lanes. Its encoded compact peak is at least 255 even after jam or an exact identity replacement. All-certified-zero cells receive +0 directly. The reader itself uses the following more conservative tests, leaving a gap should any premise fail.

* If the encoded peak is at most 10, then every s is zero and every |Xⱼ| is below 12/16. The nearest distance to the BF16 grid in a lane is at least |Xⱼ|/3. With nonzero target, this strictly excludes every BF16 vector at 10%.
* If the encoded peak is at least 250, let C be the four decoded centers in least BF16 units. Then ‖C‖ ≥ 250/16. For s > 0, the displacement per lane is less than |Cⱼ|/1024. For s = 0 it is less than 1/8. Thus ‖C−X‖ < ‖C‖/1024 + 1/4. Ordinary BF16 nearest rounding has ‖Z−C‖ ≤ ‖C‖/256 + 1 including all four subnormal terms. The ratio is strictly below

      (5/1024 + (5/4)·16/250) / (1−1/1024−(1/4)·16/250)
      = 10865 / 125827 < 1/10.

The nearest computation itself rounds q/16 to even, adding 128s to the resulting magnitude and restoring the sign. A carry to the next binade has the same encoding. An uncertain sign remains visible in the returned mask. The proof is of the contract. It makes no claim that the error observed on any row reaches this worst case.

## High cells

The original extension chooses the same flagged addresses and retains its original normalized high sums. Their true magnitude is below 33 in least BF16 units by the screen and the Q234 bound. For width w bytes in addition to 20 low bits, F = min(522,8w+12). Each signed center μ requires at most F+7 bits including sign, at most 8w+19. The two highest bits therefore agree. In the highest bit store the sign XOR the lane's projected-zero indicator. Recover the original numeric field by sign-extending the bottom 8w+19 bits. This carries an exact zero test without changing the numeric inputs to the original distance gate.

For completeness, in the Step method T is floored at Q672 and repeatedly multiplied with a floor after every product from score minimum to maximum. The wide multiplication splits inputs at 336 bits with cross carries before the last shift. One step costs less than two units of relative loss in Q672, because the starting value and all subsequent retained weights are at least one on the real scale. Up to 4,096 factors lose less than 2^13 · 2^−672 relatively. Before the final floor division a weighted mean in least BF16 units changes by at most 2^134 ρ/(1−ρ) for loss ρ. At F ≤ 522 this is below one fine unit.

When more than 57 high cells are selected, F ≤ 268. The Q480 path applies at most 13 factors per one-dimensional score, or that many for each axis. Each intermediate lies above exp(−4) before small losses. A factor and a product floor each cost less than 64 units at Q480 in relative terms, so even the two-axis weight loss is below 2^13 · 2^−480. The separate final floor of each axis sum after multiplication loses less than one additional Q480 unit. With denominator above 2^485, the induced perturbation, including that floor, is below 2^−268. Consequently every high path satisfies |2^F Xⱼ−μⱼ| < 2, including its final Euclidean quotient. An exact projected zero has μ = 0 or −1 under this bound together with the pre-division error below one. Its nearest is +0. For each unmasked lane the reader warns if |μ| < 2 or any midpoint lies strictly inside the radius-two interval. A center at or below −2 producing numerical zero receives the negative sign.

The high path retains Split's exact sufficient upper inequality ‖99X−100Z‖² ≤ 100‖Z‖² using an inflation of 198 in each fine coordinate. Its strict exclusion uses a lower bound on the distance to the nearest grid and an upper bound on the norm. An inconclusive result remains HOLD. No per-query cap is relaxed.

## Billing and memory

The public image and startup of 91,033 credits are those in dense_design/deliver. The full MirrorLive estimate is retained, including its output stage, even though it no longer has to pack the original Quartz rounding fields. The replaced jam stage uses ordered meter operations. The inherited extension charges only its remaining work. The additional raw scans for pending mean and projection tests, global grouping cost, identity lookups, ternary packing, high-bit updates, and the price of unsuccessful work are included in the setup records. As in the inherited accounting, fixed field placements, index generation, loop control, external assertions and host-side diagnostics are structural. Read totals use the same raw, public and online summary byte conventions. Internal stores, summary read–modify–write traffic at setup and physical cache traffic are outside those totals.

A temporary 28-byte record fits where the previous one lived. Twelve 512-byte compact pages retain 544 11-byte cells and page metadata. The unchanged high storage occupies at most 19 more pages. The 15,872-byte packet never grows. The compacting scan moves forward with output ending before the next source cell. No simultaneous second full image is required. Compact tags 0 through 15 encode ordinary zero masks. Tags 16 through 61 remain the prior high indices. Tags 128 through 208 hold four ternary state digits (ordinary, exact zero, wider bound). The unused tag 255 marks a transient high slot. The signed exponent and mantissa fields contain the numerical center, irrespective of the precision flag.

Use the preceding MirrorLive scratch bound of 64,642 bytes with streaming cell temporaries. After releasing contractions a pending list fits in 544 × 4 bytes, the high zero masks in 272 bytes and the direction cache in 160 bytes. Two 14,336-byte radix buffers plus at most 28,672 bytes of site data, 1,028 counter bytes and that pending metadata fit before the projection step. The projection uses 4,097 slots of 12 bytes (12 count bits and four signed 20-bit sums), the same metadata, and a few temporaries. In the inherited extension release the pending list and cache before high work. A 512-element Q480 prefix at 61 bytes, 2,048 sites at 14 bytes, 13 coefficients at 61 bytes, 544 triples at three bytes and 272 mask bytes consume 62,601 bytes. The 256-prefix axis schedule can reuse its memory with a 257-element table and at most 32 × 5 accumulators of 128 bytes plus raw row indices. The one-query path sees a two-byte public record and one or two 512-byte packet records. The logical sum 20,480 + 15,872 + 69,649 + 65,536 + 128 remains 171,665 bytes. These are constructive numerical layouts. Interpreter memory and time are separate.

All nearest and acceptance assertions rely on re-establishing the packet from the original wire and an expected policy via the corresponding receive routine. The low-level meter takes a trusted in-memory plan. Neither that interface nor an untrusted checksum establishes provenance.
