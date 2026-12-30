# The 64-key selection rule | Independent stress panel

The unchanged rule selected the cheaper method in 21 of 33 streams. Even after 515 credits per stream for selection it saved 0.74% against always choosing Branch102 and 2.19% against always choosing EagerReuse on this deliberately balanced panel. It failed on 12 streams. The results give a counterexample to optimal selection based on occupancy alone.

## A direct contradiction at 64 occupied keys

| Physical draw | Branch102 | EagerReuse | Selected incl. fee | Regret |
|---|---:|---:|---:|---:|
| cluster064 | 85,254 | 88,084 | 88,599 | 3,345 |
| scatter064 | 102,052 | 100,819 | 101,334 | 515 |
| cancel064 | 124,000 | 124,165 | 124,680 | 680 |

The keys in cluster064 span −31 through 32. The scattered keys span −128 through 128. Occupancy matches, yet even the sign of the cost difference changes. The worst defeat was cluster066, where selection cost 106,153 against Branch102 at 90,353. That adds 15,800 credits or 17.49%.

| Family | Branch102 | EagerReuse | Selector | Hindsight minimum | Wrong picks |
|---|---:|---:|---:|---:|---:|
| Cluster | 990,344 | 1,087,171 | 1,024,189 | 967,650 | 5/11 |
| Scatter | 1,136,699 | 1,106,020 | 1,105,246 | 1,092,064 | 3/11 |
| Cancellation | 1,385,189 | 1,371,050 | 1,356,665 | 1,346,950 | 4/11 |
| **Total** | **3,512,232** | **3,564,241** | **3,486,100** | **3,406,664** | **12/33** |

Against the hindsight minimum the selector spent 79,436 extra credits, including 16,995 in selection fees. Hindsight uses both costs after seeing the outcomes and is only a reference.

## Design and accounting

We froze the existing arithmetic, generator source, selection policy and sample size in plan.json before one local seed in draw.json. This is a local ordering record with no independent timestamp. Replay code followed the plan. No streams were replaced, removed or retuned. At J = 24, 60 through 68 and 128 the three families are contiguous keys with random signed values, scattered keys with random signed values and a degree-13 finite difference with sign changes plus zero-sum padding at identical keys. Every stream has 2,048 shuffled rows and all 32 signed query addresses in shuffled order. The 33 raw hashes differ from each other and from the 464 earlier streams.

We reused engine.tariff unchanged with the input and reference callbacks supplying the new cohort. Branch102 and EagerReuse saw identical physical bytes, order and labels. Each baseline pays its own setup once, including grouping, and all 32 total query charges including any signed diagnostics. Selection chooses EagerReuse if J ≥ 64 and Branch102 otherwise. It adds 515 credits for occupancy selection under a shared grouping assumption, equivalent to scanning the existing 257 counters with a test and addition at every position then testing the threshold. There is no second grouping charge. This is a cost model evaluated from both complete traces. It does not measure a fused implementation, single-query latency or costs on an external workload.

Both integer readers agreed on all 1,056 queries, with 1,051 YES and 5 IMPOSSIBLE at exact inclusive 1/10. Both candidate methods matched every verdict and all four signed nearest BF16 words at every address including the diagnostic vectors for IMPOSSIBLE. All 2,112 charged calls succeeded.

## Reproduce

From the kit root with CPython 3.12, run this command.

    python3 -IBS crossover/replay.py | cmp - crossover/summary.json

Replay checks source pins and regenerates the query labels, full charge records and stream results byte for byte. The audit table in scan.csv uses positive delta_B_minus_E to indicate a cheaper EagerReuse baseline. A negative versus_other means the selected policy including its fee lost to the opposite baseline.
