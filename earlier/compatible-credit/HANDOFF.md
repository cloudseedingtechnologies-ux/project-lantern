# Recovery and independent replay · v1.3

For Cloud Seeder and the Constellation Crew. This is a local synthetic investigation. Real V72 qualification remains HOLD. Keep campaign #426 paused, respect active reservations and never restore over a previous project.

## Read first

1. MORNING.md gives the verdict, six results, limits and proposed next steps.
2. REPORT.md contains definitions, proofs and failure cases. COSTS.md interprets work and state counts. ARITHMETIC.md binds the integer and interval requirements.
3. six.jsonl and six-analysis.csv identify the original cases. matrix.csv spans every budget. ablation.csv gives separate geometry aggregates. The full per-case files are original-campaign.csv and blind-campaign.csv.
4. The dedicated proof reader in proof.py reconstructs signed physical vectors and checks every positive tree. It does not need the original vertex labels to verify an individual certificate. SixStars.lean is the promoted Lean source. attemptLean1.lean is the failed first draft.

## Reproduce

Copy the complete payload to a fresh private folder. Use a free low-priority logical CPU. Do not disturb Cobalt's reservations. On this node-b run CPU 29 was allowed. On a different host select an allowed free CPU. From the extracted directory the standard-library primary replay is

    python3 -IBS replay.py

It verifies the portable inventory, sealed policies, input reconstruction, the independent direct-coordinate oracle on both suites, tree checks, compact decision implementation, multiplier controls, falsification tests, gauge identities and all tabulated campaign summaries against saved rows. Run with assertions enabled. It compares deterministic results, without requiring timing bytes to be reproduced.

For the extended reference checks including disposable parent replay, exact small order optimization, monotone refinement, large structured tests, 20/24-sign Gray walks and explicit compiler verification on node-b

    taskset -c 29 nice -n 19 python3 -IBS replay.py --extended --lean "$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin/lean"

For the complete 87,360-evaluation recomputation add the full flag in place of the extended flag

    taskset -c 29 nice -n 19 python3 -IBS replay.py --full --lean "$HOME/.elan/toolchains/leanprover--lean4---v4.36.0/bin/lean"

The full flag implies extended. Omit --lean if the pinned local compiler is absent. The saved compiler output is then covered by hashes only. No tool manager, network or installation is needed. Use CPython 3.13.5 for exact environment parity. The checked compiler is Lean 4.36.0 x86_64 Linux with Std. An explicit --lean compares both version and proof output byte for byte.

The extended and full replays also rerun the post-selection group and matrix supplement in SUPPLEMENT.md. Its self-contained checks can be repeated separately with python3 -IBS pool.py, python3 -IBS audit-pool.py and python3 -IBS laplacian.py.

The expected last line is

    PASS. Six Stars, 160/160 safe + 0/80 unsafe on each suite. V72 HOLD.

Full replay is several minutes of one low-priority CPU on the measured host. A slower machine may hit the deliberate 72-CPU-second Gray guard. In that case retain its evidence and use the primary replay for the main result. The independent CPU-only measurements are not performance qualification. Child tasks run serially. Disposable parent extraction and proof checks use only local files. No command uploads anything.

## Verification trail

* parent.zip is the pinned portable v1.2 evidence ZIP. The disposable baseline validates its complete inventory before running. Its optional private reference ZIPs are not needed.
* inputs.sha256 links the frozen fixture, six holds and holdout profiles. policy.sha256 seals the primary code. selection.sha256 seals the method implementations before the blinded labels were generated. The boundary choices, seeds and sign-mask convention are in REPORT.md and fixtures.py.
* The complete original and blind oracle labels and assignments are in the two truth JSONL files. original-proofs.jsonl and blind-proofs.jsonl contain complete preorder pass trees. The exact case keys are suite and one-based row number. Gray and larger structural inputs are separate diagnostics.
* The campaign generator has exclusive-create output semantics. Use replay.py to rerun without altering evidence. The disposition in numerical.log refers to the independent disposable numerical copy taken before final documentation. Recorded time, process RSS and allocation observations belong to the originating run.
* A hash does not prove historical independence or identity. The evidence allows reproducibility and tamper checks against separately transported pins. No external evaluator has signed this package.

## Astralis

The local project ID is lantern-six-stars-v13. The previous compatible-credit project remains at checkpoint 000004 under its own project ID. From the new project root use the existing helper if available

    python3 -IBS "$HOME/.agents/skills/astralis-research-continuity/scripts/continuity.py" resume lantern-six-stars-v13

Read the selected CHECKPOINT.md and verify its SHA256SUMS. The last snapshot has flat artifacts, including PAYLOAD.sha256 and all required numerical sources. Copy those artifacts to new storage or run the primary replay directly inside artifacts/. The separate portable ZIP was built from checked snapshot bytes. It has its own SHA256SUMS. The private project root uses a larger SHA256SUMS covering snapshot history and extra receipts. Standalone ZIP verification is independent of the installed skills. The external ZIP checksum and recovery receipt are staged alongside it.

If a run is interrupted, verify the last completed snapshot, use the recorded input and policy pins and replay in new storage. Never reinterpret a partially written campaign as complete. The summary requires 240 rows per method and budget. A future study should use new seeds, leave the present labels unchanged, retain the symmetric equality and cap-reversal regressions, and separately validate finite-precision arithmetic before any routing experiment.

