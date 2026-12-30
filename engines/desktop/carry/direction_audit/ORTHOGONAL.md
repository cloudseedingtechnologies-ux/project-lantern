# Projected receiver checks

`orthogonal.py` checks both the projected and earlier direction records. The earlier receiver restores the old suffix fields and prior packet. For a projected record the new check recomputes all five physical Q344 sums from equal-logit groups. It takes the signed minimum and maximum of the projected numerator over the four coordinate intervals. Both denominator endpoints must pass for both the projection and the individual components.

The module docstring gives the norm reduction. The vote squares the two signed endpoints, includes zero if the interval crosses it, and adds the residual allowance only to the upper bound. A strict lower-bound failure of the norm gate excludes all candidates only after the nearest-word and collinearity checks. The caller supplies the certified prior and the original second proposal. These controls exercise the extra vote independently of earlier outcomes.

## Deterministic fixtures

Write P as `4(z−1)^13` and E as `(z−1)^r(1+z)^t`. At each key `(h, slope*h)` use the coefficients of `z^h` in `(P+E, P, 0, 0)`. Emit repeated physical rows by clamping each remaining signed coefficient to [−128,128] and subtracting the emitted ticks until exhausted. Pad to 2,047 rows with all zeros and append `(0,1,0,0,0,0)`. Build the earlier Band packet and replace just the suffix at `(1,0)` with direction `(1,1,0,0)` and e = 56.

| Slope | r | t | Code | Suffix bits | Words | Extra vote | Single-bit rejections |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 20 | 2 | 79 | 16 | (1,1,0,0) | YES | 328 of 328 |
| 2 | 21 | 4 | 12 | 32 | (1,1,0,0) | YES | 408 of 408 |

Both projected coefficients differ from the earlier pivot formula. Both fixtures reject the pivot coefficient, a one-unit coefficient error and e = 160. The sweep flips each bit of the changed cell, all five limbs and unrelated bytes 0, 15472 and 15871 independently.

Four mixed packets covered all 14 projected tag bands and the earlier layout. A separate synthetic check compared 11,480 arithmetic votes with the absolute-value formula, including signed zeros, exact half-step guards and strict exclusion ties. All agreed. These are finite offline checks on one Cloud CPU with Python 3.12.14, `taskset -c 4 nice -n 19 python -B`. The existing controls and verifier are unchanged.
