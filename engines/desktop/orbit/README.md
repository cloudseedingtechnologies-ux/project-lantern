# Lantern Desktop Orbit 1.0.0

Private, synthetic attention study for Cloud Seeder and the Constellation Crew. This extends Astra’s equal-key cancellation and Cobalt / Neon’s progressive precision work to two key coordinates and four outputs. It continues the bounded model from Desktop Carry. Keep the scalar and seven-bin series separate. [Read the report](output/pdf/Lantern-Desktop-Orbit-v1.0.0.pdf) · [Derivation](ARGUMENT.md) · [Handoff](HANDOFF.md) · [Try the small reader](portable/README.md).

## Decision

On 32 new streams with 32 requests each, Switch chose Orbit every time. It kept 992 deliveries, proved 32 exclusions, issued no refusals and matched every physical nearest word including zero signs. Split delivered the same number accurately. It differed numerically from nearest on 74 requests and only by zero signs on 48 others. Preparation plus calls fell from 101,158,347 to 8,706,566 logical credits. Query work alone rose from 182,607 to 6,844,340. Do not extrapolate that saving to heavy reuse.

On the earlier 61,499 requests, Switch kept all 59,381 deliveries and 2,118 strict exclusions, corrected 1,020 numerical differences and 33 sign-only differences, and left 66 sign-only differences in the Split branch. It cost 362,260,623 against 323,628,122 for Split. The separate post-draw Sign check fixes all 66 at 128,898 additional credits on that branch. Evidence for each change is in controls/osigns.out. Sign does not change the represented value. The 128 extension calls include 96 uses of Split. Orbit alone withheld 80 answers on those calls.

## Reproduce

Compare the ZIP digest to an independently received pin before extraction. Keep the ZIP and the adjacent checksum and verification receipt separately. Work inside a freshly extracted copy on a Linux CPU with stock CPython 3.12 or 3.13. Numerical replay uses the standard library only. Use one permitted CPU by default. Each output directory must be new and outside this release. The tool preserves partial scratch results on failure.

    set -euo pipefail
    umask 077
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS replay.py --manifest-only
    python3 -IBS replay.py --out ../orbit-new-targeted
    python3 -IBS replay.py --full --jobs 1 --out ../orbit-new-full

Targeted replay verifies the frozen draw, recreates two new panels, rechecks the entire historical reference and Split packet baseline, repeats sign, gate and accounting controls and rebuilds eight result files. Full adds the three historical Orbit partitions. Each rebuilt record directory must match the original inventory and contents byte for byte. Timing rows are computed from stored measurements. Logs and a new verification.json are written only to the new directory. If you have three available logical cores you can use --jobs 3. Near the end of a long replay check logs before assuming an interruption.

For a short independent example use `cd portable`, then `python3 -IBS smoke.py | cmp - expected.json`. See portable/README.md for actual input pins, a one-credit refusal and a negative zero. The self-contained reader has its own manifest. A new timing run from this package root can use `python3 -IBS delivery9/clocks.py records/ofresh 14` on a free core. That timing path checks outputs against metered results. It cannot certify new claims. Rendering the optional report requires ReportLab, Noto Sans Display, Noto Serif Display and DejaVu Sans Mono fonts at the paths in delivery9/report.py.

## Evidence map

* orbit9/PROTOCOL.md sets the primary metric and selection rule. The locally written lock and draw are verified before comparison. Their ordering has no external timestamp. The separately prepared oracle and generator are in orbit_panel. Seed `3141da768defa683b6c5a8abe58e60e54a8f51a32e8a7a3a4ad9d30bc010c1e3`.
* records/ofresh, oext and oarc0 through oarc2 contain original packed wires, streams, compressed per-address references and per-method decisions with costs, signed outputs, traces by digest, and content receipts. The files are CSV, XZ, JSON and raw bytes. The order of 20,480-byte wires follows streams.csv. orbit9/assay.py defines their fields. Keep method repetitions separate from the 62,651 distinct stream and query pairs.
* tables/outcomes.csv and prefix.csv give totals and ordered prefixes. streams.csv carries input-level prices. changes.csv records differences from Split. second.csv isolates precision changes. timing.csv gives all 14 CPU observations for each prefix. families.csv groups the new inputs. headline.json summarizes each panel.
* controls/omargin.out gives the two endpoints of nearest relative error minus 1/10 in units of 10^-200. The upper error for a delivered Switch vector uses the same unit. Exact zero has no relative ratio. Inspect the two named examples with query (−11, −5). controls/ortruth.out and orextruth.out contain the separate designer’s references.
* orbit_prior/deliver reconstructs the earlier physical claims. orbit_split/deliver contains the unchanged original kernel, a stream adapter, exact fixtures and their provenance. Source bytes of the Carry and Duet archives are preserved separately. source contains context excerpts and the Duet manifest and receipt. Relative links in historical excerpts refer to the original releases.
* planar_budget gives the antecedent proof and price estimate. orbit_checks/deliver independently audits the implementation and constructs difficult inputs. ARGUMENT.md gives the final reserves. snapshot37 and snapshot38 preserve the local development checkpoints.
* history preserves development failures and superseded code for review only. Changes before the draw include ROM cache accounting, the wide merge price, guard and dispatch charges, and input checks. A later table printer lacked its final JSON formatter import. Repeating the export reproduced the written tables. prelink.py records the rejected generic manifest check. The budget proof explicitly references the common tariff one level above it. Replay validates that one named dependency as well as its local files.

Logical memory and credit counts refer to a compact representation. Python object memory, wire I/O latency, hardware performance, real inference, and general completeness remain unqualified. Real V72 stays HOLD, archived 407 remains quarantined and #426 stays paused.
