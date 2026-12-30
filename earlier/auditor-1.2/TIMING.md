# Clocks, counters and paired evidence

The integrated v1.2 receiver checks [chronology](LINKAGE.md) before crediting a correct return. It preserves known incorrect deliveries in `known_incorrect_deliveries` even if a corresponding terminal time is missing. An observed wrong answer with a missing terminal is in the `missing` category and reduces the upper bound on possible success. Never add it a second time to the exclusive counts. If the observation is impossible or the linkage is incomplete, read `invalid_for_performance_claims` and the full reasons before interpreting a count. In this simulator only, a complete witness also enforces a 512-byte application read for each bound captured delivery.

**Scope.** `src/timing.py` replays deterministic synthetic records. Its nanoseconds and byte counts describe the simulated event stream. No part of the replay benchmarks this machine or establishes any V72 measurement. The supplied six-query example is exploratory. It meets the observed 2 ms target and leaves sustainable throughput on HOLD.

## Ownership and export

`evaluate(plan, observer, producer, correct)` takes the three timing sections plus the receiver's per-query numerical decisions. The enclosing auditor separately checks run, trial, build, attempt, delivery, custody and linkage to the work ledger. The receiver owns every calculated quantity. The producer cannot supply a precomputed verdict, deadline result, counter or rate.

| Authority | Fields and interpretation |
| --- | --- |
| Registration | `run`, `purpose` (exploratory or confirmatory), `deadline_ms` (1, 2, 5 or 10), `clock`, `window_ns`, `schedule` mapping every ID to its offered offset, `workers`, `activities` mapping work ID to `[query, phase, worker]`, `meter_scope`, `caps` |
| Observer | Matching `run` and `clock`, independent `offers_ns`, query `outcomes`, capture `end_ns`, worker `coverage` intervals, `spans`, `phase_counts`, `meter_scope`, `meter_window_ns`, `meters` |
| Producer | Matching `run`, `clock`, `deadline_ms`, `spans`, `phase_counts` and optional `diagnostics` triples of label, begin and end |
| Numerical receiver | Each finished query maps to PASS, FAIL or HOLD. An omitted decision is unresolved. The package auditor also requires independent agreement for numerical credit. The scale tests supply synthetic labels directly to exercise timing in isolation. |

Use integer nanoseconds within one monotonic clock domain, with zero at window open. A real multi-clock export needs an independently documented transformation and uncertainty policy before it can use this profile. All intervals are half open. An observed offer must agree exactly with its registration in this simulator. An offer discrepancy or changed endpoint affects the deadline verdict. A disagreement about the observer's clock compromises all three measurements.

Each outcome is `["done", t]`, `["dropped", t]` or `["unfinished", null]`. Terminal time includes queueing, attempts, retries and any final checking that blocks the return. The end of observation must reach at least the scheduled window end. The receiver rejects a completion earlier than its scheduled offer or later than observation end.

Each span has the form `[activity_id, query, phase, worker, begin_ns, end_ns]`. The reserved phases are setup, hot, cold, fallback, proof and merge. An explicit count, including zero, is required for each phase. Each worker needs gapless coverage from zero through observation end. Worker execution is exclusive within a worker. Different workers may overlap. Both sources must match the registered activity inventory and each other, regardless of row order. Diagnostics require a `diag/` prefix followed by an ASCII identifier distinct from reserved phase and meter names. Their summed duration has no effect on ranking.

The output retains both sources' phase spans as unions, exclusive worker unions, summed worker time, union duration and excess overlap. Excess is the worker sum minus wall-clock union, so triple concurrency counts twice. The submitted files retain individual intervals. Aggregate summaries of invalid or incomplete traces are diagnostic only. In particular, absent spans can give an empty sum. Check `spans_supplied`, `declared_count`, coverage and `timing` before reading zero as an observation.

The six-query example includes four fallback intervals. They sum to 900,000 worker ns over 550,000 wall ns, with 350,000 ns of excess overlap. A separate 2,000-query control reports 250 ms of fallback against a 0.9 ms observed event. The receiver retains both durations and rejects the report for disagreement, work outside the query lifetime and worker overlap. Changing an optional diagnostic from zero to 1,550 ms preserves the measured rates.

## Resource model

The independent meter window is exactly `[0, end_ns]` with counters accumulated across this capture and peak memory taken over the same period. The registered synthetic process group has seven required nonnegative integer meters and seven corresponding upper limits.

- `cpu_ns` counts all workers, including abandoned attempts and fallback. Its physical limit is worker count × observation duration. In this simulation all active intervals are CPU busy and cover all simulated CPU work. The counter must also equal their summed duration.
- `rss_peak_bytes` is the peak resident footprint in the declared scope.
- `app_read_bytes` and `app_write_bytes` count application transfers. `device_read_bytes` and `device_write_bytes` are separate device observations. The example models resident inputs, 3,072 application read bytes and zero physical I/O.
- `gpu_ns` is explicitly zero with a zero cap. No device is queried during replay.

A missing limit, meter, coverage interval or scope prevents qualification. Exceeding a limit fails. For real asynchronous execution, define a separate resource profile for blocking and overlap, process membership, setup, cache residency, scheduler reservations, counter wrap and sampling precision. Preserve descriptor-level mount and device identity, direct-I/O settings, application and device receipts with attribution windows. A pathname, nominal storage label or application byte total cannot settle physical I/O.

## Deadlines and rates

Let N be the scheduled count, W the offered duration, and E the larger of W and the final terminal time if all rows are closed. Offers occupy [0, W). A completion exactly at W counts by the cutoff. Equality at a registered deadline also counts. All gates use integer comparisons.

- Offered QPS is N / W in seconds. Completed and correct scheduled-window rates use their own counts through W divided by W.
- Drain time is E − W. Completed and correct drain-inclusive rates use their own full counts divided by E. Missing or unfinished rows leave E and these rates undefined. Observation past a completed drain does not dilute throughput.
- The observed target requires at least 99% independently correct by the deadline across **all N offers**. The exclusive categories are correct on time, correct late, wrong, unresolved, unfinished, dropped and missing. Late replies cannot earn credit through uncertain accuracy. A right-censored deadline or unresolved numerical evidence forces HOLD unless failure is already certain. `p99_completed_ns` is descriptive nearest rank over finished requests, including incorrect ones.
- `point_screen` also requires at least 1,000 offers and one second, all results correct, no losses, at least 99% correct by W, at least 99% rate retained after drain, reconciled telemetry, and passing queue diagnostics. A single successful trace still leaves `sustainable` on HOLD. A failed point cannot qualify.

The four 1,000-query boundary fixtures include exactly one incorrect return, one dropped request and one unfinished request each. At 1, 2, 5 and 10 ms, 975, 985, 993 and 997 replies respectively are correct on time. The final two observed targets pass. Every point fails the lossless requirement.

### What the displayed 32K numbers can establish

If the schedule, job count and boundaries match the original all-correct v1 test, the ratio of drain-inclusive rate to offer must be in [0.99, 1]. Under that condition E/W equals offer divided by displayed QPS. These are conditional checks of the quoted numbers, with no raw runs supplied.

| Arm | Offered QPS | Displayed QPS | Percent of offer | Conditional E/W | Reading under that assumption |
| --- | ---: | ---: | ---: | ---: | --- |
| Dense | 550 | 541.0 | 98.3636 | 1.0166359 | Below threshold |
| ColdAll | 900 | 907.7 | 100.8556 | 0.9915170 | Incompatible with E ≥ W |
| Shadow | 1,750 | 1,745.3 | 99.7314 | 1.0026929 | Within the band only |

**All three historical interpretations remain on HOLD.** Retrieve exact offered and realized counts, time origins, scheduled duration, numerator membership, consumer timestamps, final drain, selection rule and aggregation per run. Active-service measurement, random arrival counts or a changed selected load could change the mapping. Separately register the exploratory 10 ms endpoint and a fresh confirmation. Preserve the original 5 ms objective.

## Queue falsification

Outstanding depth lasts from scheduled arrival to terminal time. Waiting depth lasts to first service or a pre-service terminal event. Censored requests remain outstanding. The receiver integrates an event sweep with simultaneous changes combined at each timestamp, retaining decile means, after-event snapshots, peaks and residuals. The engineering screen fails if the time-weighted mean in 60–90% of W exceeds that in 10–40% by more than one request on either measure. It preserves a rise in snapshot medians as a diagnostic. Passing this rule cannot prove equilibrium.

- A single worker needs 1,000,500 ns per arrival, spaced 1,000,000 ns apart. At one second the screen passes, although the queue is unstable by construction. By six seconds the early and late outstanding means reach approximately 1.750 and 3.249. The growth check fails while p99 still meets 5 ms at 3.97 ms. At twelve seconds p99 reaches 6.94 ms.
- A harmless shift moves a periodic 250 µs activity from 400 µs after each millisecond boundary to the boundary itself halfway through a second. Early decile snapshots are zero and late snapshots one. Every decile's integrated mean remains 0.25. This run passes.

## Independent units and limits of inference

The synthetic comparison simulates six distinct reset sessions. Each has a new schedule, seed and workload identifier and a matched pair of 2,000-query, 2 s runs with the same limits and a 2 ms deadline. Execution alternates AB and BA. Every run must pass. The fixture retains all summaries, including unsuccessful repetitions if any. The receiver checks the registered order, arms, builds, profiles and schedule bindings, rejecting mismatches. Reused or absent evidence of independent units blocks qualification. `_qualify` is internal to the synthetic harness and only consumes receiver-computed summaries.

For each pair take B minus A in the per-run p99, and separately in correct drain-inclusive QPS. The uncertainty unit is one paired session. For n independent, identically distributed continuous paired differences, the median interval uses sorted positions k and n−k+1 with largest k such that twice the lower binomial tail through k−1 at p=0.5 is at most 0.05. Six pairs give the full observed range and 96.875% nominal coverage. Fewer than six get no interval. Synthetic p99 differences have median −75 µs and range [−80, −70] µs. Both arms drain within the window and the rate differences are all zero.

These deterministic contrasts exercise a calculation. The synthetic receipts are generated identifiers. They cannot establish actual independent resets, a population p99, a performance gain or historical authenticity. Real qualification needs an independently held plan, fresh workloads and reset witnesses, schedule and build bindings, confirmation after scouting, and session lengths that expose potential drift. The intervals are marginal and do not account for comparing many endpoints or selecting a winner.
