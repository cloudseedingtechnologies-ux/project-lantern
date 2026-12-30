# Lantern Desktop Demand 1.0.0

**Compute one answer at a time when a stream will see only a few queries. Keep the exact counts.** In a synthetic scalar attention model the on-demand reader returned the same signed words as an improved all-address reader, including hard rounding cases. Packing the counts and signed sums into three records is possible. A separate live implementation uses four and trades more arithmetic for fewer reads.

Cloud Seeder directs the project. Astra developed the cross-page evidence work. Cobalt, also known as Neon, contributed the precision and traffic perspective. Codex Desktop designed and ran this study on the Cloud CPU with separate challenge, reference, review and engineering roles. This continues the Constellation Crew work with Carbon and Codex CLI. It does not assert approval by other members. Neither the real V72 run nor archived 407 nor #426 was used. No model speed or general flat-inference claim follows.

## Quick start

Verify the received ZIP and its sidecar before extraction. From a fresh extraction, using the Python standard library on Debian 13

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS replay.py --manifest-only
    python3 -IBS portable/demo.py --self-test | cmp - portable/expected.json
    python3 -IBS portable/demo.py portable/samples/joint39_0.bin 1
    python3 -IBS portable/demo.py portable/samples/joint39_1.bin 1

Use a new directory outside this package. The default uses one CPU worker. Select a larger count only when available.

    python3 -IBS replay.py --out ../demand-review
    python3 -IBS replay.py --full --jobs 1 --out ../demand-full

Targeted mode reconstructs all new main requests from the pinned draw, compares the five arms, rechecks every archived ledger and the reference targets, rebuilds the eight auxiliary pairs and runs the independent proofs. It inspects both compact representations from saved packets. Full mode additionally rescores all prior raw requests under the charged programs, repeats all four-record trials, repeats the full high-table study and regenerates the independent count-prefix diagnostic. Both modes read back the original manifest, leave the source untouched and produce verification.json and per-command logs. Both verify the physical prior input bytes. Recreating this historical input set from two separate preserved archives is optional. Elapsed measurements, their distributions and one-time design searches are observations. A verifier need not reproduce a clock.

## What was observed

| Disjoint panel | Physical streams | Requests | YES | Strictly impossible | HOLD | Wrong signed deliveries |
|---|---:|---:|---:|---:|---:|---:|
| Independent generator, one local draw | 64 | 2,048 | 1,889 | 159 | 0 | 0 |
| Earlier distinct requests | 1,551 | 13,152 | 12,355 | 797 | 0 | 0 |
| Combined descriptive count | 1,615 | 15,200 | 14,244 | 956 | 0 | 0 |

These rows describe each of EagerReuse, Line102, Branch102 and Safe102. The latter chooses one of the two request-time packets, whose online trace is reused after packet equality. Four is a later variant. It produced the same decisions and words. No previously correct delivery was lost. Swift separately retained numerical accuracy on deliveries, with 172 fresh and 959 earlier zero-sign differences. Its prior HOLDs divide into 18 feasible and 18 impossible. A HOLD supplies no result.

| Requests per new stream | EagerReuse | Branch102 | Line102 | Safe102 | Swift estimate |
|---:|---:|---:|---:|---:|---:|
| 1 | 7,565,244 | 2,409,816 | 2,417,702 | 2,405,074 | 2,174,076 |
| 4 | 7,578,571 | 3,124,883 | 3,289,009 | 3,220,773 | 2,714,416 |
| 16 | 7,635,358 | 5,632,770 | 6,421,856 | 6,131,188 | 4,872,233 |
| 32 | 7,709,426 | 8,788,238 | 10,410,604 | 9,823,360 | 7,750,154 |

These are aggregate credits for 64 streams, including one public startup and all seals. Swift is deliberately favored by omitting table construction and ancillary checks. H denotes the first H calls of each actual order. Swift changed 22 signed-zero vectors at H = 4. EagerReuse became cheaper than Branch102 on aggregate at H = 27, even though Branch102 still won on 38 of 64 streams at H = 32. A crossover is not a universal policy. In seven serialized timing rounds the median CPU comparison changed direction earlier, at H = 10. At four calls Branch102 saved 58.77% of credits and 37.35% of observed CPU time against EagerReuse, with more summary traffic. Swift spent fewer numerical credits than either here.

## Reader map

- [Experimental record](EVIDENCE.md) explains identities, assumptions, controls, unrounded tables and timing.
- [Numerical argument](ARGUMENT.md) and [independent resource audit](demand_ceiling/README.md) cover the reader. The frozen plan, packet description and seed are in demand6.
- [Exact counts and live packets](PACKING.md), [independent parser](parcel_check/README.md) and [public high walks](qstride/README.md) are post-reveal developments.
- [Count moments](MOMENTS.md), [opposite decisions](bounded/README.md) and [a shorter argument](newton/NEWTON.md) cover the information that a representation can lose.
- [Small reader kit](portable/README.md) and [handoff](HANDOFF.md) give short demonstrations and the next test. Primary tables are in tables and evidence is in records. The dated research snapshot under continuation preserves a checkpoint, including open questions at the time it was saved.
- The rendered report is in output/pdf. It can be read without replay. Optional reproduction of the PDF from a directory named delivery6 inside a copy needs ReportLab and the system fonts named by the script. The scientific programs have no such dependency.

**Scope.** Two thousand forty-eight signed rows, one scalar key per row, four values, 32 finite signed query ticks, exactly 10% relative Euclidean tolerance including equality. Signed nearestness is a separate diagnostic. Q656 is an internal fixed-point scale. No hardware implementation, shared GPU, external model run or claim of universal decisive rounding is involved. Real V72 stays on HOLD. Archived 407 stays quarantined and #426 stays paused.
