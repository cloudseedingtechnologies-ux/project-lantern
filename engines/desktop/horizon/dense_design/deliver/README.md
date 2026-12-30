# Mirror and MirrorLive • exact preparation for the Split reader

A private CPU study on synthetic two-key attention. These variants change how the 544 answers are prepared from all 2,048 rows. They retain the original public array, every single bit of the 15,872-byte packet and the same request-time arithmetic. They inherit all pre-existing feasibility, rounding and sign limitations. A sign correction is a separate experiment.

## Findings

| Prior campaign | Streams | Original Split setup | Mirror setup | MirrorLive setup |
|---|---:|---:|---:|---:|
| Carry history | 125 | 312,403,053 | 194,735,769 | 191,077,352 |
| Orbit main | 32 | 100,975,740 | 63,677,555 | 58,947,940 |
| Orbit extension | 4 | 17,849,820 | 9,375,894 | 9,307,643 |
| Total | 161 | 431,228,613 | 267,789,218 | 259,332,935 |
| Overlapping subset selected by the old fallback | 61 | 218,245,581 | 124,151,219 | 122,299,104 |

Both new preparers matched all 161 archived Split packet digests and all original setup and read estimates. These are development inputs from the earlier Orbit experiment. MirrorLive cut the original modeled preparation bill by 39.86%. The smallest individual saving was 367,515. Relative to Mirror, 109 streams improved and 52 lost one additional credit for the generation check when there was nothing to recheck. The common bank is excluded in the table. A bounded alternative builder reproduces every byte at 91,033 credits. Charge once per bank initialization under the chosen workload convention. Independent code checked its 710-bit arithmetic and 355-bit maximum multiplier input.

All 161 setup read estimates combined changed from 285,031,387 public bytes to 64,827,351. Raw reads increased from 95,305,728 to 96,294,912 bytes. The 6,144 extra bytes per stream account for input padding. Cache fills, scratch activity, digest checks, packing, inspection logs and host interpreter overhead remain outside the compact estimates. No host or hardware speed claim follows from these numbers. See [the price and equivalence derivation](PROOF.md).

## Use the drop-in reader

Keep the two source directories at dense_design/deliver and orbit_split/deliver under one root. The second is the pinned Orbit control. MirrorLive checks the first preparer by digest. Both verify the original control by its manifest and adapter digest. For a caller that already imported the Orbit switch as sw, use the following from the project root.

    import sys
    sys.path.insert(0, "dense_design/deliver")
    import live
    sp = sw.split
    state = live.prepare_wire(raw, sp=sp)
    summary = live.describe(state, sp=sp)
    result = sp.ask(state, a, b, cap=24576)

For standalone use replace sp = sw.split by sp = live.adapter(). Use paired instead of live for Mirror v1. Direct sp.describe(state) already returns the revised setup and traffic. live.describe adds the startup charge, component estimates, public digest, unpaired_setup, unpaired_raw, unpaired_public and mirror1_setup. The host state embeds accounting details that are irrelevant for online words. Original meter and online refusal behavior remain active. A raw identity and trusted reconstruction remain necessary even where two packets coincide.

## Independent replay

Use a new private copy of the release and a free CPU, on Debian 13 with standard CPython 3.12 or 3.13. From this directory run

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS startup.py | cmp - startup.json
    python3 -IBS verify.py | cmp - mirror-controls.json
    python3 -IBS live_check.py | cmp - live-controls.json

For the historical comparison set ORBIT to an extracted, verified Lantern Desktop Orbit 1.0.0 directory. The original Orbit ZIP digest is 2d2febbb001355944573781ae0222165f7b9cdf0e3d3828ef7dc260a9766c359. The scripts consume only the sealed input and identity records.

    python3 -IBS verify.py --records "$ORBIT/records" | cmp - mirror-history.json
    python3 -IBS live_check.py --records "$ORBIT/records" | cmp - live-history.json

The fixed MirrorLive program compares all 544 intermediate records and both final packets on nine wires, then checks the full price and three additional budgets on nine queries per wire. Its 81 full comparisons and 243 cap comparisons concern repeated readings of 81 stream and query pairs. It also reuses one table across the complete 160-direction catalog on changing inputs. The Mirror controls include seven invalid raw encodings, all 1,913 table positions and nine limb boundaries. The historical programs count the original 161 streams once. They check the complete packet hashes, without rerunning every original address through the decision gate.

## Critical negatives and limits

A development-only packed loop reused the high fourth-lane accumulator as a local input. The 1,537-row single-band control exposed the defect. Separate variables, chunk-boundary checks and comparison of the unrounded field packet now protect against recurrence. The previous failing source was retained in the private development directory.

The 33-factor challenge from Orbit independently supplies a poor case for Mirror v1. Concentrating the signed polynomial in one coordinate triggers 46 exact witness directions. Full clears of all four coordinates made the price climb from 2,780,917 to 3,629,872. MirrorLive uses generation tags and the active support, obtaining the identical packet at 1,967,443. Keep the failed first result.

The unchanged Split extension is billed by its inherited schedule, including work subsequently replaced. All gains are relative to named schedules. Neither the 15-record request limit nor the 24,576-credit ceiling permits treating a preparation as an online call. The method helps when the full 544-address packet is worth buying. Sparse readers can still win on short workloads. Real V72 stays on hold. No model or accelerator was involved.
