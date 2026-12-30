# Project Lantern v2.6 · Adaptive moment selection

**28 December 2026 | Scalar moment-tree branch | CPU research only | Real V72 HOLD**

The question is whether we can spend less to verify a fresh cancellation query using exactly the bytes we already store. **Yes on both new draws.** The selection-only comparison saved 65,226 and 50,119 credits against a strengthened fixed degree 18 control. The same policy with denominator reuse saved 127,488 and 50,338. No accurate delivery was lost. The largest observed cost rose on the primary draw. A single balanced answer moved by one BF16 word. All accuracy decisions use the inclusive relative Euclidean limit 1/10 on the delivered vector.

**Follow-up result.** After the first two panels, we froze two further comparisons. Page 6 details the third and fourth draws. Delaying the full-degree repeat until after signed refinement saved 12.03% vs fixed and 6.32% vs fixed with reuse on the fourth draw. Only that draw tests the reordered reader prospectively. See ORDER.md and Lantern_v26_Comparisons.csv.

## Read or replay

Start with Lantern_v26.pdf for the results, PROOF.md for derivations and REFEREE.md for the independent numerical method. Lantern_v26_Scores.csv contains the roll-ups. Each row of paired_effects.csv compares the same streams and queries under two methods. Savings are relative to the baseline in that row. Negative numbers mean a cost increase. Never add results from the two prospective draws to produce a single estimate.

From the directory containing the ZIP and sidecar, use a fresh folder. CPython 3.12.16 and the standard library were used. GNU sha256sum and unzip are only for intake.

    umask 077
    sha256sum --check --strict Lantern_v26.zip.sha256
    scratch=$(mktemp -d)
    unzip -nq Lantern_v26.zip -d "$scratch"
    cd "$scratch"
    sha256sum --check --quiet --strict SHA256SUMS
    python3 -IBS reproduce.py
    python3 -IBS ridge.py
    python3 -IBS order.py --all
    derived=$(mktemp -d)
    python3 -IBS rollup.py "$derived/table.csv"
    cmp "$derived/table.csv" Lantern_v26_Comparisons.csv
    python3 -IBS change.py | cmp - change.json

The numerical replay checks the pinned subset of the prior release, verifies and extracts both of its embedded archives, regenerates both draws and the earlier 3,984 requests, then requires identical ledger.csv and results.json hashes plus the first six fields of streams.csv. The optional --panels argument skips only historical replay. No new seeds, network, GPUs, native candidate launches or private labels are needed. REPLAY.txt records the original rerun. Host times are observations and vary on replay. report.py is optional typesetting source and needs ReportLab, Matplotlib, Pillow and DejaVu fonts. The PDF is ready to read.

## Original paired comparisons

| Method | Primary credits | Balanced credits | What changed |
| --- | ---: | ---: | --- |
| legacy | 3,151,764 | 1,828,738 | v2.5 weighted |
| shared18 | 2,184,500 | 1,152,548 | Shared scales and compact equivalent predicate |
| fixed | 1,719,610 | 1,152,834 | Also skips certified zeros, excludes tiny targets and skips zero terms in detail |
| adaptive | 1,654,384 | 1,102,715 | fixed plus per-column selection at absolute query up to 7 |
| radius | 1,700,061 | 1,105,975 | Try selection at all query magnitudes |
| reuse | 1,657,348 | 1,152,615 | fixed plus denominator reuse |
| joint | 1,592,122 | 1,102,496 | adaptive plus denominator reuse |
| screen | — | 1,113,069 | Additional post-primary screen. It prevented no proposal. |

Adaptive alone saved 3.79307% and 4.34746% vs fixed. Adding adaptive selection to reuse saved 3.93556% and 4.34829% vs reuse. Joint saved 7.41377% and 4.36646% vs fixed. It saved 49.48473% and 39.71274% vs legacy, which includes unrelated optimizations. Shared18 slightly beat fixed on the balanced set. Joint still saved 4.34% against shared18 there. Selecting at every magnitude won on historical credits but cost more than adaptive on both fresh draws. The extra screening test cost 10,573 credits and saved zero divisions.

**Why it worked.** A 19th absolute moment already in each weighted column bounds every lower moment by the power-mean inequality. Smaller queries allow a shorter prefix in some columns at just one tail unit. A failed short proof still pays for full precision and any subsequent detail. All 163 primary and five balanced detail requests with joint succeeded by keeping the positive mass interval and refining signed sums. This reduces arithmetic. The total summary reads stayed at 3,096 and 1,320 respectively for fixed and joint. In neither draw did a full mass rebuild become necessary. A separate 257-key control exercised it.

**Limits.** On the balanced panel adaptive saves 51,559 credits across 560 small queries but adds two credits on every one of 720 larger queries. Reweighting only the two groups at constant within-group means gives break-even small-query share 1120/52679, about 2.13%. That is a descriptive calculation on this mix. Actual deployment distributions and costs are unknown. No universal, hardware or asymptotic gain follows. Among these original readers joint won on total credits. Retain reuse as the tail-cost control because it never increased any observed request vs fixed and preserves the words here.

## Evidence and negative results

* PLAN.md and PANELS.md specify the primary 448 × 4 challenge in fresh/. freeze.json binds the local files before draw.json. Independent generator design was visible to the arithmetic team. The first draw omits query magnitude 5. It contains 224 exact zeros, 112 proven BF16-impossible requests and another 1,456 deliveries. Excluding both zero and tiny families leaves 1,344 requests with 7.01% savings for joint. See paired_effects.csv.
* SECOND.md and CHECKPANEL.md specify the separate 320 × 4 follow-up in balanced/. It was designed after the first score. All seven primary methods remained frozen and screen was added. balance_lock.json precedes balance_seed.json. Every signed tick in ±1 through ±16 occurs eight times per family. The two local OS draws are reproducible. There was no external timing witness. Serialized stream digests are disjoint across the new draws and history. Structural correlations from the designs remain.
* Balanced request 668, stream 167, threeway, q=+2 changed word three from 2f82 to 2f83 for adaptive and joint. change.py checks the actual target by a separate high-precision exponential calculation. Fixed is nearest here. Both pass. The radius arm also changed one vector in the primary set. Nearest-even rounding of the box midpoint does not promise nearest rounding of the exact output.
* No reader gained or lost deliveries against legacy on either new draw or history. All 3,904 prior deliveries and 80 prior exclusions agreed. The historical census was used for development. It is kept separate from both draws. Development copies are scratch evidence, some with workspace-relative paths. A loose initial tail policy lost to fixed in all four earlier confirmation families. One draft encountered an unsupported tuple test. The integer readiness flag was in the third pilot before freeze, correcting the pilot numbering in PLAN.md.
* First historical join stopped after 3,476 matched queries because the old confirmation row mixed ordinary cost with the retry division count. history26.py binds the matching orig_div to orig_cost and rechecks the bank. The original run26.py is preserved. The original partial ledger of 24,333 lines including its header matches the prefix of history/ledger.csv, SHA-256 aabe8625e19c9d33f03d8cb3a256365b15da494c9296bd5c726287b1f275fbd9. Only the raw identity set enters fresh disjointness checks. No new score uses historical cost columns.
* Every credited comparison includes failed gates and charged numerical selection. The selection column is contained in first. Do not add it twice. first + again + after = credits. Full clocks for each method appear in host.csv. Setup and validation times are in streams.csv. instrumented_cpu.csv is descriptive for one rotating Python run. The adaptive-only primary sum took slightly longer than fixed. No GPU or latency claim.
* The 171,665-byte ceiling is a logical allocation. Physical host RAM, code, logging and independent test equipment are outside it. The tariff excludes packed extraction, method dispatch, control-loop plumbing, storage preparation and physical I/O. It includes numerical decisions, divisions, charged reads and wide arithmetic. Reader code and proof have not had external review.

## New test C and confirmation D

Dates and hashes refer to local execution and file ordering. Each additional lock precedes its own new OS seed. No pooled score. These studies adapt to previous findings. Both stress draws use the same targeted design with independent raw inputs.

**C, ridge.** See RIDGE.md, ridge_lock.json, ridge_seed.json. New streams focused on magnitudes 4–7. In the 1,024 cases cutoff 5 reduced total credits from 988,849 at cutoff 7 to 967,329. Peak fell from 3,050 to 2,959. However the fixed reuse control beat cutoff 5 (964,331 credits and peak 2,142) and also beat cutoff 4. All 121 repeats at cutoff 7 failed before signed refinement succeeded. This motivated D.

**D, order.** See ORDER.md, order_lock.json, order_seed.json and late26.py. On 256 further streams, 1,024 queries, the late reader paid 905,907 credits vs fixed 1,029,792, reuse 966,981 and joint 992,141. Its peak was 2,083 vs 2,651, 2,160 and 3,015. All four readers returned identical words, 867 root deliveries and 157 refinements apiece. The new order used 3,169 divisions vs 3,478 for joint. Every one of the 128 repeated full-degree gates was avoided. Visits agreed for each query, 2,280 total per method. The independent referee covered 24,260 scalar endpoint pairs and 155,264 box corners. All four families saved credits vs reuse. The strongest negative is that 158 of the 1,024 requests cost more than fixed. No standalone speed claim.

The same meter and limits apply to D. The old compact predicate, signed scan, interval scaling, positivity and tiny checks are reused unchanged. Only the refinement order differs. After an unsuccessful short gate without exclusion, late tightens just the signed intervals first and rescales them exactly to the live mass scale. On failure it completes the mass loop and tests the original detail box. When needed it retains one final independent degree-18 root check. There are still at most four gates, two polynomial passes, one shard read and one mass loop over retained counts. There is no guarantee that a successful early degree-18 retry would cost more than opening those shards. Future tests should deliberately seek this case.

**Separate retrospective work.** order/fresh, order/balanced and order/ridge files repeat D methods on earlier cases. The late reader saved 8.13731%, 4.36646% and 11.64627% vs fixed in those retrospective tests. It preserved every joint word and visit count. On the balanced bridge and threeway designs, joint vs fixed saved 4.19% and 4.81% on designed contacts, then 3.75% and 4.82% on the remaining queries, respectively. The changed balanced vector is preserved by late.

Lantern_v26_Comparisons.csv marks each experiment's status. NA denotes a column outside that export. D uses the original name joint for cutoff 7. C calls it joint7. Per-query words, hashes and operation counters remain in ridge/ledger.csv and order/order.csv. No host clocks were used as outcomes for these stress tests. The order.py --all command rechecks the original D draw followed by its three post-hoc runs.

## Lineage and operating state

Parent [Astra v2.5](private-source-omitted), SHA-256 959df98441af3342315e6837b093056bb29c165f3876e15c678d37227f5acb21. This package includes the needed scalar and confirmation components and both of their input ZIPs. This is distinct from the seven-bin anchor research with similar version numbering. Real V72 remains HOLD. Archived 407 is quarantined and #426 stays paused. The historical 15 fallback records and unrelated blind labels were outside this experiment.

