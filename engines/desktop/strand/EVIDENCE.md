# Evidence map and reproducibility

## What was frozen

Two sequential studies used the same private Codex Cloud workspace on Debian 13 x86-64 and synthetic inputs. The first generator was designed separately before Fold. Its revealed cases became development evidence for Strand. A different panel was prepared for Strand. The numerical programs, bills, protocols and hashes of each hidden generator were committed before a single 32-byte OS draw for that study. The generators and their sources were reviewed before scoring. These are local file commitments. They have no third-party timestamps or hardware attestation. The same project and reference implementations link the studies. The inputs intentionally include correlated pairs, related controls and different addresses on the same stream.

| File | SHA-256 |
|---|---|
| fold7/frozen.json | eb8ed11fa99b8a10e3f69b08129352447c4ec432d44b229b9c46c785d60891ed |
| fold7/draw.json | 99e586ab3921de7396e2a9dde0e816fbfb500a005391067ef1e55c7fcb7be4fb |
| strand7/frozen.json | 39ebac6c12c125d30d2fe54db193cf40340309a54abc7a6de7e54c207434bdee |
| strand7/draw.json | fb994dfd4cf1fd048547ab757d2368f655a70906b00a9f72b45d9b2c55a8d2ee |
| Demand 1.0.0 ZIP | acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8 |

Fold used seed 18c8be86de391c848d7dc66bfd2b1f39f4aa2d4d752032b7da21435f74af9a5a. Strand used f1c2b25a106797c8a5d72f3a0372a2e62ad1ea37bece7b9a4c4752def3cfbc63. The immutable [first](fold7/PROTOCOL.md) and [second](strand7/PROTOCOL.md) protocols define the primary comparisons. Post-draw analyses, the second pricing sensitivity, clocks, independent stress controls and the kit do not create new untouched panels. The shell command for a deterministic scientific replay is in [README](README.md). Run only the check subcommands of the locks.

## How to audit one row

All physical data use signed <5h little-endian ticks in [−128,128]. Query q is a nonzero integer from −16 to 16. For each input verify the raw SHA-256 and the requested order. Read these subdirectories under records/ in the given order.

| Panel | Raw inputs | Demand and Swift | Grid, Sieve, Fold | Local, Strand, StrandGrid |
|---|---|---|---|---|
| Factor, even index | old | aB | old7a | s7a |
| Factor, odd index | old | bB | old7b | s7b |
| Demand | new | scoreB | prior7 | s7prior |
| Fold | panel7 | base7a | score7a | s7first |
| Strand | snew | sbaseA | s7grid | s7final |

Within a group inspect setup.csv and ledger.csv, match raw hash, signed q, position and method, then check tree and event digests against packets.xz and events.xz. The tree is the SHA-256 of a whole 15,872-byte packet. Safe102 shares the chosen parent packet. The later arms also bind the unmodified parent event line. The join rejects any unused tail, missing row, duplicate physical stream or repeated raw-and-query identity. It checks each delta, debit sum, box, stage, route, actual words, target, refusal and applicable reduced-budget cuts. Full-coverage equality checks supplement the file hashes.

The original physical referee uses integer intervals with 1,152 fractional bits for the weights. A separate shifted algorithm on each fresh panel uses 896-bit weights, degree 272 and 720 fractional bits for the final target in units of 2^−133. controls/groups7.json and sgroups.json bind the independent truth7.json and struth.json. Fold includes 13 designated count-only contrasts including a first differing moment at 17. Strand includes 8 specified offset sign checks, 96 exact rounding ties in the carry group, 64 zero vectors and 60 strict exclusions. A tie in rounding is different from an exact 10% equality. None of the independent checks relies solely on matching a producer's verdict.

## Costs and failure modes

The activated branch uses at most two certification attempts and zero raw-page reopenings. The contract retains limits of 24,576 online credits, 15 records of 512 bytes, 10 gates and two raw opens per call. Every input seal validates the raw 20,480 bytes. A process reserves 69,649 public bytes, 15,872 summary bytes, 65,536 working bytes, 20,480 raw bytes and 128 descriptor bytes, for 171,665 logical bytes. These are packed capacities. Python objects, source code, archived logs, reference checks and scratch copies use additional host memory. The independent packet and grid audits give constructive byte layouts. No native allocator peak was measured.

Grid, Sieve, Fold and StrandGrid use 65,072 public bytes, leaving 4,577 unused. Branch102, Local and Strand use 1,328, leaving 68,321. Strand's largest stored payload on the main union was 3,314 bytes. The physical stress maximum is 4,096, leaving 11,776 reserved bytes. One query reads its summary in 512-byte records plus actual public bytes. Aggregate query traffic omits seal input, summary writes, initialization, caches and processor traffic. All methods see the same 983,040 raw bytes at seal on the 48-stream panel. Unpadded logical payload sums appear as summary_payload. The programs emit fixed-size padded packets.

Addition, comparison and shift cost one, multiplication two, floor division eight, one public fetch four. The wide surcharge is two on the specified operations. See demand6/charge_gate.py and [ceilings](demand_ceiling/README.md). Structural indexing, field extraction and packing lie outside the arithmetic tariff. Multiplication inputs have at most 511 magnitude bits and results at most 1,023. Across the union Strand peaked at 21,175 credits, seven records, 503 multiplier bits and 1,006 result bits. The independent 704-request audit additionally covers all eight local records.

tables/prefix.csv charges startup once per panel, every seal, and the first H actual calls of each stream. Hot excludes public startup but includes the seal. Cold adds 1,316 for the small step image or 16,616 for the grid. Swift's estimate omits setup of public constants and some validation work, favoring Swift. Its separate CPU timing includes an initialization observation. Swift had 36 HOLDs including 18 feasible requests, plus 1,399 delivered vectors differing only in zero sign across the descriptive union. There were no observed incorrect numerical deliveries. A HOLD never counts as a successful exclusion.

The stress column adds a separately priced fixed-plan construction of 18,020 on grid readers, an alternative signed lookup price there, and three credits per applicable radix term. The plan sensitivity prices a stated construction in pair_audit, independent of Python implementation choices. At H = 4, Strand pays 55,755 additional credits, reaching 2,132,466 compared with 2,131,346 for Branch102. At H = 32, the same surcharge leaves Strand at 4,959,697. The public table alone saves no guaranteed traffic. Pair and Fold audits explicitly price alternative load rules.

## Measurements and retained negatives

Codex Cloud exposed an Intel Xeon Platinum 8573C on Linux x86-64. CPython 3.12.14, affinity CPU 2, rotated serialized batches after warmup. Process time and elapsed wall time were captured separately. controls/t7.json holds nine rounds for the eight arms current on Fold. controls/stime.json holds eleven for Strand's eleven arms. The region includes uninstrumented seal and query execution. Public startup, numerical tracing and subsequent result checks are separate. tables/timings.csv has the raw CPU totals by round, medians, minima, maxima and an estimate adding the median public initialization once. The machine was shared. No GPU was used. No timing is a forecast for another machine.

On Fold, H = 32, Fold used 7,372,871 credits against Branch102's 13,006,070 but read 20,693,824 bytes against 6,734,656. Fold's median CPU time was 376.96 ms against Sieve's 317.57 and EagerReuse's 203.81. On Strand, H = 32, 36 high visits occurred in each equivalent on-demand reader. Strand saved 202,944 low power credits, 991,512 dot-product credits and 57,174 high-walk credits. These sum to 1,251,630 online savings. Extra sealing cost 110,017. The resulting net saving is 1,141,613. The 19 links on the fresh panel give a smaller incremental benefit relative to Local than grouping gave against Branch102.

The uncompressed schedule pilot increased reads on 28 historical requests across seven streams. See challenge.py and controls/break7.json. Prefix packing restored all seven to one record. No local trial had to revert on the scored panels, so the independent audit constructed nine actual fallback attempts and included their costs. StrandGrid needed one more record on 64 control requests. All 132 exact-cap challenges and 264 denial checks succeeded in that separate audit. Twelve changed inputs or fields were rejected.

history/ retains the preliminary high walk, the pilot list-versus-tuple check that stopped with a header mismatch, development profiles, and the initial timing-table join that looked for an obsolete field. The header check was corrected before committing Strand. The table reader was corrected after the draw without changing the numerical programs or archived timing measurements. See negative_search/ for the unphysical count candidate and moment_judge/ for negative certificate controls. Keep all of these outside the primary test denominators.

This work is an extension of Astra's cross-page cancellation study and Cobalt / Neon's independent scalar and engineering work. The seven-bin proof line has separate inputs and budgets. These measurements do not pool those projects.
