# Disclosing the batch length before choosing an Orbit or Split reader

Lantern Desktop, bounded planar attention, private retrospective study v1.0.0. Frozen Orbit v1 readers and 125 older synthetic streams only. All calibration and counterexample selection used this same development set. No unseen data were opened. Keep real V72 on HOLD, 407 isolated and #426 paused.

## Main result

Use the original eligibility test before admitting Orbit. When the caller discloses an integer number H of requests in [1,544], admit Orbit only if

    J ≤ 558
    11 J + 49 Pmax + 1706 ≤ 24576
    H J ≤ B + 544 M

Here J is the number of distinct key pairs, M is the smaller count of distinct x and distinct y coordinates, and Pmax is min(J, 1 + 16 max(x span, y span)). Select signed Split otherwise. Only key geometry and H enter the new rule. The caller never discloses which queries are coming. Unknown H falls outside this claim.

The initial intercept was B = 65,536. The simpler calibrated choice B = 54,400 reduces the last test to H J ≤ 544(M + 100). Both chose identical routes on the original batches. In the nested-prefix study the calibrated choice gave lower average excess reader cost, so it is my prospective recommendation for testing. Neither threshold affects any eligible reader choice through H = 64. Do not count identical policies at that horizon as evidence for the extra test.

A reason to use M comes from the frozen Quartz builder. Its second axis is the one with fewer occupied bins. Each extra bin entails 544 exponential lookups priced at 11 apiece plus five multiply-adds per address worth 15 more. The setup slope is thus 26 × 544 credits per bin, conditional on unchanged witness and extension costs. Orbit often spends about 24 to 26 credits per site per request here. The intercept is empirical. Values, cancellations, repeats and projected collisions affect actual prices.

## Price, signed words and opportunity costs

Every projected stream pays 7,122 bank credits separately. All Split routes receive the historical free startup convention. Read prices are bytes on the logical interface. They include preparation, all public and summary reads and all screening, and exclude writes and machine-specific cache effects. These are modeled costs throughout.

| All 125 original batches | Credits | Logical reads | Numeric differences | Extra sign differences |
|---|---:|---:|---:|---:|
| Original Split | 323,628,122 | 300,212,204 | 1,020 | 99 |
| Signed Split | 323,897,753 | 300,212,204 | 1,020 | 0 |
| Original Switch, startup per stream | 362,730,675 | 365,666,408 | 0 | 66 |
| Signed Switch, startup per stream | 362,859,573 | 365,666,408 | 0 | 0 |
| Disclosed H with signed Split | 303,960,561 | 293,376,614 | 0 | 0 |
| Same with prefix screening, B = 65,536 | 301,940,217 | 292,515,430 | 0 | 0 |
| Same with prefix screening, B = 54,400 | **301,822,193** | **292,474,470** | **0** | **0** |

The benchmark contains 61,499 distinct physical stream and address pairs. The calibrated policy retains the 59,381 deliveries and 2,118 strict exclusions in the Orbit reference ledger. Every chosen delivery matches the archived signed nearest vector. We directly replayed signed Split and matched the underlying original decisions and costs. We reused the locked raw-target verdicts and Orbit call records. The scripts here do not independently recompute the transcendental reference or replay the inner Orbit kernel. Use the parent Orbit archive for those tasks.

27 streams use Orbit for 9,273 calls, and 98 use signed Split for 52,226. The numerical switch alone would leave 67 wrong zero signs. The existing strict negative-zero proof costs 221,361 extra credits across those Split calls and corrects all 67. No decimal value changes from that sign adjustment. The base numerical condition is the exact inclusive 10% Euclidean test on delivered BF16 words, with zero requiring exact zero.

Relative to signed Split the calibrated policy saves 6.82% overall and 3.17% on the 113 complete 544-address sweeps alone. In that full-sweep subset it costs 297,275,662 against 307,021,181 but reads 289,218,760 bytes against 288,330,470, an increase of 0.31%. The remaining 12 shorter batches account for a disproportionate share of total savings. The new online arithmetic costs 32,334,470 in aggregate before preparation versus 11,494,700 for signed Split. A prepared Split index can be preferable for repeated queries.

Across the original batches a cost oracle choosing the cheaper eligible reader for each batch, paying Orbit setup only for selected Orbit streams and with a free routing decision, would spend 298,149,305. The calibrated policy made those same arm choices, yet paid 3,672,888 extra credits for routing. All 27 Orbit selections saved credits against signed Split. The other 98 cost more due to selection work. Do not interpret a batch total as 125 per-stream wins.

## Screening costs and early rejection

Reusing the two radix occupancy histograms costs 2 × 257 presence tests and that many additions. The 1,040-credit bill includes these, a minimum, two small products, addition, comparison and range checks. Pay the full 57,972 Orbit fee and 20,480 raw bytes whenever performing the detailed check, even if the packet is discarded. Release the attempted summary before opening the full Split builder. Use Orbit's 171,665-byte logical allocation, 24,576 online credits and record limits unchanged.

The optional first check applies to H ≥ 512. On the first 384 rows let j be distinct key pairs and m the smaller marginal coordinate count. Every newly observed pair can raise the marginal minimum by at most one and repeated pairs cannot raise it. Therefore J − M ≥ j − m. Since H ≤ 544 and M ≤ 257,

    H J − 544 M = H(J − M) − (544 − H)M
                 ≥ H(j − m) − (544 − H)257.

If this lower bound is strictly greater than B, proceed directly to the signed Split builder. All other cases still pay the full detailed screen and reads. The strict inequality preserves the tie rule. The calibrated version makes 113 probes, 61 of which safely skip the detailed screen. Release scratch before either seal. Input ordering affects this saving and has no effect on the eventual rule.

Charge 4 credits per stream to enable the check, then 31 × 384 + 1,024 = 12,928 extra credits and six 512-byte reads for each probe. The 384 active rows occupy 2,688 bytes. Scratch needs 259 words of 256 bits and two 257-byte flags, 8,802 bytes before local registers. Clearing 773 fields and a fixed number of support tests, comparisons and products fit the 1,024 allowance. Per row, reserve 13 field operations, three for the key index, three for word and bit addressing, two for testing membership, two for setting the bit and advancing j, up to six for marginal tests, flags and increments, leaving two credits. No query touches those counters. The price is a conservative analytical allowance, independent of CPython container overhead. It assumes the same compact numerical tariff and structural field addressing as Orbit.

## Ways this policy fails

* On past044, sort the 544 addresses by (|a|+|b|,a,b). For H = 256, the inner 256 cost 1,944,973 on Orbit and 2,097,631 on signed Split. The outer 256 cost 3,004,835 and 2,090,617 respectively. Both use precisely the same input, J = 312 and M = 8. Both rules choose Split. The cheaper arm thus depends on a fact unavailable to the selector. The two comparisons omit screening on both sides. Fourteen eligible streams gave opposite winners on these two radial sets.
* If H is forecast as 64 while 544 requests arrive, the initial rule would cost 358,443,090 versus 307,021,181 on the full-sweep subset. This is a 16.75% overrun. Use a credible declared count and test sensitivity to systematic forecast errors.
* We evaluated 27 intercepts on 544 nested prefixes of the same 113 prior grids. This creates no new independent streams. At B = 54,400, over all 61,472 nested stream-prefix comparisons, 243 picked an expensive Orbit and 419 picked an expensive Split. The largest single-horizon excess against free selection before screening was 666,954 credits on the 113-stream panel at H = 318. The mean was 42,766,063 / 544, versus 240,865,704 / 544 at 65,536. The full analysis preserves every candidate tested in sensitivity.py. No signed nearest losses arose on those prefixes for the two proposed intercepts. Reducing the intercept to 32,768 restores the 1,020 numerical differences on the original batches.
* A new reader may have a different setup slope, different screening support and a different query tariff. Recheck both rules before moving the intercept. No guarantee of nearestness follows from the routing inequality alone. No claim covers real deployment, universal savings or machine throughput.

## Replay

Use a single CPU with Python 3.12 or 3.13 and the standard library including lzma. Compare the manifest digest with an independently supplied copy. From this directory, without generating new files, run

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS selftest.py
    python3 -IBS study.py | cmp - results.json
    python3 -IBS sensitivity.py | cmp - sensitivity.json
    python3 -IBS crosscheck.py | cmp - crosscheck.json

For a deeper replay set ORBIT to the verified Orbit archive root containing orbit9, orbit_split, delivery9 and records. The private development directory with work/oarc0 through work/oarc2 is also supported. Run

    python3 -IBS collect.py "$ORBIT" | cmp - events.json.xz
    python3 -IBS exercise.py "$ORBIT" | cmp - dispatch.json
    python3 -IBS exercise100.py "$ORBIT" | cmp - dispatch100.json

The collector verifies pinned input receipts and source files, binds all canonical wires and query keys, rebuilds each Split packet and regenerates charged sign decisions. events.json.xz contains individual arrays ordered by the original call ordinal. Each has signed query a,b, delivery bit, Split query credits, Split query bytes, Split discrepancy class, sign correction cost and remaining discrepancy class. Eligible streams then include Orbit credits, bytes and discrepancy class. Zero means exact signed match or an agreed strict exclusion, one numerical deviation, two sign deviation. The selector consumes none of the address fields. exercise.py and exercise100.py reconstruct and validate the routed packet hashes and billed reads. crosscheck.py checks both dispatch ledgers, the closed-form sums and the early witness at every integer horizon. Two earlier selector drafts are kept as plain text for provenance and excluded from execution.

Constellation Crew research for Cloud Seeder, with Astra and Cobalt / Neon acknowledged for the upstream cancellation and staged-reader work. This analysis was performed in Codex Cloud on one low-priority CPU. No external communication or changes to installed skills, jobs or hardware.
