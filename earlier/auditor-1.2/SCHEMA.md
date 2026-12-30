# Receiver contract · Lantern Evidence Auditor 1.2.0

This release supports the [six-query synthetic example](examples/clean/submission), a read-only v1.1 bridge and a historical v1 adapter. The archived binary32 trials and 407 CPU transcripts use separate checkers. See [COBALT.md](COBALT.md) before designing a new export. The current receiver has no production importer.

## The change requested by Astra

When an observer supplies an absolute-error interval, the receiver compares it with the actual registered input and matching delivered bytes **before** evaluating proof availability. A missing proof can make its own verification inconclusive. It cannot erase a known contradiction.

| Matched observer and supplied interval | Proof | Reference consistency | Proof verification | Certificate | Acceptance |
|---|---|---|---|---|---|
| Interval contains error | Verified positive | PASS | PASS | PASS | Yes, subject to other gates |
| Interval contains error | Missing | PASS | HOLD | HOLD | No |
| Interval excludes error | Verified positive | FAIL | PASS | FAIL | No |
| Interval excludes error | Missing | FAIL | HOLD | FAIL | No |
| Interval contains error, verified proof of a wrong return | Verified negative | PASS | PASS | PASS | No, claim and numerical decision fail |

The first four rows assume a positive numerical result. The last describes a different, incorrect return. A verified bound too loose to decide the relative test has `proof_verification=PASS`, `claim=HOLD` and `certificate=HOLD`. A direct enclosure that straddles the decision records HOLD on replay and claim. A valid universal proof may refute a requested claim even when the delivered actual-input result is accurate.

Astra’s twelve controls span three heads, two intervals and proof present or absent. The same inputs were checked on the v1.1 bridge and native v1.2. The old receiver held three impossible references when proof was absent. All three now fail explicitly. Neither receiver gave those examples credit. [The full grid](evidence/results/references.json) checks 3 policies × 3 heads × 17 reference forms × 8 proof states × 4 capture states. It retains all **36** contradictions with a valid matching capture and absent or null proof. A separate **36** have the same matching binding plus an extra field, which fails agreement. Counts describe a product of finite test alphabets.

## On disk

- The submission directory must contain exactly `plan.json`, `observer.json`, `response.json` and `checksums.json`. The last maps the three payload filenames to lowercase SHA-256 of literal file bytes. The file reader rejects links and files over 8 MiB. Work on an immutable local snapshot.
- A separate receiver-held `pins.json` maps only `plan.json` and `observer.json` to their raw hashes. Pin the plan before dispatch. Hold the observer record outside the producer’s custody. Matching copies produced by one demonstration script cannot prove independent observation. If the plan cannot be anchored, evaluation stops at registration. A conflicting observer withholds delivery credit while the independent calculation on submitted bytes can still fail.
- Files use UTF-8 JSON with unique keys. Floats, nonfinite constants and integer tokens longer than 24 characters are rejected. Rational fields use reduced strings exactly as Python `Fraction` writes them. A maximum of 100 characters is allowed. `0` and `-1/2` are canonical. Padded integers, unreduced terms and negative zero are invalid. Error bounds and reference endpoints must be nonnegative.
- For **statement** digests, use sorted keys, ASCII escapes, compact separators and no terminal newline. The example’s envelope files add a newline before calculating their raw file digests. The outer ZIP and `SHA256SUMS` inventories are another layer.

Each payload has `profile`, `heads`, `lineage` and `timing`. The checked profile identifies schema, source, checker, interpreted artifact and runtime family, simulated device, flags, run and trial, score and mask, input and consumer format, task and contract. The v1.2 checker digest covers the canonical map of the literal SHA-256 hashes of `receiver.py` and `numerics.py`. The whole package is covered separately. The checker digest does not pin the interpreter, the observer or a physical run.

### One statement

1. A registered head extends the profile with query ID, head index, attempt, delivery ID, route, input digest, proof kind, displacement list, optional task and the v1.2 Boolean `reference_required`. q1 and q2 use attempt 2. Only q2 is dense. All other queries use the active route. The scheduler owns the permitted six-query topology.
2. The producer supplies `spec`, 512 input bytes and 128 output bytes as canonical lowercase hex, a proof and a task label. Its numerical proof binds the exact spec, output SHA-256, output length, proof kind and payload. A missing or null proof means HOLD. A present malformed or mathematically incorrect proof fails verification.
3. The observer’s `capture` is the spec plus `output_sha256` and `output_bytes`. Optional or mandatory `reference` is an ordered pair [L,U] for the **absolute L₂ error** of the observed return on the actual input. The v1.2 examples require it. An absent required reference is HOLD, an absent optional one is NOT APPLICABLE. A malformed supplied interval fails validation. Comparing a well-formed interval against a missing or different capture is HOLD. A broken detached pin supplies no trusted observer.
4. For a matched delivery with error squared E², the interval is consistent exactly when L² ≤ E² ≤ U². A bound b has a separate relation to the interval. L > b contradicts it. U ≤ b is consistent. L ≤ b < U is unresolved by the reference alone. A stronger exact proof can settle the last case.
5. Use `reference_consistency` and `reference_check` for actual reference status and reason. `bound_vs_reference` applies to a replayed budget. The compatibility field `reference` is the old ceiling relation when present, NOT APPLICABLE for a supplied interval without a comparable ceiling, and `absent` when no interval was supplied. It is never the new interval decision.

## Numerics

The input is four rows of 64 signed little-endian integers divided by 256. The exponents of two are (2,1,0,6) with row 3 masked. For the first three scaled rows a,b,c define N = 4a + 2b + c and y = N/7. The consumer supplies 64 finite little-endian binary16 components h. The exact test is

    D = 100 ‖N − 7h‖² − ‖N‖² = 49 (100 ‖y − h‖² − ‖y‖²).
    PASS iff D ≤ 0.

This includes equality and permits only exact zero when the target vanishes. The independent integer oracle evaluates the same condition through an expanded quadratic form. [ORACLE.md](ORACLE.md) gives its codec and edge formulas. The target label is the first maximum. It need not agree with the returned label when the vector error passes.

| Proof kind | Payload | Verification |
|---|---|---|
| `direct` | `deficit` endpoints and `verdict` | Require L ≤ D ≤ U. A nonpositive upper endpoint passes. A strictly positive lower endpoint fails. Otherwise HOLD. The supplied verdict must match. |
| `budget` | `terms` and `bound` | Replay the prescribed final bits. Each nonnegative term must cover its exact edge norm. Their sum must fit the claimed ceiling and the full error must fit as well. |
| `finite` | Ordered `deficits` | Replay every registered displacement with the same delivery. Use the largest D. A strictly positive value refutes the universal claim. |

The finite domain contains 2–32 distinct integer displacements including zero. They apply to coordinate 1 of row 2, both zero-based, on the active route. v1.2 allows ±65,535 if the final integer stays in [−32,768,32,767]. v1.1 retains the old ±32,767 policy. No universal claim extends beyond the registered values. The observed reference remains tied to the original input even during this replay.

The ten ordered budget terms cover omitted mass, score approximation, decoded value, exponential evaluation, normalization, hot and cold accumulation, reduction order, fallback arithmetic and final output rounding. Zero terms are explicit. See `src/numerics.py` for the exact centers. The example proposes ceilings rounded upward to a grid of 2⁻²⁴. A tighter rational is acceptable if its square covers the exact squared edge. For total bound b, the sufficient rule 121b² ≤ ‖h‖² gives 11b ≤ ‖h‖ and therefore 10b ≤ ‖h‖−b ≤ ‖y‖. A loose sufficient bound cannot prove an inaccurate output. For direct proofs, unexpected execution bits can still be judged mathematically. The independent `specified_fp` decision remains visible.

### Decimal boundary challenge

The receiver independently records a 70-digit and a 120-digit point evaluation. Both are diagnostics. The two specified equality cases in `tests/references.py` have D = 0 and a positive 70-digit diagnostic, which would incorrectly reject them. The 120-digit signs pass. Adjacent representable output words have strict signs and both diagnostics agree there. The exact method alone determines the result.

A useful separation bound applies to this profile. Each y coordinate lies in (1/1792)ℤ and each h in 2⁻²⁴ℤ. Hence G = D/49 is a multiple of 1/(49·2⁴⁸). Any nonzero |G| is greater than 7 × 10⁻¹⁷. In the stated evaluation order, |y| ≤ 128 per coordinate, |h| ≤ 65,504 and every intermediate magnitude is below 10¹⁴. At 70 digits each rounded operation on these magnitudes incurs absolute error below 10⁻⁵⁵. More tightly, the conversion of y incurs less than 10⁻⁶⁶ and a difference less than 10⁻⁶⁴ of additional rounding. Squaring a difference magnifies that error by less than 132,000, with local product rounding below 10⁻⁵⁹. Accumulating 64 terms, multiplying by 100 and subtracting remain within 10⁻⁵⁰ even with the loose per-operation accumulation bound. There is no exponent underflow in the stated decimal context. Such diagnostic drift can change an exact decision only at equality in this profile. The argument does not transfer to an arbitrary precision, exponential kernel or unbounded input.

## How to read a receipt

PASS establishes a criterion in its stated scope. FAIL means a contradicted claim, invalid evidence or failed criterion. HOLD means evidence is missing or inconclusive. NOT APPLICABLE identifies an optional absent claim. Within an applicable group FAIL survives HOLD, then PASS. A failed prerequisite can prevent later evidence from being interpreted.

| Decision | Scope |
|---|---|
| transfer | Closed file roster and internal payload hashes |
| registration | Detached plan, supported schema, build, identities and input |
| agreement | Observer custody and binding, corresponding work and timing |
| numerical | Exact-real decision on submitted bytes |
| certificate | Validity, conclusiveness and reference consistency of the supplied evidence |
| lineage | Full task, attempt, child, retry and terminal accounting |
| resources | Simulated meter scope, measured presence, minima and caps |
| deadline | Correct, justified and on-time deliveries over all scheduled arrivals |
| sustainable | Window, drain, drift and evidence for sustained operation |
| downstream | Submitted label, returned label and target label under the task contract |

`evidence` aggregates proof presence, proof verification, reference consistency, claim, specified floating-point bits and the two delivery-bound outcomes. A head earns certified numerical acceptance only with identity, agreement, numerical, certificate and claim all PASS. At run level, every head must do so and transfer, registration, agreement and lineage must pass. The other axes remain separate. A correct delivered vector can count toward the measured deadline without proving a numerical theorem. Read the deadline and certificate separately. [LINKAGE.md](LINKAGE.md) explains incomplete timing and preserved wrong returns. [LINEAGE.md](LINEAGE.md) describes the unchanged ledger schema. [TIMING.md](TIMING.md) describes independent timing scope and confirmation.

## Compatibility

The frozen v1.1 submission and detached pins regenerate byte for byte. The prior control code runs with both the v1.1 and v1.2 example factories on the new receiver. Both give the same selected and observed fields. Compared with the original v1.1 outcomes, 81 of 82 cases retained the selected expectations. The one changed assertion is a known inaccurate submitted result under observer disagreement. Its delivery remains HOLD. All 48 explicit acceptance fields agree with the original. All 248 checks of the unchanged v1.1 replay stay in their original scope.

The [wider comparison](evidence/results/compatibility.json) lists five changes among the 65 cases that also stored the complete gate vector. These are additional details about the same tests.

| Control | Original → current | Why |
|---|---|---|
| Missing consumer head | Certificate and resources PASS → HOLD | Unverified observation and incomplete evidence of metered inputs |
| Replaced observer, detached pin unchanged | Numerical HOLD → FAIL, downstream HOLD → PASS | The submitted vector is wrong but keeps its label. The delivery remains unbound. |
| Completion outside signed range | Resources PASS → HOLD | A malformed input registration leaves the lower-bound evidence incomplete |
| Missing work | Deadline PASS → HOLD | No positive credit before the work is linked |
| Clock contradicts work order | Deadline PASS → FAIL | The trace cannot support the stated completion order |

`lantern12.py legacy` delegates to the inspected and pinned v1.1 adapter in temporary storage. Its `original` field preserves historical v1 behavior. Original receipts can still reproduce the known false acceptance of `colluding_observer`. The adapter withholds the stronger certificate and cannot establish actual collusion. For timing, the original 250 ms fallback report against 0.9 ms observed remains a distinct historical test.
