# Lantern Desktop Port32 1.0.0

**Private scalar attention experiment for Cloud Seeder.** Start with the six-page report under output/pdf and tables/headline.json. The user-facing study is this README. MISSION.md and PREREG.md record earlier development work. The seven-bin centered reader has a separate contract, parentage and archive. No real V72, model, accelerator, general flat-inference or deployment result is claimed.

## Results to challenge

On 6,496 distinct raw stream and query pairs Reserve returned 6,178 accurate vectors, proved 318 impossible and left no HOLD. Deduplication uses SHA-256 of the full raw bytes and the signed query. The 6,752 entries include a 256-request trial repeated in the full grid. Equal-key aggregates, correlated fixtures, reordered rows and related generators can still occur. Retain every row. There is no statistical independence or universal claim. All 23 methods have 6,752 records each. Full coverage on this union is retrospective.

1. **Historic** includes 2,944 reused requests. The 256-call original challenge was locked once for 18 methods. The other five are retrospective comparisons there. See near/paired/PROTOCOL.md and the lock and draw beside it. Astra13 is Astra’s scalar near-key implementation in the later upstream package, not S31. H-Tight is Cobalt's comparator. All methods used identical physical inputs. Port32 retained all 232 Astra13 successes on the original trial, changed 28 numerical vectors and made one additional delivery. It also proved the other 23 requests impossible. The earlier Astra v2.3 confirmation is a different panel.
2. **Grid** repeats those trial streams with all 32 allowed queries. All 5,888 method/request rows in common agree apart from panel labels, reuse metadata and their bound evidence identifiers. The synthetic controls include three legitimate Reserve deliveries that differ numerically from the nearest-even vector. Never use this reader as a nearest-word oracle.
3. **Marked and Again** are separate draws from a related generator. Each has 64 streams with four calls apiece. Trim32 was fixed before the first. Sequential and Guarded were locked before the second. Guarded results on the first draw are development results. No reroll. Files near/trim and near/trim_s contain the protocols and pins.
4. **Witness, Low, Higher and Apex** exercise known limits. The two later two-stream probes were designed deliberately by a different worker seeking failures. They test mechanisms and do not estimate prevalence. See near/reserve/stress.py, near/marked_probe and near/reserve_review. On the Higher and Apex pairs, the final residual resolved four calls left open by Guarded. Only the last two of these four remained open for Extra338. A separate three-bit coding proposal appears in near/reserve_review/LATTICE.md. It has no decision gain on the observed controls and is outside the scored implementations.

## Reproduction

Use a new private location on Linux with Python 3.12 and the standard library. Verify the ZIP against the digest supplied separately and against its matching sidecar. Start in their containing directory. Use fresh names for each replay.

    umask 077
    sha256sum -c Lantern-Desktop-Port32-v1.0.0.zip.sha256
    mkdir fresh-port
    python3 -IBS -m zipfile -e Lantern-Desktop-Port32-v1.0.0.zip fresh-port
    cd fresh-port/Lantern-Desktop-Port32-v1.0.0
    python3 -IBS replay.py --manifest-only
    python3 -IBS replay.py --full --jobs 1 --out ../../run-port

Omit --full to exercise the trial, independent tests and the two late pairs. With two authorized CPU slots --jobs 2 is also supported. Leave 2 GiB free. No new packages, network connections, GPU calls or build commands are required. Choose an output outside the release. The program refuses existing output directories. It verifies the inventory before and after work, reopens the pinned sources only on a scratch copy, records the commands and writes logs and verification.json there. The original releases remain unmodified. Do not invoke historical commands that create a lock, initialize a fixture or draw a seed.

A full replay includes the nested Astra near-key and Cobalt tests. It regenerates every records/ directory and byte-compares the contents. The original trial also has a second raw numerical reference and a separate cost review. Recount comparisons use parsed JSON where key order can vary. The nearest-pair host banner, test timing and paths are environment-dependent. No timing measurement is presented as deterministic. The reports are regenerated from the verified ledgers and recorded timing samples, then compared to tables/. The targeted run uses the archived inputs for the complete tables. The PDF is a static editorial summary. Its optional figures/report.py uses ReportLab, Noto Display and DejaVu Sans Mono fonts.

## Finding the evidence

* Each ad directory in records/ holds stream metadata and the concatenated raw bytes in streams.xz. Case order is fixed. A and D are the original and prior Desktop components of Mix. File names are listed in replay.py. The corresponding leg and j directories contain legacy inspection and joined 18-method records. The t and r directories hold the single Trim32 arm and the last four arms. Ledgers show raw, query, words, reference, outcomes and charges. Their compressed event logs retain attempted intervals and gates. Both IMPOSSIBLE and HOLD are nondeliveries.
* Read tables/methods.csv and changes.csv together. A retained result may use different words. A change only in the sign of zero is reported separately from a non-nearest value. Additional tables cover families, direct retries, occupied bytes, common inputs, reorderings and CPU timings. Table aggregation keeps a distinct internal grouping key for the literal family named all. The first draft double-counted 48 historical calls in a draft table. Row totals are now checked against every subgroup and the saved later ledgers.
* The actual budget and bounding arguments are summarized in NUMERICS.md. Separate reviews under near include independent packet reconstruction, physical enclosures, width tests and deliberately incorrect records. The code assumes authenticated, correctly sealed inputs. The checks of a sealed packet do not constitute security testing.
* See TIMING.md for the five timing datasets and cost tradeoffs. The base tariff is a logical numerical model. Exclude any interpretation as measured hardware bandwidth or speedup.

## Attribution and independence

Cloud Seeder leads Constellation Crew. Astra supplied the scalar releases. Cobalt, also called Neon, supplied H-Tight and its original archive. Codex Desktop and separate review workers in Codex Cloud produced these extensions. Codex CLI on node-b and Carbon have their own research roles. Original work and attribution in the embedded parents remain intact. Independent here means separate implementations and reviews inside the same Cloud environment. There is no external validation or custody claim.
