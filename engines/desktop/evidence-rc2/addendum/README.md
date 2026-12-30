# The 180-call addendum

**All 180 addendum rows match the input commitments reconstructed from Lantern45.** The results below score the recorded vectors against those exact inputs. They remain conditional on Cobalt's claimed input association. The complete Build 4 archive, a second candidate-side physical transcript, native proof details, explicit acquisition path and independent runtime custody are absent from this comparison. Real V72 remains **HOLD**.

The JSONL in the Build 5 container is the previously pinned **Build 4 Feature E addendum**. These 180 calls stay outside the 618-fixture qualification. The comparison counts neither Build 5 observations nor additional candidate calls on the 618 grid.

| Source | Accurate | Wrong | Refused |
|---|---:|---:|---:|
| Original archived Build 1 (407) | 54 | 69 | 57 |
| Lantern45 | 99 | 0 | 81 |
| Feature E addendum | 91 | 0 | 89 |

Against Build 1, Feature E kept all 54 accurate vectors byte-identical, corrected 33 wrong answers and recovered four refusals. A further 36 wrong answers became refusals and 53 refusals stayed refused. All 69 wrong Build 1 deliveries also failed proxy containment. Their nominal-to-output charges passed. These are separate properties.

Against Lantern45, Feature E lost eight accurate deliveries. No new accuracy gains, wrong returns or unpaired digest keys appeared. All 81 previous refusals stayed refused. **Both comparisons hold simultaneously because their baselines differ.**

| Format | Switch | Accurate in both | Accurate → refusal | Refusal → refusal |
|---|---|---:|---:|---:|
| FP64 | ON | 29 | 0 | 1 |
| FP64 | OFF | 8 | 8 | 14 |
| FP32 | ON | 20 | 0 | 10 |
| FP32 | OFF | 7 | 0 | 23 |
| BF16 | ON | 20 | 0 | 10 |
| BF16 | OFF | 7 | 0 | 23 |

All eight losses were FP64 OFF on `positive_tail`, `unit_tail`, `tail_708`, `tail_708_half`, `tail_708_threequarters`, `tail_709`, `tail_720` and `tail_744`. Six had been wrong under the original Build 1. The remaining two had been refusals. Of the 89 Feature E refusals, 47 have a legal same-input, same-format ON witness. The other 42 have strictly positive targets whose 10% interval lies below the first positive representable word. No refusal counts as a delivery.

### Same accuracy, different words

Of 91 jointly accurate deliveries, 89 are identical in all 64 binary64 words. Both FP64 `tail_704` calls differ on coordinate zero alone. The nearest true-target word, also returned by Lantern45, is `0x0143d34489ab257e`. Feature E reports `0x0143d34489ab2816`, 664 positive binary64 steps higher. The relative error is about 1.19 × 10⁻¹³, well within 1/10. Exact interval bounds are in [the per-call record](expected/transitions.jsonl). Its denominator is the exact target, bounded by the enclosed endpoints.

The other four Feature E returns differing from the nearest true-target word are FP64 `divider_constant` and `sum_constant` with either switch. They match Lantern45. Nearest-to-target is a diagnostic. It cannot prove or disprove whether the implementation rounded its internal nominal correctly. The addendum provides neither the Feature E nominal words nor output charges. Proof, proxy and rounding checks for those delivered rows stay unresolved.

### Evidence and identity

* The [Build 5 ZIP]([private-source]) pins the exact archive version used here. Its SHA-256 is `8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b`. Checkpoint 000008 contains the 180-line JSONL with the prior independent SHA-256 `925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478`. Checkpoint 000009 contains the auxiliary identity map. The [summary](expected/addendum.json) pins both, the [resume.1]([private-source]) inputs and the two historical transcript groups. Each transcript list is in original, guard, O0, O3 order.
* Each case has six typed settings. The JSON representations must round back to the exact 512 supplied bytes for every return, including any signed zeros. The output digests, route flags, indicated grid and comparison labels are checked independently. All original Build 1 returns and refusal states agree with the earlier raw capture.
* The old input and packet lines match across four transcripts. The two Lantern45 result transcripts agree byte for byte. We decode the physical BF16 tensors with the query, four sinks, 128-token cold pages, remaining hot rows and any trailer. Eleven fixtures store one packet group multiplied by a repetition count. Seven include a ninth trailer packet. Reconstructing a repeated packet does not establish separate observation of each copy.
* Cobalt's `input_wire_sha256` matches all 180 query-inclusive, expanded, length-prefixed byte streams. For router fixtures the cold-page and widened query digests agree independently. The auxiliary `framed_wire_sha256` is the packet-only digest with repeats folded. Mixing these conventions would misidentify the evidence.
* Seven of the 30 fixtures also match the 618 collection on full stored identity, widened query and ordered packets. Their 42 settings map to 48 indexed rows because `constant_threshold` occurs at both 8 and 24. Reopening rc1 directly confirms the query, stored digest, every packet, original internal path and all returned or absent final vectors at those indices. The matching indices are 6, 8, 10, 14, 24, 64, 65 and 67. This establishes cross-reference, without granting any new candidate observation.

### Independent target and controls

The physical reader recomputes exact dot products and all 64 sums per score group in units of 2⁻¹³³ for BF16 and 2⁻²⁶⁶ for products. Twenty fixtures have a common mean across every score group. Ten have a singleton positive tail of amplitude a and gap g against m zero-valued maxima, with target a/(1 + m exp(g)). For x = g/1024, the degree-52 Taylor sum encloses exp(x) from below. Add the first omitted term divided by (1 − x/54) for an upper bound, since every subsequent ratio is at most x/54. Ten outward integer squarings at scale 2³⁸⁴ give strict width checks. These intervals intersect the prior independently computed bounds.

For each final vector z, we test 100‖z − t e₀‖² − t² at both endpoints. This convex quadratic passes everywhere if its maximum is nonpositive. A strictly positive minimum at the clamped vertex proves failure. Any unresolved straddle stops this replay. The [fixture ledger](expected/fixtures.jsonl) gives exact endpoints. The [compact table](expected/transitions.csv) uses A for accurate, W for wrong, R for refusal and blank for inapplicable fields. All nine cells per source and setting are in the JSON summary.

Sixteen controls cover row order, duplicate and missing records, incompatible switches and query commitments, route differences, representative format errors, signed zeros, wrong last coordinates with updated hashes, true zero, small positive targets and exact equality at 1/10. An initial exploratory filter looked for the word REFUSE instead of the recorded DECLINE. The reader uses the observed schema and validates the separate lowercase route.

### Offline replay

Use an extracted, verified resume.1 directory as `OLD` and the unchanged Build 5 ZIP as `B5`. From this folder run the following commands. They require only Python's standard library. Python 3.12.14 and 3.13.5 reproduced identical files on one Cloud CPU process. No embedded scripts, native engines, compilers, hardware workloads or external connections are used.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS compare.py "$OLD" "$B5" "$work/recheck"
diff -rq expected "$work/recheck"
```
