# Independent Horizon review

This is an offline, synthetic CPU audit for the bounded planar attention study. The controls are designed to reveal discrepancies. Their frequency does not estimate behavior in a workload. A correct result at 10% can still miss the nearest BF16 vector or its zero signs. The ambiguity mask matters.

## Critical pricing finding

**The frozen dual-pass reserves can fail.** The initial 47 controls happened to fit and the first envelope scan checked the declared dispatch constants. The parent study then found a failing historical address. Independent stress reproduced the problem on both two-pass routes, including full-budget refusals. Projection had been discounted twice. Use the corrected slopes and separate follow-up evidence below before adopting this reader.

## Reproduce

From this directory inside the verified project, use one available logical CPU. All numerical scripts use the Python standard library. The paths in audit.py bind the six core Horizon files, their Orbit and Demand dependencies and the independent 77th-order fixture. The later extension also pins tensor.py. No external data or installation is needed.

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS audit.py | cmp - receipt.json
    python3 -IBS dual.py | cmp - dual.json
    python3 -IBS tensor_audit.py | cmp - tensor.json
    python3 -IBS reserve.py | cmp - reserve.json

The first file preserves the initial four-degree comparison. The second exercises two-stage projected ties. The third repeats the same physical controls as the first using the larger moment search and adds two transposed controls. The fourth script independently tests the corrected reserve constants using additional physical wires. Keep their populations separate. The original local checks ran on Codex Cloud under CPython 3.12.14 and 3.13.5, at low priority with affinity to logical CPU 3.

## Primary audit

Every mode returned 42 accurate vectors and 5 strict exclusions on the same 47 addresses from 32 distinct wires. The independent physical calculation accepted all 210 deliveries and agreed with all 25 repeated exclusions. It found no silent signed-nearest mismatch under the stated mask. In the table, numeric and sign-only differences are disjoint subsets of the flagged deliveries.

| Reader | Uncertain rounding | Numeric | Additional sign only |
|---|---:|---:|---:|
| Light | 23 | 2 | 2 |
| Mono | 23 | 3 | 8 |
| Plain | 23 | 3 | 8 |
| Lift | 22 | 3 | 8 |
| Ray | 10 | 2 | 3 |

Light happens to guess more nearest words on these specially selected contacts, despite its wider error bounds. Ambiguity remains meaningful even when the guess is correct. Ray here means the original moment.add and repair.ask combination. All 47 exact-cap replays matched. All 94 shortened attempts withheld results and intermediate stages. Eleven invalid inputs were rejected. Eighteen additional probes straddled the 10% arithmetic boundary and gave six passes, six exclusions and six overlaps. They are gate tests, without a realizability claim.

### What the folded control demonstrates

The inherited integer residual polynomial is the product of 77 terms 1 − T^k, of which 15 have k divisible by 4. For the signed midpoint case, set s = 15x + y from the original control. Replace the two keys by floor((s + 128)/4) and (s + 128) mod 4 − 128. Query (4,1) preserves every score. The true residual is negative at positive query scale. The reverse direction gives a positive residual.

For each residue class the carry-free factors with steps divisible by four contribute a common factor (1 − X)^15 to the polynomial in the first coordinate. Translation of scores can relabel residue classes or shift polynomial degrees. Every joint moment of total degree less than 15 therefore vanishes. The initial four-degree search finds no candidate. At starting score −638 the medium retained residual is +48, giving 3f01 where 3f00 is nearest. At −630 the reversed query fails instead. Both remain accurate. Test the otherwise omitted (4,1) direction directly and the original factor routine discovers the order-77 witness in 176,469 additional preparation credits on the first midpoint case.

The five cliff fixtures give a stronger control. They have identical key counts and the same projected data for the two tested queries. Rearrange six ballast rows on a single score line. Their added signed polynomial is a monomial times (1 − X Y^−4)^d in one lane and its negative in the next. The new leading directional form is proportional to (a − 4b)^d, with d from one to five. The projected numerator and denominator at (4,1) remain identical. For d up to four, Ray detects both sign relations. At d = 5, it delivers 3f00 0000 8000 0000 with mask 6, where the signed-nearest words are 3f00 8000 0000 0000. Its numerical value is unchanged. The fixture isolates the direction search. These folds and ballast variants are new controls derived from the same 77-factor source.

### Two precision stages

The four additional dual.py wires have nonconstant values at individual sites and fixed ratios after projection. All yield 3f00 bf02 0000 0000. At 239 projected scores the cross-product test proves exact proportionality in one stage. At 290 the second precision is F532. At 470 and 511 it is F348. The last three are correct words with conservative uncertainty on the two exact ties. All eight shortened replays withheld the answers.

## Follow-up on preparation and reserve failures

The separately pinned 32-degree search found the omitted lines on the same primary panel. It delivered 42 signed nearest vectors and excluded five, with no remaining ambiguity. Direct powers and primitive-direction enumeration agreed on 35 distinct residual profiles. Reverse polynomial division confirmed every completed sign proof.

The extra orientation control repeats one signed lane, alternating its sign in the other three lanes. Starting from the prior midpoint fixture at score −378, take s = 15x+y. Store the two keys as (s mod 3, floor(s/3)) and query (1,3). In a second wire transpose the keys and query. Counts and sums at every score agree.

| Key orientation | Preparation for signs | Completed proofs | Delivered at positive query | Mask |
|---|---:|---:|---|---:|
| Wide y support | 1,400,000 | 2 | 3f00 bf00 3f01 bf01 | 12 |
| Narrow y support | 1,141,738 | 4 | 3f00 bf00 3f00 bf00 | 0 |

The wider orientation exhausts its budget and retains only the first two verified proofs. Its last two coordinates miss nearest rounding and stay flagged. The nearest vector is the one in the second row. Both are accurate. The two negative queries agree numerically as well. Choose the smaller-support axis for grouping or reuse exactly related lanes only after pricing and testing those changes.

The separate reserve sweep contains 16 full-budget feasible requests. The frozen reader returned six, raised seven reserve exceptions and withheld three on price. Corrected dispatch in the independent in-memory diagnostic returned all 16 at their physical nearest words. This is a targeted stress result. It leaves the original reader intact.

| Sites | Scores | Original bound | Price needed | Original result | Diagnostic price |
|---:|---:|---:|---:|---|---:|
| 240 | 239 | 24,517 | 10,327 | Accurate | 19,403 |
| 308 | 307 | 24,497 | 24,503 | Exception | 18,234 |
| 309 | 308 | 24,567 | 24,578 | Denied | 18,290 |
| 409 | 408 | 18,527 | 19,588 | Exception | 19,588 |
| 559 | 559 | 24,560 | 26,372 | Denied | 15,315 |

The price-needed column uses a separate unrestricted diagnostic meter to measure the original sequence of operations. It never supplies a reader answer. The independent invoice checks those charges. The first row is an important cost reversal. A more conservative cross-check reserve can trigger a full second pass even when the original inexpensive proportionality proof would have worked. The 33-factor residual fixtures reuse the factor sequence attributed in orbit_checks with newly constructed physical rows.

## Limits

The referee assumes locally constructed, trusted seals. A named tuple and a matching-looking digest do not authenticate imported data. Rebuild from verified raw bytes before use. The review covers the bounded reader and its direct arithmetic. It does not measure the original Split comparator, the workload selector, native memory, hardware performance or real inference. ARM, other languages and other builds were not tested. See PROOF.md for the resource and enclosure reasoning.
