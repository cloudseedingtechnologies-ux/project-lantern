# Evidence Engine v3 | Which decisions survive compression?

Cloud Seeder and the Constellation Crew · 28 December 2026 Pacific · Astra · CPU research release

Start with **Evidence_Engine_v3.pdf**. The two tests keep different facts. Lantern keeps each exact 1/10 decision and its nearest BF16 reference. QForge Atlas keeps each shot's true observable, fired-flag count, recorded certificate flag and five actual prediction words. The proofs, raw evidence and original ledgers have their own storage. No source file was replaced. Real V72 remains HOLD. Archived 407 remains quarantined and #426 paused.

## Replay

Use the private ZIP and matching checksum in an empty folder. The commands assume Bash and a fresh extraction. Read the code before execution. All validation uses standard-library Python. We ran CPython 3.12.16 and zlib 1.4 on Linux. The complete replay compares even the zlib byte counts, which can depend on the zlib version. Absolute times will vary. No compiler, network, GPU or original candidate is needed.

    set -euo pipefail
    umask 077
    sha256sum --check --strict Evidence_Engine_v3.zip.sha256
    work=$(mktemp -d)
    unzip -nq Evidence_Engine_v3.zip -d "$work"
    cd "$work/Evidence_Engine_v3"
    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS replay.py
    python3 -IBS review.py | cmp - results/examples.json

The replay checks the complete file set in the extracted directory. Save any new output outside it. To trace a single result from compressed bytes back to its source, use either example below. For Lantern the reader regenerates the numerical verdict for that query. For Atlas it compares the entire decoded cohort with the original receipt.

    python3 -IBS review.py lantern Four refill01 -1
    python3 -IBS review.py qforge fresh_w108_heldout_2560 dualkonig_cat36_mirror292_X_seed208402 137

## Receiver contract

Let A be the exact tuple that a receiver needs. A summary S preserves A if and only if A is constant on each set of inputs with the same S and known query. Necessity follows from determinism. For sufficiency, map each attained summary to the common answer. This gives an existence statement. The practical tests below supply real encoders and decoders. If a policy may select any acceptable answer, all inputs sharing a summary need at least one common permissible answer. An unrestricted right to abstain changes the problem.

Keep separate the raw identity, ordered addressing rule, schema, decision fields, original evidence and receiver expectation. The reader checks the identity and full projected result against a separately obtained expectation. A checksum recomputed by the sender can be consistent with an incorrect verdict. In results/controls.json the altered opposite verdicts, query swap and zero-sign change all pass structural decoding. The receiver and second arithmetic check reject them. An intentionally inserted HOLD is structurally legal but fails the prior coverage comparison. No checksum establishes independent custody.

## Lantern | Exact numerical contract

* The 2,048 rows each have a signed key and four value ticks. See oracle/README.md for the physical model and outward bounds. Query order is −16 through −1, then +1 through +16. If nearest fails, every finite BF16 vector fails by squared-error separability. IMPOSSIBLE nearest words are witnesses only. HOLD releases nothing. For unknown inputs an inconclusive numerical reader must abstain. The second checker aborts a replay on an unproved non-HOLD row.
* The primary reader in oracle/oracle.py uses an alternating exponential enclosure and repeated interval multiplication. The second reader in lantern/second.py shifts every exponent into [0,8] and evaluates the positive series backwards. At depth 256 the remaining factor lies in [1,2], since each further ratio is at most 8/257. Each step rounds outwards on a grid of 960 fractional bits. Both neighboring cells and exact tie parity are checked. The second reader uses the equivalent inequality ‖99N − 100DZ‖² ≤ 100 D² ‖Z‖² with D positive. Both readers rely on the same physical model and Python integers. Agreement is a cross-check, with no external review implied.
* A fixed field preserves an input-independent choice of 60 bits per address. audit/WORD60.md gives the upper bound and a simple lower bound for magnitude one. **audit/extension/README.md** proves the lower bound separately at all 32 addresses. audit/extension/check.py verifies the 16 polynomial sequences at 320 bits. lantern/ladders.py independently checks their capacities with reciprocal exponential bounds and reruns all 128 physical examples through both readers. The counts are constructive, with no formal proof assistant claim. The 1,048,575,999,999,840,000 strict YES outcomes per address are a lower bound on distinct attainable answers. Different addresses can use different input streams. Joint coding is outside this fixed-field result.
* lantern/wire.py implements one 72-byte envelope per stream including the raw identity and integrity digest. The version fixes the contract and order. Dense uses 32 two-bit verdicts and 128 full words. Fixed uses 240 bytes. Adaptive selects four lane codes using exact lengths. Codes cover constants, raw signed 15-bit words, or zigzag finite differences with Rice parameters 0 through 14 and a seven-one escape to an absolute word. Equal and opposite zeros stay distinct. A decision bit is stored for each small vector. Every other nearest vector must pass, assuming it is resolved. Any HOLD, tie on length or expansion selects fixed. The worst frame is 312 bytes, the largest observed 265. Both zlib 9 framing controls are re-encoded and decoded. All size figures include the common framing, excluding the optional CSV seek index, Python workspace, expected references, proof archive and generation costs.
* Results are in results/score.json and results/packets.csv. Results for the 208 streams from Desktop Factor were visible during development. The five-family challenge in lantern/fresh.py uses a single local entropy draw bound to lantern/freeze.json. It covers 32 streams per family, retaining every outcome. Each stream generates 32 correlated queries. The null and midpoint families repeat across the query axis. These samples do not estimate real-model success rates. Code pins record local ordering and do not establish an external timestamp.
* The 259-byte retrospective addition in history/README.md restores the **actual** three-method historical projection over the first 38,553 bytes of results/adaptive.bin. A numerically accurate historical answer may differ from the closest word. See the six mutation checks, statuses and signed-zero counts. This calculation is separate from the preregistered frame comparison. No HOLD was upgraded by compression.
* results/batch.json reports a second retrospective comparison with a single 72-byte envelope per dataset including the digest of the ordered raw IDs. The adaptive batch uses a one-byte payload length per stream. All streams are read together. Reusing an external ordered ID list is required. These figures are unsuitable for individually bound stream access.
* timings/ records process CPU on one Python worker. The script measures one complete numerical preparation per stream per checker and five rotating codec passes, including validation and digest calculations. In-memory timings exclude disk, network, initial raw digest construction, and module loading. The measurement uses available cached exponential values. Optional fresh observation with a new path outside this folder

    python3 -IBS lantern/timing.py ../my-new-timings

## QForge | Five complete predictions per shot

See qforge/README.md for the enumerative subset proof, complete size table, stress losses and the limits of shot matching. Both historical cohorts are from #213. Its held-out cohort was visible during design and is different from the five post-freeze generated stress panels. The independent reader compares the packets to #213. The recorded certificate bit is retained without proving its underlying claim. The physical detector bytes and candidate search traces are outside the projection. For future paired comparisons, use the same detector bytes and physical event identity. A shared seed alone failed the #208 versus #213 check.

## Sources and preservation

* [Desktop Factor v1.0.0]([private source]). Parent SHA-256 0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b. The selected raw panel files and the full parent manifest index are included. in/originals.csv contains the nine selected fields from eleven ledger files. We regenerated those extracts from the parent and compared the bytes. To repeat with the joined original ZIP, run python3 -IBS parent.py /path/to/Lantern-Desktop-Factor-v1.0.0.zip and optionally python3 -IBS oracle/check.py /path/to/Lantern-Desktop-Factor-v1.0.0.zip | cmp - oracle/summary.json.
* [Atlas #208 and #213 source receipts]([private source]) are reproduced under in/atlas. qforge/run.py pins both digests. [Previous cross-check]([private source]) describes their history and the original Port32 comparison. The present Port32 diagnostic groups by recorded digest and query.
* The included PDF is readable directly. The optional make_report.py is a static typesetting source using ReportLab and the named local fonts, outside the analytical replay. Its numbers are frozen in this release. Recheck them against machine records before updating the paper.
* Proposed v3.1 experiment. Freeze a separately addressable block size of 1, 2, 4, 8, 16 or 32 queries. Charge offsets, identifiers, candidate selection, bytes read, numerical preparation and verifier time. Compare on fresh streams at exact 1/10. Give QForge an equivalent random-shot test with identical detector input. Keep full archives as the authority for new questions.
