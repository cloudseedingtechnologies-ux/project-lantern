# Project Lantern | Desktop Factor 1.0.0

**Private, synthetic, CPU-only.** Prepared for Cloud Seeder, Astra and Cobalt / Neon with the Constellation Crew. This continues the scalar cross-page investigation by Astra and Cobalt. The seven-bin series has its own numbering. Read [the illustrated report](output/pdf/Lantern-Desktop-Factor-v1.0.0.pdf), [proof map](PROOF.md), [evidence guide](READING.md) and [handoff](HANDOFF.md). Real V72 remains on HOLD. Archived 407 is quarantined and #426 stays paused.

## What changed

The new receiver retains exact grouping by key before uncertainty enters. It puts two query signs in one 512-byte record and preserves extra fractional bits when BF16 feasibility is hard to decide. It regenerates its constants with integer arithmetic. A shorter test preserves the earlier fallback. The optional refinements protect rounding near a BF16 midpoint and the sign of a zero output. The extra preparation is substantial.

| Common physical requests | Delivered | Strictly impossible | HOLD | Query credits | Valid but numerically non-nearest |
|---|---:|---:|---:|---:|---:|
| Reserve | 11,308 | 726 | 94 | 1,649,589 | 7 |
| Refill498 | 11,355 | 773 | 0 | 3,760,100 | 7 |
| Duplex498 | 11,355 | 773 | 0 | 1,478,134 | 11 |
| Factor330 | 11,337 | 755 | 36 | 886,904 | 11 |
| Factor498 | 11,355 | 773 | 0 | 883,012 | 11 |
| Side102 | 11,355 | 773 | 0 | 883,012 | 0 |
| Zero102 | 11,355 | 773 | 0 | 941,951 | 0 |

All 35 methods saw these same 12,128 requests. The last three policies were refined at different stages. See tables/changes.csv for saved, lost and changed outputs. Query credits exclude sealing. On the larger set including 1,024 rounding probes, the four policies tested throughout (Factor498, Low102, Side102 and Zero102) all delivered 12,355 and proved the other 797 impossible. Side102 corrected 15 numerically non-nearest deliveries. Zero102 also corrected 972 zero-sign disagreements and matched all four reference words in every delivery. These observations do not imply universal correct rounding. No population inference, speedup on deployment or general flat inference claim is supported.

## Quick start on Debian

Keep the original archive and sidecar. Compare the digest to the separate handoff first. Allow several GiB of scratch, one available CPU and standard CPython including lzma and zlib. No installations, external services or accelerator work are needed. Use a private shell with Bash and GNU coreutils.

~~~bash
set -euo pipefail
umask 077
sha256sum --check --strict Lantern-Desktop-Factor-v1.0.0.zip.sha256
place=$(mktemp -d)
python3 -IBS -m zipfile -e Lantern-Desktop-Factor-v1.0.0.zip "$place"
cd "$place/Lantern-Desktop-Factor-v1.0.0"
python3 -IBS replay.py --manifest-only
python3 -IBS portable/demo.py --self-test | cmp - portable/expected.json
python3 -IBS portable/examples.py | cmp - portable/examples.json
python3 -IBS replay.py --jobs 1 --out "$place/targeted"
~~~

The full mode checks the sealed parent, all new inputs, all new record directories, paid decisions, controls, independent signed-word audit, timings inventory, derived tables and portable examples. It regenerates the new ledgers. The original Port32 study remains a separate replay whose preserved 81,437,788-byte ZIP is verified and unpacked for input here. Its old ledgers are joined by verified identity. Timings are observations and are never expected to regenerate bit for bit.

~~~bash
python3 -IBS replay.py --full --jobs 1 --out "$place/full"
~~~

Do not reuse an existing --out directory. Omit the flag for an automatically allocated private directory. Logs and verification.json belong outside the package. All child processes use the invoking interpreter with -IBS. Full mode is considerably slower than the reader kit. Default targeted mode reconstructs the new inputs, Side and Fixed panels, checks all saved Zero102 events independently against the physical bytes, verifies all table summaries and reruns the controls. The optional chart generator needs ReportLab and the listed system fonts. Numerical replay never imports it.

## Read a single example

The useful comparison is the same pair of original streams at q = −1.

~~~bash
python3 -IBS portable/demo.py portable/samples/refill00.bin -1
python3 -IBS portable/demo.py portable/samples/refill01.bin -1
~~~

The first returns four words, the second returns no words and proves infeasibility. Both requests used identical earlier Port32 packet bytes. A missing input must be refused. The complete kit instructions and eight selected examples are in [portable](portable/README.md).
