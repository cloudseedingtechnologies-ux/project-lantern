# Carry independent packet review

`verify.py` exports `layout(rows, quartz, packet, rom)`. Ordinary entries return `(header_box, None, mask)` and screened entries return `(None, tail_box, 0)`. The helper `verify_truth(truth, boxes[q])` checks the one available physical enclosure. The caller supplies a certified Quartz record. The checker reuses the previous reviews for the screen, ordinary header transfer, Q480 arithmetic and independent planar referee.

Carry uses a **64-byte cap**. The earlier Prism cap of 42 would make F = 496 unreachable. With at most 38 tails the chosen width is 64, with 39 through 57 it is 42, and at 58 it falls to 32. Empty packets use mode 0. Counts 1 through 57 require mode 3. Larger counts allow modes 0, 1 and 2. The checker verifies the page metadata, exact mask or local ordinal, and every byte of unused space. It combines the signed quotient and unsigned remainder in each lane, checks the signed floor by cross multiplication, and checks every screened box against the planar referee. Axis order in modes 1 and 2 cannot be inferred from the resulting sums. Prices, actual execution order, verdicts and scored inputs are outside this review.

## Constants and error

Padé lower and upper bounds scaled by 2^864 agree on every required floor. For ρ = floor(2^672 exp(1/512)), the reconstructed integers ρ >> 192 and ((ρ² >> 672) >> 192) agree exactly with the independent Q480 floors at ticks 1 and 2. The ROM uses 68,850 prefix bytes, 85 bytes for ρ, eleven 61-byte powers, and 43 zero bytes.

For mode 3 put S = 2^672. Subtracting the minimum physical logit multiplies all ideal weights by one positive constant and preserves the ratio. Every shifted ideal weight is at least one. Each step loses at most 1/S relative error from ρ and at most 1/S more from product flooring. With at most 4,096 increments the relative loss is bounded by 8,192/S. Since |v| ≤ 128, subtracting the exact ratio bounds its absolute error after scaling by

    2^622 · 256 · 8192 / (2^672 − 8192) < 2^−28.

For modes 0 through 2, applying the Prism review bound at F ≤ 268 gives scaled error below 2^−66. The final signed floor adds less than one unit, so radius two suffices in every mode. The common screen bounds the exact scaled coordinate in subnormal units by 33. Thus |μ| < 33·2^F + 2 < 2^(8W+19), fitting the signed W-byte quotient plus 20 unsigned low bits. These are conditional arithmetic arguments.

## Synthetic controls

Seven mixed finite-difference or constant packets reached counts 0, 38, 39, 57, 58, 87 and 105. The controls checked 3,808 entries, 384 physical tails, all 545 width choices, the 4,097 old signed weights, and the 4,097 Q672 recurrence weights. Additional cases cover distinct signed splits and a zero-value row at the minimum projection with spread 4,096. All 29 mutations were rejected. No scored data or producer implementation was used.

Results replayed byte for byte on Linux x86-64 with isolated CPython 3.12.14 on CPU 4 at nice 19. Reproduce from the project root.

```sh
taskset -c 4 nice -n 19 bash -o pipefail -c 'python3 -IBS carry_review/checks.py | cmp - carry_review/results.json'
(cd carry_review && sha256sum -c SHA256SUMS)
```
