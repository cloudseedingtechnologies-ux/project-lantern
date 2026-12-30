# Extended study · When matching bits miss the target

**Completed synthetic census, 27 December 2026, Codex Cloud.** This is a separate appendix to Lantern Evidence Auditor 1.2.0. It concerns the Q8 receiver, its integer oracle and a prescribed toy calculation. It does not measure W142, real V72, throughput or a model. Counts describe this finite design. They should not be interpreted as incidence rates, probabilities or independent trials.

## Result

The full run attempted 3,145,728 cases in 3,072 batches of 1,024. Both the rational and integer receivers rejected the 16,384 nonfinite substitutions. They agreed on every registered finite comparison, comprising the unnormalized signed deficit, each squared arithmetic debit and upward bound, bit-exact status, vector decision, both labels and actual-input reference consistency. The producer’s unmodified bytes always matched the unmodified integer specification. Edited outputs and alternate completions were judged separately.

| Across finite tests | Vector within 10% | Vector outside 10% | Total |
|---|---:|---:|---:|
| Bits match the specified calculation | 1,163,727 | 671,360 | 1,835,087 |
| Bits differ | 319,193 | 975,064 | 1,294,257 |
| All finite | 1,482,920 | 1,646,424 | 3,129,344 |

All 671,360 inaccurate matching cases came from the active route. They comprise the single-row and cancellation families (262,144 each) and changed completions (147,072). The omitted or approximated input can matter even when every execution bit follows the rules. The dense route had zero matching-but-inaccurate cases in this design. **4,715 accurate results changed the first maximizing coordinate.** A numerical pass alone cannot certify the task label.

There were 71,280 cases at the inclusive error boundary and 131,082 zero targets. The 70- and 120-digit point diagnostics did not disagree with the exact test in this grid. Two specifically constructed equality cases outside this grid do disagree at 70 digits. See [the receiver specification](../SCHEMA.md) and `decimal-disagreement.*` in the control file. Exact arithmetic decides both.

## Design and independent checks

[The source plan](../evidence/extended-plan.json) identifies the four files used for the main run. [The generator](../extended.py) is authoritative for every entry. The earlier pilot digest records a short rehearsal and is excluded from the final counts.

Each family crosses four variants, both routes (`active` and `dense`) and every integer code from 0 through 65,535. Each of the 48 combinations contains 64 bands, visited in six-bit reversed order. No random sampling is used in the main design.

| Family | Perturbation | What it checks |
|---|---|---|
| row | Vary one of four rows with odd multipliers modulo 2¹⁶ | Signed Q8 limits and the masked row |
| cancellation | Construct a vanishing or small residual 4a + 2b + c | Exact zero and sensitivity to omitted values |
| words | Replace one output at index 0, 1, 32 or 63 with every half word | Signs, subnormals, infinities and NaNs |
| edge | Supply the nearest half to 90% or 110% of a target or one step farther out | Inclusive comparisons and nearby failures |
| completion | Shift the third row’s second coordinate from each of four starting points to every i16 | A wider displacement than the stored integer, with the delivered bytes fixed |
| constant | Match the three visible values and vary the masked row | Normalization, rounding and labels |

Each of eight word scans encounters two signs × 1,024 exponent-31 encodings. That accounts exactly for all 16,384 rejections. For each finite input the reference generator cycles through an absent optional reference, two containing intervals, two exclusions and three malformed intervals. Totals are 391,168 not applicable, 782,336 passing and 1,955,840 failing. References always describe the **unshifted actual input**. A displaced test changes the arithmetic question while preserving the observed output. The dense stress variants are standalone arithmetic probes and do not broaden the integrated finite-proof policy.

1. **Full computation.** CPython 3.12.14 ran the rational and independent integer algorithms. Each record stores an ordered digest over input bytes, output bytes, displacement and decisions along with summary counts. It is a compact reproducibility record. Recompute a batch for a per-case investigation.
2. **Independent C++23 census.** The [integer comparison](census/README.md) regenerated all cases without reading the Python outcomes. Optimized and undefined-behavior-checking builds produced identical CSV files. The separate Python reader matched all 30,720 integer counters (10 per batch). A deliberate exchange preserving all group totals was detected at batch 0769. Counts can conceal compensating changes within a batch. This method does not check all arithmetic edges.
3. **Cross-version repeat.** CPython 3.13.5 recomputed one complete batch from each of 48 groups, 49,152 cases, including every recorded transcript digest in that selection. The post-run selection is deterministic, defined in [sample.py](sample.py). It deliberately touches both signs of nonfinite encodings. This is partial per-case replay on the second interpreter.
4. **Readback.** Both Python versions rebuilt the full inventory and summary and checked job boundaries, log digests, comparison records and the second-interpreter receipt. A local digest establishes consistency with a held copy. It cannot attest a historical worker.

The primary worker started at 09:14:12 UTC and completed at 14:36:53 UTC. Elapsed time was 19,361.45 seconds, with 19,334.55 cumulative child CPU seconds. The measured peak child RSS was 17,100 KiB. The run used one worker at nice 15, 64 sequential blocks, each 48 batches, with a 15:50 UTC stop limit. The Cloud cgroup reported a quota equivalent to four CPUs and a 16 GiB memory limit. This was shared capacity. No GPU or storage workload was requested. Runtime data is provenance only.

## Verification and resumption

From the release root use supported CPython with the standard library. The first commands are quick. They aggregate stored observations. They do not rerun the full study.

    python3 -IBS study/verify.py
    python3 -IBS extended.py --out study/arithmetic --summary
    python3 -IBS study/census/compare.py study/census/counts.csv study/arithmetic

For a repeat of the selected 48 batches use an external fresh output name. Allow several minutes on one CPU. For a full repeat use `--all` with another path and a suitable CPU budget. All 3,072 saved records must agree exactly in the full version.

    SCRATCH="$(mktemp -d)"
    nice -n 15 python3 -IBS study/sample.py --out "$SCRATCH/sample.jsonl"

For a resumable new run use a separate folder under that scratch directory. The examples run only the first two batches. Preserve the same four source digests, use one writer and never point a writable repeat at the packaged evidence.

    nice -n 15 python3 -IBS extended.py --out "$SCRATCH/new" --start 0 --stop 1
    nice -n 15 python3 -IBS extended.py --out "$SCRATCH/new" --start 0 --stop 2 --resume
    python3 -IBS extended.py --out "$SCRATCH/new" --summary

A resumed range checks prior records before skipping them. The first command must use a new folder. To complete a full run, resume with stop 3072 after checking capacity and compare the final root against `429964b8300c486c192d5de4a114a874ad4e7f4fa34bb7b230b21c12d43208e5`. Stop at the first unexplained mismatch, preserve the attempted records and rerun the affected batch in a fresh directory. Do not merge divergent designs.

The original job ledger is preserved in the authorized Cloud project. [jobs.jsonl](jobs.jsonl) replaces only the interpreter, directory and output path with portable equivalents. The original log byte hashes remain in each job’s closing record. The [study summary](summary.json), [C++ comparison](census/comparison.json) and [sample receipt](sample-313.jsonl) are independently inspectable.
