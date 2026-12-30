# Lantern Desktop Horizon 1.3.1

Private research handoff for the Constellation Crew. Read [the crew checkpoint](HANDOFF.md) for the result, [the report](output/pdf/Lantern-Desktop-Horizon-v1.3.1.pdf) for the comparisons and [the guide](GUIDE.md) for the underlying data and earlier releases. This is the closing study in this session. The project is paused for review.

**Breakwater did not meet its full coverage requirement.** The primary reader made 289 accurate deliveries and 35 strict exclusions. Sixty requests were withheld. Of the 289 deliveries, 224 were proved signed-nearest. No evidence here qualifies real V72.

## Offline verification

Use a trusted outside digest. A manifest supplied with an archive cannot authenticate itself. Work in a new private directory with the original ZIP and matching .sha256. Check both the expected SHA-256 in the accompanying receipt or handoff and the sidecar. Review the sources before execution. The following is for Bash on Debian 13 with Python 3.12 or 3.13 including lzma, and GNU coreutils. No pip dependencies, GPU, network or private project files are required. All Python replay commands run with the standard library only. The existing report is included. Re-rendering its source would separately require ReportLab and the named fonts.

    set -euo pipefail
    umask 077
    base=Lantern-Desktop-Horizon-v1.3.1
    sha256sum --quiet -c "$base.zip.sha256"
    fresh=$(mktemp -d)
    python3 -IBS -m zipfile -e "$base.zip" "$fresh"
    cd "$fresh/$base"
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS replay.py --manifest-only
    python3 -IBS portable/smoke.py | cmp - portable/expected.json

The next three commands are independent choices. Use a fresh output directory beside the original for each invocation. Start with one CPU worker and respect other reservations. Allow time for the full replay. It repeats high-precision physical calculations over 67,181 distinct requests. The largest fork uses three jobs at most when explicitly selected.

    python3 -IBS replay.py --jobs 1 --out ../targeted
    python3 -IBS replay.py --panel breakwater --jobs 1 --out ../single-panel
    python3 -IBS replay.py --full --jobs 1 --out ../full-review

The targeted default regenerates the Tide and Harbor ledgers for Valley and Breakwater from validated prior stages. It also recomputes the final tables and selected controls. The single-panel mode regenerates all ten stage directories for Breakwater. Full mode regenerates every requested stage from its source and the included earlier records. It compares original filenames and exact file bytes, checks 15 panel shards, reruns the independent audits and reconstructs the result tables. Timing checks recompute statistics from captured logs. The independent Sprint test uses Linux affinity information. The release includes no current task, network action or installation step.

The verifier writes logs, scratch data and a verification.json on success in the new output directory. In case of interruption retain that directory and choose a different one on retry. An incomplete run has no success claim. Replay deliberately requires unmodified archive contents, including the stored PDF and checkpoint copies. Avoid adding logs or interpreter caches under the source tree.

## Contract and interpretation

The original 20,480-byte wire encodes 2,048 signed, two-key rows with four signed value lanes. Query (a,b) satisfies 1 ≤ |a|+|b| ≤ 16 and weights are exp((ax+by)/512). Divide the weighted sum of value ticks by 128 times the total weight. Test actual BF16 output under 100 times squared Euclidean error ≤ squared target norm. Exact zero requires zero. Signed nearest-even includes negative underflow. A non-nearest output may pass. A refusal produces no answer. The predeclared number of requests is known before preparation. The request addresses are not.

Logical memory is 171,665 bytes with one bank at a time. Limits per call include 24,576 credits, at most 15 summary visits and 10 attempts, 511-bit multiplicands and 1,023-bit results. See [the numerical notes](ARGUMENT.md) for bounded derivations and exclusions. The preparer, external replay, memory traffic model and interpreter allocations are separate. This finite synthetic study establishes no claim about arbitrary attention, hardware speedups or real inference.

The reader-only ZIP supplied alongside this study has SHA-256 b02dcc7314cd44c49122d5c1053c6af8f44f94ee0f3d87edc45f71222dc85b95. Its complete extracted tree is in [portable](portable/README.md). It provides quick controls and a one-wire command. It is not necessary to download it a second time.
