# Evidence and costs

## Provenance

The continuation starts from Desktop Port32 and Factor. They pursued Astra’s grouped scalar-key proposal and Cobalt’s signed, bounded precision approach. This release is a separate comparison. Its seed, challenge author and budget are independent of any later application claim. The observer, challenge author and reader implementer shared a Cloud environment. There is no external timestamping or independent institution.

| Item | SHA-256 |
|---|---|
| Port32 ZIP | cd091315201b018f2acfe3d3e651142b0d44ca297594e666925378acf73f753b |
| Factor ZIP | 0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b |
| Demand method lock | 791d08eee5c5c693ee1ae68364179229b7db9d4b77b298030bace425b96d3a12 |
| Draw file | 5eb970648e55d6a62bef6a84c2545af5f04a7ac0a58ab56d9666402040ea1a09 |

The single 32-byte OS draw was a153381b1005df686fafd79604d75550ccbc852bd052d91ae9e98e3b855675ad. The policy, readers, independent floor checker, two numerical referees, challenge and protocol were frozen before this draw. The generator had been developed separately on synthetic pilot data. It was inspected before execution after the draw. The observation driver, cross-record audit, timing and all additional studies were prepared later. The reported panels are intentionally structured and correlated. Modulo sampling and repeated permutations make population error bars inappropriate.

The standalone release includes the old raw bytes and answers. The historical extraction drops repeated query subsets and the separate fixed controls from Factor. All retained stream bytes are pairwise distinct, both within each panel and across panels. A repeated mathematical target, permutation, or related construction can still occur. The checks are based on actual physical identities, not only names. Parent receipts live under source. Optional re-extraction from verified, unpacked originals uses

    python3 -IBS demand6/inputs.py parent PORT32_ROOT FACTOR_ROOT ../old-check
    diff -r records/old ../old-check

## Reading the evidence

- The raw material in records/new and records/old has streams.json and raw.xz. Consecutive decompressed chunks of 20,480 bytes follow the JSON order. The program checks SHA-256, signed query order, header fields and unconsumed bytes.
- For the draw use records/scoreB. For prior streams in original ordinal order use records/aB for even indices and records/bB for odd. Each setup.csv line binds a method and input. In packets.xz each stream occupies four 15,872-byte images in EagerReuse, Line102, Branch102, Swift order. Safe102 is exactly one of the two middle images.
- A stream starts with one setup line in decompressed events.xz. One JSON line follows per query in recorded order. The event key is SHA-256 including the terminating LF. The ledger holds five rows per request. Each retains identifiers, proposal words or blank on no delivery, independent truth, signed nearest vector, method, cost, stop reason and width observations when instrumented. Peak width fields for Swift are unavailable, represented by empty fields in the ledger and a zero placeholder in methods.csv.
- summary.py compares the original bytes against every identifier, cost counter and public record. The target is recomputed. A second reader checks each low floor and every reconstruction. The challenge verifier translates exponents into [0,8], using a separate Taylor expansion at degree 256. See demand_panel/README.md and demand_ref/README.md. Stored fallback and refusal controls are under controls. Each fully instrumented comparison ran at the original budget, exactly the observed debit, one below and zero. Safe102 reuses the selected trace only after verifying identical bytes. A short budget releases no words. The meter charges a denied operation only to the extent already committed by the time it stops.
- Tables cover physical streams, queries, charge prefixes, read volume, per-family results, departures from Swift, and timing. In tables/margins.csv the lower and upper relative-error numerators use denominator 10^232. An exact-zero target has both fields empty. The verifier checks squared quantities before printing a decimal. The two independent score panels contain 688 exact-zero targets and 3,520 exact component ties.
- KnownH is a diagnostic choice between the two real schedules using a declared future query count. Its reported price includes the original decision credit and the observed price of its selected packet. Safe102 remains the predeclared unknown-horizon rule. Neither uses future signs or request order.

## Measurement details

The common logical reservation is 171,665 bytes. It includes 15,872 bytes of summary, 20,480 original, 69,649 public, 65,536 working and 128 descriptor. The study does not reclaim unused space. Reported used bytes and logical 512-byte record visits complement this reservation. The Python host also uses dynamic object allocations and extra verification memory. Reads do not measure cache or device transfers.

At most 24,576 credits, 15 records, two raw openings and ten attempts per query are allowed. The primary signed readers need at most two attempts, zero raw openings and one public 83-byte step per nonmasked on-demand query. The independent proof gives a bound of 23,705 on the request-time readers, inside the original conservative 24,179. The setup tariff is separate. Public constants are counted once per panel at 1,316. Compiling six extra shifts at run time would add six. The Swift estimate excludes its public construction. The earlier signed setup total of 166,031,774 for the historical panel falls to 161,093,225 after sharing a walk and reusing proportionality facts. EagerReuse still evaluates all 32 addresses.

A pre-draw pilot hit a missing floor-division adapter. The locked implementation includes the fix. After the draw the first grading script halted because the syntax meter intentionally excludes array indexing, so a negative key reference did not appear as a debit. The original protocol explicitly counted it. The revised external driver adds one debit per negative key to every affected seal, retaining the lower literal price as syntax_setup. The locked methods, draw, inputs and all query prices stayed unchanged. The original errors and driver are under controls/negative. A later count-prefix reference mismatch and a swapped exploratory argument are also retained. No observations were removed for these reasons.

The Cloud CPU study used Debian 13 Linux x86-64 and isolated Python 3.12.14, with separate Python 3.13.5 checks. The script records exact clocks, CPU affinity and rotation. The main medians sum measurements over 64 streams per round before taking the median of seven rounds. The clock includes preparation, field packing, reads, unpacking and query computations. Validation runs outside. Common public setup was measured separately, with a median of 32,008 ns for the 16 steps and 38,299,865 ns for Swift. QStride times include its public initialization. Four’s separate timings exclude public initialization but include its variable decoder. Avoid mixing absolute numbers from separate runs.

    python3 -IBS demand6/timing.py records/new records/scoreB
    python3 -IBS parcels/speed.py records
    python3 -IBS qstride/speed.py records

Historical timings are in controls/fresh6time.out, controls/speedFour6.out and qstride/speed.json. Measurements in a busy Cloud session are one observation. Hardware speedup, statistical representativeness and universal completion are open.
