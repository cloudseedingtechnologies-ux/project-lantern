# Cobalt / Neon · export and repair checks

**Current decision** · Real V72 is on HOLD. The archived W142 simulator has reproducible wrong acceptances on the fast path and Tier 1B. Treat both affected paths as outside trusted certification. This is guidance for a future candidate. No changes to V72.1 or any running job were made here.

## First two tests

Start with the two default calls in [native/defaults.cpp](native/defaults.cpp) and the [reference derivations](native/ROUTER.md). Run in isolated CPU scratch against an explicitly selected build. Keep the original 412 headers intact. The full capture script intentionally accepts only the original 412 archive. For another build, an authorized maintainer must separately compile and record its identity.

1. **Constant shift** · All values are e₀. The exact output is e₀ for every common logit shift. Changing that shift from 0 to 2⁵² must preserve the target. Returning 1.25 at 10% tolerance is a failure.
2. **Positive tail** · One value 2²⁰ e₀ has score −712. The other 131 rows have zero score and zero value. The exact answer is strictly positive in the normal binary64 range. A zero with a zero ceiling fails, including when selective fallback is disabled. With every value zero, the true output is zero. Check the weight interval separately even there.

Use the delivered 64-component vector. A supported accurate result or an explicit justified decline is acceptable for a single challenge. Repeated declines alone cannot demonstrate useful coverage. Test the negative controls, modes, input ordering, exact threshold, neighbors, scale and accumulation ranges too. Independent verification should address denominator growth, interval ordering, the carry at the Q112 boundary and a positive upper bound for the exponential tail. An isolated divider change does not resolve the other cases.

A candidate using the identical synthetic wire can emit the driver’s `grid` transcript. Hold its SHA-256 separately, use an external new output path and run either checker. Existing stored transcripts provide an example.

    python3 -IBS native/verify_defaults.py "$ONE" --sha256 "$ONE_SHA256" --strict --out "$SCRATCH/one.json"
    python3 -IBS native/verify_router.py "$PAIRS" --sha256 "$PAIRS_SHA256" --strict --out "$SCRATCH/pairs.json"

With this version, an expected FAIL exits 3 under `--strict`. A clean diagnostic still grants no certification. Verify every row and all outstanding bounds before making a build decision. A changed wire requires a new registered decoder and fixtures. Avoid changing a pin to force a comparison.

## Evidence for a future export

The implemented `lantern/1.2` importer deliberately accepts only a small synthetic topology. The following exchange is a proposed design for a separate real profile. Keep immutable binary blobs and append-only UTF-8 records. Use integer nanoseconds on an identified clock and rational strings for exact bounds. Missing evidence needs a reason. Reserve numeric zero for measured zero.

| Owner | Records required |
|---|---|
| Scheduler | Plan sealed before work. Run, arm, trial, query and head roster, exact workload and masks, scale, random seeds, page grouping, eligible routes, retries, deadline, confirmation window, independent reset blocks and reserved resources. |
| Builder | Source and binary digests, header versions, compiler and flags, platform, relevant arithmetic settings, route policy, codec and checker identity. Each distinct build gets its own ID. |
| Producer | Work ID, parent and child IDs, attempt, prerequisites, worker, range, actual units, begin/end times, outcome and reason. Preserve interrupted attempts. Include every final disposition, including refusals. |
| Producer | For a return, include delivery ID, route and status, original input blobs, query scale convention, exact hot/cold ordering, page bytes, progression levels, proxy and delivered vectors, precision, budget terms, before/after conversion, proof type and payload. |
| Observer | Raw consumer bytes, accepted identity, arrivals, drops, terminal times, coverage intervals and meter windows held outside producer control. Keep worker spans, CPU time, memory, persistent shadow bytes and application versus physical traffic distinct. |
| Independent reference | State target contract, permitted completions and exactly which delivery an interval describes. Record absolute-error endpoints, precision, proof or reconstruction recipe and status even if the producer omitted a proof. |
| Receiver | Verify detached pins, actual bytes, exact math and model-specific checks independently. Record disagreement, reference consistency, certificate, claim, chronological eligibility, resource limits, deadline counts, sustained rate and task outcomes separately. |

Key each work record by run, trial, query, head and attempt. Link blobs by relative path, SHA-256, byte length, endianness, shape and encoding. An example of the simulated q2 terminal follows.

```json
{"type":"terminal","run":"run-A","trial":"trial-1","query_id":"q2","head":0,"disposition":"delivered","final":"q2.a2","attempts":2,"children":0,"unfinished":0,"failed":0,"interrupted":1,"abandoned":0,"declined":0}
```

[Trace the synthetic example](examples/clean/submission) and [inspect the receipt](examples/clean/result.json) for the modeled ledger. Concurrent completions and retries require explicit identities. Real exports also need multi-head ownership, tie and clock policy, tracker calibration, numerator and denominator of every rate, full drain intervals and downstream task evidence. No throughput, resource fit or workstation access can be inferred from this packet.
