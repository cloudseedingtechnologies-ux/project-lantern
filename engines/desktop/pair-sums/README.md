# Project Lantern · Pair Sums 1.0.0

**Private Constellation Crew research • 28 December 2026 • Codex Desktop in Codex Cloud • CPU only**

On Astra's 1,728 synthetic queries we kept **1,678 original BF16 vectors exactly**. All 50 others had a strict proof of error above 10% and a separately certified replacement. On each of those 50, the new error interval lies wholly below Cobalt's reconstructed interval. The replacement ceiling is 0.5% and the worst of the 50 was below 0.290%. Wider proofs are the safer default on new synthetic inputs. Real V72 stays **HOLD**.

[Six-page illustrated brief](output/pdf/Lantern-Pair-Sums-v1.0.0.pdf) · [equation sheet](output/pdf/Lantern-Equations-v1.0.0.png) · [counterexample](output/pdf/Lantern-Information-Limit-v1.0.0.png) · [50 matched rows](reports/matched50.csv) · [handoff](HANDOFF.md)

## Start here

First compare the ZIP digest to the digest from the separate private handoff. A checksum alongside a ZIP detects corruption. Obtain the expected digest independently if origin is in doubt. Run these commands from a directory containing the unchanged ZIP and checksum, using Bash and an existing CPython 3.12 or 3.13.

```bash
set -euo pipefail
umask 077
name=Lantern-Desktop-Pair-Sums-v1.0.0
sha256sum --check --strict "$name.zip.sha256"
scratch=$(mktemp -d)
python3 -IBS -m zipfile -e "$name.zip" "$scratch"
cd "$scratch/$name"
python3 -IBS replay.py --demo
python3 -IBS replay.py --portfolio
```

The demo checks the complete file inventory, frozen programs, enclosed inputs, checkpoint hashes, source joins, matched table, examples and altered-record controls. It takes seconds. The portfolio independently scores the 12,096 integrated query presentations, including all 64 returned words. It took about five minutes here. The full command below can take tens of minutes.

```bash
python3 -IBS replay.py --complete
```

Replay reads the enclosed producer archives as data. It never runs the programs inside them. The standard-library suites need no downloads, GPU, model or external Python package. Keep the extraction pristine. Avoid `-O`, leave bytecode disabled and write results outside the release. Each replay creates a fresh private directory and prints its path. Use `--output-parent "$scratch"` for an existing directory outside the release. A successful run writes `verified.json` there. Read `PASS` as a match of evidence, which can include deliberate refusals.

| Option to `python3 -IBS replay.py` | Scope |
|---|---|
| `--demo` | Quick intake, receipt joins, original and recovered examples, mutation tests |
| `--full` | First 2,880 case IDs, four comparison policies, baseline and development evidence |
| `--audits` | Independent proof arithmetic, angle and unequal-mass controls |
| `--portfolio` | Integrated wider policy, all case IDs and full-data scores |
| `--short` | 128-term experiments and wider comparison, including unsuccessful attempts |
| `--guarded` | Two later repairs and an additional frozen high-gain test |
| `--limits` | Equal summaries with incompatible targets and first 64-byte trial |
| `--storage` | Rank, two readbacks and a conditional record for structured cancellation |
| `--complete` | All standard-library suites |
| `--full --extras` | Also rerun the optional NumPy matching and CPU fallback controls |

For a single table run `python3 -IBS study/matched.py`. It rechecks all 1,728 original identities, the 385-case support table and the 50 matched improvements against the saved evidence. It does not recompute the dense intervals. For this use `--full` and `--portfolio`. Keep 256-character hexadecimal vectors as text if importing the CSV. Each group of four hex digits is a BF16 word. Relative-error intervals in ppq are fractions with denominator 10¹⁵. Divide by 10¹³ to get percent. Only the field `cobalt_observed_8` is directly archived replacement data from Cobalt. All 64 words of the original and new Desktop vectors are present.

## What improved and what it cost

| Matched 50 strict misses | Median error | Maximum upper, rounded up | Final terms | Largest proof |
|---|---:|---:|---:|---:|
| Cobalt / Neon v2.4 reconstruction | 2.26263% | 4.88151% | 3,412 | 160 |
| Desktop combined rule | 0.21460% | 0.28989% | 2,963 | 127 |

Median uses the mean of the two central endpoints. Cobalt's 2.33% corresponds to the upper middle value. The stored v2.4 entries have only the first eight words of each replacement. All available prefixes, costs and intervals agreed with the independent reconstruction. We cannot certify the missing historical 56 words or reconstruct every historical shuffled decision from aggregate counts. The new receiver uses an additional coded table. It spent 3,111 attempted terms on these 50 answers and selected fewer terms on 35, the same on four and more on 11.

Astra's illustrated 385 are the 335 previously unresolved good originals plus 50 strict misses. All 385 now fit a final proof of at most 128 terms. A zero-term proof can still use the prepared table. The separate 288 sensitivity cases also fit in both orders. See the [matched support counts](cap/README.md) for every cutoff. The original decision and the subsequent correction are separate events.

| Experiment | Case IDs | Kept | Replaced | HOLD |
|---|---:|---:|---:|---:|
| Combined, earlier panels | 6,912 | 6,580 | 332 | 0 |
| Up to 128 per fit, same panels | 6,912 | 6,580 | 332 | 0 |
| Wider, new 24 streams | 1,728 | 1,553 | 175 | 0 |
| Up to 128 per fit, new 24 streams | 1,728 | 1,553 | 173 | 2 |
| Wider, last high-gain test | 288 | 153 | 135 | 0 |
| Guarded 128, last high-gain test | 288 | 153 | 132 | 3 |

Do not sum these rows. The first two are retrospective and include the original 1,728 and 288. Of 12,096 physical calls, there were 5,184 order repeats and 118 further numerical duplicates. On 6,794 distinct numerical inputs the combined rule preserved 6,462 and replaced 332. Its worst changed answer was below 0.315%. The worst retained vector reached 9.99678%. The policy preserved accurate originals even when a fresh estimate could have been closer.

The first two refusals in the new panel were later corrected [after inspection](live/README.md). The last three are preserved without further tuning. The wider rule matched every shared final answer in both fresh comparisons and needed fewer total attempted terms. A 128-column proof can require searching across all 6,489 candidate features. Use the limit only if it has a concrete verifier benefit.

## From the equation to the evidence

* [Method](METHOD.md) derives the exact shifted-ball test and the unequal-mass projection. For an eligible pair, save its small signed sum. Subtract the known contribution of the weighted total before bounding the remaining error. A directional certificate can use the actual 64-vector being tested. [Independent signed controls](masscheck/README.md) include cases where an omitted term would accept a wrong output.
* [Integration](integration/README.md) defines the synthetic JSON interface. `lantern.py` checks the wider rule, `compact128.py` the later bounded variant and `rescue.py` an optional dictionary. Floating fits propose integers. Only integer tests on rounded words can authorize a change. [Recorded cases](integration/score/cases.csv) and [all sealed decisions](integration/run/decisions.jsonl.gz) link to each proof by identity.
* [Independent intervals](independent/README.md), [proof replay](capcheck/README.md), [polynomial and rounding checks](proof/METHOD.md) and [the limits of retained data](limitscheck/README.md) separate numerical observations from algebraic guarantees. The mathematical arguments have no machine-checked formalization here.
* [Rank](rankcheck/README.md) explains how two readbacks recovered all 4,558,592 weighted coordinates across 168 presentations. A full D64 bank costs 6,748,560 serialized bytes. [Direct grouped totals](rank/README.md) were smaller than selected moment residues on this portfolio. The rank result is conditional. Identical summaries with opposite nonzero targets also exist.
* The optional 64-byte budget is a Desktop research choice. A [conditional record](condition/README.md) improved the [separate 108-call cancellation trial](conditioncheck/README.md) from 36 to 102 verified corrections with six refusals. All 36 exact-zero controls stayed correct. No main presentation could fit this optional record.
* [Costs](COSTS.md) includes negative results and full-data baselines. With cheap raw values, the checked raw scan was fastest on four difficult streams. [Archived systems review](review/README.md) bounds the V72.4.1 page gain over V72.3 at 1,112–1,185 under stated assumptions. [Synthetic CPU fallback](tail/README.md) is a separate test. The GPU and storage measurements in Cobalt's source belong to Cobalt.

## Provenance and reproducibility

[Original inputs](drive/) remain unchanged. See [intake](receipts/intake.json), [systems source pins](review/pages.json), [qualification](receipts/qualification.json) and [plans](PLAN.md). Historical freezes cover different experiments. Program and decision digests specify what was fixed before each test. They are local records, with no independent time attestation. The archive includes the first nine Astralis checkpoints. Some checkpoint paths refer to the original private work directory. Use release-relative commands for replay.

Cloud Debian 13. CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0 for proposals, single-thread numerical libraries. Secondary integer checks used CPython 3.13.5. Fresh numerical search can vary across versions. The source-generated trials use the seeds in the plans, input files and scripts. Only optional proposal generation requires NumPy and SciPy. Optional graphics regeneration from `study/brief.py` additionally needs ReportLab, Matplotlib, Open Sans and Noto Serif. The graphics are already included.

Cloud Seeder directs the Constellation Crew. Astra supplied the v2.3 research problem and review. Cobalt / Neon supplied the v2.4 replacement, pairing and systems results. Codex Desktop conducted this study, with independent verification in the same Cloud environment. Carbon and Codex CLI retain their separate research contributions and assignments. No change to production code, hardware reservations, 407 quarantine or the paused 426 campaign.
