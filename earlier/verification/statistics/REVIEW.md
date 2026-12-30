# What the latency screen establishes

**Verdict.** Keep v1.0.0 as a descriptive screen for observed runs. Reserve the word “capacity” for a separately confirmed operating point with a workload, deadline, correctness rule and uncertainty statement. V71's batch medians cannot supply these inputs.

This appendix is an independent analysis of the published decision rules. The two synthetic streams below were evaluated analytically and by direct interval counting. They are not submissions, altered source fixtures or claims of measured hardware performance. Reproduce from this directory with `python3 -IBS calibration.py` and compare with `observed.txt`. Python 3.12 and 3.13 produced identical output.

## Tail calibration

The implementation uses queue-inclusive latency from scheduled arrival to consumer-visible completion and the nearest rank ceil(0.99 n) for completions. Equality meets the deadline. Separate screens require every planned request to complete and be correct for qualification (auditor/lantern.py lines 60–72, 269–298, 308–342). For held runs retain the loss and wrong-answer counts. Add a direct **correct and on-time** count divided by all scheduled arrivals. The current miss-or-noncompletion field can exclude a fast incorrect answer.

For independent trials with one constant miss probability p, an exact one-sided 95% upper limit at k misses solves Pr[Binomial(n, p) ≤ k] = 0.05. The table shows this limit evaluated at the largest count passing the empirical p99 screen, with integer inversion for the last column.

| Completed trials | Empirical late allowance | Upper limit there | Largest k giving upper limit ≤1% |
|---:|---:|---:|---:|
| 512 | 5 | 2.0423% | 1 |
| 1,000 | 10 | 1.6903% | 4 |
| 10,000 | 100 | 1.1797% | 83 |

The 512 row is illustrative. Version 1.0.0 holds runs below 1,000. One cannot infer that six runs use the same decision as one run. Under independent, identically distributed requests and sessions, at p = 1% a 1,000-request empirical p99 passes with probability 58.3041%. Requiring six such passes gives 3.9282%, even before the other screens. At p = 0.5% the six-pass probability is 92.1859%. These numbers explain why the repetition rule can be conservative and why the single-run table alone cannot diagnose its overall confidence. Serial queues can violate both independence assumptions.

For six independent continuous draws from a common distribution, the observed min–max covers its population median with probability 1−2/64 = 96.875%. This confirms the code's order interval. For run p99s the estimand is the median **of run p99s**. For paired differences it is the median paired difference. Neither directly bounds a future request p99. If the target is the probability a new session passes, six passes in six independent representative sessions give only a 60.6962% one-sided 95% lower limit (0.05 raised to 1/6). Distinct labels, seeds or input digests cannot establish independence.

## How the stability screen responds to timing

Version 1.0.0 uses median depth at the 10/20/30% and 70/80/90% boundaries, plus time-weighted mean depth in 10–40% and 60–90% windows (lines 78–93, 282–286). Event intervals are half-open. The end count divided by duration is an endpoint statistic, not a fitted growth slope. Consider two fully correct single-server streams under a 2 ms target, each initially empty and allowed to drain.

- **Slow accumulation.** One arrival every millisecond starting at zero, deterministic service 1.0008 ms. Request i, indexed from zero, incurs 0.0008 i ms of waiting. Over 1,000 arrivals, p99 is 1.792 ms. There are 999 completions by window end, 0.8 ms of drain, no change in either sampled median and only 0.4 additional requests in either mean. This clears the run timing screens. Yet capacity is 999.201 QPS against an offer of 1,000 QPS. Continue the same stream to 10,000 arrivals and p99 reaches 8.92 ms. The residual queue grows, even though reported drain-inclusive correct QPS is identical.
- **Sampling phase.** For i = 0…999, arrivals occur at i + 0.70 ms in the first half and i + 0.95 ms in the second. Service is 0.10 ms. No request waits. Both integrated mean changes are zero. The later decile samples intersect busy periods and the earlier samples miss them, increasing the outstanding median by one and triggering a hold. A hold should prompt inspection of timing phase, with no automatic diagnosis of overload.

The one-second minimum, +1 mean-depth allowance, sampled-median zero allowance and 99% drain cutoff encode engineering choices. They need workload-specific calibration. Use independently repeated, successively longer fixed windows, full queue traces and time-integrated depths. Inspect blockwise arrival and terminal rates, head-of-line age, residual work and drain quantiles. Keep a maximum pause or censoring rule fixed in advance. Distinguish scheduled window, actual generator release, completion and capture stop. A late producer must not remove planned arrivals. Separate post-run observer housekeeping from operational checks that gate delivery.

## Fair capacity comparisons

At a common offered rate λ = n/T, every qualifying run has correct throughput n/end with T ≤ end ≤ 100T/99. Thus the only possible range is [0.99λ, λ]. Paired gains by that metric cannot exceed 100/99 − 1 = **1.0101%** at that rate. It makes a poor primary measure of available headroom.

1. Preregister a common offered-load grid, query bytes and schedules, burst profile, cache preparation and entire resource budget. Pair by session, randomize or counterbalance method order, and retain receipts of thermal state, other activity and clock synchronization. Distinguish disjoint independent sessions from repeated traces on one host.
2. Compare latency and request cost at shared passing loads. Version 1.0.0 can report a paired QPS delta even when no deadline is shared. Restrict any deadline claim to `baseline_also_qualified_ms`. Report inconclusive rates along with failures and abstentions. Only the intersection of all candidate and baseline passes at the same load supports a joint comparison.
3. To compare maximum sustainable rates, report each method's highest confirmed passing offer and the tested failures above it. Examine nonmonotone outcomes before treating them as brackets. Use a fresh, prespecified confirmation set after selection. A selected grid maximum does not inherit a pointwise median interval as a simultaneous confidence guarantee.
4. Fix whether inference concerns a randomly chosen request, a session passing, or a paired session difference. Plan independent sessions around that estimand and the smallest useful effect. For serial dependence, use the independent session as a unit and preserve paired arms. If estimating within-session uncertainty by blocks, justify block length using dependence and assess sensitivity. Six sessions alone cannot validate a complex model of tail behavior.
