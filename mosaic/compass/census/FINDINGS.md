# Horizon v1.3.1 independent ledger audit

Run `python3 -IBS audit.py /path/to/extracted-Horizon-root` and compare stdout with `summary.json`. The root contains GUIDE.md. Only the Python standard library is used. The audit imports no release modules. Pass a separately verified release. The expected ZIP SHA-256 is `9409d6ab5538601ef877e11f03439115c6fb25c37ed91b6f210bf5929724de8e`.

## Scope and counts

The script decoded 817,152 rows from 399 distinct wires, checked padding and physical digests, and matched ordered addresses across 15 physical ledgers. There were 67,181 unique (wire digest, x, y) keys and 544 distinct geometric addresses. Archived grades counted 64,705 feasible cases and 2,476 impossible ones. Three history shards account for 61,499 requests across 125 streams. Only Breakwater was fresh for Harbor.

For Breakwater the script joined 384 ordered addresses to all 2,688 method outputs. It checked receipt ancestry, row keys, ordinals, delivered words, risk masks, recorded limits and the joined panel. Feasibility labels and signed-nearest words come from the archived physical ledger. This checks consistency with those labels. Numerical rederivation is a separate test. Costs here sum recorded per-wire setup, one public bank start per wire and per-query charges. Bytes count recorded setup and query reads. They are modeled quantities and carry no timing claim.

| Reader | Delivered | Excluded | Held | Signed proofs | Exact word matches | Cold credits | Logical bytes read |
|---|---:|---:|---:|---:|---:|---:|---:|
| Shore | 289 | 35 | 60 | 224 | 228 | 9,624,365 | 13,274,286 |
| Tide or Harbor | 289 | 35 | 60 | 224 | 228 | 10,369,137 | 13,663,804 |
| Ripple | 292 | 35 | 57 | 229 | 235 | 9,646,651 | 6,103,350 |
| Tide64 or Harbor64 | 292 | 35 | 57 | 229 | 235 | 10,891,996 | 6,581,673 |
| Dense Horner | 313 | 71 | 0 | 224 | 235 | 94,885,184 | 32,085,130 |

All Harbor holds were on four Shoal wires at schedule 348, with 24 feasible and 36 impossible. The separate 65 signed-proof gaps involved Shelf (55 different, four matching) and Soundings (six different). Differences in returned words need not violate the 10% accuracy target.

Harbor and Horner shared 196 signed proofs, with 28 exclusive to each reader. Horner changed 84 common output vectors. Harbor64 preserved every Harbor proof and delivery by address, changing 57 vectors while adding three deliveries and five proofs. Plain Ripple matched Harbor64 by verdict, delivered words and proof flag for 1,245,345 fewer credits and 478,323 fewer logical bytes here.

## Three threshold flips in two stream pairs

In each pair, 1,024 physical rows differ by one tick in the second key coordinate. The remaining 1,024 rows are identical and all value words are unchanged. Each pair has the same signed nearest vector on 15 of 16 common addresses. These flips include a negative zero.

| Left and right IDs | Query | Nearest BF16 words | Feasible side |
|---|---|---|---|
| break16 and break04 | (4, −1) | 0004 0004 0001 8000 | left |
| break16 and break04 | (−4, −1) | 0004 0004 0000 0000 | right |
| break14 and break00 | (2, −1) | 8004 8004 0000 8000 | right |

## Exploratory control only

A retrospective whole-wire selector illustrates a control for future work. Require 1,024 sites each of mass two and axis cardinalities 4 and 257. For each lane compute the largest absolute site sum. If the smallest lane peak is at most 192, take archived Horner results for the whole stream, otherwise take the chosen base. Four wires qualify. All four have a smallest peak of 140. The other four with that geometry have minima at least 236.

- Using Shore as base preserves all 289 Harbor outputs byte for byte, yields 313 deliveries, 71 exclusions and 248 signed proofs, and costs 41,030,069 engine credits.
- Using Ripple as base preserves all 292 Harbor64 outputs byte for byte, yields 313 deliveries, 71 exclusions and 250 signed proofs, and costs 41,051,989 engine credits.
- Routing all eight matching geometries through Horner loses five Harbor proofs and seven Harbor64 proofs.

These are retrospective recombinations of recorded engine paths. The threshold was chosen after inspecting the panel. The selector itself has no charged implementation here. This control is expensive, cannot support an equal-budget or prospective result, and makes no guarantee for another draw. Freeze a candidate policy and measure dispatch, workspace, setup and query costs before a fresh comparison.
