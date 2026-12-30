# Evidence Engine v3.2 • Strand, adaptive receipts and Firefly

Cloud Seeder and the Constellation Crew · 28 December 2026 Pacific · private CPU research

Start with Evidence_Engine_v3_2.pdf. For repeated queries, compute a missing answer once, keep signed words and their decision together, and compress only at handoff. For a complete scan keep EagerReuse as a speed control. On Firefly try resident compressed blocks if they fit. Give the queue a wall-clock timeout before considering live use. Real V72 remains HOLD. Archived 407 is quarantined and #426 stays paused. No native candidate or device qualification. No private challenge labels.

## Reproduce

With CPython 3.12 and the standard library, in a fresh extraction of the package, run

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS replay.py

No network, external data, compilation, hardware or nonstandard dependencies are needed. The replay verifies the entire inventory, generates the challenge from its seed, compares the two independent interval calculations, reconstructs all 288 seals, meters 9,216 calls, independently checks their prices, regenerates the snapshots and order checks and replays the waiting experiments. It verifies deterministic reductions of the historical timings. It does not expect new timings to agree. To measure on a new machine choose an absent destination outside the package.

    python3 -IBS bench32.py --clock ../newtimings
    python3 -IBS size_tree.py --clock
    python3 -IBS paired.py --clock
    python3 -IBS slots.py --clock
    python3 -IBS firefly/run.py --clock

The first command writes new raw times. The other clocks emit CSV on stdout. The optional typesetter paper.py takes a fresh PDF filename and uses ReportLab with IBM Plex Sans and DejaVu fonts. The finished PDF is included.

## What was fixed and what changed

PLAN.md, freeze.json and draw.json record the primary comparison, 58 file pins and the one scored OS draw. The independent Firefly lock and seed are in firefly/. Both are local order records without independent timestamps. Metering, timing, reviews and report production followed. Code and panel design were visible before the draw. No adaptation of a scored reader. Challenge construction and proof details are in fresh/README.md. See check/README.md for the separate pricing derivation. The 96 fresh raw streams exclude 1,952 prior hashes and 96 development streams. Their 92 tested symmetry classes include four reversal pairs. Four exact cancellation streams share the same answer grid.

The following are follow-ups on revealed inputs. The size tree, alternating-sign codec example, paired clocks, compressed-resident readers, digest slot reuse and smaller Firefly budget need fresh confirmation. The frozen three-width policy remains the primary result. An initial timing harness collided with the vendor module name fold. Renaming only the new helper to size_tree resolved it before the follow-up measurements.

### Lantern numerical ledger

* The data are scalar keys with four signed value coordinates. The 10% threshold is exact and inclusive, using Euclidean error relative to the target. A coordinatewise nearest vector minimizes the squared distance because it minimizes every summand. Its strict failure proves exclusion. At zero the only acceptable value is zero. IMPOSSIBLE stores diagnostic words only. HOLD and uncomputed are separate. The two truth routes use different enclosures and share the problem definition and Python runtime.
* Read setup.csv, calls.csv and numerical.json. The first query of each stream and arm was also tested at its core credit cap and two insufficient budgets. 288 exact-cap repetitions passed, 576 underfunded calls withheld delivery. Control costs are in numerical.json, separate from benchmark calls. Additional exclusion diagnostics cost 2,023 credits per full arm. The signed table costs 3,084 bytes within each 15,872-byte packet, at offset 8,192. It is derived from the same grouped sums. The Q480 extra sign scan was available but never triggered. No new raw records were opened after sealing. Maxima are observed, without a universal resource claim.
* A 60-bit record uses reserved first-lane codes to distinguish exclusions and unresolved states. Negative zeros survive. Indexed delta mode adds an explicit decision bit for tiny vectors. Outside that small region the format only admits YES with ordinary words. If a future reader needs an unsupported negative record the encoder must stop. The occupancy mask tracks which queries were attempted. The raw digest, engine, schema, order and expected root must be known independently to the receiver. A digest stored with a packet is an accounting convenience, not an independent witness. The raw data remain necessary to prove the answer again.

### Cost and storage conventions

* costs.csv has 144 rows. Filter by method, order, horizon and search. A horizon is a request prefix per stream. draw uses the initial permutation. hot repeats its first four ticks eight times. bursts repeats each group of four twice. sorted uses increasing query tick. Never sum overlapping prefixes or treat them as independent samples.
* cold is the sum of common initialization once (1,316 credits, 50 numerical divisions), seal, reader arithmetic and diagnostic work. cold_nocache pays all calls. total_div includes setup and initialization. Diagnostic shifts are tracked separately from general divisions. A failed compact attempt on rim01 still pays the planning fee. Radix, bit packing, hashing, codec search and movement are outside this arithmetic tariff. See price_plus_radix2 and the independent price audit. No conversion of bytes into credits or energy.
* source_read charges 512 bytes per visited record plus actual public table reads. start_bytes charges the 1,328-byte table, original stream, separate hash pass, packet and setup table reads. local_bytes adds source, staging and export reads and writes. This is an explicit logical model. The hit lane charges an eight-byte read, structural frame updates use full replacement, and charged_with_page_rounding is a 512-byte staging sensitivity. It excludes physical cache lines, filesystem, network, allocator traffic and offline verification. transfer_with_sink adds the final frame once. local_nocache covers numerical service without a receipt. The 32-byte root is charged within each frame. The archive wrapper adds two length bytes per snapshot outside the transport model.
* sizes.csv and snapshots.csv align with strand.bin. Check the selected width, frame length, byte offset and digest. Width zero is the flat fallback. The comparison tries every listed width and charges all candidate writes, opens, digest inputs and block trials. The measured peak live frame bytes exclude temporary algorithmic objects. inspect32.py independently parses the 2,304 winning frames, compares 17,280 stored slots to the reference, rejects one modified image per frame and matches 2,016 recorded timed snapshots to the final digests. Threshold00 at +1 passes and threshold04 at −1 fails despite identical nearest words.
* times.csv aggregates three rotated cold trials per stream, 30,240 observations plus allocation checks on 12 streams. Times include validation of attempted exports and initialization per stream. The arithmetic ledger shares one initialization per cohort. Final offline comparisons, timing reduction and input generation are separate. Memory peaks from tracemalloc describe these Python runs. The declared storage envelopes are logical data structures, not measured RSS.

### Exact size tree • exploratory

size_tree.py computes all six lengths in a single fold, retaining the source image. A node covers an aligned address interval. Empty children vanish. Store the first and last occupied words, live count n, HOLD flag, tiny count t and per-lane maximum zigzag bit widths clamped at 15. The ordered edges of the parent consist exactly of both child lists and one cross-edge if both children are occupied. Maxima and counts therefore merge exactly. With m live records the tree visits 63 nodes and evaluates m−1 edges once per lane. For a nonempty block, round each candidate bit length up to a byte before comparing.

    raw bits   = 1 + 60 n
    delta bits = 77 + (n−1) sum(widths) + t
    indexed frame bytes = 76 + 96/B + sum(chosen block bytes)
    flat frame bytes = 76 + ceil(60 m / 8)

If n is one or HOLD appears, only raw is allowed. Width 15 stores each subsequent full lane code. The 77 fixed bits comprise a mode bit plus four first words and four width fields. A flat tie wins, otherwise the smallest winning width wins. This proves exact length selection for these encoders. It says nothing about optimality among all encodings. All 13,824 predicted lengths and all selected images checked. 198 more width controls test HOLD positions and a synthetic four-record run counterexample. The latter requires no claim about realizability by attention.

fold.json counts full-draw source and verification reads, written frames, hashes, and edges. The 576-byte peak counts only live frames. The parsed staging dictionary, recursion summaries, arithmetic temporaries and Python runtime require additional space. fold-time.csv has 12 isolated rotations. paired.csv and paired-time.csv hold a separate end-to-end comparison including setup, raw hashing, staged answers and final export, three rotations and a fourth memory pass. Compare clocks within each panel only.

### Firefly

Read firefly/README.md, firefly/reads.csv and windows.csv. Inputs are two archived 2,560-shot Wave 108 cohorts. The six access orders are constructed. The frozen test compares six widths, two layouts and seven arrival caps including zero. Immediate controls reserve equal queue space. The envelope selects the fewest logical cold bytes under a cap retrospectively. On a stalled live stream add a separate deadline and explicit close. Neither solver speed nor physical I/O latency is measured. small.py repeats 792 runs at a 4,096-byte allowance through 256 arrivals with the same heads, queue and cost rules. It changes the memory setting only in the new interpreter.

slots.py streams the already committed width-32 sparse directory into an array of 160 end offsets and 160 body slots. Each body is at least 52 bytes, so its expected 32-byte digest fits until first use. On demand, check the block and its format, fill the slot and set its ready bit. Keep the local memory trusted thereafter. With 1,024 fixed bytes, 320 offset bytes and 20 flag bytes this costs 9,902 bytes including 8,538 payload bytes. The two input wires are external backing. For this complete-index protocol every requested distinct block needs one read, giving exactly 5,995 plus the sum of the touched lengths. An unread block carries no body verification claim. slots.csv also records initialization, directory writes, body writes and answer bytes. slots-time.csv measures five open-plus-serve passes, excluding archive creation, request generation and comparison. The decoded-cache clocks collect waits as well, so avoid exact cross-harness speed claims.

## Parents

Desktop Strand v1.0.0 • 381 internal records verified. Selected source files are included unchanged in vendor/. Their original protocol notes describe earlier experiments.

    a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb
    [private source]

Evidence Engine v3.1 • 136 checks. Original truth readers, decision codec and shot projection inputs are retained. The fresh panel and every new analysis are separate.

    03be898813bb9a83c79638498d164c53b4f2df141f6339ce94cdfd7e32f8c0ff
    [private source]
