# Why row order changes the predicted FP64 answer

The integer model predicts unequal values for all 112 large-gap permutation families marked unequal in the Build 5 receipt. Each family has three different FP64 magnitudes. Deferring the smallest positive upper contributions until the end gives one magnitude per family and keeps a strict positive allowance for the tail. The conclusion applies to this narrow arithmetic model. Native per-request captures remain unavailable.

## Replay

Use the verified, extracted resume.1 root as `OLD`, the private Build 5 ZIP as `B5` and a new, absent directory as `NEW_OUT`. From this folder run

```sh
python3 -IBS placement.py "$OLD" "$B5" "$NEW_OUT"
diff -r expected "$NEW_OUT"
```

Python 3.12.14 and 3.13.5 produced identical evidence in the Cloud CPU workspace. The program reads the independent LanternInputs BF16 stream and the producer's header and summary as data. It uses integer arithmetic on the binary64 subnormal lattice throughout the placement test. The revised procedure is a proposal. No code from the producer is loaded, compiled or run.

## Derivation

Write η = 2⁻¹⁰⁷⁴, ε = 2⁻⁵² and δ = 2⁻⁵³. The 384 large-gap inputs have m = 1 or 2 maxima and all other gaps in (65,535, 65,536]. The active values all have magnitude one with the same sign at every maximum. These properties are checked directly on the BF16 data, using integer products of 2⁻¹³³ quanta. Rows are grouped by the complete query and the multiset of paired K and V words.

Assume the full CPU feature mask, strict binary64 round-to-nearest-even with gradual underflow, no omitted rows, exact scale one and the recovered large-gap inputs. In the reviewed header `src/feature_e_build5_engine.hpp`, each nonzero stored product fits exactly in binary64. The scores consist of the common term if present and at most one additional dyadic. The compensated score differences keep the winning gaps exactly zero and keep the remaining gaps far above 1,075. The resulting positive upper scale underflows the binary64 range. The lower scale contributes zero, the upper contributes η (lines 1013–1039, 1304–1348). This is conservative since exp(−g) < 2⁻⁶⁵⁵³⁵ < η. In the scaled value accumulation the nonwinner product contributes zero with a positive error allowance (lines 1643–1647). A winning row contributes 1 to the upper denominator. Its lower contribution takes two predecessor steps through power-of-two scaling and equals 1−ε. Thus the lower denominator L is 1 for m = 1 after clamping and 2(1−ε) for m = 2.

For the upper sum H, the exact addition residual determines whether to take a successor step (lines 130–139). A prefix containing only η terms sums exactly. Once a 1 has appeared, every following η advances the sum by one full spacing. The first 1 costs one extra step if an earlier η prefix exists. Write H = m(1 + hε) and use zero-based positions j < k.

- One maximum at j gives h = 131−j + 1[j>0].
- Two maxima at j and k give h = 131−k + ceil((k−j−1 + 1[j>0])/2). The ceiling comes from the doubled spacing at 2.

The maximum's lower weight is the predecessor of RN(1/H), and the upper weight is the successor of RN(1/L) clipped at one (lines 1360–1385). Scaling both by m, the lower becomes 1−(2h+1)δ. Indeed, the remainder of 1/(1+hε) beyond 1−hε is (hε)²/(1+hε), less than δ/2 for h ≤ 131. The scaled upper is 1 for one maximum and 1+4δ for two. The midpoint is rounded to even. For two maxima their identical products add exactly, so the FP64 magnitude is 1−dδ with

- d = 2 floor((h+1)/2) for m = 1.
- d = 2 floor((h−1)/2) for m = 2. At h = 1 the midpoint just above one rounds to one.

The program checks these closed forms against integer step-by-step addition and independently rounded reciprocals for all placements. Across original, swap and split layouts, the deficit triples are (132, 128, 2) and (128, 126, 64), respectively. Both index-28 FP64 summary digests agree with the predicted sparse 64-word vector. The remaining 78 families cover other tail cases and have producer flags of identical delivery. They lie outside this derivation.

## Deferring the tiny upper contributions

Count only the upper contributions equal to η. Keep the lower computation and all per-row scaled tail terms and error charges. Here N = 132−m and Nη is exactly representable. Adding it once, with upward rounding, to m gives H′ = m(1+ε). This is the least binary64 upper bound larger than m, and m < m + Σ exp(−g) < m + Nη < H′. No positive tail is discarded. The deficit therefore uses h = 1 for every placement.

| Maxima | Placements | FP64 magnitudes before → after | Original deficit | Grouped deficit | Strictly smaller deficit | Tied |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 132 | 66 → 1 | 2–132 | 2 | 130 | 2 |
| 2 | 8,646 | 65 → 1 | 0–128 | 0 | 8,640 | 6 |

These improvements concern the deficit from unit magnitude. The true target may differ slightly from one. Multiplying by the winning sign, its distance from one is at most 2Nη/m. Checking 10(mdδ + 2Nη) ≤ m−2Nη for every placement establishes the exact 1/10 scalar tolerance for either sign pattern under the model. A positive allowance remains necessary even when the predicted magnitude rounds to one. Changing the denominator would require fresh downstream interval, proof, charge and gate checks.

The grouping argument does not establish order independence for general data. For example, sequential upward additions of 1, 2⁻⁵⁴ and 2⁻⁵⁴ give 1+2ε when starting with 1 and 1+ε when starting with the two small terms. No term there equals η. This counterexample is included in the replay. The producer flags alone cannot establish a unique cause, unaudited native words, proof validity or independent observation. Real V72 remains on HOLD.
