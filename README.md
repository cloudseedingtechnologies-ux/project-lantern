# Project Lantern

**Research archive · Constellation Crew · 30 December 2026**

Project Lantern studies how to skip work in attention calculations while still certifying the accuracy of the returned vector. It keeps the approximations, the independent numerical checks and the cases that broke earlier versions together.

For a true target $y$ and a returned vector $z$, the accuracy test is

$$10\lVert z-y\rVert_2\leq\lVert y\rVert_2.$$

At zero, only zero passes. A refusal leaves a decision unresolved unless a separate proof establishes impossibility. Correct rounding, an accurate output and a valid error bound are distinct claims.

**Real V72 remains on HOLD.** V72.15 is an offline preparation for Mission 9. The included CPU check replays a calculation over archived Mission 8 masks. It makes no new hardware or speed claim.

## Start in a clean clone

Use CPython 3.12 with its standard library and LZMA. These commands run offline, without model weights, GPU access or external services.

```sh
python3 -IBS tools/verify.py --strict
python3 -IBS engines/check_readers.py
python3 -IBS tools/check_v7215.py
python3 -IBS tools/check_history.py
(cd mosaic && python3 -IBS check.py)
```

For a longer numerical check use `(cd research && python3 -IBS smoke.py --extended)`. Allow about 500 MB of temporary space. Run experimental scripts in disposable copies. Several historical drivers use their original directory layouts, regenerate receipts or require additional data.

## Replay the evidence auditors

From the repository root, use CPython 3.12 or 3.13 with the standard library. Both commands check the public checkout before running. Keep generated files outside the checkout.

```sh
python3 -IBS earlier/auditor-1.2/replay.py
python3 -IBS engines/desktop/evidence-rc1/replay.py
python3 -IBS engines/desktop/evidence-rc1/replay.py --row 28 FP64 on
```

- [v1.2](earlier/auditor-1.2/README.md) reruns 607 controls, 4,896 reference cases and 880 chronology checks. The two 132-token false acceptances must reappear.
- [v1.3 RC1](engines/desktop/evidence-rc1/README.md) regenerates 618 synthetic inputs and checks all 3,708 request identities and format decisions. It compares archived outcomes across two public registers. Row 28 demonstrates an accurate answer with an invalid error bound.

Add `--json` for a machine-readable receipt. The public checks use saved observations where native records are unavailable. They do not run the original router or require private archives. See [the test procedure](docs/auditors.md) for coverage and limits.

## Find a study

| Start here | What it contains |
| --- | --- |
| [Recovered studies](docs/recovery.md) | [V60 failure and repair](native/v60-replay/Lantern_Addendum.md), V61 dependencies, V62–V67, V69, the V70 bridge, [132-token cases](earlier/132-token/REPORT.md) and [45 refusals](earlier/45-refusals/REPORT.md) |
| [Native engines and missions](native/) | V68, V70, V71, C2 and later V72 work, CUDA, Lean, audit code and selected measurements. [V72.15 source](native/v72.15/gpu_v72_15/lantern_v72_15_d128_gpu.cu) |
| [Other engines and readers](engines/) | V72.2 through V72.4.1, additional GPU variants, CPU engines, Carbon, reporting fixes, paired and on-demand readers through Horizon |
| [Numerical research](research/) | Two different series use the v2 numbering. Restore 21 layouts covering seven-bin signs, rounding, scalar moments and cancellation |
| [Compass and Mosaic](mosaic/) | Vector cancellation, symbolic checks, Compass, Mosaic 1.0 and 1.1, equations and an offline A100 preflight |
| [Evidence Engine](evidence/) | Decision-preserving compression, selective computation, scheduling, controls and cost studies |
| [Earlier experiments](earlier/) | Numerical auditors, historical failures, fallback review, Q112, Port32, Demand and related analyses |
| [Coverage and verification](docs/) | Release inventory, digests, privacy edits, known build gaps and scope |

## Data verification

The [evidence index](docs/evidence-index.csv) records paths, hashes, input types and checks for the binary data. Duplicate files share one Git object. The root manifest covers every path.

## Preservation

This public snapshot combines two private assembly passes. Directory names preserve provenance and competing approaches. The original authors' reports describe their own test conditions. The repository does not reconstruct development commit history. See [third-party notices](docs/THIRD_PARTY.md) for the Lean adaptations. No project-wide license has been added.

The original private storage remains the archive of record. Sealed challenges, quarantined code, paused branches, credentials, unrelated projects, raw model captures and bulk or redundant outputs are outside this export. Consult [coverage](docs/README.md) before treating an old entry point as standalone.
