# Fallback and refinement evidence · unchanged 1.1 ledger in Lantern 1.2

The v1.2 receiver preserves the original ledger format. See [LINKAGE.md](LINKAGE.md) for the new chronology checks before deadline credit and the [complete example](examples/clean/submission).

The scheduler registers an inventory before the synthetic run. The observer and producer each account for all ten tasks, including the two that do not deliver an output from attempt 1. The receiver independently expands the registration and checks both transcripts. All times and workers in this example are simulated.

## Reading the example

| Query | Initial work | Further registered work | Delivered ID |
|---|---|---|---|
| q0 | Hot attempt delivers | None | `q0.a1` |
| q1 | Gate declines after 8 units | `q1.a1.c0` handles [0,4) on cpu1 and `q1.a1.c1` handles [4,8) on cpu2. Both feed the join on cpu1. | `q1.a2` |
| q2 | Interrupted after 2 of 8 units | A full dense retry on cpu2 supersedes the partial hot work on cpu0. | `q2.a2` |
| q3, q4, q5 | Hot attempts deliver | None | `q3.a1`, `q4.a1`, `q5.a1` |

Child 1 finishes before child 0. Query 2 returns before query 1. The producer writes its rows in reverse order. All three choices are valid. Both transcripts retain the interrupted work, including its reason and partial count. The submitted example has zero failed queries. Separate controls exercise failed and abandoned attempts followed by a successful reroute.

## Export contract

Call `lineage.evaluate(plan, observer, producer)` on three JSON objects. Use `None` for an absent whole object. Reject duplicate JSON keys, non-finite numbers and malformed input at the decoding boundary. The Python API sees already decoded documents. Preserve the original bytes, trusted registration and observer receipts separately.

Every object has `schema` equal to `lantern/lineage/1.1`, `run` and `trial`. The fixture uses `run-A` and `trial-1`. Names for queries, workers, runs and trials contain 1–128 ASCII letters, digits, underscores or hyphens. Integers must be in [0, 2⁶³). Boolean and float substitutions fail. The schema is closed. Put optional diagnostics in a separate file.

**Plan.** Add a nonempty `requests` array. Each request has the following fields.

| Fields | Required value |
|---|---|
| `query_id`, `head` | Unique query key in this run and integer head. This profile registers one head per query ID. |
| `units`, `hot_worker` | Positive integer extent and initial worker. The fixture uses eight abstract work units. |
| `route` | `direct` for one delivery, `refine` for a decline followed by children and join, or `reroute` for a failed, interrupted or abandoned attempt followed by a full dense retry. |
| `retry_worker` | Null for direct. Otherwise the join or retry worker. Rerouting requires a worker change. |
| `cuts`, `child_workers` | For refinement, strictly increasing integer boundaries from 0 through units and a worker per adjacent pair, at least two children. Both arrays are empty for the other routes. |

**Observer and producer.** Each adds `work`, `terminals` and `failed_queries`. Each array must contain precisely the registered IDs once. Array order is immaterial. Duplicating one item to hide a missing one fails before counts can match.

| Work row fields | Required value |
|---|---|
| `task_id`, `query_id`, `head`, `attempt` | Root `Q.a1` has attempt 1. Child `Q.a1.cI` belongs to attempt 1. Join or dense retry `Q.a2` has attempt 2. |
| `parent_id`, `child`, `requires` | Parent is null at the root and the root ID elsewhere. Child is its zero-based partition ordinal or null. Prerequisites are empty at the root, the complete ordinal-ordered child list at join, and the singleton root ID elsewhere. |
| `role`, `worker` | Exactly the registered `hot`, `refine`, `join` or `dense` operation and assigned worker. |
| `lo`, `hi`, `actual_units` | Half-open scheduled interval and work actually done. A hot or dense attempt covers the whole extent. A child covers its exact registered slice. The join counts child receipts in [0, child count). |
| `begin`, `end` | Integer logical event positions. A task starts strictly before it ends. Every dependency closes before or at the start of a dependent. A serial worker cannot overlap its own tasks. Independent workers can overlap. Use the timing evidence for elapsed nanoseconds. |
| `outcome`, `reason` | Exact pair from the table below. A running item, extra delivery or unexplained outcome cannot close a registered slot. |

| Outcome | Reason | Actual work |
|---|---|---|
| delivered | output_recorded | Full |
| refined | slice_complete | Full |
| declined | gate_declined | Full |
| interrupted | process_interruption | Strictly partial, including zero |
| failed | read_failure | Between zero and full inclusive |
| abandoned | budget_cancelled | Strictly partial, including zero |

A terminal row gives `query_id`, `head`, `disposition` equal to `delivered`, `final` equal to the delivering task ID, and the integers `attempts`, `children`, `failed`, `interrupted`, `abandoned`, `declined` and `unfinished`. All counts are reconstructed. All zeros must be present. A failed attempt can precede a recovered delivery. The mandatory run counter `failed_queries` equals zero only when all six deliveries close in this example.

## Verdicts and limits

- **Lineage** passes when each stream satisfies the registered graph and dispositions. Contradicting the registration fails. Missing a whole document places the decision on hold unless the remaining evidence already contradicts the plan.
- **Agreement** passes when both valid transcripts match by ID, including actual units, causal positions and explicit zeros. Two plausible but different partial counts produce lineage PASS and agreement FAIL. Matching omissions violate the registration and leave agreement on hold. Missing a whole stream also leaves agreement on hold.
- Metrics are diagnostic summaries of a validated observer transcript. Inspect both decisions before using them. Each validation reports the first fault in its stream. Retain the raw input even on a failure.

The synthetic fixture hand-defines the observer history, then copies and reorders it to exercise comparison. This tests receiver logic. Independent real collection still requires a separately controlled observer, frozen registration, build and workload identity, output receipts and trustworthy channels. A jointly fabricated history can satisfy both checks. An ID and unit count do not prove arithmetic, coverage of a mathematical domain, actual CPU consumption, hardware identity or historical authenticity.

This bounded profile requires one eventual delivery per query and at most two top-level attempts. Failed and abandoned attempts remain visible. An unresolved delivery fails this profile even if accurately recorded. Preserve lost and unfinished arrivals in the separate deadline denominator. A production scheduler with adaptive fan-out, deeper retries or multiple heads per ID needs a registered policy and independently witnessed scheduling decisions before generalizing these checks.

The source for the design is Astra's supplied `guide/ATLAS.md`. Family 266 motivates explicit parent, child, ordinal and zero counts. Families 090 and 189 motivate the separate arithmetic and receiver checks. Family 229 motivates the distinct build and registration binding. These are engineering lessons, with no claim of independently checking those manuscripts.

## Replay

From the kit root, run the controls with either available interpreter.

```sh
python3.12 -IBS src/lineage.py
python3.13 -IBS src/lineage.py
```

The module emits one JSON array of expected and observed verdicts. A nonzero exit signals an unexpected outcome. `example()` returns the three input documents in evaluation order. `tests()` returns the same control records as the standalone command.
