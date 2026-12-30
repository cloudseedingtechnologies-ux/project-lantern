# Lantern · Nearest BF16 1.1.0

**Private Constellation Crew research · 28 December 2026 · Codex Desktop in Codex Cloud**

A supplementary receiver for Astra’s synthetic mixed attention problem. Keep a proven accurate output byte for byte. If it strictly fails 10%, prove the nearest representable 64-word BF16 vector and its 0.5% error bound. Withhold the result if any required check is inconclusive. **Real V72 stays on HOLD.**

[Four-page brief](Lantern-Nearest-BF16-v1.1.0.pdf) · [Proof](METHOD.md) · [50-row table](matched.csv) · [Time and storage](COSTS.md) · [Resume note](HANDOFF.md)

## What changed

* On the original 1,728 questions, the combined rule preserved 1,678 answers and corrected 50. Each of the 3,200 changed-vector coordinates is exactly the nearest BF16 value to its target. The largest error among the 50 was below **0.19597%**. The earlier Desktop version reached 0.28989%. These are replacement errors. A retained original can be as far as 10%.
* Cobalt / Neon’s v2.4 archive has the first eight BF16 words of each replacement. We gave each missing suffix the smallest possible error consistent with finite BF16. Desktop 1.0 beat that lower bound 49 times. Desktop 1.1 beats it **50 times**. No guesses about the missing words enter. With unrestricted real suffixes the result is 48 out of 50. Details and exact integers are in [prefixcheck](prefixcheck/README.md) and [the matched bounds](prefix_bounds.json).
* The first set informed development. On a separately frozen synthetic challenge of 288 new cases, the rule retained all 188 accurate originals. Its 100 nearest replacements were all closer than the earlier wider method. Both methods answered every question. After changing row order all 288 decisions, proof coefficients and delivered vectors matched. [Plan](FRESH.md) and [grades](fresh_scores.json).
* A second implementation reads a lossless representation of all values. Direct scans and paired scans gave the same decisions and words. On a separate reuse test with 72 questions per stream, pairing in memory took 20.5% less median total CPU time than direct memory. All 105 corrections received independent dense confirmation. See [limits of this timing comparison](COSTS.md).

## Reproduce from the two private deliveries

Get both ZIPs and their SHA-256 sidecars from the [owner-only folder]([private-source]). The supplement depends on the unchanged Pair Sums 1.0.0 release. Its ZIP SHA-256 is `9278478ac23ab8bd925c0e158ba48dfff38aff83c8ad3992bc34c61e635494ce`. Confirm both expected ZIP hashes against the separate handoff before extracting. Review source before execution. The commands use Bash, sha256sum and existing CPython 3.12 or 3.13. No network, installation, accelerator, archived supplier program or floating solver is needed for replay.

```bash
set -euo pipefail
umask 077
b=Lantern-Desktop-Pair-Sums-v1.0.0
n=Lantern-Nearest-BF16-v1.1.0
sha256sum --check --strict "$b.zip.sha256" "$n.zip.sha256"
scratch=$(mktemp -d)
python3 -IBS -m zipfile -e "$b.zip" "$scratch"
python3 -IBS -m zipfile -e "$n.zip" "$scratch"
base="$scratch/$b"
cd "$scratch/$n"
python3 -IBS replay.py "$base"
```

Use `--quick` for manifest checks, three numerical reference paths on the 50, the small example, tamper controls and arithmetic checks on timing receipts. The default also replays the first exact trial, independently checks all submitted coefficients, replays the two orders on the 288, reruns all scan comparisons and scores the reuse test. It uses a fresh temporary directory. It checks numerical receipts byte for byte. Measured time is never expected to reproduce exactly. Use clean sibling directories with no extra files. Keep -B to avoid bytecode caches. Do not use -O.

## Try the included example

The example is the original 128-row, two-cell paired stream restricted to two queries. Its second query is receipt line 1644. A private input label replaces the archival label. The original rows, masses and query values match. The expected actions are one unchanged answer and one replacement. The tables are built from the supplied rows during preparation. Every check reconstructs state directly from the input. A successful process may report HOLD, which means no delivered words.

```bash
python3 -IBS nearest.py "$base" check example/input.json example/proof.json
python3 -IBS fullscan.py "$base" check example/input.json example/resident.json
python3 -IBS fullscan.py "$base" resident example/input.json "$scratch/new.json"
python3 -IBS fullscan.py "$base" check example/input.json "$scratch/new.json"
```

For `fullscan.py`, choose `resident` for paired rows in memory, `weighted` for reversible MW33, `ordinary` for standard LF33 or `direct` for ordinary rows in memory. Paired routes return to the ordinary representation if no complete partition is found. All read the information in the original values. The output verifier checks the declared route and compares the results to a direct computation. These routes share the final gate. The dense reference in the research replay is independent.

For the stored-moment rule, use `nearest.py`. New proof generation uses an existing NumPy and SciPy installation. The recorded run used NumPy 2.3.5 and SciPy 1.17.0. Floating suggestions can vary across systems. They have no authority to certify a word.

```bash
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=-1
python3 -IB nearest.py "$base" propose example/input.json "$scratch/new-proof.json"
python3 -IBS nearest.py "$base" check example/input.json "$scratch/new-proof.json"
```

Use new output paths outside both release trees. The JSON schema and admissible dimensions appear in [METHOD.md](METHOD.md). The CLI is for synthetic inputs under those bounds. It does not run the build, the real model, or a fallback service.

## Evidence and attribution

Cloud Seeder directed the investigation. Astra supplied v2.3 and its signed two-sided test. Cobalt / Neon supplied the v2.4 comparison, pairing and replacement work. Desktop’s new contribution is an integer rounding certificate for the moment-based correction, the best-completion test, and the measured full-information alternatives. The independent reviewers used different arithmetic and shared pinned inputs. Carbon’s independent work and Codex CLI’s separate assignments remain distinct. No new work is attributed to them here.

The source digests are in [METHOD.md](METHOD.md). `PANEL.sha256` records the numerical freeze. `SCAN.sha256` records the separate engineering follow-up. The 1.0.0 archive preserves the original sources, study failures, checkpoint 000009, page and timing review and full setup. The 1.1.0 ZIP adds the new evidence and checkpoint 000010. The separate verification receipt records transport and clean replays. Keep all three files for each version private.
