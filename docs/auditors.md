# Replaying the public evidence auditors

Use a clean clone and CPython 3.12 or 3.13 with its standard library, including LZMA. No model files, native compilation or external services are needed. Run from the repository root.

```sh
python3 -IBS earlier/auditor-1.2/replay.py
python3 -IBS engines/desktop/evidence-rc1/replay.py
python3 -IBS engines/desktop/evidence-rc1/replay.py --row 28 FP64 on
```

A successful replay confirms that the evidence checks agree, including the original wrong answers and refusals. Real V72 remains on HOLD. Neither command executes the historical 407 router.

## Check the results

| Study | Recomputed from public data | Preserved historical observations |
|---|---|---|
| [v1.2](../earlier/auditor-1.2/README.md) | 607 controls in 13 groups, 4,896 reference cases, 880 chronology checks and 60 synthetic binary32 returns. Twelve regenerated reports and six example trees must match byte for byte. | All 14 report hashes must match both historical receipts. The archive provenance and long arithmetic run remain recorded. The replay checks 3,072 saved shards against the independent census. |
| [v1.3 RC1](../engines/desktop/evidence-rc1/README.md) | Rebuild 618 synthetic inputs, including repeats. Check 3,708 request identities, format feasibility, 2,748 feasible witnesses and their radii. Recheck published coordinates and detailed receipts. | Compare the two public registers and the original totals. The 1,584 accurate, 1,116 incorrect and 1,008 refused outcomes describe one earlier CPU run. The public archive lacks a complete raw capture. |

The v1.2 constant-shift case has 25% relative error. The positive tail has 100% error. Both remain false acceptances at the original 10% threshold. The RC1 example at index 28 has the opposite diagnostic problem. Its FP64 result differs from the target by about 8.33%, within tolerance, yet the proxy error exceeds the reported radius. The `--row` receipt separates the two verdicts.

RC1 uses the [independent register](../earlier/review-rc1/observed/calls.csv), [reconciled requests](../earlier/rc2-resume/reconciled/all-requests.csv) and [tail analysis](../research/seven-bin/v2.3/crew/referee/). It checks 100 distinct recorded output coordinates, including 36 accurate answers with false bounds. Two public RC1 receipts preserve full delivered and proxy vectors for indices 28 and 90. Three others record refusals. The replay also verifies that the 864 archived zero-delivery misses have nonzero targets. The comparison with v1.2 checks 42 shared settings, including 33 previous delivered vector pairs, and 64 earlier maxima. These sets overlap. Earlier vectors remain separate from RC1 observations. The `checks` fields on a row say which tests used actual recorded values. Format witnesses are never substituted for missing router output.

## Receipts and regression tests

Append `--json` to print a receipt. Add `--out` followed by a new directory outside the checkout to keep a copy in `verification.json`. Only v1.2 also exports the regenerated reports and examples. The receipt names the SHA-256 of the root manifest. Use a fresh destination for each run.

```sh
python3 -IBS tools/check_auditors.py
python3 -IBS tools/verify.py --strict
```

The first command checks output files, saved receipts, all three outcome types, an unavailable full vector, invalid options and refusal to overwrite prior results. The second verifies all files. The public entry points check both the repository and local inventories before calculating results. Keep logs, caches and environments outside the tree. If verification fails, compare with a clean checkout of the same commit before retrying.

The two local `SHA256SUMS` files identify the public auditor directories. Original distribution manifests, private inputs, checkpoints and unredacted captures are outside this workflow. A replay cannot certify withheld files, production accuracy, GPU performance or a new native implementation.
