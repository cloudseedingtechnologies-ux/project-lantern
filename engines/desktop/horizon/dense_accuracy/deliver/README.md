# Facet • independent dense fallback study

This is a retrospective study of the existing two-dimensional synthetic problem. Read PROOF.md for compact and high-cell guarantees and SIGNS.md for the additional sign methods. The older panels informed this work. None is claimed as a new blind test. All runs here are offline CPU calculations in Codex Cloud, Debian 13, Intel Xeon Platinum 8573C, pinned to one logical CPU at low priority. The original receipts used CPython 3.12.14 with −IBS and the standard library. No model, throughput or physical memory claim follows. Real V72 remains on HOLD.

## What changed

A 15,872-byte packet retains separate numerical scales before shared numerator truncation can erase a small coordinate. The direct rounded-odd representation supports much sharper signed rounding proofs. The optional Horner and PairedSign methods spend additional numerical preparation work to locate unresolved contacts on the correct side of a zero or midpoint. Each stream is fully prepared from physical rows before any request is read.

Checked uses the prior MirrorLive preparation and Split proof, with the previous sign correction and explicit endpoint checks. Facet, Wide, Horner, PairedSign and Line below are dense readers evaluated in isolation. A planner may instead choose a grouped method. The receipts label as dense the addresses on which Horizon chose Checked before this experiment. They exclude any outer planner overhead. The selectors themselves are unchanged.

| Historical 61,499 addresses | Signed nearest proved | Numeric or sign differences | Credits including startup |
|---|---:|---:|---:|
| Checked | 21,170 | 1,020 | 221,694,213 |
| Facet | 58,429 | 0 | 205,912,639 |
| Wide | 59,381 | 0 | 205,814,339 |
| Horner | 59,381 | 0 | 205,815,291 |

All four gave 59,381 accurate deliveries and 2,118 strict exclusions, with no HOLD. Every newer method reduced total billed work on each of the 125 historical streams. Wide removed the 952 remaining saturation warnings on past038 and past039, changing no signed word.

On the 98 older streams actually sent to Checked, Wide kept all 51,068 accurate deliveries and 1,158 strict exclusions byte-for-byte, while increasing the number of deliveries fully proved signed nearest from 19,215 to 51,068. Total cost fell from 184,973,893 to 171,107,001 credits with the same billed reads. On the four main streams sent to Checked, 252 deliveries and four strict exclusions were unchanged. Fully proved signed nearest rose from 16 to 252. The total fell from 11,032,035 to 10,923,490 with identical logical reads.

| Method | Main signed proofs out of 1,519 | Main credits | Direction proofs out of 332 | Direction credits |
|---|---:|---:|---:|---:|
| Checked | 187 | 48,446,441 | 23 | 42,405,700 |
| Facet | 1,407 | 48,302,950 | 164 | 43,573,721 |
| Wide | 1,491 | 48,235,034 | 248 | 43,183,421 |
| Horner | 1,519 | 50,128,698 | 332 | 53,777,782 |
| PairedSign | 1,519 | 48,648,062 | 332 | 47,370,769 |
| Line diagnostic | 1,519 | 48,664,478 | 332 | 47,409,359 |

All versions kept the same accurate and strict classifications. The two panels contain 17 and four strict exclusions respectively. On directions alone, Facet and Wide gained 48 signed nearest deliveries versus Checked and lost 10. Their 25 remaining numerical differences and 23 sign-only differences were all flagged. They also had 12 flagged sign-only differences on the main panel. Horner, PairedSign and Line cleared these differences. Horner won total credits against Checked on 14 of 24 main streams and four of 42 direction streams. Incremental proof work can dominate a short batch.

The 5,440 control requests in controls.json and wc.json include 1,344 exact midpoint coordinates, 11,120 exact zeros, both high-cell paths and all 81 precision-tag combinations. Wide proved all 5,314 delivered vectors nearest and agreed on 126 strict exclusions. The original Facet control also exercised eight deliberate binding failures. The separate seam check spans 524,288 signed encodings and every possible nonzero high-cell count.

## Negative controls worth preserving

* On four constructed 2,048-site streams in challenge.json and pairchallenge.json, Checked has 13 numerical differences and Wide has six numerical plus three sign-only differences. Horner and PairedSign prove all 2,176 outputs nearest. Direct Horner adds 1,436,573 credits to Wide preparation, compared with 403,361 for PairedSign. The latter's full 8,584,155 credits still exceed Checked's 8,450,157.
* The first switchbacks.json stream has three sign changes along one direction. The remaining three streams each contain 1,610 distinct sites but carry only a line of nonzero signed values. Their 1,632 numerical deliveries stay accurate. Horner and PairedSign hit the separate extra setup ceiling with 242 and 216 flagged signed-zero differences respectively. The Line specialization proves every one of the 1,632 vectors nearest. Its extra work is specific to affine support and can be wasteful elsewhere. Keep it separate from the general method.
* A proof warning means that a signed nearest claim is unavailable. A refusal supplies no words. Every observed incorrect nearest word was warned. No unconditional guarantee of nearestness is claimed.

## Reproduction

Keep this directory at dense_accuracy/deliver within the parent tree. Verify the parent source inventory first. Required siblings are horizon_fix, orbit9, orbit_split/deliver, dense_design/deliver, demand6/charge_gate.py, delivery9/negative_zero.py and orbit_prior/deliver/taylor.py with their pinned parent dependencies. No source archive extraction or network is needed in a complete release tree.

From the project root the following command checks all local digests, regenerates six control receipts and compares their exact bytes. Use --only seams for a short smoke check.

    python3 -IBS dense_accuracy/deliver/replay.py

The optional full comparison needs the original main and direction ledgers followed by the three corrected historical shards in order. Supply the actual paths to these receipt directories if the parent release uses different names. Parent receipt hashes are part of the comparison.

    python3 -IBS dense_accuracy/deliver/replay.py --main work/hmain --angles work/hangles --history work/fpa0 work/fpa1 work/fpa2

To regenerate individual receipts compare standard output to the indicated file, with d=dense_accuracy/deliver. No command below writes to the release.

| Receipt | Command after python3 -IBS |
|---|---|
| phase1.json | $d/study.py work/hmain work/hangles |
| phase2.json | $d/study.py work/fpa0 work/fpa1 work/fpa2 |
| wide.json | $d/extra.py Wide work/hmain work/hangles work/fpa0 work/fpa1 work/fpa2 |
| horner.json | $d/extra.py Horner work/hmain work/hangles work/fpa0 work/fpa1 work/fpa2 |
| pairmain.json | $d/paired_trial.py work/hmain work/hangles |
| linemain.json | $d/line.py work/hmain work/hangles |
| controls.json | $d/controls.py |
| wc.json | $d/paired_trial.py controls Wide |
| seams.json | $d/seams.py |
| challenge.json | $d/challenge.py |
| pairchallenge.json | $d/paired_trial.py challenge |
| switchbacks.json | $d/switchbacks.py --line |

Add --rows to a ledger command to stream the ordered comparison to stdout and put the ordinary receipt on stderr. Each panel's rows digest covers its exact UTF-8 JSON-lines sequence. Each row contains stream ID, ordinal, a, b, feasibility, physical nearest, zero and tie masks, Checked decision, words, warning and price, then new decision, words, warning, mismatch mask, price, visits, route and zero mask. For every request the script rebuilds a physical Q1152 Taylor calculation independent of the candidate, cross-checks the inherited ledger and verifies every actual delivery. The exact debit, one credit short and zero cap are exercised on each proposed call. A shortened call must withhold all words.

Call facet.prepare, wide.make, facet_horner.prepare, paired_sign.prepare or line.prepare with the canonical physical bytes. Reconstruct the trusted plan with the corresponding receive routine and an independently preserved facet.pin record, then call facet_read.ask(plan,a,b,cap). Include plan.setup and plan.reads separately from query work and charge 91,033 startup credits for the public image once per independent stream in these comparisons. The additional Horner or PairedSign budget applies to setup. A quantitative performance comparison on hardware remains open.
