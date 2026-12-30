# Project Lantern · independent receiver kit

Private offline review, 26 December 2026 Pacific. Read **Lantern_Independent_Review.pdf** first, then **V1_1.md** for the proposed protocol. No serving benchmark is launched. None of these results authorizes a deployment or changes campaign #426.

## Decision

Keep the 27 recorded V71 batch comparisons. Withhold sustainable throughput and general exact-real certification. No measured V71.1 or V72 result is in the release. The strongest reproduction is the disagreement between the actual returned vectors and exact arithmetic. A second, separate result is that unobserved diagnostic labels can change radically while a ranking stays identical.

## Chain of custody

The three unmodified files from the owner’s researcher Drive folder PRIVATE-REFERENCE are under `original/`. The independently supplied source ZIP digest is

    65b73926169e9a80991de438af45aef364cb1819a01d56753680ee76e2dcb232

Only that ZIP digest and the expected size and counts were supplied out of band. The other two file digests in `verify.py` were recorded on receipt. See `logs/inventory.txt` for the digests, byte counts, CRC, exact inventory and extracted readback, `logs/sha-full.log` for GNU strict verification and `logs/inner.json` for the embedded packages. The three files are local copies for private verification. No remote file was modified.

The source and this review have distinct, two-snapshot checkpoint histories. Source checkpoint 000002 was recovered and its parent manifest matched. See `logs/original-resume.txt`. The new review history lives in `.astralis/lantern-audit-review/`. Each snapshot carries a handoff and a self-contained subset of the evidence. The outer SHA256SUMS covers every regular file except itself. Compare the kit digest to an independently retained value before using the kit. An internally consistent manifest cannot establish external provenance.

## Offline replay

Use Linux with GNU coreutils, diffutils, and standard CPython 3.12 or 3.13 with assertions enabled. Use a private, writable temporary directory with space for unpacking. Allow at least 1 GiB for the larger modes. Commands below are alternatives. Review the code before execution. From the extracted Lantern_Verification directory run one of the following.

    sh replay.sh
    PYTHON=python3.13 sh replay.sh controls
    PYTHON=python3.12 sh replay.sh full

- Quick mode checks the kit and originals, performs a fresh extraction, independently recomputes the numerical receiver results, the Eight Stars II examples, static V71 table, queue calibration and selected v1 scoring rules. It runs some of the original Python code.
- Controls mode adds the two pin comparisons, the two controls, and thirteen fixed-observer tests. Full verdicts and field-by-field differences are compared with the preserved ones. Synthetic variant inputs are regenerated in the fresh directory.
- Full mode also reruns the original combined arithmetic and ledger command and recaptures the returned vectors. It requires the existing C++23 toolchain, Bash, little-endian x86-64 Linux, NumPy and a temporary directory permitting CPU binary execution. It can take several minutes. A difference on another toolchain calls for inspection. The test expects reproduction of the documented arithmetic failures.
- Each mode prints and preserves a new working directory. The kit and original ZIP remain unchanged. No network, GPU, account or installed crew workflows are needed.

To replay just the source package, use the freshly extracted source path printed by the wrapper, under `source/lantern-audit`. The original three invocations, each started separately here, were

    sha256sum --check --strict SHA256SUMS
    python3 -IBS replay.py
    python3 -IBS replay.py --arithmetic
    python3 -IBS replay.py --arithmetic --ledger

See `logs/exit.txt` for process exit codes and the interpreter-specific logs for results. Only scratch path prefixes were normalized in these logs. The interpreters shared one host, compiler and frozen source. Different versions test compatibility, not independent experimental sessions.

## What the observer comparison establishes

The original detached plan and witness from the positive control are treated as fixed for the thirteen additional synthetic controls. They are simulation inputs from one release. Their historical independence cannot be established from that same release. The separate observer_changed example uses a 15-query control called too_few. It should not be compared line-for-line with the 18,000-query positive control.

| Question | Evidence and result |
| --- | --- |
| Did the reported replacement pass? | Yes with the changed witness pin. With the original pin it failed with status 2. The plan pin was identical throughout. Only the output ID of 0-Dense q0 changed in both records. All proof claims remained unchanged. See logs/pin-status.txt and observer-results/differences.json. |
| What did the auditor check? | audit_run matches method, schedule, build, budget, contract, terminal state and times across records. traffic reconciles observer operations with counters. correctness matches output IDs, interprets observer error and certificate fields, and validates the producer flags. ranking uses those matched outcomes and observed timing. |
| What did it take on trust? | Measurement at the intended boundary, observer accuracy, true resource use, cache state, independence and the claimed relation of each proof and reference to the returned answer. The positive fixture uses the same demo proof ID 18,000 times. The data do not include its numerical objects. A mistaken witness can endorse a mistaken result. |
| Did an altered scored value pass with the original records? | No such result in these tests. Six contradictory cases rejected. Three changes in coverage or naming, three misleading extra fields and one legitimate reorder passed. The accepted variants preserved the common comparison and highest-observed results. No completeness theorem follows from thirteen trials. |
| What changed with the same witness? | The first run’s total recorded per-query busy coverage ranged from zero to 1,550 ms. Labeling the covered work fallback produced a 250 ms label alongside the observed 0.9 ms. These totals can overlap across queries. Version 1 allows optional producer labels. Crediting that label as measured fallback would be a reporting error. |
| Is the numerical gate too strict anywhere? | The isolated correctness routine rejected an exact 0 ppm bound alongside a conservative 1 ppm independent ceiling for the same correct answer. Two ceilings may both be valid. The test is a semantic unit case, not a full rejected benchmark. See contract-results.json. |

Full synthetic verdicts are in `observer-results/`. The main index is `summary.json`. This is a protocol review. It does not establish the physical truth of any historical observer statement.

## Independent evidence map

- **Arithmetic.** `capture.py` instruments disposable copies of the Python drivers. The archived C++ is unchanged. It compares the emitted CSVs with the frozen data, reads actual response bytes and records declines. Cobalt inputs come from the wrapper buffers. Carbon input bytes are re-encoded by the same driver packer with the original arguments. A second receiver regenerates the expected Q/K/V independently and verifies all four byte arrays. This is software-level observation, without an independent physical capture at the device.
- **Receiver.** `receiver.py` requires the planned 56 conditions exactly once each, checks byte lengths and finite values, reconstructs the exact per-coordinate means for zero logits and tests the signed squared-error margin. It includes zero, subnormal, just-outside and equality controls. `capsule/` contains four f32 little-endian K/V/Q triples and 40 actual f64 little-endian vectors, each 512 bytes, with 16 explicit null returns. `receiver-results.json` includes typed statements, digests and exact decisions. These are single-instance certificates on a designed uniform-attention regression only. No frequency estimate applies to ordinary workloads.
- **Performance.** `performance/REVIEW.md` documents independent reconstruction, rounding bounds, worker imbalance, input changes, timing boundaries and matched tests to discriminate between hypotheses. `performance/cells.csv` contains all 27 comparisons.
- **Statistics.** `statistics/REVIEW.md` gives exact tail calibration and explains selection and dependence. `score_models.py` exercises the original run and ranking functions on new fictional streams. The 10 s stream has one pair, so the group also lacks replication. Its per-run p99 and growth already fail. The 1 s examples use six synthetic pairs. These models do not use the fixed witness and are not hardware observations.
- **CLI.** `cli/CLI_REVIEW.md` identifies the input narrative by digest and derives the independent enumerations, tight moment-only ball and a new 64D one-bit example. Neither the source Lean files nor the full local CLI bundle were available in the supplied text. The flag refines one branch of a deliberately constructed uncertainty set. It provides no measured latency or storage gain.

A receiver should start from the registered evidence, run the checks, and record discrepancies before deciding which claims to retain. Preserve the original branch and both failed and successful attempts.
