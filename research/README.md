# Lantern numerical research

[Project Lantern](../README.md) · [Archive guide](../docs/README.md) · [Restore a release](#read-or-run-a-specific-release)

The main test asks whether the **actual returned vector** $z$ satisfies
$10\lVert z-y\rVert_2\leq\lVert y\rVert_2$ for the target $y$ defined by the stored inputs. A zero target requires a zero answer. A deferred decision leaves the question open. Only some releases also prove impossibility or certify nearest rounding.

Two distinct sequences reuse the v2 numbers. The first develops general attention bounds, then specializes to seven scalar bins. The second studies moment trees with scalar keys and vector values. Results across these models cannot be pooled. These are CPU research artifacts. The separate hardware review in the second sequence uses archived measurements. **Real V72 remains on hold.**

## Start here

Use CPython 3.12 with the standard library and LZMA. Run from the `research/` directory. Choose the first command for a shorter check or the second for the full 30-program suite. The checks use a temporary directory and need about 500 MB of free space. No downloads or accelerator are needed.

```sh
python3 -IBS smoke.py
python3 -IBS smoke.py --extended
```

The first command verifies the exported layouts and runs example, proof, control and scoring checks. The second adds the v2.6–v2.9 release verifiers and v2.11 scoring on saved inputs, plus the longer scalar v2.5 discrete-anchor proof check. These checks sample the research. They do not regenerate all historical experiments.

## Read or run a specific release

This tree stores repeated sources and evidence once. Before running an old script, reconstruct the desired layouts into **a new directory**. Omit the release names to expand all 21 layouts.

```sh
work="$(mktemp -d)"
python3 -IBS restore.py "$work/versions" seven-bin/v2.11 scalar/v2.6
(cd "$work/versions/seven-bin/v2.11" && python3 -IBS replay211.py "$work/scores" --quick)
(cd "$work/versions/scalar/v2.6" && python3 -IBS change.py > "$work/change.json" && cmp "$work/change.json" change.json)
```

| Directory | What to look for |
| --- | --- |
| [build5](build5/) | Build 5 and rc2 numerical review, normalization, routing and tail controls. Scripts and summaries only. |
| [equations](equations/) | Original and revised LaTeX sheets, worked example checker. |
| [seven-bin/v2.0](seven-bin/v2.0/) and [v2.1](seven-bin/v2.1/) | Per-head certificates, projected and exponential moments, streaming assumptions and counterexamples. |
| [v2.2](seven-bin/v2.2/) and [v2.3](seven-bin/v2.3/) | Tensor contractions, signed residuals and the 1,728 synthetic decisions. Keep 335 recovered accurate deferrals distinct from 50 incorrect proposals. |
| [v2.4](seven-bin/v2.4/) and [v2.5](seven-bin/v2.5/) | Prefix proof, BF16 repairs, signed cancellation and five anchors. |
| [v2.6](seven-bin/v2.6/), [v2.7](seven-bin/v2.7/) and [v2.8](seven-bin/v2.8/) | Adaptive anchors, signed corrections and contacts in a single exponent cell. |
| [v2.9](seven-bin/v2.9/), [v2.10](seven-bin/v2.10/) and [v2.11](seven-bin/v2.11/) | Polynomial signs, midpoint checks, cofactor correction and the 64-division reader. |
| [scalar/v2.2](scalar/v2.2/), [v2.3](scalar/v2.3/) and [v2.4](scalar/v2.4/) | Adaptive moment trees, cross-page cancellation and near-key translations with a common cost model. |
| [scalar/v2.5](scalar/v2.5/) and [reference](scalar/reference/) | Scalar baseline audits, four pinned translation dependencies, A100 layer summaries and discrete query checks. |
| [scalar/v2.6](scalar/v2.6/) | Adaptive degree selection, denominator reuse, scheduling, independent checks and a one-word change. |

## Provenance and limits

Older READMEs describe their original distribution and may label an archive as owner-only. For this public edition, use the [project license](../LICENSE), [upstream notices](../docs/THIRD_PARTY.md) and the restore procedure above.

- [layout.json](layout.json) maps release paths to stored source, encoding, SHA-256 and length. The digest is over the expanded export bytes. The layouts contain 1,800 file paths, 1,053 distinct contents and 280,534,073 expanded bytes before adjusting checksum lists. Large generated tables use `.store.xz`. Existing compressed numerical inputs retain their original format. The 7.5 MB compressed v2.9 input is retained for replay.
- The original checksum lists are stored as `SHA256SUMS.upstream` or by alias in the layout. [edited.csv](edited.csv) lists original hashes for redacted documentation, paths and intake metadata. In scratch only, the restorer removes excluded entries from checksum lists and updates plain checksum references affected by those edits. Original code and numerical decisions are unchanged. Use `--historical` to keep the old lists verbatim. Historical lists will reference excluded or redacted files. Neither mode authenticates authorship or reconstructs an original ZIP.
- [omitted.csv](omitted.csv) records exclusions from the root manifests and the optional static QR prediction cache. The two early companion files `Lantern_D64_Deferrals.csv` and `00_START_Lantern_v2_3.md` are covered by the export layout only. Build 5 also excludes raw inputs, per-call certificates and transfer records. Rendered pages, nested archives, local checkpoints, machine captures, notebooks and interpreter caches are outside this source edition. Use TeX sources and tabulated results where present. Historical references marked `private-source-omitted` are intentionally inactive.
- Old archive-bound entry points can require excluded material. Examples include Build 5 replay, seven-bin v2.3–v2.4 parent ZIP checks, scalar v2.3–v2.6 external audit and predecessor checks, and the scalar v2.2 full verifier, whose original JSON freeze covers a redacted mission document. Historical JSON freezes and scalar predecessor manifests under `old/` remain untouched. Use the checks above for the exported edition. The archived scores, late repairs, deferred decisions and negative results retain their original scope.
