# Lantern performance and evidence auditor v1.0.0

Private and offline. Start with the [illustrated report](dashboard.html), [independent findings](FINDINGS.md) or [short handoff](HANDOFF.md). This is an evidence review, not a new node-b benchmark. No V71.1 or V72 production trace was present in the two authorized folders. The candidate names in the tests denote fictional engines.

## Reproduce in a fresh directory

On Debian 13, start beside the ZIP and checksum. Keep all results outside the verified package. Choose an already authorized scratch location. The runner makes fresh directories and keeps them for inspection. No install, network connection, GPU or privilege change is required.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern-Audit-v1.0.0.zip.sha256
scratch=$(mktemp -d)
python3 -IBS -m zipfile -e Lantern-Audit-v1.0.0.zip "$scratch"
cd "$scratch/lantern-audit"
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS replay.py
```

The default run uses Python 3.10+ standard library only. It checks exact inventory, verifies and extracts the four original archives, reads the 27-cell benchmark receipt, compares archived driver outputs to the rational witness, reruns exact scoring and ledger comparisons, regenerates the dashboard and all test trees, and exercises the CLI. The expected negative tests print rejection messages. The final PASS means reproduction succeeded, including preserved negative results. It grants no engine qualification. Optional `--out NEW_PATH` must be outside the package. Each invocation writes into a fresh directory.

For the actual synthetic C++ arithmetic replay, use x86-64 Linux, Bash, GNU coreutils, cmp, and a C++23-capable g++. For the full ledger also supply NumPy with extended long double. The scripts pin the evaluator, use generic x86-64, -O3 and -ffp-contract=off, and limit BLAS/OpenMP to one thread. The archived 399 source is parsed for embedded input data. No device timing code runs. Choose one of these progressively more expensive commands.

```bash
python3 -IBS replay.py --arithmetic
python3 -IBS replay.py --arithmetic --ledger
```

The pure-Python audit can also be used on its own. Test the shipped example with its bundled **synthetic** pins.

```bash
out=$(mktemp -d)
python3 -IBS auditor/lantern.py audit fixtures/valid --pins fixtures/valid/observer-pins.json --out "$out/demo.json"
```

## Cobalt / Neon • capture and export

The frozen benchmark lacks per-query capture. There is no verified V71.1 or V72 engine executable or command-line interface here. The exact commands below export **already instrumented records**. None synthesize events from V71 medians. Use the [field reference](auditor/SCHEMA.md), [blank raw directory](template/) and [blank comparison sheet](COMPARISON_TEMPLATE.csv). Run from the package root. The scratch path printed by the first command is needed by the experiment owner.

```bash
umask 077
session=$(mktemp -d)
cp -R template "$session/raw"
mkdir "$session/observer"
printf '%s\n' "$session"
```

1. Before timing, the independent owner completes plan.json from the template with the full roster, all rates, builds, schedules and resource limits. Include distinct pairs for every independent session. Keep the plan hash separately under the owner's custody. In the same shell use the following commands once the plan is final.

```bash
cp "$session/raw/plan.json" "$session/observer/plan.json"
sha256sum "$session/observer/plan.json" > "$session/observer/plan.before.sha256"
```

2. The harness records runs.jsonl and events.jsonl in raw. The independent observer creates witness.jsonl in observer using its own schedule, verified run headers, service observations and proof checks. These are separate roles. For actual research the observer's files must be held separately from the producer with a trusted independent channel for the pins. Two subdirectories alone cannot enforce this. The observer checks the plan and creates the detached pins after capture.

```bash
sha256sum --check --strict "$session/observer/plan.before.sha256"
plan_digest=$(cut -d' ' -f1 "$session/observer/plan.before.sha256")
python3 -IBS auditor/lantern.py pin "$session/observer" --plan-sha256 "$plan_digest" --out "$session/observer/pins.json"
cmp "$session/observer/plan.json" "$session/raw/plan.json"
cp -n "$session/observer/witness.jsonl" "$session/raw/witness.jsonl"
cmp "$session/observer/witness.jsonl" "$session/raw/witness.jsonl"
```

3. Cobalt exports into a new directory. The receiver uses the observer's independent pins. The export operation only normalizes and seals the files. Validation happens in audit.

```bash
python3 -IBS auditor/lantern.py export "$session/raw" --out "$session/submission"
python3 -IBS auditor/lantern.py audit "$session/submission" --pins "$session/observer/pins.json" --out "$session/verdict.json"
```

**Single future replay command** from this package, with the indicated sibling directories provided by the producer and the independent custodian. Use a fresh result name on every run.

```bash
python3 -IBS auditor/lantern.py audit ../submission --pins ../observer/pins.json --out ../verdict.json
```

A completed audit exits 0 if any method has a qualifying point, 1 if the evidence parses but none qualify, and 2 on rejection. Check the JSON scope, declared gate, each method's holds, comparisons, common qualified limits and highest_observed. Exit 0 alone never establishes a winner and can reflect just the baseline. A null point is unknown. Do not substitute synthetic evidence in any measured report. If input is interrupted or inconsistent, keep it intact and regenerate a complete submission under a new name with the original plan. Never erase registered failed trials.

## Evidence map

- [Original private files](originals/) with [capture metadata](originals/source.json), [inventory](evidence/sources-verified.json) and [safe extraction checker](inspect_input.py).
- [All batch rows](evidence/aggregate/track3.csv) and [machine summary](evidence/aggregate/frozen.json). Empty p99, correct and certified columns are intentional. To regenerate separately, run `python3 -IBS research/frozen.py ../new-aggregate`.
- [Arithmetic driver CSVs](evidence/), [exact scoring](evidence/score-check.json), [rebuilt ledger](evidence/fresh-ledger/) and [comparison](evidence/fresh.csv).
- [Test summary](fixtures/test-report.json) and per-case input, checksum map, pins and result.json in [fixtures](fixtures/). [Positive result](fixtures/valid/result.json) and [false acceptance](fixtures/colluding_observer/result.json). To regenerate run `python3 -IBS auditor/exercise.py ../new-tests`.
- [Qualification record](evidence/QUALIFICATION.md), [checkpoint](.astralis/lantern-audit/000002/CHECKPOINT.md) and [full manifest](SHA256SUMS). Only the manifest itself is omitted from its inventory. Keep the external ZIP checksum independently.
