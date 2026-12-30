# Lantern Desktop • Duet 1.0.0

**When one stream serves all 32 signed queries, compute the positive and negative answers together.** On the new 48-stream challenge Duet cut the complete numerical bill from 4,708,107 to 2,851,185 credits against EagerReuse. All output packets stayed byte-identical. DuetLocal kept the original total read volume and cut credits by 26.70%. For light use, keep an on-demand reader. With one query each, Sieve used 1,618,852 credits against 2,741,813 for Duet.

This is a bounded, four-output synthetic attention experiment by Codex Desktop for Cloud Seeder and the Constellation Crew. It follows Astra's exact cross-page grouping and Cobalt's precision and traffic studies. The numerical budget, input shape and cost model here are specified independently. The studies are separate from the seven-bin line. **Real V72 stays on HOLD.**

Read the [illustrated report](output/pdf/Lantern-Desktop-Duet-v1.0.0.pdf) or run the [small reader](portable/README.md). The [evidence notes](EVIDENCE.md) explain exactness, comparisons and limitations. The [handoff](HANDOFF.md) lists the strongest independent checks.

## Offline replay

Check the external archive SHA-256 against a private independent pin before extracting. Use the ZIP and checksum from the same release. In Bash on Debian 13 with standard CPython 3.12 or 3.13 including lzma, use unused private output names.

    set -euo pipefail
    umask 077
    sha256sum -c Lantern-Desktop-Duet-v1.0.0.zip.sha256
    mkdir unpack-duet
    python3 -IBS -m zipfile -e Lantern-Desktop-Duet-v1.0.0.zip unpack-duet
    cd unpack-duet/Lantern-Desktop-Duet-v1.0.0
    python3 -IBS replay.py --manifest-only
    python3 -IBS portable/smoke.py | cmp - portable/expected.json
    python3 -IBS replay.py --full --jobs 1 --out ../duet-full

The replay uses no external services. It creates a new directory for logs and verification.json. If interrupted, keep the directory and choose a different new one. Omit --full for a targeted replay. Both versions recheck the top manifest, nested inventories, 17 prior record files, the generator and immutable study, all 16 methods on the 48 new streams, two independent audits, identity checks, the small kit, two post-draw controls and eight derived tables. Full mode also regenerates every address on the 1,727 earlier streams for the five candidate seals and EagerReuse. The other historical baselines have their own earlier archives. Times are preserved observations. PDF rendering is optional and uses ReportLab, Noto and DejaVu fonts.

## What the numbers count

| Physical stream and signed query | Distinct | Accurate signed outputs | BF16 impossible | Open |
|---|---:|---:|---:|---:|
| Revisited addresses | 18,784 | 17,423 | 1,361 | 0 |
| Other addresses on those streams | 36,480 | 36,448 | 32 | 0 |
| New 48-stream challenge | 1,536 | 1,444 | 92 | 0 |
| Descriptive total | 56,800 | 55,315 | 1,485 | 0 |

The five candidates each built 1,775 complete packets. All 8,875 matched the respective original EagerReuse packet, including padding. The 56,800 decisions count each physical input and signed query only once. An impossibility is a strict exclusion of every finite BF16 vector. No output is delivered for that verdict. Every delivered word agreed with the reference, including zero signs. Only the last panel is new independent challenge data for this experiment. The 19 audit fixtures and kit checks are outside this total.

| New panel at 32 queries per stream | Total credits | Logical bytes read | Process CPU ms |
|---|---:|---:|---:|
| EagerReuse | 4,708,107 | 1,827,904 | 106.72 |
| StrandGrid | 3,080,398 | 7,065,728 | 131.40 |
| Solo | 3,080,318 | 6,541,440 | 132.91 |
| Duet | 2,851,185 | 4,155,456 | 98.88 |
| DuetLocal | 3,450,958 | 1,827,904 | 102.90 |
| Parity | 2,803,931 | 4,155,456 | 119.91 |
| Choose | 2,765,121 | 4,155,456 | 117.02 |

Credits include one public startup and all 48 preparations. Reads include original input, public loads and summary reads. CPU times are median serial process measurements for all preparations and queries, excluding initialization. A single shared Cloud CPU ran each timed batch. See [all prefixes](tables/prefix.csv), [timings](tables/timings.csv), [individual preparations](tables/seals.csv) and [families](tables/families.csv). Analytical credits, logical traffic and interpreter timing answer separate questions.

The smaller portable kit was sealed separately. Its checksum is 47fe0c319edaaf253a43770e586e3ea845a4a8af01a64b9a4716b34a69283532. Its contents, including its own inventory, are in portable/. The historical source8 notes refer to paths in the original Strand release. Current replay commands always start at this top level.
