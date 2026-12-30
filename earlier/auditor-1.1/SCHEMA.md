# Lantern Evidence Auditor 1.1.0 • executable schema and compatibility

Use the small [example](example/submission) as the canonical wire example. The receiver is deliberately narrow. A separate archived-data receiver handles the two historical numerical corpora. [COBALT.md](COBALT.md) describes a minimal future export, [LINEAGE.md](LINEAGE.md) the task grammar, [TIMING.md](TIMING.md) the time series and [ARCHIVED.md](ARCHIVED.md) the larger numerical reconstruction.

## File contract and custody

The run directory contains exactly `plan.json`, `observer.json`, `response.json` and `checksums.json`. The last maps each of the three payload names to SHA-256 of its literal bytes. UTF-8, unique keys, integers, strings, nulls, arrays, objects and Booleans are supported. Floating JSON numbers are forbidden. Numerical fractions use the reduced strings produced by Python Fraction, including plain integers. The small-file reader rejects links and files over 8 MiB. Use an immutable snapshot. This receiver assumes local, reviewable data and a trusted installation.

Each payload contains `profile`, `heads`, `lineage`, `timing`. Within heads the keys are q0 through q5. Registration lists one head per scheduled query. Each record has one delivery. A separate file held by the receiver maps just plan.json and observer.json to their digests. Pin the schedule before execution, then pin the observer under separate custody. A matching bundle supplied by a single party cannot establish historical authenticity. The example ships both sides for demonstration only. A manifest pass never supplies missing evidence.

The profile includes the run, trial, source artifact and checker hashes, version, runtime family and flags, workload layout, precision, score and mask and task. The interpreted toy source is its own artifact. The exact replay interpreter versions are recorded separately. The numerical proof binds the source and allowed runtime family. No installed Python binary is attested by these synthetic captures.

The integrated command accepts this registered six-query topology, the simulated clock and 2 ms example. The timing module exercises 1, 2, 5 and 10 ms registrations in its own trace tests. The plan must match the expected schedule, roles and worker assignments. Logical ledger ranks are reconciled with the chronological order of distinct span endpoints. Row permutations are allowed. Future profiles must handle ties explicitly. Delivery is after the final work span. A loaded plan or observer digest constrains its contents even when an internal manifest is regenerated.

## Verdict semantics

PASS establishes the stated check in its declared scope. FAIL means contradiction, invalid evidence or a failed criterion. HOLD means missing or inconclusive support. NOT APPLICABLE requires an absent task by design. A failed prerequisite may leave later verdicts on HOLD. Within a verdict, FAIL takes precedence over HOLD and then PASS. The receiver returns a map rather than a single rank.

| Key | Evidence tested |
|---|---|
| transfer | Closed inventory, raw transport hashes and readable envelope |
| registration | Detached plan, supported profile, source, checker, exact query, input layouts and bindings |
| agreement | Pinned observer, received bytes, work and timing transcripts, worker/order cross-links |
| numerical | Exact-real vector tolerance for the submitted result on the registered input |
| certificate | A replayable proof of the declared claim, including a conclusive proof of failure |
| lineage | Scheduled work, parent/child inventories, retries, actual units, terminals and explicit zeros |
| resources | Measured scope, counter presence and simulated caps, distinct from trace labels |
| deadline | Correct and on-time across all scheduled arrivals at the registered endpoint |
| sustainable | Run-level exclusions, drift, drain and paired confirmation where applicable |
| downstream | Exact-reference argmax versus returned vector argmax and declared label |

The numeric result refers to the submitted bytes. Observer disagreement blocks using those bytes for deadline credit and certified numerical acceptance. Inspect `heads[q].claim` separately. A replayed direct proof can have certificate PASS and claim FAIL. A per-head `certified_numerical_acceptance` requires identity, observation, exact result, certificate and claim all PASS. Its run-level counterpart also requires transfer, registration, agreement and lineage. It says nothing about speed, task labels, or bit-exact implementation conformance. A separate `specified_fp` field checks the prescribed computation. A resource or deadline failure remains visible even if all vectors are certified. Follow every axis needed for the research claim.

## One numerical statement

* The plan head repeats the profile plus query_id, head, attempt, delivery_id, route, input_sha256, registered_kind, delta_q8 and task. Attempt 2 is required for q1 and q2. Route denotes the arithmetic after routing. q2 is dense. q1 joins two child partitions of the active path.
* The response contains spec, input and output as lowercase hex, a proof object and a task_label. The observer supplies capture and an optional reference. Capture is the spec plus output_sha256 and output_bytes. The proof contains binding equal to that capture, proof_kind, payload and statement_sha256 over the first three fields in a JSON object. Canonical bytes are ASCII JSON with escaped non-ASCII, sorted keys, compact comma and colon separators and no final newline. The proof digest binds these fields together. Replay, input custody and independently observed returns carry separate evidential weight.
* The archived recipe is separate. In this example the 512 input bytes are 4 × 64 signed little-endian integers scaled by 1/256. Scores are (2,1,0,6) times ln 2. The last token is masked. Thus N = 4a + 2b + c and Z = 7. Output is 64 little-endian IEEE binary16 coordinates, exactly 128 bytes. Non-finite returns are invalid. The consumer buffer is authoritative.
* The numerical receiver decodes exact rationals. For the target y=N/Z the test uses D=100‖N−Zh‖²−‖N‖². With Z positive, division by Z² gives the original relative condition without dividing by ‖y‖. At y=0 this permits only h=0. An interval [l,u] enclosing D proves success when u≤0 and failure when l>0. Otherwise refine or HOLD. A separate 70-digit point calculation is diagnostic. The task is the first index attaining the largest value. Its answer can flip at arbitrarily small vector error.

### Proof types

**direct** carries `deficit` as two rational strings enclosing the recomputed D, plus `verdict`. The comparison uses the interval actually supplied. A straddling interval stays HOLD even if receiver recomputation determines the answer. This full-reference proof includes omission, arithmetic and final conversion by testing the actual end-to-end residual.

**finite** carries the ordered array `deficits`. Each distinct registered delta modifies coordinate 1, zero-based, of input row 2 in integer Q8 units. Require 2–32 admissible completions including zero. Replay all with the same return. A positive maximum refutes the universal claim, even if the actual zero-delta case passes. No interpolation or unregistered domain is implied.

**budget** carries a closed `terms` object and a nonnegative total `bound`. The following chain specifies the exact centers used to validate every edge. Rk denotes ties-to-even rounding on the grid 2⁻ᵏ. The producer calculates the toy result independently of the receiver. The receiver evaluates the rational path, computes each squared L2 distance and verifies each claimed nonnegative term by squaring it. It never requires a claimant to match an arbitrary rounded upper bound. The generator rounds norms outward to the nearest multiple of 2⁻²⁴.

| Edge | New center on the active path |
|---|---|
| omitted_mass | (4a+2b)/6 |
| score_approximation | (4a+b)/5 |
| decoded_value | (4u+v)/5 with u=R6(a), v=R6(b) |
| exp_evaluation | (4u+wv)/(4+w) with toy LUT value w=255/256 |
| normalization | H+C with g=floor(65536/(4+w))/65536, H=4ug, C=wvg |
| hot_accumulation | R14(H)+C |
| cold_accumulation | R14(H)+R13(C) |
| reduction_order | R12 of the previous center |
| fallback_arithmetic | unchanged for the active path |
| final_output_rounding | delivered h, required to equal reference nearest-even binary16 in this chain |

The dense retry retains y for the first eight edges, applies R16(y) on the fallback edge and then returns binary16. Explicit zero terms matter. This is a synthetic arithmetic model. The supplied cold and hot terms describe numerical groups, independent of physical device activity. Direct proofs can still verify unexpected bytes if the specified execution model differs.

By telescoping and the triangle inequality, the sum bounds the total error. Require b at least that sum and check the end-to-end error as well. For E=b≥0 the test 121 E²≤‖h‖² implies E≤(‖h‖−E)/10≤‖y‖/10. A failed sufficient test holds the certificate. It cannot establish that h is wrong.

A supplied observer interval [L,U] concerns the absolute L2 error of the delivered result. Require 0≤L≤U and actual error squared between L² and U². For a bound b, L>b contradicts it, U≤b is consistent, and L≤b<U is unresolved by the reference. A separately replayed tight proof can succeed in that third case. A direct or finite proof must also respect any supplied actual-input interval. The q0 and q2 examples show why the old ceiling comparison was overly restrictive.

## Historical adapter

`lantern11.py legacy FOLDER --pins FILE --out NEW.json` loads the exact v1.0.0 auditor from compat after checking its pinned source digest. It reports the complete historical return under `original`. The v1 manifest covers four declared payloads only. v1.1 checks that scope separately and assigns HOLD to evidence needing stronger fields, with downstream NOT APPLICABLE. Read the original rejection reason even if transport passes. The adapter neither repairs old receipts nor reclassifies old rankings as verified proofs. The original standalone script remains in its untouched ZIP for pin and export operations.

All 52 original submissions remain inside the frozen release. Replay compares their full results and retains the known false acceptance of colluding_observer. The new adapter withholds certification on that record. It cannot prove collusion from the historical files alone. Three extra tests rewrite only scratch producer phases with the original plan and witness. See evidence/results/legacy-timing.json.

