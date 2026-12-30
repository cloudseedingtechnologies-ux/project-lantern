# Work, memory and implementation matrix

## How to read the data

The two campaigns include 26 methods, seven resource settings, 240 decisions per set and two sets, for 87,360 evaluations. Every upper returned by a method was checked against the independent integer maximum. Any finite upper smaller than truth would abort the run, even if both gave the same decision. No such event occurred. A failed sign or capacity guard returns HOLD. Positive uppers can be loose on unsafe decisions. Do not compare average signed gaps as a measure of model accuracy.

* matrix.csv gives safe passes by method, by budget and separately for each geometry. Every geometry has 48 decisions, 32 safe and 16 unsafe on each set.
* ablation.csv includes safe holds, unsafe passes, exact rational sum, mean and maximum gap, and work and memory measurements for each group. The upper gap is reported upper minus exact maximum. Legacy budget declines without a numeric upper are excluded from gap statistics. The finite column gives the count used.
* original-campaign.csv and blind-campaign.csv give per-decision costs and exact gap values. The key is dataset, row, method, B. The oracle masks and profile identities are stored in the corresponding truth JSONL. The last three columns are timing and process-memory observations. measurements.json records a SHA-256 of the deterministic columns in row order and the highest CPU observation.
* original-nodes.jsonl and blind-nodes.jsonl give the chosen policy's detailed node counts. The tree logs are separate evidence and need no place in the decision-state budget. compact.csv records the peak number of pending plus active nodes, the exact typed-array size and traced allocations for a second implementation.
* orders.csv, ordering-optima.csv, gauges.csv and nested.csv contain the graph, common-component and monotone hierarchy experiments. Six-row results are in six-analysis.csv.

## A–H ablations

Each method is a separate proof attempt. Work is charged for unsuccessful attempts too. No per-row method selection based on the oracle is used for the primary decision. The table gives safe passes out of 160 per suite at B=256. All entries have zero unsafe passes. A single tried proof is sufficient to preserve an acceptance. A new failed attempt cannot overturn an earlier certificate of the same problem.

| Group | Method in data | Original | Blind | Main change |
|---|---|---:|---:|---|
| A | legacy | 154 | 154 | Exact v1.2 historical retained-cap replay |
| A | base | 147 | 146 | Strict live cap, natural order, L1 merge |
| B | order_fold | 145 | 144 | Alternate ends |
| B | order_degree | 147 | 147 | Minimum degree with fill |
| B | order_fill | 147 | 147 | Minimum fill |
| B | order_front | 147 | 146 | Minimize exposed prefix greedily |
| B | order_weighted | 148 | 148 | Minimize incident cut-weight change |
| B | order_separator | 147 | 147 | Recursive BFS separator |
| B | order_rcm | 148 | 147 | Reverse Cuthill–McKee |
| B | order_predicted | 148 | 148 | Cheap observable order selector |
| C | filtered | 155 | 155 | Separate reachable terminal classes with plain L1 |
| C | exact | 158 | 156 | Same classes, continuous conditioned penalty |
| D | global | 147 | 146 | One band |
| D | two | 149 | 150 | Two fixed bands |
| D | four | 150 | 153 | Four fixed bands |
| D | eight | 155 | 153 | Eight fixed bands |
| D | adaptive | 152 | 155 | Split positive bands to depth three |
| D | hull | 150 | 153 | Four bands, literal endpoints for the multiplier |
| D | discrete | 150 | 153 | Four bands, discrete support within remaining memory |
| E | gauge | 150 | 153 | Least squares per terminal credit, ordinary L1 |
| F | rank1 | 83 | 83 | One selected latent vector axis and full error charge |
| F | rank2 | 85 | 89 | Two latent axes |
| F | rank4 | 92 | 92 | Four latent axes |
| G | select | 152 | 153 | Split at largest single score-inflation layer |
| H | combo | 153 | 154 | Predicted order with four conditioned bands |
| H | graph | **160** | **160** | Credit absorbed into interactions, forced signs, triangle packing and splitting |

The absolute advantage of conditioned compensation alone is three additional passes on development inputs and one on holdout inputs over the equal-class filtered control. Conditioning makes the exact-class score sharper. It still requires thousands of passes. A single globally available multiplier per merge can always recover λ=0. Coarser partition changes can worsen a specific result by changing which candidate records are grouped together.

The graph pilot on the original set also tested the unbranched packed bound without forcing (132), forcing with packing but no branching (152), and branch search without packing (160 at B=256, 158 at B=16). With packing at B=16 the result was 159. The largest un-packed tree inspected 31 nodes instead of 23. These are development-only comparisons saved in pilot1.log.

### Primary pass counts by budget

| B | 16 | 32 | 64 | 128 | 256 | 512 | 1,024 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original graph | 159 | 160 | 160 | 160 | 160 | 160 | 160 |
| Blind graph | 160 | 160 | 160 | 160 | 160 | 160 | 160 |
| Original exact-class conditioned | 95 | 137 | 152 | 156 | 158 | 158 | 160 |
| Blind exact-class conditioned | 92 | 145 | 153 | 155 | 156 | 160 | 160 |

No claim of a minimal sufficient budget follows. The smallest tested visit budget covering both sets was 32.

## Resource ledger

B counts **simultaneously retained assignment, search or support records**, not bytes, not the number of coefficients in the input and not a demand for constant-time execution. Input arrays, scalar counters, static coefficients, workspace and proof logs are accounted for separately.

* **Historical A** uses the old retained-output limit. The program also constructs the next layer and replacement dictionary. The passive counter observed up to 1,024 coexisting records at the historical setting 256. This is a lower bound on that implementation's working storage, including the prior, pending and output dictionaries at a merge. The legacy retained diagnostic can include the candidate dictionary observed during instrumentation. It is not a strict-cap qualification.
* **Strict merge** uses K=floor((B−R)/3) records per retained layer. R is nine records, or twelve for adaptive splitting. At expansion there are at most K parents and 2K children. The parent layer is released before a replacement layer is formed. At merge there are at most 2K candidates and K replacements. Sorting and bucket lists refer to existing keys. R reserves in-flight representatives and extrema, incumbent and current band, scalar bit masks, and the bounded adaptive stack. Python references and sort workspaces add bytes. At B=256 a fixed pass has K=82, an adaptive pass K=81. Exact discrete support is charged against free slots after accounting for candidate and replacement layers. Both support dictionaries must fit. Exhaustion triggers continuous compensation. At a capacity overflow on distinct credits, a valid absolute band upper replaces the interrupted computation. There is no silent truncation. Nested sign refinement deducts two slots per ancestor from each child's cap. Terminal bands run serially, one score table at a time. Their number and full work are reported.
* **Graph** uses one depth-first node per level and charges two extra scratch records. Children are evaluated in sequence. The production-style decision function stores no history of visited nodes. The configured total visits are also capped at B. Across the two suites the observed maximum was eight charged live records. The static coefficients use n(n−1)/2 interactions, n fields, one constant, plus two n-element scratch vectors. At n=16 that means 169 scalar coefficients and scratch entries before traversal bookkeeping. An offline proof-emitting rerun for the 320 passes stored trees for verification. No certificate trace was supplied to the decision algorithm.
* **Iterative compact cross-check** uses 120 interaction slots, 16 initial fields, 16 mutable fields, 16 row budgets and 32 slots for up to 16 pending pairs. A pending pair is a packed live/positive bit mask plus an exact constant. The 200 signed 64-bit array slots occupy 1,600 payload bytes. At most six active-plus-deferred nodes were observed. Read-only inputs, the interpreter and loop scalars are outside the typed array. An independent per-call tracemalloc rerun found peaks of 2,456 Python-allocated bytes for this compact implementation and 6,952 for the graph implementation. These measurements exclude input construction, process baseline, allocations predating tracing and proof storage. They are not total process memory or a guarantee for another runtime.

At most 153 length-64 inner products are needed for one n=16 graph, including the midpoint norm, fields, diagonal and distinct off-diagonal. The algorithm need not reread page values when these summaries are already resident. Whether they are resident is unknown. Raw graph edges equal 120 at n=16. The algorithm can form signed entries in place. The matrices in the many-page experiments are explicitly dimensioned separately. Per-evaluation Gram counts are vector dot products. Low-rank projections, alignment scans, transformations, sorting and scalar operations are additional. Search charges count visits to conflicting edges, including those with exhausted capacities. The projection merge charge column records charged records, with tax_terms counting suffix lengths. Legacy charges report the original compensation coordinate terms. Edge visits, DP transitions, raw vertices and projection terms are different units.

## Observations on node-b

One allowed logical CPU, number 29, nice 19. CPython 3.13.5 -IBS, integer and Fraction arithmetic, standard library only. The low-priority environment restricted numerical thread counts to one. No production binaries, GPU work, NVMe timing, external uploads or system changes. Host affinity was 0–31 at intake. The process namespace did not expose a complete reservation ledger or all host jobs. No exclusive-resource claim was made. Timing is one measured evaluation per method, budget and input in the original campaign processes. process_time_ns excludes waiting. perf_counter_ns captures the interval around each algorithm call. Additional runs for verification are distinct. This is descriptive CPU evidence without repetitions for precision estimates. No latency or speedup inference is warranted.

| B=256 | Development | Holdout |
|---|---:|---:|
| Graph visits including roots | 339 | 321 |
| Graph transitions excluding roots | 99 | 81 |
| Forced substitutions | 2,379 | 2,239 |
| Interaction visits | 39,413 | 36,211 |
| Gram dots including norms | 18,240 | 18,240 |
| Graph CPU summed over 240 calls | 57.60 ms | 56.42 ms |
| Graph maximum observed CPU per call | 1.701 ms | 0.913 ms |
| Legacy CPU over 240 | 1.019 s | 1.005 s |
| Exact credit-class passes | 4,050 | 3,873 |
| Exact credit-class transitions | 1,467,510 | 1,392,426 |
| Conditioned support calls in exact-class mode | 271,905 | 265,542 |
| Exact credit-class CPU over 240 | 4.388 s | 4.195 s |

The wall-time and CPU counters, upper gaps and worst state counts for every method are in ablation.csv. The 87,360 measured calls consumed 364.162 CPU seconds in aggregate. The outer loops with logging took 185.377 and 180.670 CPU seconds respectively, excluding separate fixture preparation and setup. The slowest single evaluation was a development dense n=16 terminal-credit pass at B=1,024, about 406 ms CPU. Both campaign processes reached a reported high-water RSS of 25,636 KiB, including the interpreter and measurement infrastructure. This measure is cumulative within a process, not a per-call delta. Aggregate figures exclude auxiliary diagnostics, formal checks and replays. The holdout class comparisons and exact rows can be reproduced without reproducing timing noise.

