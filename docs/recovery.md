# Recovery record · 30 December 2026

The second private assembly pass added 555 files from 16 release packages. This history documents the assembly of the collection. Historical research dates and results remain in the individual reports.

## Locate the evidence

| Material | Start here |
| --- | --- |
| V60 streaming failure and earlier V58–59 headers | [V60 addendum](../native/v60-replay/Lantern_Addendum.md) |
| V61 guard and V62–63 follow-ups | [V62](../native/v62/Lantern_V62.md) · [V63](../native/v63/Lantern_V63.md) |
| Storage layouts and transport | [V64](../native/v64/Lantern_V64.md) · [V65](../native/v65/Lantern_V65.md) · [V66](../native/v66/Lantern_V66.md) · [V67](../native/v67/Lantern_V67.md) |
| Native pilot and bridge studies | [V69](../native/v69/README.md) · [V70 bridge](../native/v70-bridge/README.md) · [Wave 140](../native/w140/Lantern_Carbon.md) |
| Independent numerical checks | [64D](../earlier/64d/README.md) · [Verification kit](../earlier/verification/README.md) · [Independent checks](../earlier/independent-checks/README.md) |
| Error investigation | [132 tokens](../earlier/132-token/REPORT.md) · [45 refusals](../earlier/45-refusals/REPORT.md) · [RC1](../earlier/review-rc1/REVIEW.md) |

## Check a clean checkout

Run both commands from the repository root with CPython 3.12. Allow 60 MB of temporary space.

```sh
python3 -IBS tools/verify.py --strict
python3 -IBS tools/check_history.py
```

The second command checks the recovered file hashes and expands the synthetic 132-token input in a temporary directory. It verifies the original input digest before running the saved-result checks. The 180 paired comparisons, 736 row mixes and 187 tail pairs passed. The refusal replay confirmed 15 of 45 recoveries at the fixed 10% limit, 30 format exclusions and 78 unchanged prior vectors. The optional scaled encoding is counted separately. These tests use saved observations. They do not rerun a model or the quarantined implementation.

The standalone V69 score stress check also passed on an AVX2 Linux CPU with GCC, covering 65,536 BF16 words and 124,416 edge and seeded comparisons. Run on a Haswell-compatible x86-64 system with the following commands.

```sh
out=$(mktemp -d) &&
g++ -O2 -std=c++17 -march=haswell -ffp-contract=off native/v69/stress.cpp -o "$out/stress" &&
"$out/stress"
```

## What was preserved

All 656 source manifest entries were checked before selection. [Packages](recovered-sources.csv) records outer digests, how they were obtained and file counts. The V67 and V69 ZIPs match Drive checksums. The nested V66 ZIP matches its V67 manifest. Other computed outer digests identify the copies used. [Files](recovered-files.csv) maps each export to the source member and both SHA-256 digests. Some files have privacy edits. The synthetic wire input was compressed losslessly. The [public edit log](public-edits.csv) identifies further changes before publication.

Historical paths may reference filtered material. Use the pinned original releases for complete native reruns. Embedded real traces, archive inputs such as `inputs.npz` and `base/test.dat`, nested distributions, administrative files and native experiments requiring the quarantined 407 source were omitted. The 132-token check uses the wrapper above to restore `wire.bin`. Old per-release manifests describe the original layouts. No original was changed.

**Real V72 remains on HOLD.** The earlier quarantine, paused branches, missing V72 headers and blind challenge boundaries remain as recorded in [coverage](README.md).
