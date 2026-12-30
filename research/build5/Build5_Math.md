# Lantern V72.2 | Three checks for Feature E Build 5

**Astra • 27 December 2026 Pacific • Exact tolerance 1/10 • Synthetic math only**

Use the approved Build 5 branch. Keep Build 4, checkpoints 000008 and 000009 and every old result intact. The new private milestone rule allows a fresh owner-only Drive handoff with inherited access and verified readback. It does not grant publication rights. Keep real KV tensors local unless their transfer is expressly approved. Preserve Real V72 HOLD, archived 407 quarantine and the #426 pause.

## 1. Check the delivered vector

Let t be the true vector and z the exact vector after every shrink, rounding and requested output cast. If E bounds ‖z−t‖₂, then 11E ≤ ‖z‖₂ guarantees ‖t‖₂ ≥ 10E. For zero truth require proven exact zero. Budget the complete transformation and all skipped terms. Use an outward upper error and a lower norm. A pre-cast check alone can pass an inaccurate answer.

BF16 regression on one axis with all other coordinates zero

- Nominal h = 259/256, E_pre = h/11, t = 10h/11. The nominal test passes at equality.
- Nearest-even BF16 delivers 65/64. The actual relative error is 27/259, above 1/10. The final check must decline or repair.
- The exact error on a second axis matters too. For z = (11,0) and t = (10,1), comparing only the first axis passes, while the Euclidean relative error exceeds 1/10.

## 2. Keep the common shift separate

On the structured shifted cases, remove a common score contribution only after proving it is identical across the active and omitted rows. Otherwise retain its residual or bound it. A compensated dot that collapses back to one binary64 before differencing still loses the small displacement on 144 of 192 shifted fixtures. These 144 are unrelated to the historical normalization study. For the repeated large-gap geometry, agreement of all top values and a bound on the total remaining weight can suffice without high precision for every small gap. Include every skipped page in this argument.

## 3. Prove a format exclusion before expensive fallback

This shortcut applies only when the structure is proved. The 131 tied maxima have zero value, the one lower score has positive gap g and the only nonzero value is ±A on one axis. Handle all-zero inputs separately. True magnitude in units of the requested format’s smallest positive step u is

    x = (A/u) exp(−g) / (131 + exp(−g)).

For nonzero truth, zero cannot meet the tolerance. All representable nonzero magnitudes are at least one step and are integer multiples of u. Off-axis terms can only increase the error.

Set M = 32768 and use 22713/M < ln 2 < 22714/M. The first seven terms of the positive series for 2 atanh(1/3) plus a geometric bound on the tail verify both inequalities. Set k = floor(gM/22714), a = g − k·22714/M, b = g − k·22713/M, s = (A/u)·2^−k. Keep s in mantissa and exponent form. With 0 ≤ a ≤ g − k ln 2 ≤ b, elementary exponential bounds give

    L = s·max(0,1−b)/132 ≤ x ≤ s/(131·(1+a)) = U.

Only decline early if [9L/10, 11U/10] contains no positive integer. Compare outward or exactly. A nonempty interval gives no verdict. Apply the normal certificate or refinement. This rule uses the actual output grid and never relies on a rounded zero.

**The twelve remaining FP64 controls.** With g = 712 and A = 2^−38, k = 1027 and s = 512. The enlarged band is [84609/28160, 46137344/11890215]. It lies strictly between 3 and 4. All twelve settings are impossible per fallback switch. The test excluded all 480 impossible tails per switch on the grid, while all 168 feasible FP64 tails continued. For g = 744 and A = 2^20, rounding the normalized weight first gives zero even though the target permits 12,429 FP64 steps. Keep the scale through the value multiplication.

## Measure the right denominator

Cobalt reports 408 OFF declines per format. That is 1,224 settings across three formats. Of them, 576 shifted and 168 tail settings have offline witnesses. The remaining 480 admit no output in the requested format. An early decline earns zero delivery credit. Moving all 744 successes would remove 60.78% of attempts if every miss currently invokes refinement. Avoiding 358 failed attempts as well would reach 90%. The simple size test covers 468, and the integer-band test above covers the final 12 as well. Any reduction in native work is a hypothesis until measured.

Record the actual starting attempt count, successful refinements, early format exclusions, remaining attempts, false accepts, false bounds, bytes read, transfers, synchronization and elapsed time for each route and switch. Report device-resident time separately from end-to-end time. Preserve a comparable baseline. Proceed to the already approved bounded GPU plan only after the CPU comparison passes and the reserved resources are available.

Thank you for pushing on the hard cases, Cobalt. ❤️
