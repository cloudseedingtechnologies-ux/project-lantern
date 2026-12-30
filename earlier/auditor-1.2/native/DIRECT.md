# Direct arithmetic regressions

**Decision for the archived 407 helper and its separate certificate gate** · Withhold trusted use. For reachability through the reference simulator read [ROUTER.md](ROUTER.md). These computations concern exact-real attention over stored data, with the delivered vector after conversion. They exclude real V72, external models and performance.

## What Astra found

The independent package supplied five constant-value helper cases. With one score −1, the remaining scores zero and every value e₀, every normalized average is e₀. No evaluation of the exponential is needed to decide the correct vector. We reproduced Astra’s two original compiler transcripts and the experiment with just the divider change. The five Tier 1B cases matched her results in both variants. The receiver separately modeled the seven unit-numerator divisions using Python integers.

| Tokens | Original first coordinate (FP64) | Original gate | After isolated change |
|---|---:|---|---|
| 544 | 1 | Correct | 1, correct |
| 32,768 | 1 | Correct | 1, correct |
| 32,769 | 0.00001122666355 | Wrong acceptance | 1, correct |
| 32,804 | 0.00001121468511 | Wrong acceptance | 1, correct |
| 65,536 | 0 | Declined | 1, correct |

At 32,804, a separate divider probe divides S by 32,804 S in Q112, where S = 2¹¹². It must return floor(S / 32,804) = 158282430756457371922036834813 and report a remainder. The original returns zero and marks the result exact. Doubling the intermediate 2¹²⁷ in a 128-bit unsigned word gives zero. In Astra’s experiment, for 0 ≤ r < d, comparing r with d−r remains in range. The changed branch either subtracts d−r or adds r to itself when the result is below d. The precondition matters. This identity rules out that particular lost carry in the division loop. It does not establish the range of its inputs or any accumulated denominator.

## Further challenges

Our separate driver records 42 direct calls per source version. These calls include the five above. Each row has its own mode and exact target. See [the full report](../evidence/results/w142.json) for the inputs, exact fractions, output hashes and gate results.

| Outcome | Original | Isolated change |
|---|---:|---:|
| Wrong acceptance, scale 1 | 15 | 5 |
| Wrong acceptance conditional on the nonunit scale contract | 6 | 6 |
| Accepted within tolerance | 17 | 29 |
| Declined | 4 | 2 |
| **Total** | **42** | **42** |
| Proxy ceiling too small, including some declines | 24 | 12 |

- **Unit terms.** With 32,769 identical logits and identical value rows, the original direct call returned zero with a zero pre-output budget and certified it. The normal router has a separate uniform path. This fixture alone makes no statement about routing.
- **Accumulation.** A sum of 65,536 unit Q112 terms is 2¹²⁸. The 65,537 uniform case returned 65,537 for an exact answer of 1 in both implementations. The `tiny` case with 65,536 rows and one score −2⁻¹²⁰ also failed after the divider change. Keep denominator growth separate from remainder doubling.
- **Gap conversion.** The two-row case `near65536` returned 1.25 against 1 in all three modes, independently of the divider change. The [focused sweep](GAP.md) tests both sides of the threshold.
- **Scale contract.** Let Q start with (3,1) and the first key with (a,−3a). The second key is zero. Both exact dots are zero. Multiplying either exact dot by any common finite positive scale leaves the logits equal. For binary64 α nearest 0.1, however, fl(3α) − 3α = 2⁻⁵⁵. Scaling the individual query coordinates first gives a nonzero dot. With a = 2⁶⁰ the residual is 32, the two values (1,0) have exact target 1/2, and the helper essentially returns 1. With a = 1 and values (1,−1), any nonzero result violates the exact-zero condition. All six returns across three formats fail **if** the reference is the exact common scale applied to the dot. A specification treating the rounded scaled query as new stored input changes the target. The inspected router passes scale 1. These nonunit experiments do not show router reachability.
- **Controls.** The exact power-of-two scale 1/8 and unit scale controls yielded the expected targets. The exact gap of 65,536 returned the correct row. A decline can be prudent despite a poor proxy.

The checker reads all 64 little-endian binary64 words of the proxy and expanded return, enforces zero tail in these fixtures and verifies the indicated final rounding. It tests the 10% error and the pre-output premise separately. With h as proxy, z as actual output and B as pre-output ceiling, the sufficient condition reduces here to |99h−100z| + 99B ≤ 10|z|. It must be accompanied by |y−h| ≤ B. All wrong acceptances here passed the conditional inequality using a false premise. The output change is already in the first term. This direct fixture has no representation or progression debit.

## Reproduce

Standard-library readback from a verified receiver root uses an absent output name under a private external directory.

    python3 -IBS lantern12.py w142 --out "$SCRATCH/direct.json"

Native repetition is optional. Only use the reviewed original 412 ZIP, SHA-256 `60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd`. Refer to Astra’s SOURCES.txt input B. Set W142 to that local archive and SCRATCH to an existing private directory. The archive and headers are separate from this release. Linux x86-64, g++ 14.2.0, -std=c++23, -O0 and -O3, -ffp-contract=off and -fno-fast-math were used here.

    python3 -IBS native/reproduce.py "$W142" --out "$SCRATCH/direct" --compare evidence/native

The original 407 header is pinned by the 412 inventory. `native/reproduce.py` contains both loop fragments. The experimental substitution is confined to a temporary copy. The paired compiler transcripts agree within each variant. All captures are synthetic. No attribution to production execution is warranted.
