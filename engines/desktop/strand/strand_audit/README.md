# Independent audit of Strand packets and charges

**Local and Strand preserve the Branch102 result and use at most as many online credits, summary records and public bytes under the specified numerical tariff.** Both pay additional preparation work. StrandGrid has two genuine record regressions, each of one 512-byte visit. The controls below exercise both.

## Replay

Use the verified release with sibling strand7, fold7 and demand6 directories. From this directory

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

The new test script constructs all 22 physical inputs independently of the sealed challenges. It calls the released readers and meters as test subjects and the Demand physical interval oracle for ground truth. Its packet parser, column reconstruction, plan derivation, operation counts, finite capacity bounds and minimum power recurrence are separate code. It makes no network calls. On Codex Cloud Debian 13 x86-64, one low-priority CPU produced identical receipts with CPython 3.12.14 and 3.13.5. These are synthetic controls, outside any primary test set.

## Observations

Across 704 distinct requests, 702 have a verified signed nearest BF16 answer within the inclusive 10% limit and two admit no BF16 answer. The three arms exactly matched all 704 Branch102 boxes, stages, verdicts and signed outputs. This included four marked and two refined queries. All 66 setup bills and all 2,112 online differences agreed with separate arithmetic counts. Each receipt entry identifies the generated raw data and packet by SHA-256. The query digest covers the ordered rows [tick, outcome, delivered words, credits, records, credit saving, record saving, stage] using compact JSON.

| Arm | Lower online cost | Equal online cost | Extra summary visits |
|---|---:|---:|---:|
| Local | 448 | 256 | 0 |
| Strand | 480 | 224 | 0 |
| StrandGrid | 672 | 32 | 64 |

All 132 exact-budget checks succeeded. All 264 denial controls withheld every word. The parser and authenticated client rejected twelve deliberately changed inputs or packet fields. The archived-packet check requires a fresh seal against the physical original. These tests do not validate untrusted standalone packets.

The 511- and 512-byte attempts fit a single record. The 513- and 518-byte attempts fell back to the 508-byte Branch packet. In another case a verified integer link reduced 518 to 433 bytes and avoided the fallback. Both Local and Strand accepted the exact 4,096-byte limit. They replaced 4,097- and 4,139-byte proposals by the original 3,988-byte packet. All nine failed layout attempts retained their setup charge.

## Exact packet peaks

The following are logical payloads before padding.

| Representation | Proved maximum bytes | Attaining fixture |
|---|---:|---|
| Branch102 | 4,013 | max-grid |
| Initial Local or Strand temporary | 4,229 | max-grid |
| Tagged Local or Strand proposal | 4,139 | max-attempt |
| Selected Local or Strand packet | 4,096 | fits-last-byte |
| StrandGrid | 3,595 | max-grid |

Let J be the occupied key count and W the number of wide rows. Each of these rows is an endpoint at +128 or a key with at least 256 tokens. Hence W ≤ 8, since eight heavy keys already use the entire stream. For R = J−W ordinary keys, let m be the sum, over distinct ordinary counts, of their frequencies capped at two. The count lane uses exactly R+m bytes. A singleton takes two bytes and a group of frequency f ≥ 2 takes f+2. Each regular signed lane costs at most 3R bytes. A link can only replace eight or more occupied ordinary entries, which already cost at least 11 bytes before the four-byte header. It never increases this bound.

The m representatives use each positive count at most twice. Above one row per key they consume at least the first m entries of 0,0,1,1,2,2,… in total, or floor((m−1)²/4). An upper allowance is D = 2,048−J−255 max(0,W−1). Thus m ≤ min(R,1+isqrt(4D+3)). Including five headers, ordinary data, 20-byte wide rows and the common 13-byte header gives a bound of 33+13J+7W+m before schedules. The temporary adds up to 3×254 bytes, StrandGrid up to min(128,J).

The tagged proposal adds two prefix bytes. Each sign contributes at most 116 explicit triples. For the gap schedule every nonempty suffix has already removed powers 2 through 11 and omitted at least one target. For the balanced schedule the same count applies if at least ten powers were removed. Otherwise a missing magnitude t between 2 and 11 means none of 8t−7 through 8t+7 can occur. Each would reach t after three recursive balanced splits. This removes at least 15 of the 127 possible nodes. Any nonempty suffix also requires an unoccupied signed key. Both signs therefore contribute at most 116 min(2,257−J) triples. The checker maximizes each expression over J,W. Physical controls attain the bounds.

Branch has at least max(0,J−3) triples, since only −1, 0 and +1 are roots. Grouping the capacity calculation by the minimum possible Branch record count 1 through 8 gives StrandGrid bounds of 561, 1,039, 1,502, 1,961, 2,389, 2,804, 3,232 and 3,595 bytes. Thus only a 1 to 2 or 2 to 3 increase is possible. Both occur on the synthetic controls grid-cross-1 and grid-cross-2. Their respective Branch, Strand and StrandGrid payloads are 503, 483, 513 and 1,019, 963, 1,026 bytes. For Local and Strand, the page-capacity selector rules out every such increase. A complete zero mask needs just the first record.

## Powers, signed links and arithmetic

A normal key is at most index 255 and its count is below 256. Its lane magnitudes are at most 32,640. A group count minus one fits a byte even for all 256 normal indices. A wide aggregate has magnitude at most 262,144. For a link j to an earlier direct column i, cross multiplication checks b v_j = a v_i at every key including wide rows, with nonzero b. Any exact weighted sum obeys the same identity. Signed floor division by b is exact, including when b is negative. This works independently on the two limbs of the high computation. A wide-row disagreement in signed-link-9 suppresses a link that would otherwise look valid.

An upper limb of a high weight is below 2^340. The coefficient absolute sum is at most 2^18. A direct component is below 2^358 and a new link product is below 2^373. Even a subtotal of 257 unweighted upper limbs is below 2^349. The new arithmetic is narrow under the 511-bit operand rule. The subsequent recombination, contact, gate and rounding use the same inputs and bounds as Branch102. The packed schedules only need increasing, same-sign parents. A decoded consecutive prefix can change discarded Q274 bits. For each query and sign, the checker minimizes the downward-rounded product over every split of every magnitude from 2 to 128. Monotonicity covers all same-sign trees. Every minimum gives the exact Q250 floor compared with the independent exponential intervals. All 4,096 nonzero positions pass.

Let C be the number of Branch products, A the number chosen across both signs, and T the compact price of one dot product over all five fields. Local and Strand have A ≤ C. A direct group of f entries costs f+2, at most 3f. Each verified link costs ten and replaces at least eight contributing sites. Thus T ≤ 15J. For an active compact query the low schedule saves 7(C−A) credits. In StrandGrid this term becomes 6+7C+J−4M, with M the number of occupied nonzero magnitudes. It is nonnegative since M ≤ C+1. All three save another 15J−T on the low dot products.

A high call saves twice that dot difference again. The first original transition costs 31 and every subsequent one 37 for all 16 steps, as checked by a separate wide-operand calculation. Starting with the known first power and stopping at the last occupied signed position e saves exactly 28+37(256−max(1,e)) after charging three extra loop operations. An all-zero bypass or a page fallback has zero net online change. The tariff treats fixed field extraction, format tags, indexing and control as structural. These statements do not imply lower total cost after setup, faster execution or equal public traffic for StrandGrid.

The preliminary receipt writer once used the same name for a bounds function and an interval variable. This stopped printing after the checks. The corrected writer and additional grid checks were rerun in both Python versions. No candidate was changed.
