# Independent accounting check

From the kit directory run

    python3 -IBS audit31/check.py

The program emits deterministic JSON on standard output. It reads charges.csv, trace.csv.gz, the Desktop setup and query ledgers, and the frozen input generator under ref. It imports no producer, tariff kernel, codec or numerical referee.

## What the audit checks

1. Rebuild the physical row counts and signed sums. Reconstruct the Branch102 setup price from occupied keys, early exits in the two masks, the union of multiplication ancestors, and the protocol's surcharge for negative keys. Reconstruct the EagerReuse common prefix and number of ordinary addresses, then add the reported dynamic setup components. Check Desktop's archived prices on all 64 historical streams.
2. Recompute each Q250 weight floor as a rational interval using a degree-160 positive Taylor expansion on [0,4], or its reciprocal. Successive terms of the omitted tail have ratio below 1/2, so twice the first missing term bounds the tail. Require both floor results to agree. Verify all denominators are positive and derive the Q250 marking test independently. These denominators test routing. The independent numerical referees check accuracy.
3. Reprice the recorded unit counts, including extra work, and check division counts against routing. Check single-address caps, page counts, step-table reads and historical joins. Branch102 retains its decoded rows and pays no additional backing page read for a diagnostic. EagerReuse fetches seven extra pages when needed. Both pay the extra public step load. The program relies on the recorded instruction counts and reported dynamic seal components. It does not re-instrument the fresh kernels.
4. Reconstruct the draw, sorted and hot schedules. Verify the cache state per address, each missing entry, each block expansion, call costs, and all prior and subsequent lengths. A block read refers to the old compressed payload. A write refers to its replacement. The checker uses the trace's compressed block sizes as observations and checks their consistency across time. Actual block decoding and payload validation are separate checks.
5. Verify all prefix positions 1 through 32. Positive Branch-minus-Eager means Eager wins. A strict crossover excludes ties. A sustained win must last to position 32. In the uncached repeated-query projection let g be Eager setup minus Branch setup, and r the positive Branch-minus-Eager call premium. The first strict Eager win is max(1, floor(g/r)+1). The check tests the two adjacent integer inequalities. This projection assumes no caching and can extend past 32 calls.

## Reading the totals

Each cold cohort pays 1,316 once for the process plus one setup per stream. Steady-state totals remove 1,316. Every scheduled stream contributes exactly 32 requests, including repeats. Setup is never divided by the number of filled entries. The two arithmetic totals distinguish the original contract and extra diagnostic work. Crossover locations coincide when both arms pay the same diagnostic charge at each address.

The cache footprint at any step is 76 bytes plus 3 bytes per possible block plus live compressed bytes. The byte counts separate cache payload traffic, backing packet reads in units of 512 bytes, public step loads and raw input. They exclude scratch, CPU cache-line effects, code, instrumentation, digest verification and metadata transfer. Arithmetic credits do not price codec CPU time, bytes or authorization. Aggregate fills above the single-call limits are batch projections only.
