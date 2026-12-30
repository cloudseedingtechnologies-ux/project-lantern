# Lantern rc2 • Independent replay results

**Decision on 28 December 2026**  The recovered preflight and original rc1 replay agree. Real V72 is **HOLD**. Archived 407 remains quarantined and #426 remains paused. All numerical decisions apply only to the synthetic 411 A1 fixtures at a relative tolerance of exactly 1/10.

## What the old run actually delivered

The original rc1 ZIP, checksum and detached receipt passed their independent pins. The unmodified Python replay regenerated all 17 reports and the HTML table from the saved capture. A separate integer check read all 3,708 calls, including the 64 nominal and 64 final coordinates of each of the 2,700 returns. Every final vector could be narrowed to the requested grid and widened back without changing a bit. The old capture does not establish every intermediate rounding step.

| Archived 407 setting | Calls | Accurate | Wrong | Refused | Full rc1 evidence |
|---|---:|---:|---:|---:|---:|
| FP64 ON | 618 | 318 | 228 | 72 | 102 |
| FP64 OFF | 618 | 210 | 144 | 264 | 6 |
| FP32 ON | 618 | 318 | 228 | 72 | 102 |
| FP32 OFF | 618 | 210 | 144 | 264 | 6 |
| BF16 ON | 618 | 318 | 228 | 72 | 102 |
| BF16 OFF | 618 | 210 | 144 | 264 | 6 |
| **Indexed** | **3,708** | **1,584** | **1,116** | **1,008** | **324** |
| Distinct tensor and setting | 3,420 | 1,368 | 1,116 | 936 | 252 |

An accurate return can carry false evidence. Among the 1,584 accurate calls, 36 failed proxy containment and another 1,224 passed proxy containment but failed the weight check. The remaining 324 have the full **historical** rc1 label. The new native provenance and rounding requirements remain separate.

### Actual key comparison

Each key includes fixture index, stored BF16 SHA-256, requested format and a boolean fallback switch. We also matched the widened query and eight ordered packet lengths and hashes for each fixture. All 618 indices were retained. There are 570 distinct stored tensors. In 288 repeated settings, query, packet and original result fields agreed after separating the index.

The archived full-pass keys matched the literal frozen expectation list and the re-evaluated weight records. Both set differences were empty. All 3,708 keyed predictions, including reversal flags and feasibility, matched the archived categories. Of 252 passing settings, 180 occur once and 72 occur twice. The passing indices in each 103-row block are 8–11, 24–27, 40–43 and 56–59 with fallback ON, plus 78 with either switch.

| Canonical file | SHA-256 |
|---|---|
| [324 indexed keys](reconciled/full-pass-keys.jsonl) | `af0e4a88eb9f2193c2eaf581860f7472f8516b1b721ae054bb80f96e3059411a` |
| [252 distinct settings](reconciled/full-pass-settings.jsonl) | `cae1419311eb84a0c2e406816b4aeb7f535bb69e9e72b63c86c7f6b5ad74c8d5` |

Astra's observed table matched on all 3,708 keys and the shared decision fields. It contains individual checks and 2,748 constructive format witnesses. The full-pass labels come from rc1. A constructive witness provides no delivery credit. In particular, 696 refusals had attainable answers. See the [key report](reconciled/comparison.json), [request ledger](reconciled/all-requests.csv), [all nominal and final words](raw-evidence/raw-results.jsonl) and [repeated-key groups](reconciled/full-pass-groups.csv).

### Changing the archived fallback switch

These 1,854 pairs measure ON versus OFF within archived 407. They provide no candidate comparison.

| ON to OFF | Accurate OFF | Wrong OFF | Refused OFF |
|---|---:|---:|---:|
| Accurate ON | 630 | 0 | 324 |
| Wrong ON | 0 | 432 | 252 |
| Refused ON | 0 | 0 | 216 |

Switching OFF withheld 252 wrong answers and lost 324 accurate deliveries. Of the latter, 288 had passed all historical gates and 36 had false proxy bounds. No wrong answer became accurate. Eighteen pairs passed all historical gates in both settings. In the reverse direction, ON recovered 324 accurate deliveries and introduced 252 wrong deliveries. All six settings remain in the [pair ledger](reconciled/switch-pairs.csv) and the per-format matrices in the [comparison](reconciled/comparison.json).

## Gaps derived from stored BF16

The [stored-word calculation](audit/stored_gaps.py) reads only the pinned input stream. It checked 3,168 dot products across 24 fixtures using signed integer units of 2⁻¹³³ and, independently, exact rational products of widened FP32 words. The resulting [record](reports/stored-gaps.json) was frozen before reading producer summaries. It matched the builder input stream on recheck. Each fixture has two maxima, one near-boundary row and 129 far rows.

| Original indices | Near word | Gap | Gap times 2¹¹² | Floor | Ceiling |
|---|---|---|---|---|---|
| 28, 29 | `2300` | 65,536 − 2⁻¹¹³ | 2¹²⁸ − 1/2 | 2¹²⁸ − 1 | 2¹²⁸ |
| 30, 31 | `1f80` | 65,536 − 2⁻¹²⁰ | 2¹²⁸ − 1/256 | 2¹²⁸ − 1 | 2¹²⁸ |

The common 2⁵² term cancels exactly. In both cases the near-row ceiling requires 129 unsigned bits. The far gap is exactly 65,536. The archived model takes a separate shortcut at that boundary. This arithmetic alone cannot establish what any new implementation did.

On the constant-value fixtures 28 and 30, the target is exactly 1 before any sign transformation. On 29 and 31 the target along the original axis is (2 − E)/(2 + E), where E is the total mass of the 130 nonmaxima relative to the maximum. Each gap exceeds 65,535. Hence 0 < E < 130 × 2⁻⁶⁵⁵³⁵ and 1 − 130 × 2⁻⁶⁵⁵³⁵ < (2 − E)/(2 + E) < 1. The exact stored input and sign transformation determine the active axis.

| Case across six layouts and signs | ON, 18 calls | OFF, 18 calls |
|---|---|---|
| 28 and 30, each | Accurate, false proxy and weight evidence | Refused |
| 29 and 31, each | Wrong, false proxy and weight evidence | Refused |
| 64, positive tail | Wrong zero | Wrong zero |
| 65, true zero | Accurate zero, failed weights | Accurate zero, failed weights |
| 77, lower transition | Refused | Refused |
| 78, lower-transition zero | Full historical pass | Full historical pass |
| 88 and 89, each | Refused | Refused |
| 90, upper transition | Wrong zero | Wrong zero |

For 28/FP64/ON the stored answer and nominal were 4878899596318037/4503599627370496. The exact error from 1 is 375299968947541/4503599627370496, below 1/10. The claimed pre-output radius was 562949953421321/5070602400912917605986812821504. The error exceeds that radius by a factor greater than **750,599,937,895,070**. See [all 36 contradictions](reconciled/false-proxy.csv) and the [priority rows](reconciled/priority-rows.csv).

The **36 different refused signed-zero cases** are indices 89, 192, 295, 397, 500 and 603 in all six settings. Their exact products using the saved fast center and stored V are strictly between −2⁻¹⁰⁷⁵ and 0 with a zero arithmetic charge. Negative zero is an inferred intermediate under nearest rounding. None delivered a vector. Their intersection with the false-proxy set is empty. See [diagnostics](raw-evidence/diagnostics.jsonl).

## Weight evidence and rounding

The [weight audit](reports/weight-review.json) rechecked the archived grouped tables covering 356,400 physical weight positions on delivered calls. It found 288 calls with reversed intervals, 2,088 ordered cases with failed containment and 324 with containment. Of the 324 passes, 288 rely on the old Tier 1B reconstruction plus observed basis responses and 36 use the public fast helper. No native standalone proof was exported for those historical passes.

On all 324, the interval boxes admit mass one. The centers of the primary archived model have nonunit mass. The archived evaluation-order envelope excludes one on 180 and leaves 144 unresolved. This diagnostic has no additional vote in the frozen rule. The experimental F5 interpretation was excluded.

The [two synthetic controls](reports/double-rounding.json) start at 1 with exact shrink factor 1 − 2⁻⁽ᵖ⁺¹⁾ − 2⁻⁷⁰. A binary64 intermediate lands on the target midpoint. Direct rounding and rounding through binary64 give different words, despite both deliveries meeting the exact accuracy limit.

| Format | Precision p | Direct result | Through binary64 | Minimum direct output charge |
|---|---:|---|---|---|
| FP32 | 24 | `3f7fffff` | `3f800000` | 1/16,777,216 |
| BF16 | 8 | `3f7f` | `3f80` | 1/256 |

A zero charge after the direct shrink is false. The frozen suite also distinguishes a changed last coordinate, swapped switches, a repeated tensor at a wrong index, missing evidence and explicit failure.

## Separate 180-call baseline

[Lantern45](legacy-study/evidence/legacy.json) has 30 physical inputs. Saved O0 and O3 transcripts agree byte for byte. Input and packet lines agree across four captures. Eleven cases store a page with a repetition count. Recomputed expanded hashes agree, with no separate observation of each repetition. Seven cases include a ninth trailer. The main eight-frame decoder cannot represent all these cases. [Physical commitments](legacy-study/evidence/inputs.jsonl) and [180 calls](legacy-study/evidence/calls.jsonl) use the historical layout.

| Historical setting | Accurate | Wrong | Refused | Total |
|---|---:|---:|---:|---:|
| ON | 69 | 0 | 21 | 90 |
| OFF | 30 | 0 | 60 | 90 |
| Both | 99 | 0 | 81 | 180 |

Among the 81 historical refusals, 42 had no format-representable answer and 39 had a legal ON counterpart. The latter are still refusals. All 99 delivered vectors met the exact relative, proxy and output-charge checks. The cross-source comparison requires the Cobalt addendum and input transcripts. Gains and losses are unmeasured. A reported net difference cannot supply them.
