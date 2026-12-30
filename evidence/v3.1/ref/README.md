# EE3.1 | Integer reference and input provenance

Run from the kit root. The expected ledger, totals, and retrospective overlap report regenerate locally. The time observations are preserved separately.

    python3 -IBS ref/replay_ref.py | cmp - ref/summary.json
    python3 -IBS ref/checks.py | cmp - ref/overlap.json

Add `--timing` to replay_ref.py to print another observation on standard error. With the untouched original Demand archive available, pass its path to checks.py as the single positional argument for an additional parent audit. This checks the archive digest, all 305 manifest entries, three copied data/generator members, and all 2,048 historical truth and nearest fields on the Branch102 ledger rows. The source check passed here. Neither command runs the original candidate.

## Construction and scope

The original Desktop Demand archive has SHA-256 `acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8`. We copied records/new/{streams.json,raw.xz} and demand_panel/generate.py unchanged. The v3 readers are byte copies of oracle/oracle.py and lantern/second.py. The sorted prior.txt inventory is the 368 unique raw hashes from v3 results/packets.csv, whose SHA-256 is `08bf4fa057bb313946e1485f7ab097c7b343ec68a585c6f5fa63fb58ab487361`.

We fixed the two v3 readers, parent, generator, and 32 generator positions in inputs.py and freeze.json before one local 32-byte entropy draw in draw.json. No independent timestamp or claim of a blind end-to-end benchmark. Fresh names keep their original generator indices. All selected streams and all 32 original query positions per stream were retained. The order is available as `runpy.run_path('ref/inputs.py')['streams']()`. The generator iterates over its full template to reproduce the stream sequence.

| Panel | Streams | YES | IMPOSSIBLE | Negative zeros | Positive zeros |
|---|---:|---:|---:|---:|---:|
| Desktop Demand | 64 | 1,889 | 159 | 343 | 2,427 |
| New raw draw | 32 | 954 | 70 | 209 | 1,201 |

No HOLD or disagreement. The 12,288 words include nearest vectors on IMPOSSIBLE requests for audit. Only YES authorizes delivery.

The draw shares templates. It adds 32 distinct physical hashes, 30 different exact key summaries and 29 different signed-query answer tables versus Demand. Under key translation or reflection and signed permutations of the four lanes, all 12 mass streams share previously present geometry. The other 20 streams span 16 additional geometry classes and account for 618 YES and 22 IMPOSSIBLE results. This secondary breakdown is retrospective and leaves every case in the main score. Geometric symmetry preserves feasibility after mapping the query, with exact zeros always encoded as +0. It need not preserve address order, original word bits or code cost. The test captures a sufficient subset of dependencies. Neither related streams nor queries within a stream can be treated as independent draws.

## Exact decision and cost

For a row of signed ticks (k,v), the weight is proportional to exp(qk/512) and the value is v/128. Both readers independently group by k and use positive denominators. With N in least-positive BF16 units and D the weight sum, nearest-even rounding minimizes Euclidean distance for each coordinate. For the resulting integer-unit z we require 100 ‖N − Dz‖² ≤ ‖N‖². Equality passes. Exact zero requires zero error. Negative tiny nonzero values rounding to zero keep their sign. A strict failure at the nearest vector rules out every finite BF16 vector.

The first reader shifts down, bounds a negative exponential step by adjacent alternating series truncations, and raises outward integer intervals to powers. It can recognize per-key proportional ties and polynomial identities. Of 3,072 queries, 102 used a second precision pass at 480 bits, the rest resolved at 224. Margin columns m p e denote m × 2^e, outward-rounded for the unnormalized squared margin at this reader's shift. The second reader shifts up, uses a 960-bit positive Horner enclosure, validates both adjacent cell faces with exact per-key identities for ties, and checks the equivalent completed square ‖99N − 100Dz‖² ≤ 100 D² ‖z‖². This is a proposal plus independent validation. Both share the model, physical bytes and Python runtime.

Each reader traversed 196,608 rows or 1,966,080 logical input bytes, then reused its own grouped data. The first visited 375,026 key terms through all numerical passes, the second 351,680. In a single CPython 3.12.16 process the physical grouping took about 195.4 and 109.8 ms of CPU time respectively. The numerical passes took 543.6 and 1,078.3 ms. Input preparation and generation took 129.7 ms separately. The two exponential caches started empty, then persisted across streams, Demand first. These spans exclude orchestration, result formatting and packaging. They are measurements of these offline checks, with no conversion to a candidate credit schedule or throughput claim. See cost.csv and cost.json for all original observations and summary.json for counts.
