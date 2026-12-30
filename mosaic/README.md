# Lantern · Compass, Mosaic and vector cancellation

This collection follows two related experiments. Compass and Mosaic compress a stream while preserving enough information for signed BF16 answers. The vector experiment asks when an attention head can safely leave pages unread. All checks below use CPU arithmetic. Real V72 qualification remains on hold.

| Study | Entry point | Evidence |
|---|---|---|
| Compass and Horizon | [Independent review](compass/README.md) | [Sixty Harbor holds](compass/Lantern_60_Holds.csv), [seeded comparison](compass/seeded/requests.csv), [failed stress generator](compass/initial_stress_failure.txt) |
| Mosaic 1.0 | [Policy, proof and costs](adaptive/base/README.md) | [Twelve recovered calls](adaptive/base/evidence/report/Mosaic_Recovered.csv), [pairs with equal words and opposite verdicts](adaptive/base/evidence/report/contrasts.csv) |
| Mosaic 1.1 | [Adaptive evaluation](adaptive/README.md) | [Cost argument and counterexample](adaptive/COST.md), [family comparisons](adaptive/evidence/analysis/comparison.csv), [card](adaptive/Mosaic_v1_1_Card.tex) |
| Vector cancellation | [Derivation and replay](vector/README.md) | [Original equations](vector/original/Lantern_Equation_Card.tex), [vector proof](vector/Lantern_Vector_Proof.tex), [1,060 recovered cases](vector/results/recovered.csv) |
| Combined equations | [LaTeX sheet](integrated/Lantern_Identity.tex) | [Arithmetic checks](integrated/exact.py) |

## Local checks

Run from this directory using CPython 3.12 with its standard library. Use a new output directory for the vector replay. The commands require no network, GPU, model files or account access.

```bash
sha256sum --check --strict --quiet SOURCE.sha256
python3 -IBS check.py
python3 -IBS vector/replay.py "$(mktemp -d)/vector"
python3 -IBS integrated/exact.py
python3 -IBS adaptive/a100/check_preflight.py
```

The default check compares 16 Compass calls, all 128 Mosaic 1.0 zero-panel calls and 16 calls each from the primary and supplemental Mosaic 1.1 panels. It compares decision records and charges against saved results, checks Mosaic preparation data and proofs, and exercises the decision codec. To replay all 384 seeded Compass calls, 1,408 generated Mosaic 1.0 calls and 2,304 generated Mosaic 1.1 calls, use `python3 -IBS check.py --full`. This option excludes the earlier archived-input comparisons. The independent vector replay checks 30,356 decisions. CPU clock observations are historical. The Mission 8 tests exercise only the host checks on mock records.

The relative error test is inclusive at 10%. A zero target requires a zero answer. A HOLD means the certificate did not settle the case. In the vector study, an unsafe corner can refute a proposed bound even when a particular dense answer happens to be accurate. In Mosaic, strict exclusion requires proving that the closest representable vector fails. The two rates answer different questions.

## Export and provenance

- The Mosaic 1.1 parent directory matched Mosaic 1.0 file for file. Its single copy is [adaptive/base](adaptive/base). The two copies of Compass serve separate historical imports. The earlier reply equations are preserved under [vector/original](vector/original). The unified sheet includes the final exact arithmetic checks.
- The historical protocol digests and draws identify the released experiments. The source export uses its own `SOURCE.sha256`. The vector wrapper verifies the extracted parent directly and uses source-only manifests. The Split reader manifest omits one compressed binary fixture. Four reader modules embed updated source digests. The `EXPORT_PINS` table in [check.py](check.py) records the mapping, retaining the frozen numerical code. The wrapper checks the protocol entries present here and skips unshipped binary fixtures and full-archive inventories.
- Saved CSV and JSONL decision records are expanded to plain text. The shared sweep is stored once under [compass/sweep/results](compass/sweep/results). Text run receipts use the .txt extension. Historical reports describe sizes from the original compressed archives. Raw input dumps, opaque packets, binary fixtures, rendered artwork, transfer receipts, private links, notebook sessions and compiled files are excluded. Report generators use optional ReportLab and DejaVu fonts.
- Some preserved archive drivers, including `adaptive/replay.py`, `adaptive/base/replay.py` and `compass/replay.py`, depend on those omitted files. Use the local checks above for this checkout. [Offline preflight checks](adaptive/a100/check_preflight.py) contain the six Python helpers extracted from the Mission 8 notebook and their synthetic tests. [CUDA review](adaptive/a100/CUDA_REVIEW.md) documents the separate V72.14 engineering work.
