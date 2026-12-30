# Evidence Engine v3.6 • Sustained pressure, protected answers

Cloud Seeder and the Constellation Crew · 28 December 2026 · private CPU research

Start with Evidence_Engine_v3_6.pdf, results/summary.json and PLAN.md. This is an additive research version. The untouched v3.5 tree in previous/ has 218 original manifest entries. Its source ZIP SHA-256 is 6c4082d8df56bce1c266c7d1cf886c172e37ac30c3ed6f6f802456b663e29886. Its 17 default tests passed during intake. The originals remain in private Drive at [private source] .

## Reproduce

Verify the external checksum against a separately supplied copy of the archive digest where available. Run from a private directory containing the two new release files. The destination must be fresh.

    set -eu
    umask 077
    sha256sum --strict --check Evidence_Engine_v3_6.zip.sha256
    root=$(mktemp -d)
    python3 -IBS -m zipfile -e Evidence_Engine_v3_6.zip "$root"
    cd "$root/Evidence_Engine_v3_6"
    sha256sum --strict --quiet -c SHA256SUMS
    python3 -IBS replay.py

The default runs 14 checks with two local workers on CPython 3.12.16 using the standard library. Allow several minutes. Add --serial for one worker, --ancestry for the v3.5 replay too or --quick for eight checks that omit major workloads. Do not add files to the extracted tree. Measured clocks are inputs, so replay never expects identical durations. For a separate timing trial run python3 -IBS meter.py and redirect stdout into a fresh file outside this tree. Optional PDF typesetting via paper.py needs ReportLab, IBM Plex Sans and DejaVu at the listed system paths. The PDF is a static illustration, while rollup.py recomputes the reported ledger totals.

## Reading the evidence

1. common.py and rapid/ test the compressed CR35 bytes. An immutable validated generation and a correctly bound ordinal are prerequisites. A signed word alone cannot identify a stream or settle a verdict. fresh/replay.py regenerates both new panels and checks the two integer references. Physical novelty, normalized novelty and repeated scheduling demand have different denominators. The numerical rule is inclusive 100 ||N − Dz||² ≤ ||N||² with D positive. At a zero target this requires exact zero. A strict exclusion is a timely determination with no answer credit. An overflow, timeout or refusal never counts as an answer.
2. results/legacy.csv covers all 49,152 archived records. The same dispatch and the accelerated lookup return identical bytes. On two fresh grids (6,144 requests) use results/final-comparison.csv for the main 80-pass test. Prior answers rose from 478,624 to 485,920 and correct exclusions rose from 5,527 to 5,600. No deadline or numerical regression. The first aggregate draft had an unset overflow field. history/ preserves the error and explains how compare36.py reconstructed the 7,369 original refusals.
3. server.py records startup, queue release, memory, traffic and timing in results/schedules.csv. A streaming sink consumes each result at commit without extra queueing. The server uses the original abstract prices for both readers. The lookup acceleration is measured separately. See results/cpu.csv for eight rotating runs and results/guarded.csv for a sensitivity with rounded CPU prices including a dispatch charge. Its reference is repriced too. Figures are shared-host observations, logical working layouts and modeled deadlines. They exclude new table generation from lookup and do not bound Python process memory or physical bandwidth.
4. clock/ and priority_check/ explain and independently recompute the bounded-service results. The million-offer schedules use known length, uniform spacing, no coalescing and the specified one-server tariff. results/priority.csv contains per-panel results. The field lost_yes counts feasible refusals from the whole population. old_lost counts lost prior successes. These are different. Eager dispatch, shifting the necessary drops onto previous misses, higher queue capacity and CPU-priced protection are follow-ups. Do not pool overlapping traces or generalize the fixed-schedule proof to unseen arrival streams.
5. firefly/ tests selective residency on synthetic six-byte receipt rows. runs.csv holds the ablations, guard.csv the four-pass admission study and arms.csv the per-baseline comparison. Preverified warm storage preserves all earlier short-trace successes. A cold full scan fails that rule. Tagged cold access requires additional storage and a separate trusted sealer. Neither Firefly nor shots/ adds to Lantern coverage.
6. shots/ is a small simulated Monte Carlo experiment. It shows that unequal service costs can select an unrepresentative sample even if all returned bytes are correct. Accounting for the full sample requires paying for preparation. Keep identity, sampling condition, original weight and omissions with each observation. Replays are never independent draws.

Local freezes and digests aid reproducibility. They do not confer external custody. Real V72 stays on HOLD, 407 is quarantined and #426 remains paused. No native qualification, publication, blind-label access or modification to the production path. Next test the admission rules prospectively with variable interarrival times, no known endpoint and a measured sink cost, then repeat on real Firefly receipts and independently generated noise strata.
