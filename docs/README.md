# Reading this archive

[Back to Project Lantern](../README.md) · [Run the public checks](auditors.md) · [Find a recovered study](recovery.md)

## Which version am I looking at?

The numbers belong to different parts of the project. **v1.2 and v1.3 RC1** are versions of the evidence auditor, the software that checks results. **V72** names a line of attention implementations. The [numerical studies](../research/README.md) have their own numbering. Use the directory and study name together when citing a result.

## How to read a result

| Term | Meaning in these studies |
| --- | --- |
| Fixture | A test input with a known construction. One input can appear in several requests. |
| Request | One input evaluated with a particular number format and fallback setting. RC1 tests three formats with fallback on and off, giving six requests per input. |
| Witness | An example showing that a value in the chosen format could meet the tolerance. The system may have returned something else. |
| False acceptance | The system accepted an answer that missed the accuracy target. |
| False bound | The claimed margin around an estimate failed to cover the target. The returned answer can still be accurate. |
| HOLD | The evidence is insufficient to approve the claim. |

## When an old link leads nowhere

Some release READMEs describe the files that shipped together at the time. The public archive keeps those instructions alongside the research. A link to an old PDF, log, checkpoint or ZIP can point outside this checkout. The labels `[private-source]` and `private-source-omitted` mark deliberately removed references.

| What you were looking for | Where to start in this checkout |
| --- | --- |
| An auditor dashboard, input archive or per-run log | [Earlier experiments](../earlier/README.md) and [public auditor commands](auditors.md) |
| A desktop reader kit or Horizon download | [Five offline readers](../engines/README.md) and [Horizon portable files](../engines/desktop/horizon/portable/) |
| Factor references to neighboring Port32 studies | [Port audit](../earlier/port32/near/port_audit/README.md), [extra byte analysis](../earlier/port32/near/trim_s_review/EXTRA_BYTE.md) and [reserve review](../earlier/port32/near/reserve_review/README.md) |
| A release-specific checksum list or native build | [Native guide](../native/README.md) and [recovery record](recovery.md) |
| The original folder layout for a v2 experiment | [Restore a numerical study](../research/README.md#read-or-run-a-specific-release) |

## Verify the files

The authoritative list of bytes in this snapshot is [SHA256SUMS](../SHA256SUMS). Run `python3 -IBS tools/verify.py --strict` before generating new files. It checks the exact paths and digests, excluding Git metadata and the manifest itself. The Git commit identifies the manifest. These checks detect differences from this snapshot. They do not authenticate upstream authors or prove the research.

## Public export

The public history starts with this release. The private assembly history and source archives remain separate. The [public edit log](public-edits.csv) tracks removal of storage identifiers, host aliases in the native and earlier collections, and embedded data in historical verifiers 374 and 399. Their source remains available for review. They require private inputs for a full rerun. Some original reports describe older sharing, review, and custody arrangements. See [third-party notices](THIRD_PARTY.md) for attribution.

## Provenance

The [recovery record](recovery.md) covers 16 additional packages with separately tracked digests. The following notes describe the initial export.

- [catalog.csv](catalog.csv) lists 84 matched release names from the project inventory. It includes two items recorded only as metadata, a large real-KV archive and an optional static prediction ledger. The catalog describes discovered releases, not every historical file in the project.
- [sources.csv](sources.csv) records source packages for the native and earlier imports, plus the split Factor archive. Identical V71 archives map to the same directory. Factor readers live under engines. Text imports count retained paths in the target section. Source pins count checks on the input before export filtering. A file may have been checked and excluded. Masks were derived separately.
- A matched sidecar means the source archive agreed with the corresponding saved checksum. A computed digest identifies the bytes inspected. A local candidate was matched by archive size to the project inventory. Its digest identifies the local file and does not independently authenticate the Drive copy.
- [privacy-edits.csv](privacy-edits.csv) records source and exported hashes for edited earlier and native text. See also [engine changes](../engines/source-edits.csv), [research changes](../research/edited.csv), [omissions](../research/omitted.csv) and [Mosaic notes](../mosaic/README.md). Private links, storage IDs and machine-specific paths can be replaced with placeholders. Older checksums and receipts often refer to the original release layout.
- No bundled installers or automated workflows are required. Manifests and comparison code are included for local review. The [Apache License, Version 2.0](../LICENSE) covers Project Lantern. See the [third-party notices](THIRD_PARTY.md) for upstream credits and license terms. Historical reports retain their original experimental limitations.

## Reproduction boundaries

Start with the [public auditor procedure](auditors.md) for v1.2 and v1.3 RC1. Historical package instructions elsewhere can reference withheld inputs.

The V72.15 check copies the historical verifier into temporary storage and redirects its two machine paths. It compares the complete regenerated CPU receipt as parsed JSON, and the digest of the actual CUDA file. The five JSONL inputs contain only KV group, cold-page count and Stage 1 active-page mask from the checked Mission 8 records. The CPU referee reads earlier audit declarations. It does not compile Lean or CUDA.

Representative checks in the preparation environment included the reader kit replays, Mosaic comparisons, the vector replay, 21 restored numerical layouts, the v3.0 controls, v3.3 scalar study and the v3.8 Orbit check. The V68, V70 and V71 translation units compiled to objects with GCC on x86-64. No complete historical campaign, Lean kernel run, GPU qualification or end-to-end speed test is asserted.

The V72.2 Build 5 router and a V72.1 witness depend on a missing `lantern_v72_io.hpp`. The earlier build matrix supplies these identifying digests for recovery.

| File | Expected SHA-256 |
| --- | --- |
| lantern_v72_io.hpp | `8650deace70eda281013c7d28500447a72899e2cc360346829bc52bc4b6214d2` |
| lantern_v72_core.hpp | `fcc5ec6d90cb78f598c0cdaf68614d668f12f5e4392d0a8c5a7dff334de84b08` |

Do not substitute V71 headers for V72. Some original Carbon sources require excluded dependencies. See the [engine notes](../engines/README.md). The 407 quarantine, issue 426 pause, Delta pause and existing blind challenge boundaries stay in effect. Historical failure cases and HOLD decisions are part of the record.

## Omitted material

Private administrative records, notebook launchers with account-specific setup, nested distribution archives, most rendered reports, linked checkpoints, large captures, some generated tables and redundant intermediate data remain with the source releases. The active repository is a research export, not an original-archive backup. The initial export began at V68. The recovery commit adds earlier suites and dependencies. Version coverage remains partial.
