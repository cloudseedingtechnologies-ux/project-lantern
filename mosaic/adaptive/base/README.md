# Project Lantern · Mosaic v1
**Private research handoff · Cloud Seeder and the Constellation Crew · 29 December 2026**

Start with [the experimental plan](PLAN.md) and [the twelve new answers](evidence/report/Mosaic_Recovered.csv). The latter gives the input digest, signed query, result bits, proof reference and costs for each hold that became a certified answer.

## Decision

Mosaic combines Compass, the one-site Mend route, a new multi-site reader and a lossless decision archive. A single pass through the preparation policy selects the reader before any queries. The new route writes a signed residual at every changed key, including the count. At query time it adds corrections having the same score. Only a group that vanishes in all five sums can disappear entirely. The packet can then support the same fixed query budget as the older readers. The separate ledger compresses the evidence of each decision after the call.

| Fresh synthetic calls | Compass | Mosaic |
|---|---:|---:|
| Accurate deliveries | 1,378 | 1,390 |
| With a signed nearest-even proof | 1,366 | 1,390 |
| Strict BF16 exclusions | 18 | 18 |
| Unresolved | 12 | 0 |

All 12 recovered cases were on the staggered Shoal panel, three each at 2, 4, 8 and 16 moved sites. The separate 12 Shelf vectors that changed were already accurate, and are counted only once. The shared-profile primary panel had no holds to recover. All fresh signed proofs from the incumbent kept the same words. The historical comparison found 5,065 unchanged signed deliveries and 183 unchanged exclusions across 5,248 distinct inputs and signed queries. Those grades come from prior evidence. This comparison does not cover every older Horizon experiment.

**Acceptance.** For delivered BF16 vector z and exact target y, require 100 ‖y−z‖² ≤ ‖y‖², including equality. If y is exactly zero, require z to be exactly zero. An exclusion must prove that even a closest finite BF16 vector fails strictly. A hold proves neither conclusion. See [the error argument](ERROR.md), [challenge design](CHALLENGE.md) and [wide geometry](WIDE.md). Both offline judges check the original physical data. They share the input definition and mathematical target. Neither feeds the selection or serving policy.

**Cost.** The observed 23.16% reduction is in the total arithmetic model for 16 calls per stream, including preparation and public bank starts. Query-only credits fell 5.73%. Eight irregular streams paid an extra 5.80% overall. Merging equal scores cost more than direct corrections on 855 calls and less on 425. See page 3 for the CPU measurements and limitations. The per-query limits are 24,576 credits and 15 visits, with a 15,872-byte packet limit. The wide branch can still abstain on other inputs.

**Archive.** The 66,013-byte decision total includes four pins and all proof references. Compressed fixed records cost 72,915 bytes. Full proof records cost an additional 207,801 compressed bytes under either option. Source wires, full proofs, prepared packets and the Python heap are separate. Use [the format notes](CODEC.md). A receiver must independently establish which source was expected. A packet or rounded vector alone cannot identify that source.

## Run from this source export

See the Mosaic study index and its check.py at the root of this collection. Some historical replay programs require fixtures outside this export.

## Evidence map

- [Policy](PLAN.md), [pre-draw manifest](lock.sha256) and [one seed](seed.txt) record the design. The 123-file manifest has SHA-256 `790db3b18daff2666e0256a456dc87ad920fb7039ec6bce229131777bd7562ea`. This is a local freeze. No independent timestamp or external custody is claimed.
- `mosaic.py` contains dispatch, reconstruction, grouping, constant-ratio witnesses and the final gate. `panel.py` runs the comparison. `judge.py` contains the separate positive-series check and direct physical row summation. `codec.py` implements six archive formats.
- `evidence/{primary,wide,zero,stress}/` contains decisions, preparations, cost and timing data, and proof records. The CSV columns m, c, direct and bare denote Mosaic, Compass, unmerged and witness-disabled. Use the wire digest and signed (a,b) for cross-panel joins. The primary seed generates related pairs, so the calls are not independent population samples.
- [Six pairs with identical nearest words and opposite verdicts](evidence/report/contrasts.csv) are compact regression controls. [Aggregate counts](evidence/report/totals.json), [times](evidence/report/observed.json) and [historical comparisons](evidence/legacy/summary.json) include the unsuccessful alternatives. `collect.py`, `replay.py` and `report.py` are post-draw reporting tools. The original capture used CPython 3.12.16 and the [repeat](receipts/replay-3.13.5.txt) used 3.13.5.
- `development/prezero.py` preserves an earlier exploratory reader. The all-zero development seed and the discarded easier variant are excluded from scoring. See CHALLENGE.md for the small-norm issue. No challenge labels from other projects were used.
- Desktop Horizon v1.3.1 has SHA-256 `9409d6ab5538601ef877e11f03439115c6fb25c37ed91b6f210bf5929724de8e`. The included offline subset uses the Horizon reader kit (SHA-256 `b02dcc7314cd44c49122d5c1053c6af8f44f94ee0f3d87edc45f71222dc85b95`) and the Breakwater generator in original/gen.py. Compass v1 has ZIP SHA-256 `bd26e6f87dbd1bc48f0b6126c43a342111be6578e2de15041bf36b1f6833d52b`. Neither prior archive is needed for check.py.

## Next experiment

Keep Mosaic v1 frozen. Test a cheap query rule that predicts whether score grouping will pay for itself. Charge that rule on every call. Include more irregular streams, missing sites, collisions, and new hard shapes. Compare against both current readers by raw identity, decision, signed words, proof and cost. A wider study should test real query reuse separately.

Real V72 remains on HOLD. Archived 407 remains quarantined and #426 remains paused. The historical fallback investigation stays separate. No production changes or hardware qualification.
