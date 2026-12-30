# How the receiver ties a return to its work

The six-query simulator has ten scheduled activities, twenty distinct logical event positions and one eventual delivery per query. The observer and producer each supply timed spans and a work ledger. In v1.1 the full ordering check ran after deadline credit had already been counted, and only when both subchecks had passed. A missing field could hide a separate, detectable conflict.

**Example.** Change q0's observed completion to 1,000 ns while its work spans 50,000–200,000 ns. The old receiver detected an invalid trace yet still reported all six queries correct on time. In v1.2 q0 cannot earn deadline credit. Its independent arithmetic on the returned bytes remains available. A missing terminal observation by itself gives HOLD. A drop or unfinished observation contradicts this profile's delivery-only graph and fails the join, even if an unrelated phase count is missing. The separate large timing fixtures permit losses and use their own registered denominators.

## Execution contract

Call `linkage.evaluate(plan, observer, producer)` on the same decoded top-level records used by the numerical, lineage and timing receivers, after authenticating the plan and observer against the detached pins. The function expects the already validated six-query topology. It never mutates its inputs.

| Result | Meaning |
|---|---|
| `per_query` | Each query's eligibility for positive deadline credit based on temporal and terminal linkage. Arithmetic success and matching observed bytes are also required. |
| `agreement` | Cross-stream identity, scheduled offers, timed activity, coverage and chronology checks. |
| `deadline` | Whether timing and terminal evidence support the deadline calculation. The actual target comparison belongs to the timing receiver. |
| `resources` | Additional coverage and lower-bound checks for counters. The timing receiver also checks caps, reported totals and required meters. |
| `reasons` | Sorted findings with affected query IDs where applicable. An established contradiction survives a missing witness. |

The caller combines these decisions with all other applicable checks. A successful join alone cannot establish accuracy, a task answer, or sustainable throughput. HOLD prevents positive credit. Retain independently established negative evidence where possible.

## Which facts can be joined

- Match the registered clock and run, ledger trial and run, worker, role, task, query, head, attempt and terminal delivery ID. Check both transcripts independently. Array order is irrelevant.
- The scheduled offer and the observed offer must agree. Each task must lie within its query lifetime, and the completion may equal the last task endpoint. A completion even one nanosecond before work closes fails.
- A root closes before refinement or retry. A join follows the two child closures. A worker may serve only one task at a time. Other workers may finish in either order if their clocks and logical ranks agree.
- In this profile, endpoints have strictly increasing integer nanoseconds and ranks 0 through 19. Compare known endpoint pairs directly, keeping gaps for missing ranks. Count how many known times precede and follow an endpoint. Neither count may exceed its available rank slots. A rank-5 start and rank-8 end must be at least three nanoseconds apart, even if the two intervening times are missing.
- A missing task holds its own query without renumbering the other tasks. The partial checks are necessary conditions. They do not reconstruct missing events or establish that a valid completion exists. Coincident clock readings and multi-clock traces require another registered profile.

## Counter evidence

The registered synthetic process group reads one 4 × 64 signed 16-bit input per matching captured query. That gives **512 application bytes once per matched input**, or 3,072 bytes with all six present. A retry or a split does not add another mandatory whole-input read. An identical buffer used by two distinct scheduled queries counts once for each query in this model. A matching witness must bind all plan fields for that input and delivery. The output bytes receive a separate comparison in the numerical receiver.

This minimum applies only with a matching meter scope and a complete measurement window. Five matching witnesses and no sixth witness establish a lower bound of 2,560 bytes. Reporting 2,559 fails. Reporting 2,560 leaves incomplete evidence on HOLD. A larger reported count must still satisfy the registered cap.

CPU service has no blocking intervals in this simulator. Fully covered observed activity on each exclusive worker establishes a CPU lower bound from the union of its intervals. Missing activity leaves the full total unresolved, yet a reading below the known minimum still fails. Coverage gaps during a task hold its query. A gap in an otherwise idle interval leaves observed deliveries available for deadline calculation, while complete resource accounting and stream agreement remain on HOLD.

Application transfers cannot establish physical storage reads, RSS, memory traffic, or hardware execution. There is no inferred RSS minimum. This join neither measures a real V72 process nor attests historical independence.

## Reproduction

The offline suite includes 50 targeted link checks. To inspect those checks alone from the release root, use either supported interpreter with its standard library.

```sh
python3 -IBS -c 'import sys,json; sys.path.insert(0,"src"); import linkage; r=linkage.tests(); print(json.dumps(r,indent=2)); sys.exit(not all(x["pass"] for x in r))'
```

During development, moving a child start earlier lengthened its service time. Three early expectations omitted that change to the CPU lower bound. The released tests preserve each contradiction and then explicitly adjust the CPU reading in a distinct synthetic control to isolate the order check. The first version of the join also left two impossible partial orders on HOLD and failed to flag an unfinished count alongside a delivery. The final controls cover all three.
