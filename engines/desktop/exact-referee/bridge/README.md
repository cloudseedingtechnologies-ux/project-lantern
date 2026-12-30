# V72.3 • Which assumptions need a separate proof?

**The ten named statements are conditional mathematical results.** The archived log names all ten and includes no `sorryAx`. No Lean, CUDA, archived program or producer script was run. This review models selected source expressions on synthetic data. None of the hypothetical deliveries below was observed. These controls establish discrepancies in individual quantities and an external scoring rule. They leave the end-to-end candidate verdict open.

## Reproduce

Use the original V72.3 ZIP with SHA-256 `66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90` as ZIP. From this directory run

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS controls.py "$ZIP" "$work/out"
cmp expected/controls.json "$work/out/controls.json"
```

The reader checks the ZIP pin, all 96 internal digests, the source and log digests and the ten names. Output creation is exclusive. Codex Cloud CPU, CPython 3.12.14 and 3.13.5, standard library, no random seed. Both produced SHA-256 `cc1d0f6824d0ff267fddb842e1dc585b640ae5c469ee61fb6c2e5a99a2069c0a`. The existing-output control was refused.

Assume serial source order, no reassociation, gradual underflow, nearest-even for indicated ordinary operations, directed rounding where specified, and exact conversion of stored BF16 to binary32. The model uses integer and rational rounding. In the examples square roots of zero and of exact powers of four are exact. The scalar scoring examples have zero or one active coordinate, and all reported differences and squared differences in those examples are exactly representable. References to lines below refer to `gpu_v72_3/lantern_v72_3_gpu.cu`.

## From the theorem to a delivered answer

Let y be the true vector, z the actual rounded answer and E an upper bound on ‖z−y‖₂. If 11E ≤ ‖z‖₂ then 10E ≤ ‖y‖₂ by the reverse triangle inequality. Lines 1272, 1585 and 1766 compare against a lower estimate of the delivered norm. The Lean composition theorem assumes the total error bound and the triangle inequality as premises. Its integer algebra does not discharge those numerical premises. The C2 theorem concerns scalar integer residuals and presupposes the residual-sum bound. In a real vector proof one can use the Euclidean triangle inequality on the same pivot decomposition with valid vector norm bounds. At y = 0 the exact test 10‖z−y‖₂ ≤ ‖y‖₂ requires z = 0.

## Three controls on upstream bounds

1. **Mean residual** at lines 667–713. Put BF16 first coordinates [1, 2⁻⁵⁴, −1, 125 zeros] on one cold page. All other coordinates are zero. The middle addend disappears in binary64 both in the original sum and in the second residual sum with stored c = 0. The exact mean residual is 2⁻⁶¹. The advertised upper endpoint is the binary32 upward conversion of the binary64 literal 1e−36, below 2⁻¹¹⁹. The Lean C2 mean premise fails with n_delta = 128 times this endpoint. If all ideal weight intervals were [1,1] with pivot one, the abstract formula would omit a residual 2⁻⁵⁴ while charging less. Actual weight intervals can have enough width to cover that difference. No such singleton interval is assumed to occur. A page with adjacent +1 and −1 followed by zeros provides a successful control.
2. **Key quantization** at lines 635–652. Choose one BF16 key coordinate [−2⁻⁶⁰, 127 copies of 255]. The binary32 step is one. At code 255 the real reconstruction is 255−2⁻⁶⁰. The binary64 expression rounds to 255. The computed maximum error is zero so the relative and conditional absolute padding both contribute zero. Setting the minimum to zero gives a valid endpoint. Other terms at 971–979 may absorb the missing charge.
3. **Upper norms** at lines 248–272 and 488–515. Feed the binary32 helper [2⁴¹, 2⁻¹³³, 62 zeros], both nonzero components representable as BF16. After the nearest scale 2⁻⁴⁰ the second component vanishes. The unscaled upper endpoint is 2⁴¹, short in squared norm by exactly 2⁻²⁶⁶. The binary64 example [4, 2⁻¹⁰⁷⁴, 62 zeros] loses the final bit on the first half scale, leaving a squared shortfall of 2⁻²¹⁴⁸. The latter example tests a general binary64 helper outside the BF16 input domain. Downstream padding could still cover either discrepancy.

For general-purpose bounds, compute the residual against the actual stored centroid with exact dyadic summation, evaluate the key reconstruction difference as an exact dyadic, and scale magnitudes upward for upper norms and downward for lower norms. Check final rounded enclosures independently. These are suggested tests and repairs, with no candidate change.

## A scoring distinction

At lines 1802–1829 use four zero-valued sinks before the mean-residual page above and all-zero Q and K. Each exact weight is 1/132. With p = RN64(1/132), scaling p by 2⁻⁵⁴ yields less than half the upward spacing at p. The serial reference accumulates p, loses the middle term and cancels to zero. The exact target is 1/(132·2⁵⁴). For hypothetical z = 0 the comparison at 2088–2091 or 2220–2225 would see zero error. The exact relative error is one. In a separate example y = 0 with z = 1/16, the same scoring expression checks absolute error against about 0.1 and would accept. The exact rule rejects. Positive and boundary controls y = z = 0 and (y,z) = (10,11) pass, and (10,12) fails. The residual example assumes exp(0) = 1. The host comparison also adds 1e−12 to the threshold. Tight cases need an independent enclosure and the exact fraction 1/10.

The candidate zero branches have separate predicates at 1267, 1550 and 1754. They are distinct from this reporting calculation. Nothing here demonstrates an incorrect native acceptance, changes a historical vote or qualifies Real V72.

