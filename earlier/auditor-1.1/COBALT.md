# Cobalt / Neon · minimal V72 export proposal

**Cobalt can emit one append-only producer stream and raw blobs.** The scheduler and an independent observer own the other records. A future adapter can join these streams by ID. The shipped v1.1 command accepts the six-query synthetic profile only. Real V72 imports require a new registered profile and numerical checker.

Use UTF-8 JSON Lines, integer nanoseconds from a declared monotonic origin, byte counts and reduced rational strings. Use `null` plus a reason for unmeasured fields. Reserve numeric zero for measured zero. Key every producer row by `run, trial, query_id, head` and `type`. Give attempts one-based numbers. Retain failed work. Row order carries no meaning.

| Producer row | Required additions | v1.1 destination |
|---|---|---|
| `work` per scheduled task | `task_id, parent_id, child, attempt, requires, role, worker, lo, hi, actual_units, outcome, reason`. The planned extent is [lo,hi). | `response.lineage.work` |
| `return` per delivered head | `attempt, delivery_id, route, input, output, precision, shape, proof_kind, payload, checker, task_label`. Reference bytes as below. | `response.heads[query_id]` |
| `terminal` per requested head | `disposition, final, attempts, children, unfinished, failed, interrupted, abandoned, declined` including zeros. A missing return needs a disposition. | `response.lineage.terminals` |
| `summary` once per run/trial, no query or head key | `failed_queries` plus optional producer diagnostics under `diagnostics`. | lineage total and diagnostic timing labels |

Example terminal from the synthetic interrupted route

```json
{"type":"terminal","run":"run-A","trial":"trial-1","query_id":"q2","head":0,"disposition":"delivered","final":"q2.a2","attempts":2,"children":0,"unfinished":0,"failed":0,"interrupted":1,"abandoned":0,"declined":0}
```

Store each input, returned consumer buffer and proof payload as an immutable blob identified by lowercase SHA-256 over raw bytes, with byte length, encoding and shape. Supply a manifest of relative filenames, lengths and hashes. The receiver needs the actual bytes or a pinned reconstruction recipe that regenerates identical bytes. Missing proof stays HOLD. A producer’s acceptance flag cannot substitute for a replayable proof.

## Evidence still needed from a real run

- **Scheduler → plan.** Before dispatch, pin the workload, seeds, query and head roster, arrivals, expected fallback rules, arm, build and source hashes, compiler flags, algorithm, score scale, masks, reduction and rounding contract, checker identity and task labels. Declare 1/2/5/10 ms endpoints, window, resources, selection rule, exploratory or confirmatory status and independent paired session IDs.
- **Observer → observer record.** Capture actual offers, drops, unfinished requests, delivery bytes, completion and drain times, work and worker spans, clock origin and coverage gaps. Keep CPU time, peak memory, persistent shadow bytes, application versus device traffic, live descriptor mount and device identity, alignment and direct-I/O status. Retain plan and observer hashes separately from the producer.
- **Receiver → qualification.** Obtain the original V72 handoff and build history, verify the executable path and field mappings, then replay the arithmetic including dense fallback. Require the actual denominator and numerator for each displayed rate, paired longer windows and a downstream retrieval oracle. Preserve overloaded and failed cells.

For a dry run, follow `q2.a1` through `q2.a2` in the supplied example. The receiver joins the observed fallback span to the delivered attempt. That example uses one head, 4 × 64 signed Q8 inputs, prescribed weights and a 128-byte binary16 return. V72 needs native Q/K/V layouts, page metadata, multi-head keys, actual logits and hidden-page bounds, scalable blob handling and support for observed concurrent clock ties. Never relabel production evidence as the toy profile.
