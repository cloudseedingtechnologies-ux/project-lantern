# Project Lantern · Mosaic v1.1

Private research for Cloud Seeder and the Constellation Crew · 29 December 2026

Read [the study design](DESIGN.md) for the comparison, [COST.md](COST.md) for the proof and counterexample and [a100/CUDA_REVIEW.md](a100/CUDA_REVIEW.md) for Cobalt’s separate engineering run. The numerical replay needs no GPU or network. No hardware run was launched. Real V72 stays HOLD. Archived 407 stays quarantined and #426 stays paused.

## What changed

Mosaic v1 already combined corrections with equal projected scores. Version 1.1 keeps that decision and pays for discovering repeats. It uses each zero test once, then chooses between immediate and deferred recombination of integer products. Ten live products trigger deferral. All five comparison readers use the same prepared packet per stream. The choice never uses the referee. See [DESIGN.md](DESIGN.md) and [IRREGULAR.md](IRREGULAR.md) for the rules locked before the first draw.

| Set | Requests | Delivered | Strict exclusions | Holds | Fewer credits than v1 | Equal | Higher |
|---|---:|---:|---:|---:|---:|---:|---:|
| Historical replay | 6,656 | 6,455 | 201 | 0 | 1,224 | 5,432 | 0 |
| Primary irregular | 1,152 | 1,152 | 0 | 0 | 954 | 198 | 0 |
| Additional threshold stress | 1,152 | 1,115 | 37 | 0 | 1,073 | 79 | 0 |

All original decisions and signed answers survived. The historical comparison reuses saved grades. Fresh deliveries matched the nearest four BF16 words and satisfied 100 ‖y − z‖² ≤ ‖y‖² using both numerical checks. Equality passes. At y = 0 only z = 0 passes. A strict exclusion requires proof that the closest representable vector fails. The stress panel included 816 midpoint coordinates and 12 pairs with matching nearest words but opposite decisions. It is separate because it was added after the primary yielded no exclusions.

The primary used 17,559,274 query credits against 17,874,455 for frozen v1. With public-bank and per-stream preparation included, totals were 22,175,516 and 22,490,697. Of the 315,181 query credits saved, 16,047 came from the single scan and 299,134 from the subsequent change to accumulation. Packet layout and modeled bytes read stayed constant relative to v1. Median query time in the first CPU run fell from 17.68 to 17.52 ms while summed query time went from 21.828 to 21.897 seconds. The workers shared CPU resources. There is no reliable clock-speed win here.

The separate no-grouping control with the same adaptive sums isolates the cost of grouping. All 423 primary and 502 stress requests with collisions saved credits against it. On 601 primary misses the lookup wasted 9,217 credits. The other 128 primary requests took the unchanged alternative path. Net savings against this control were 252,906 credits for the primary. The counterexample in COST.md demonstrates why a guarantee of savings against this control for every request would be false.

### Cost scope and records

- The online tariff covers arithmetic, wide operands, comparisons and public lookups. Readers keep the v1 limits of 24,576 query credits, 15 visits, 15,872 packet bytes, 511 multiplier-input bits and 1,023 result bits. The primary reached 21,601 credits, 15 visits, 502 multiplier-input bits and 992 result bits. No change to the serving packet or extra predictor table.
- Structural overhead, hashing, compression and offline numerical verification are outside serving credits. The primary decision ledger with its pin took 55,171 bytes against 60,857 for DEFLATE on fixed records. Proof storage was another 182,244 bytes. Stress sizes were 52,303 vs 57,934 bytes and 158,288 proof bytes. The codec is unchanged. See base/CODEC.md.
- evidence/analysis contains totals.json, comparison.csv by family, bounds.csv for 2,176 Mosaic-route calls, and counterexample.json. The family CSV uses positive savings for wins. Evidence for each panel is under evidence/new or evidence/edge. The source export keeps the prepared identities, five decisions, timings and proof lines. The codec regenerates the decision ledger and pin. Historical identities are in evidence/history/prior.csv. Observed CPU times are descriptive.
- A valid replay compares the ordered decoded records, proof references and numerical results. The timing samples and the bytes of a particular compressor build need not reproduce. A packet digest alone does not identify the original input.

## Run from this source export

See the Mosaic study index and its check.py at the root of this collection. Some historical replay programs require fixtures outside this export.

## Provenance and boundaries

- base/ contains the source export of Mosaic v1. The original ZIP digest is `d2bd91500966e4b4b32b497c3aa131dd0f103a1de38cff7138ed1c17f8171e2a`.
- The primary lock protocol.sha256 has SHA-256 `e3f3dd7d7fe600a9088881184f4aa5c4f0ec690173d46a59198361d7f68eb38b`. Its one OS draw is recorded in draw.txt and seed.txt. The supplemental lock extra.sha256 binds the earlier lock, primary decisions and edge_run.py. Its SHA-256 is `ddd670b91450bbcb58adb7bdeb78e196ff3713855130ce16e59a48c7d46481ff`. The new draw in extra-seed.txt supplies two domain-separated subdraws. Neither panel was rerolled. These are local research records without independent observer custody.
- audit.py is post-run analysis. The first analysis read used a wrong historical column name. That read was corrected without touching grades, frozen code or the draw. The constructed example is outside the scored sets. Related synthetic queries share streams, so this experiment supports no population-wide estimate.
- The Mission 8.1 Colab notebook tests a different, 128-coordinate engineering implementation. Only offline tests ran here. Its comparison against a rounded FP64 reference cannot establish the true softmax error. See a100/CUDA_REVIEW.md for the source observations.
