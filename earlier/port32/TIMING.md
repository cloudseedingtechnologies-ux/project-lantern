# Computation, traffic and timing

Recorded observations used Linux x86-64 in Codex Cloud and CPython 3.12.14. Every timed invocation was serialized on one logical CPU with a fixed affinity. Some rounds overlapped other low-priority numerical checks on different CPUs. Each row includes setup from the 20,480 raw bytes and reads, with ROM construction, independent checks, input generation and I/O outside the timed window. Gaps between samples, warmup and reference comparisons do not enter the kernel timer. Reported medians aggregate all streams by round first. Separate column medians need not add. Warm tables have their own allocation. Python objects, trace logs and interpreter memory are outside the logical budget.

## Repeating the measurements

After full replay, enter its new scratch directory, which contains initialized parents and fresh work/ records. Choose an unused output directory. Pin to one authorized CPU when reproducing. These optional commands do not have to reproduce a specific timing.

    mkdir separate-timing
    python3 -IBS near/paired/bench.py work/adTrial work/jtrial A 3 > separate-timing/benchA.json
    python3 -IBS near/paired/bench.py work/adTrial work/jtrial D 3 > separate-timing/benchD.json
    python3 -IBS near/mirror/check.py time work/adTrial work/jtrial 7 > separate-timing/mirror-time.json
    python3 -IBS near/mirror/reuse.py work/adGrid work/jgrid A 3 > separate-timing/reuseA.json
    python3 -IBS near/mirror/reuse.py work/adGrid work/jgrid D 3 > separate-timing/reuseD.json
    python3 -IBS near/reserve/bench_last.py work 5 > separate-timing/extensions.json

* The prospective comparison uses the 64-stream trial and four queries per stream. A and D run in separate interpreters with P in common. All readers are timed before checking the digest, grade, actual words and credits. On the original trial the three whole-panel median CPU times in milliseconds were 583.78 for Astra13, 271.89 for Port32 and 260.91 for Shelf32. The Port32 and Shelf32 ranges overlap.
* The post-draw setup comparison uses the same 64 streams. Frozen and paired-byte Port32 medians were 239.62 and 138.39 ms, including grouping. Both use bytes for lookups. The decoded hot variants use a different representation and have larger Python object overhead. No comparison in this experiment subtracts a failed attempt from its cost.
* A separate reuse diagnostic runs the same four chosen queries first followed by all remaining addresses. Read prefixes have lengths 1, 2, 4, 8, 16 and 32. See tables/process_time.csv. At one request, median panel times for Swift, frozen Port32 and paired-byte Port32 were 242.40, 298.24 and 175.22 ms. At 32 they were 4,623.62, 537.36 and 422.05 ms. These are measurements, with no assumption of linear extrapolation.
* The extensions comparison uses a paired-byte implementation where applicable and the recorded Swift method. Five rotating rounds on 196 streams compare setup and actual queries on five panels separately. On Again, Guarded took a median 326.81 ms and Reserve 584.75 ms. All 64 Reserve builds appended refinements. None was needed by a query. The late pairs demonstrate the opposite tradeoff. The method-specific time records are stored in controls/extensions.json.

## Resource interpretation

The independent review of the original trial gives the Port32 setup estimate as 7,306,798 numerical credits across 64 streams. Its branch-sensitive variant totals 7,278,540. This illustrates the effect of early exits and how much computation moved into setup. The tariff applies on query, so do not add an estimated setup as if it were an exact online debit. The later packing and refinement arms have measured setup time and byte counts. No exact whole-seal credit theorem is claimed for them.

Shelf32 reserves eleven 512-byte records and visits one. The one-record variants store at most 512 meaningful bytes and still reserve all 31 records. Logical read_bytes counts records and raw page traffic. ROM accesses are separately recorded by the numerical modules. Byte counts exclude cache effects and hardware transactions.
