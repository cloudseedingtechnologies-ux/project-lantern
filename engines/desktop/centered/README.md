# Lantern Desktop Centered 1.0.0

**Private synthetic research for Cloud Seeder.** Open the four-page report in output/pdf. This is the seven-bin, 64-coordinate line of work. It has a different scoring law, proof, input representation and cost model from the separate four-coordinate scalar cross-page study. The two studies share an inclusive 10% relative Euclidean tolerance and BF16 with subnormals. Real V72 is on HOLD. Archived 407 stays quarantined. #426 stays paused.

## What changed

The frozen centered reader can be justified on **59,773 signed ticks** given the assumptions in near/centered_proof/PROOF.md and near/transfer_audit/AUDIT.md. The query is T / 2^149. The exact list in tables/signed_ticks.csv contains zero, all ticks through ±4,396 and scattered ticks of higher magnitude. The first omission at 4,397 records an offline search limit. The verification concerns every legal bank **conditional on** the pinned mapping, guard, dispatch, exact arithmetic, clipping, tables and sign argument. It is a mathematical derivation backed by finite integer checks. There is no formal proof assistant or native hardware qualification here.

* near/row_recheck revisits the inherited sources. near/centered_proof contains the 29,855 positive witnesses, failed attempts, two direct matrices, search and checker. near/transfer_audit independently reconstructs their verification. The two polynomial degrees cover different questions, rounding and the actual error test. Both must pass.
* near/edge_more adds 31 positive ticks. Its reproduction check applies one explicit, digest-pinned in-memory change to the first checker, increasing only the enumeration cap. Neither the archived reader nor the original checker is edited. The independent full transfer audit predates these last 31 positive ticks.
* near/bank_trials contains the one-bank-per-tick sweep, physical contact examples and challenge. The 39,848 passes and 19,925 exclusions describe the sweep alone. Additional tests overlap. Do not add them as independent draws.
* near/ladder_check checks the challenge and explores retrospective changes. Shared powers trade a smaller count of exact products for more shifts, additions and wider short operands. The observed timing ranges overlap. Keep the order-56 backup and the full fallback. See tables/products.csv and tables/kernel.csv for costs and near/ladder_check/ARGUMENT.md for the bound. All costs here concern a sign subroutine and exclude common work.
* Tables are computed from evidence, with checks in summarize.py. The PDF is an editorial summary of this release. The optional figures/report.py uses ReportLab plus system Noto Display and DejaVu Sans Mono fonts and accepts a fresh PDF path.

## Reproduce

Use a new private directory on Linux, with CPython 3.12 and the standard library. No installation, network, GPU, candidate compilation, changing permissions or writing to a source archive is required. First compare the ZIP SHA-256 with the private handoff message and the sidecar. From the directory containing the three release files run the following, using new paths.

    umask 077
    sha256sum -c Lantern-Desktop-Centered-v1.0.0.zip.sha256
    mkdir fresh-centered
    python3 -IBS -m zipfile -e Lantern-Desktop-Centered-v1.0.0.zip fresh-centered
    cd fresh-centered/Lantern-Desktop-Centered-v1.0.0
    python3 -IBS replay.py --manifest-only
    python3 -IBS replay.py --full --jobs 1 --out ../../run-centered

A shorter check omits --full. Use --jobs 2 only when two CPU slots are available. Keep approximately 2 GiB free. The runner checks the whole release inventory, works on a disposable copy, verifies the three nested inputs and writes logs and verification.json outside this release. It refuses existing output directories. A successful full run regenerates the proof-search records, the original signed reader checks, the extra tick search, physical probes, ladder checks and all tables. Time measurements are preserved as observations and are excluded from exact comparisons. Full does not request any unrelated history, change a parent, repeat random seed selection or run a GPU workload.

For an audit, inspect the parent pins in private_replay.py, the comparisons in replay.py and the acceptance tests in each named module. A manifest establishes byte integrity relative to the supplied digest. It does not establish scientific correctness. Nested historical notes and alternative invocation examples document their own runs. Use the top-level replay above for this release.

## Attribution

Cloud Seeder directs Constellation Crew. Astra supplied the modified rows and the near-key package, and earlier Codex Desktop runs supplied the seven-bin and sign-comparison parents. Codex Desktop and independent review workers in Codex Cloud produced this extension. Attribution in all parent packages is preserved. Codex CLI on host-a, Cobalt (Neon) and Carbon remain distinct collaborators. No external or workstation replay is claimed by this report.
