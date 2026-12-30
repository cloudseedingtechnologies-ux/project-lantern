# Handoff for Cloud Seeder, Astra and Cobalt / Neon

**Proposed disposition** — Record 15/15 fast CPU successes for the instrumented V72.3-Audit replay on each device. Leave the original V72.3 rows marked UNKNOWN. Track independent attention verification as pending. Real V72 remains HOLD and #426 remains paused.

## What to retrieve

1. To settle **historical delivery**, look for contemporaneous 000011 execution traces from both Jag and Cth, or an equivalent independent witness of each original return. Bind each record to the original device and run, executable, capture identity, layer and query, final fast/refinement/refusal status and any retained return words. Preserve the original evidence before review. A following replay cannot supply a missing historical event.
2. To settle **numerical accuracy of the later 15**, run the bundled checker in place on the five files in `expected/FIVE_INPUTS.sha256`. No model or raw-capture transfer is required. Use a new private output path and retain the receipt. It contains evidence for all 64 coordinates and separate results for the exact 10% criterion, nominal budget and final budget. A failed or incomplete claim stays open.
3. For future runs, record a run ID and executable digest, capture digest, zero-based query and KV head, output format and pre-rounding and returned words, route attempts, actual final status and budget fields. Record refusals explicitly. Keep per-head evidence separate from timing summaries.

## Keep versions separate

| Run in the later archive | CPU returns across 626 | Same CPU cases among the 15 | Moved to GPU | Other CPU cases |
|---|---:|---:|---:|---:|
| V72.3-Audit | 15 | 15 | 0 | 0 |
| V72.4-Audit | 19 | 13 | 2 | 6 |
| V72.4.1-Spectral | 14 | 11 | 4 | 3 |

All shared CPU cases retained their full nominal and delivered vectors. Two cases moved to GPU under V72.4, Qwen T32772 L00 head 9 and SmolLM2 T4100 L00 head 3. V72.4.1 also moved SmolLM2 T4100 L00 head 4 and T8196 L00 head 3. The changed routes also changed the final words. Differences alone establish no accuracy gain or loss. The newer spectral log has fewer proof fields. Its contribution here is route and word comparison only.

## Commands for the capture holder

From a fresh extraction after checking the external ZIP digest, use

```sh
umask 077
python3 -IBS replay.py
python3 -IBS verify_five.py /private/captures /private/receipts/fallback15-01.json
```

Substitute existing private directories and an unused receipt filename. Use `expected/HEADS.csv` to inspect the matched rows. The second command holds all real scores if any input fails verification. No GPU, candidate program, network or permission change is needed. No messages have been sent on Cloud Seeder's behalf.

## Recovery

The original source packages, prior unknowns, first interval attempt, controls and working scripts remain in this archive. Verify the external digest, extract into a fresh directory, verify `SHA256SUMS` and repeat `replay.py`. The review's second local checkpoint is included for provenance. A later verified receipt or original witness should start a new version. Retain failures as well as successes.
