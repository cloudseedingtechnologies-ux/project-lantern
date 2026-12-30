# Prism packet review

`verify.py` exports `layout(rows, quartz, packet, rom)` and `verify_truth(truth, boxes)` with the earlier Halo API. The caller supplies a certified Quartz record for the rows. The checker reuses the Halo review for the public ROM, Quartz intervals, jammed lattice, nearest-even words and interval transfer. It reapplies the narrower screen, searches all byte widths for the largest fit in 19 pages, verifies page metadata and local ordinals, and checks every tail and padding byte. The planar referee checks physical containment for every tail.

The two separable modes have identical integer results. The checker verifies the declared mode and its arithmetic. Packet bytes alone cannot establish which axis was processed first. Equal projected logits can have different truncated axis products, so the checker combines only identical rows. It floors each signed field once after the whole sum. Reader behavior, costs, mode selection policy and scored data are outside this review.

## Radius

Let S = 2^480. Each ideal partial exponential is greater than 1/55. A truncation loses less than 55/S in relative terms. At most 23 truncations give at most 1265/S relative loss per weight, since products of downward approximations add at most their individual relative losses. The axis product therefore loses at most 2530/S. After whole-sum floors,

    |T − SD| ≤ 2530D + 1
    |V − SN| ≤ 128·2530D + 1
    |V/T − N/D| ≤ (256·2530D + 129) / ((S−2530)D − 1).

Since D > 2048/55, scaling by at most 2^452 leaves less than 0.0025 error. Flooring the signed ratio adds less than one unit. Radius two suffices under the stated operations.

## Controls

The private fixtures reuse the Halo review's synthetic finite differences. Independent column sums in both orders exercise the separable modes. A separate cancellation test distinguishes direct and separated weights and checks the final signed floors. Five full packets covered 0, 43, 70, 87 and 105 screened entries. Checks passed on 2,720 headers and 305 physical tails. All 14 mutations were rejected. Width selection matched the closed formula for all 545 possible counts. Only the five listed counts were exercised as full packets.

Reproduce from the project root on Linux x86-64 with isolated CPython 3.12.14, CPU 4 at nice 19.

```sh
taskset -c 4 nice -n 19 bash -o pipefail -c 'python3 -IBS prism_review/checks.py | cmp - prism_review/results.json'
(cd halo_review && sha256sum -c SHA256SUMS)
(cd prism_review && sha256sum -c SHA256SUMS)
```
