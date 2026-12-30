# Horizon 1.3.1 • evidence map

Read the [handoff](HANDOFF.md) and [mathematical argument](ARGUMENT.md) first. This release uses the Desktop Horizon numbering. Astra's scalar-key studies and the V72 line are separate.

## Reconstruct a decision

1. Use the physical wire digest and ordered query as identity. Stream labels aid navigation. In `records/fbreakwater/streams.jsonl`, line j, starting at one, describes wire j. Decompress `wires.xz` in that directory and take bytes [20480(j−1), 20480j). Compare SHA-256 with `raw`. Read `portable/README.md` for the exact encoding.
2. Read `ledger.jsonl.xz` there for the physical target decision, signed BF16 words, ties, exact zeros and the older readers. Read the ordered `calls.jsonl.xz` with its `streams.jsonl` and `receipt.json` for later policies. Match the same wire, address, ordinal, length and bank. Some compact entries refer to the baseline path. `harbor15/board.py` implements the join and checks all identity, billing and evidence conditions.
3. `tables/board/totals.csv` separates accuracy, strict exclusion, withheld decisions, signed proofs, word identity, mismatches, charges, transfer counts and maxima. Gains and losses are against the corresponding base reader, Shore or Ripple. Compare the paired methods by address before attributing an effect to Harbor. `remaining.csv` preserves both Tide and Harbor limitations in both banks. `changes.csv` also records other policy differences. An entry marked HOLD supplies no answer. A risk bit means that nearestness was unproved even when the actual word agrees.
4. `tables/tab15/results.csv` carries the dense and historical controls. Mirror denotes the MirrorLive setup with the original Split packet and requests. `gains.csv`, `changes.csv.xz`, `unresolved.csv.xz`, `reserve_failures.csv`, `prefix.csv`, `wires.csv` and `streams.csv` retain paired effects, amortization and identities. The tab14 and complete14 tables predate Breakwater. Do not pool them with tab15 and board.
5. `controls/panel15.csv` joins the seven leading methods at all 384 addresses. Each method has its own verdict, words, proof, uncertainty and discrepancy masks, and query fee. `controls/rtbreakwater.out` is the independent directed Taylor receipt. `controls/balign.out` checks the challenge designer's input and verdict digests. `tables/board/receipt.json` records the independent Q2048 checks. `controls/pairs15.out` binds two pairs to all their original rows and bounds the signed relative error gap in integer units of 10^-210. Only the reported pair addresses with changed feasibility are expanded. `controls/newcert.out` covers supplementary side claims for Breakwater, including unused legal radii. `controls/allcert14.out` covers earlier panels and separate oblique controls. `controls/hide.out` contains the development test that suppressed the direction trigger.

To recover the high-precision CSV without running the candidate, use a fresh output location outside the extraction.

    set -euo pipefail
    set -C
    python3 -IBS delivery10/independent.py records/fbreakwater > ../breakwater-reference.csv
    python3 -IBS harbor15/pairs.py records/fbreakwater | cmp - controls/pairs15.out

## Frozen sequence and later analysis

| Local lock | Inputs | What was prospective at that point |
|---|---|---|
| horizon10 | main, angles | 1.0 batch planning, projection and sign tests |
| meridian11 | radial, reserve | Meridian at the first reserve and radial stress |
| meridian12 | fog, arcs | The Arc policy |
| horizon13 | sky | Shore, with Summit as the fresh test |
| after13 | valley | Tide, with the alternate bank predeclared |
| harbor15 | breakwater | Harbor on Shore, compared with Tide and fixed alternatives |

Each lock directory holds a protocol, a source inventory and a single draw. The chain is local evidence of reproducible commitments. There is no external trusted timestamp. Later methods on older panels are development comparisons. `pa0`, `pa1` and `pa2` are the three history shards. `orbit`, `ext` and `controls` are prior panels, not additional blind draws. The history branch of the supplementary readers reuses verified, unchanged query traces after checking input, plan, binding, route, packet and initial request. See the `reused` count. It is not a second independent execution of those traces.

## Record prefixes

| Prefix | Source |
|---|---|
| f | Physical wire, corrected Horizon and baseline grading |
| s | Original frozen Horizon failures retained as failures |
| mt | Meridian with the list-to-tuple caller fix |
| z | Arc policy and alternative dense paths |
| b, q, rv | Beam, Shore and Ripple |
| y, ye | Seam and the eager sensitivity variant on the two declared panels |
| td, ha | Tide and Harbor, each with two separate banks |

The exact exceptions to directory names and subprocess arguments are in `delivery10/suite.py`. Run `python3 -IBS delivery10/suite.py` for the machine-readable map. `replay.py` adds the independent pairs, last alignment, clock summary and host execution checks. `controls/bench15.out` is the historical alternating-order clock log. `controls/clock15.out` is its reproducible summary. `controls/sprint0.out` through `sprint5.out` give trace commitments paired to `turbo13a.out` through `turbo13f.out`. See `meter_speed/deliver` for the independent host checks. Rerunning a clock is a new observation.

## Preservation

`originals` retains partial executions, earlier scripts or error outputs where applicable, including failures of the first reserve estimate, address adapter and a premature side check. `delivery10/negative12` and `delivery10/early13` preserve other development work. These files are evidence. Follow the root replay instructions for executed paths. The private full archive includes the same reader kit tree as the separate download. `snapshot50`, `snapshot51` and `snapshot52` carry the closing checkpoint chain and pins. The correction to the Valley length is documented in snapshot51. It is 14 queries per wire across 20 wires.

## Earlier private releases

The crew can use the existing owner-only Drive connection. The following links require authorization. Full per-file records are in `delivery10/PREVIOUS.json`. For any split delivery, check each part first, then verify the assembled archive against the ZIP digest.

| Private folder | Original ZIP SHA-256 |
|---|---|
| [CrossPage v2.4.0-rc1]([private-source]) | `ad75767c859eb8a64d2a9b66ca409ebd64f8ce7882ba62c815b03c2978bbe601` |
| [Carry v1.0.0]([private-source]) | `25315e749b21191d702c2909ff1ed3a3acd447b327073cb51abdea91a31b8b40` |
| [Port32 v1.0.0]([private-source]) | `cd091315201b018f2acfe3d3e651142b0d44ca297594e666925378acf73f753b` |
| [Centered v1.0.0]([private-source]) | `dc39f3f53dad44c706a5cda09335970ad9037f5313dcc1e0a390abee2e11e456` |
| [Factor v1.0.0]([private-source]) | `0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b` |
| [Demand v1.0.0]([private-source]) | `acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8` |
| [Strand v1.0.0]([private-source]) | `a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb` |
| [Duet v1.0.0]([private-source]) | `0dd0db7223b8dccfe799fc3117259ba493f68b930ab5bbe2f1b5a59383a80c66` |
| [Orbit v1.0.0]([private-source]) | `2d2febbb001355944573781ae0222165f7b9cdf0e3d3828ef7dc260a9766c359` |
