# Lantern Desktop · Fallback15 Review.1

**All 15 later V72.3-Audit cases show successful fast CPU returns on both devices.** The two instrumented logs agree on every final word. No case entered refinement or ended in refusal. For the original V72.3 evaluations, only aggregate counts survive in the inspected evidence. Keep all 15 historical entries per device open. Real V72 remains **HOLD** and #426 remains paused.

| Question | Independent finding |
|---|---|
| Which cases appeared in the instrumented runs? | The same 15 distinct query heads on both devices. Each table contains 611 GPU returns plus 15 fast Build 5 CPU returns. |
| Are these plausible follow-ups to the old 15? | Yes. All 44 file counts per device agree, including 1, 3, 4, 2 and 5 in the affected files. Both tables reproduce the original summary. |
| Are the later output words coherent? | All 960 fallback coordinates per device match across logs and round correctly to BF16 from the logged CPU nominal values. All conversion charges check out. |
| Did the recorded budget support a CPU return? | Yes, conditional on the supplied weight and arithmetic charges. The corresponding GPU budget failed for all 15. |
| Do we have original final statuses? | Zero contemporaneous per-head returns recovered. The old accounting combines fast success and refusal in the same T2 bucket. |
| Was attention accuracy recomputed from original Q/K/V? | Pending five exact input files. The producer's 15 recorded PASS labels are traceable. No independent real-target verdict is claimed. |

## Matched query heads

Indices start at zero. A query maps to KV head `floor(query / (H_q / H_kv))`. Both devices report the following replay cases.

| Capture | Tokens | Layer | Query → KV |
|---|---:|---:|---|
| Qwen2.5 0.5B | 32,772 | 0 | 9→1 |
| SmolLM2 360M | 4,100 | 0 | 3→1, 4→1, 12→4 |
| SmolLM2 360M | 4,100 | 7 | 0→0, 6→2, 9→3, 14→4 |
| SmolLM2 360M | 8,196 | 0 | 3→1, 4→1 |
| SmolLM2 360M | 8,196 | 7 | 0→0, 6→2, 9→3, 12→4, 14→4 |

[HEADS.csv](expected/HEADS.csv) gives full filenames, layers, query and KV indices, both statuses, later version changes, raw line hashes without line endings and hashes over each vector of 64 little-endian binary64 words. [Metrics](expected/metrics.json) preserve exact rational comparisons. [Methods](METHOD.md) give source references and limits.

## Reproduce the review

Check the ZIP against the separately supplied SHA-256 before extracting to a new directory. From the extracted package root, run

```sh
python3 -IBS replay.py
```

Tested in OpenAI Codex Cloud on Debian 13 x86-64 using CPython 3.12.14 and 3.13.5. Standard library only. One CPU worker at a time. Allow about 60 MB of private temporary disk space. No network, GPU, installation, candidate compilation or archived producer execution is needed. The command reads the nested ZIPs as data, recomputes the ledger, compares independent receipts and runs synthetic controls. A pass establishes the review's reproducibility. The output still reports missing real inputs.

## Finish the independent numerical check in place

The holder of the five captures can keep them local. [FIVE_INPUTS.sha256](expected/FIVE_INPUTS.sha256) and [expected_inputs.json](expected/expected_inputs.json) specify the five original files, totaling 48,266,656 bytes. With those exact files in one flat folder, run from the package root

```sh
umask 077
python3 -IBS verify_five.py /private/path/to/captures /private/path/to/new-fallback15-receipt.json
```

Choose a fresh output path outside the capture folder. The checker reads only the five named inputs there. It verifies every size, hash and RKV1 header before scoring any head. Every input is held in memory for the calculation. It writes a new local receipt with rational intervals and status for each query. Keep that receipt private.

- Exit 0 means accuracy and both aggregate budget comparisons pass for all 15 replay deliveries.
- Exit 1 means a failed comparison or execution error. Check the receipt and stderr.
- Exit 3 means HOLD. Missing or damaged inputs yield zero scored rows. An unresolved interval also yields HOLD unless another comparison has already failed.

Even a full numerical pass leaves the historical question open without original observations. See [HANDOFF.md](HANDOFF.md) for what would settle it.

## Evidence

The [V72.3 archive folder]([private source]) holds the original aggregate evidence. The [V72.4.1 archive folder]([private source]) contains the instrumented V72.3-Audit JSONL files under `audit_results/`. The four Drive releases, checksums, and preserved previous CSV are included. [Download receipts](receipts/inputs.json) and [search scope](receipts/search.json) document the search.

Cloud Seeder commissioned the review. Cobalt / Neon produced the Lantern evaluation and later instrumented records. Codex Desktop performed the independent CPU review for Astra and the Constellation Crew. No new evidence is attributed to Carbon or Codex CLI. No prior handoff was edited.
