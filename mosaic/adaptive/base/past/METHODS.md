# Compass and Mend checks

See Lantern_Compass.pdf for the four-lane model, FOLD.md for the original table bounds, and REFEREE.md for independent decisions. The following are our working proofs for the added mechanisms.

## Compass

Use the original Shore planner with H = 16. For an admitted compact plan, let M be the smaller axis support and J the number of distinct sites. At M = 4 and J = 1,024 try Fold. On failure retain the paid base path. If M > 16 and there are no prior radial proofs, compute the covariance using all physical multiplicities. Enumerate primitive non-axis directions with first coordinate positive and taxicab length 9 through 16. Minimize the normalized second moment by exact cross multiplication. Loop bounds and the finite direction set are structural. All score products, covariance, comparisons, sign work and two packet walks are billed. If the span exceeds 320, skip the added proofs. The direction is a proposal, so selecting the wrong one can only reduce coverage here.

For a selected direction there is only one positive and one negative legal multiple. Primitivity ensures integer multiples, and twice its taxicab length exceeds the limit of 16. For each lane pick a representable contact t from the original anchor selector. It can be zero. For the given direction and its negative, compute the signs of the residual about t / 2^18 as derived in the report. Per-lane field mass satisfies sum of absolute V_s at most 2^18 and |t| at most 2^18, so sum of absolute C_s is at most 2^30.

Let Q = 2^1016 and K = 2^508. Evaluate 104 terms for exp(1/512) by descending integer Horner from Q. The omitted tail in Q units is at most 2Q / (512^105 times 105!), below 1. Each floor loses less than one unit and all intermediate loss propagates with ratio at most 1/512 per step. The seed is low by less than three units. Multiply it into each preceding power and floor once. Write z = exp(1/512). For deficits d_i in Q units, d_0 = 0 and

    d_(i+1) <= z d_i + 3 z^i + 1
    d_i <= 4 i z^(i-1) < 2560      for 1 <= i <= 320.

This follows by expansion and exp(320/512) < 2. The split product computes the exact floor by the identity in FOLD.md. The signed dot error is below 2^42. The 2^52 guard is conservative. High and low sums represent H K + L even for negative coefficients. Floor carry gives q = H + floor(L/K). For q > 0 the residual is positive and at least K. For q < −1 it is negative with magnitude above K. Otherwise combine only the low remainder and q K, then demand the guard. No full unscaled dot product is formed in the reader.

The sign tag has the sign of the negative ray and odd parity if and only if the sides differ. It is emitted only when both sides have a proved sign. Existing Shore contact repair consumes it only on a matching line and contact within one fixed-point tick of the candidate center. These normal midpoints or zero are isolated by far more than the interval error of the active scale. A signed side selects the nearest adjacent level. A zero contact selects the sign of subnormal underflow, without treating a small interval as an exact zero. The two result cases are never decided from a guessed slope. Four terms add at most 24 bytes to a 7,584-byte compact payload, so the new payload stays at or below 7,608 bytes. When existing terms are present this extension declines to replace them.

The separate script rays.py checked every packed term against independent physical enclosures. It verifies all signed projections and compares the recurrence to full-width offline products. This also tests direction indexing and sign decoding. A zero result inside the new guard never produces a sign term.

## Mend

Changing one occupied key moves the entire aggregate at that site. The frozen Compass recognizer expects exactly four complete strips. Our stress moved both rows from one position along a vector orthogonal to a scheduled address, producing a fifth short-axis value. At the protected address each changed score is identical to its original. Other addresses must be recomputed. The move log is never an input to Mend.

Find a singleton axis slice and a slice with 255 distinct long-axis positions. Try legal 256-position supports starting at −128 or −127 and put the singleton aggregate into the gap of the virtual strip. Require complete Fold admission. Even if the virtual reconstruction is ambiguous, the following identity holds for any successful placement. For the physical singleton key p, virtual key r, count and value aggregate C, and address q, the field vector is

    physical = virtual + (exp(q·p/512) − exp(q·r/512)) C.

The reader appends nine signed 32-bit fields, 36 bytes, to the virtual packet. Each site weight has absolute error below 58 in units of 2^-816. The correction increases the field error by at most 116 times 2^18, less than 2^25. Combining with the Fold bound gives less than 2^37. The true physical count remains 2,048, guaranteeing the same positive denominator bound. Since (2^133 + 2^126) times 2^37 is below 2^176, the original rounding and feasibility guard is unchanged. The correction multiplies signed 408-bit limbs separately. Peak charges are measured, and exhaustion of the query meter returns HOLD.

This specialist assumes an eligible virtual packet. If its search fails, no fallback is priced or claimed. Costs in repair/summary.json include its own preparation, repeated virtual passes, source reads, public starts and query charges. These are standalone results. Combining selector branches in production would require separate billing. The moved case modifies one site, without assuming a solution for multiple moves.

## Accounting

One-time credits are charged per stream. In the main comparison all of Compass, Keep, Fold + Shore, Shore and Harbor pay 39,159 public credits per stream. For Fold the four modified error constants replace the corresponding Shore bank constants at the same construction prices. The exponential table bytes are identical. Ripple pays 33,251 and dense Horner pays 91,033. A full 512 bytes is charged per summary visit, plus actual public block reads. Raw rescans are accounted for. The original compact construction is included even on a successful Fold route. Only one packet and one table variant are needed for the serving path. Building both for comparison, interpreter object overhead, receipt computation, hashing, structural packet parsing, loop and index mechanics, local scratch traffic and oracle work are outside the inherited arithmetic model. Measurements of Python peak memory, latency and energy are absent. No hardware acceleration claim follows.

Every panel row is identified by stream digest, signed address and request index. Intersections compare individual words and masks. Independent truth uses physical keys, values, and the actual output. The eight repeated-word classes with mixed verdicts give a lower bound by summing the smaller class count in each group. Restrict this statement to a classifier that only sees the stream and the rounded words, without the signed address, residuals, or any additional evidence.
