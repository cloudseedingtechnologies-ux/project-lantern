# Lantern Desktop • Strand 1.0.0

**Use Strand for a compact reader when a summary will serve several queries. Keep Branch102 for one-off requests.** For 48 newly drawn synthetic streams at 32 queries each, Strand reduced total numerical cost by 18.88% and logical query reads by 26.34% against Branch102. The one-query cost rose by 4.38%. The result at four queries is sensitive to how we charge data movement. The experiment compares alternative bounded scalar readers. It does not qualify real V72.

The [illustrated report](output/pdf/Lantern-Desktop-Strand-v1.0.0.pdf) gives the decision and tradeoffs. Start with the [small CPU reader](portable/README.md) to see why matching rounded words alone cannot prove the 10% condition.

## Offline verification

Use an unchanged ZIP and its external checksum in the same directory. Compare that digest with the private receipt before running any code. Choose unused directories. The commands below use Bash on Debian 13 and standard CPython 3.12 or 3.13 including lzma. No package download or network access is needed.

    set -euo pipefail
    umask 077
    sha256sum -c Lantern-Desktop-Strand-v1.0.0.zip.sha256
    mkdir unpack-strand
    python3 -IBS -m zipfile -e Lantern-Desktop-Strand-v1.0.0.zip unpack-strand
    cd unpack-strand/Lantern-Desktop-Strand-v1.0.0
    python3 -IBS replay.py --manifest-only
    python3 -IBS portable/demo.py --self-test | cmp - portable/expected.json
    python3 -IBS replay.py --full --jobs 1 --out ../strand-full

Remove --full for a targeted replay in a different new output directory. Keep all extracted files unchanged. The top manifest covers every other file. The replay binds five inherited record directories to the Demand manifest, verifies nested inventories and locks, regenerates both new draws, checks their physical targets, replays all eleven arms on both, reruns the separate proof, packet and refusal checks, and regenerates six study tables. Full mode also regenerates the six new arms on all 15,200 inherited requests. Historical parent traces are pinned inputs. Their original replay is distributed separately with Demand. The offline replay compares exact bytes and writes logs plus verification.json outside the release. Runtime measurements are archived observations. An interrupted verification leaves its output intact. Restart into a new directory.

## Results by physical input

| Panel | Streams | Distinct calls | Accurate | Strict exclusion | Unresolved |
|---|---:|---:|---:|---:|---:|
| Earlier Factor | 1,551 | 13,152 | 12,355 | 797 | 0 |
| Earlier Demand | 64 | 2,048 | 1,889 | 159 | 0 |
| Fold, first draw | 64 | 2,048 | 1,703 | 345 | 0 |
| Strand, second draw | 48 | 1,536 | 1,476 | 60 | 0 |
| Descriptive union | 1,727 | 18,784 | 17,423 | 1,361 | 0 |

Each of ten signed readers produced this table, with no lost feasible delivery or wrong signed word observed. Swift is separate. The 206,624 reader observations repeat inputs and are not independent trials. Only the last panel was new to Strand. An exclusion proved no four-word BF16 vector can meet the tolerance on the indicated input. It is never counted as a delivery. Exact equality passes. The 704 requests in the independent packet audit and the demo inputs are controls outside these totals.

| First H requests per Strand stream | Branch102 credits | Strand credits | Branch102 bytes | Strand bytes | Strand wins / losses by stream |
|---:|---:|---:|---:|---:|---:|
| 1 | 1,689,254 | 1,763,244 | 91,370 | 67,306 | 1 / 47 |
| 4 | 2,131,346 | 2,076,711 | 365,480 | 269,224 | 35 / 13 |
| 32 | 6,045,555 | 4,903,942 | 2,923,840 | 2,153,792 | 40 / 8 |

Credits include every seal and one public startup for the batch. Bytes are summary and public reads during queries. Both readers ingest 20,480 raw bytes per seal. The shared startup is identical for these two methods. The model treats structural operations separately. At H = 4 the three-pass grouping sensitivity puts Strand 1,120 credits above Branch102. Local costs 1,043 fewer credits than Strand there. At H = 32, StrandGrid is cheaper at 3,905,780 credits but reads 7,820,608 bytes. EagerReuse has the lowest measured Python CPU time and query bytes there. No method wins every comparison.

## Guide

- [Numerical argument](ARGUMENT.md) explains the invariant, certified powers, compact layouts, finite checks and count-moment result.
- [Evidence and method](EVIDENCE.md) documents the two protocols, prices, limits, timing observations, comparisons, data lineage and negative controls.
- [Independent parser and exact bounds](strand_audit/README.md) covers packet size, economic guarantees under the tariff, mutated inputs and two genuine record regressions in StrandGrid. [Fold audit](fold_audit/README.md) and [pair audit](pair_audit/README.md) cover the earlier table method.
- [Independent count argument](moment_judge/README.md) includes the degree-41 upper bound and physical degree-38 counterexample. The stronger impossibility of a collision through degree 39 or 40 remains open here.
- [Handoff](HANDOFF.md) describes recovery and the next independent test. continuation/ is an immutable working checkpoint taken before this release was assembled. Its open items reflect that time.

The optional presentation script delivery7/report.py needs ReportLab and the specified system fonts, with a new PDF destination outside the extraction. It is separate from scientific replay. Private Constellation Crew study, Codex Cloud CPU. Keep real V72 on HOLD, archived 407 quarantined and #426 paused.
