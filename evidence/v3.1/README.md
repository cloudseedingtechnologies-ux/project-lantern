# Evidence Engine v3.1 • Compute on request, compress at handoff

Cloud Seeder and the Constellation Crew · 28 December 2026 Pacific · private research

## Read first

The practical question is when it pays to combine Desktop’s scalar attention readers with v3 decision compression. Use the PDF for the working recommendation and COSTS.md for exact definitions and exclusions. Use costs.csv to filter the full experiment. A block is a group of adjacent query addresses. The horizon is the number of requests seen per stream. Both independently take values 1, 2, 4, 8, 16, 32.

1. Compute a missing answer individually. Preserve four distinct states. An absent address has never been computed. A HOLD withholds the vector. An IMPOSSIBLE record stores a diagnostic nearest vector but authorizes no delivery. YES authorizes the actual four words. The scalar test is inclusive at 1/10.
2. Budget setup from the expected number of distinct addresses. Branch102 built a smaller summary on request-ready streams. EagerReuse computed all 32 centers at setup and evaluated their gates when needed. The two methods produced identical decisions and signed diagnostics. The pooled original-order arithmetic changed leader at 27 distinct requests. For all 32, EagerReuse won on only 40 of 96 individual streams. The 64-key rule guessed the cheaper method on all 96, then failed on 12 of 33 new stresses. See reconcile.json and crossover/README.md.
3. Cache repeated requests. On a unique scan, even perfect caching avoids zero numerical queries. When one final portable receipt suffices, compare the no-index staging control in flat.py followed by one compressed export in defer.py. See paired.json for the actual paired handoff. Use B=8 for a compact live compromise when size matters, and compare B=32 for transport. Choose dense scatter or sparse scatter by CPU versus read cost for archived Firefly batches. The latter needs all indices up front.

## Replay

Unpack into a fresh owner directory. Run from the extracted root with CPython 3.12.16. The replay takes about a minute here and uses the standard library. Compare the outer archive digest against a separately obtained pin first. The internal checks protect a given release and cannot provide independent custody.

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS replay.py

Passing the original Desktop archive as a single optional path adds parent checks. The original is available through [Desktop Demand v1.0.0]([private source]). Original SHA-256 acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8. All 305 parent manifest entries and the selected copies were checked here. [Evidence Engine v3]([private source]) supplied the signed codec, the two reference procedures and the QForge base. Original SHA-256 d501ca3628ea2d84b6f61ff83c684efc3968c94a1c52647a19c7db3b7133d7cd.

    python3 -IBS replay.py /path/to/Lantern-Desktop-Demand-v1.0.0.zip

Replay regenerates deterministic outputs from local inputs and compares them byte for byte, using the uncompressed stream for gzip. It checks the recorded observations and recalculates their summaries. Wall times, CPU samples and allocator peaks vary. To collect fresh observations separately, use a new directory each time. Timing scripts print CSV except bench.py (directory output) and the atlas timing commands (JSON). Output paths below must be absent.

    set -C
    python3 -IBS bench.py ../new-measurements 3
    python3 -IBS flat.py --clock > ../new-flat.csv
    python3 -IBS defer.py --clock > ../new-export.csv
    python3 -IBS pairtime.py --clock > ../new-paired.csv
    python3 -IBS atlas/probe.py --clock > ../new-atlas.json
    python3 -IBS atlas/batch.py --clock > ../new-batch.json

## Evidence map

- ref/ covers historical intake, fresh draw, both integer reference readers, truth, costs and overlap. The 32 new physical streams share templates. Twelve share prior geometry under tested symmetries. This was a local draw without an external time witness. The codec research and follow-ups are exploratory.
- desktop/ contains selected unmodified modules and scoreB setup and call ledgers. engine.py adapts their results. charges.csv records debit breakdowns, input and packet hashes, routes, integer widths and signed diagnostics. boxes.py independently encloses all 24,576 coordinates. See early/Desktop_SPEC.md for the original contract. This experiment adds a separate mutable cache and optional side data.
- study.py produces archive.bin, binding.json and trace.csv.gz. archive.bin concatenates 576 Branch102 lazy final snapshots in stream then block-size order, each prefixed by uint16 image length then image and 32-byte digest. The two-byte export delimiter is extra to a live frame. The other terminal images bind into one ordered digest. Negative controls are in controls.py.
- audit31/ is an independent accounting check of all 221,184 cached schedule positions. summarize.py outputs costs.csv. reconcile.py checks pooled and subgroup totals. See flat.csv, defer.csv, paired.json and timings/ for comparisons with fixed-width staging and a one-time export.
- crossover/ preserves a separate 33-stream selector challenge. atlas/ reports on the archived Wave 108 #213 QForge/Firefly shot projection with six sizes, two encodings, two memory regimes and ordered recovery.
- early/ stores superseded arithmetic sketches. first.py proposed the wrong signs for three underflow zeros of one diagnostic. uncoupled.py solved the signs but allowed up to seven extra source reads on Branch102. engine.py reuses its decoded sums. These two sketches depended on their old working layout. early/expanded_v0.py is a development ledger using eight as a stricter read threshold. The full ledger uses 15 and retains the eight-record sensitivity. pilot/ holds the original 15-arm run, before extension to both readers at every size. Its source_over column is sensitivity above eight, not the original cap. Its shared ref/ and desktop/ inputs reside in the main tree. The pilot is preserved as history and excluded from all final rankings. A first export summary invocation started before the input table finished and stopped. The same samples were summarized once the table existed.
- paper.py only typesets the PDF and needs ReportLab, IBM Plex Sans and DejaVu fonts. It is outside the standard-library replay.

## Scope

The scientific unit is the unique stream and signed query. Repeated lookups, orders, engines, clocks and archive copies give no extra independent observations. The builder must run with trusted arithmetic and a verified physical input. The digest binds a particular issued frame. A self-supplied frame and digest do not prove the answer. The independent controls compare every decoded record with the expected grid. No live Firefly decoding, native GPU qualification, external custody, general flat-inference proof or change to any upstream implementation follows. Real V72 remains HOLD. Archived 407 stays quarantined, #426 paused and the blind labels closed.

## Late update and follow-up

[Desktop Strand v1.0.0]([private source]) appeared during the work. Its 48 streams stayed separate. strand/README.md records the independent verification and all six sizes. strand_cost.csv gives 99 independent sums of recorded setup and call charges. choose.json records a retrospective adaptive-width test. The best of 8, 16 and 32 tied all six for both complete sets, including every byte of the width tags. A sensible follow-up would test this smaller search on a separately locked panel with real address repetition, an explicit export buffer and a trusted receipt source.

The local replay includes deterministic checks of these late additions and the paired timing summaries. Rerun python3 -IBS choose.py --clock for a new export observation. No independent re-execution of the Strand production program is claimed.
