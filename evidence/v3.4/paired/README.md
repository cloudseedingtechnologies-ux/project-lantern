# EE3.4 • Paired computation and signed decision storage

Run from this directory with standard-library CPython 3.12.16, the original runtime.

    python3 -IBS replay.py
    python3 -IBS audit.py

Each release check is read-only. The first regenerates the draw, numerical meter, two integer references, 96 complete grids and costs byte for byte. The second checks all 768 segmented lane prices from the other end, tests decision separation and recomputes medians from the original sample file. A new timing run can use `python3 -IBS times.py` with stdout redirected to a fresh file outside the kit.

## Result

There were 3,036 deliveries and 36 strict exclusions on 96 fresh physical inputs, each with 32 signed queries. No holds, lost deliveries, changed words or disagreements occurred. Each of 12,288 signed nearest BF16 words passed both readers. Strict exclusions retain diagnostic words only. Seven different four-word tuples occur with both verdicts across the panel. See audit.json for the exact paired stream names and queries. All 28 controlled decision changes survived decoding as distinct records. All 768 source or method substitutions and 384 one-bit mutations failed the pinned receiver checks.

| Sealing policy | Cold numerical credits | Input + public + online reads | Better setups |
|---|---:|---:|---:|
| EagerReuse | 11,504,654 | 3,661,120 B | 27 |
| DuetLocal | 9,605,281 | 3,661,120 B | 69 |

| Full-grid format | Stored bytes | Additional lane candidates | EagerReuse CPU ms | DuetLocal CPU ms |
|---|---:|---:|---:|---:|
| Flat | 30,336 | 0 | 544.85 | 559.46 |
| v3.3 uniform block selector | 16,681 | 0 | 515.16 | 606.56 |
| + aligned dyadic lane splits | 16,260 | 24,192 | 556.16 | 604.34 |
| + unrestricted lane splits | 15,889 | 202,752 | 575.30 | 647.20 |

DuetLocal saved 16.51% of numerical credits. In the four rotated runs EagerReuse with uniform selection had the lowest cohort median CPU. Unrestricted segmentation saved another 792 bytes versus uniform (4.75%), at twice the median DuetLocal export CPU (109.00 vs 54.48 ms). Picking the aligned variant instead costs 371 more stored bytes while avoiding 178,560 segment candidates. The unrestricted and aligned arms each compare against uniform and flat. The unrestricted implementation computes its own optimum directly, so it does not need to run the aligned algorithm first.

## Exact contract and provenance

For 2,048 rows with scalar key k and four-lane value ticks v, use exp(qk/512) and v/128. All ticks lie in [−128,128], q is a nonzero integer from −16 to 16. For exact numerator N, denominator D > 0 and nearest-even BF16 vector z the inclusive test is 100 ‖N−Dz‖² ≤ ‖N‖². Nearest in each coordinate minimizes squared distance over the product grid. A strict failure excludes every BF16 answer. oracle.py uses negative-exponent alternating bounds. second.py uses positive-exponent Horner enclosures plus the completed square and verifies both faces of each rounding cell. Its bounds also check each archived center ±2 ticks in its recorded precision. No epsilon or nonzero floor was introduced.

The original EE3.3 archive e3d17360416508ed9b67b25610c9f10b15d00557686ae320de7b07554578e509 supplied the known generator, signed diagnostic, two references, flat and delta formats, length fold and archived Desktop sources in src. The latter come from Duet 0dd0db7223b8dccfe799fc3117259ba493f68b930ab5bbe2f1b5a59383a80c66. The local PLAN.md and source hashes precede the single OS seed. There is no independent timestamp. No physical collisions occurred against the union of 2,288 prior input hashes checked. Only 93 distinct signed decision grids occur here. Eighty-four streams represent new normalized signed response functions relative to EE3.2, EE3.3 and development seed zero. Eighty distinct new classes remain after selecting their first representative. These gave 2,533 deliveries and 27 exclusions with 13,179 B unrestricted versus 13,894 B uniform and 25,280 B flat. The normalized comparison permits lane permutations, independent lane sign changes and key reflection. Equality at X=2³¹ tests formal rational-function equality here because every cross-product difference coefficient has magnitude at most 2³⁰. Reduction from the constant coefficient upward determines every digit. No statistical independence follows.

## Format

The order is −16,…,−1,+1,…,+16. Every stream has a 44-byte header including a source/method/augmented-packet binding and a 32-bit strict exclusion mask, plus a 32-byte expected root. The v3.3 uniform rule chooses among flat and indexed widths 1,2,4,8,16,32, paying the same header and root. New per-lane segments use the inherited 15-bit signed code. For each contiguous run, a 24-bit header stores n−1, residual width k and initial code. Remaining entries are zigzag differences, or literal code if k=15. Segment size is 3+ceil((n−1)k/8). The optimum for a prefix ending at j is the minimum over each allowed last split i of optimum(i) plus segment cost(i,j). Every cover has such a final segment, proving optimality inside this grammar by induction. The two arms vary which last splits are allowed. A contiguous full scan decodes all four lanes without a lane index. This result does not establish random lookup cost. The 96 sequential frames in frames.bin include an additional two-byte length prefix each, for 16,081 B total. The stored root requires a separately trusted release manifest. A received frame cannot establish its own origin, original request order or elapsed time.

## Costs and limits

The 1,316-credit public startup is charged once per cohort. A 1,328 B public step image, 122,176 B of public reads, one 20,480 B source per stream and one 512 B read per query are tracked separately from setup scratch and frame I/O. Both arms write a 15,872 B augmented packet per stream (1,523,712 B total), including 3,084 diagnostic bytes in prior padding. The side lane is tapped from the same grouping sweep. Metered query work totaled 249,612 credits plus 2,110 diagnostic credits, at most 181 per call against 24,576. No extra diagnostic page scan was required. Zero online divisions does not describe setup work. Numerical tariffs follow the inherited meters and exclude hashes, structural movements, allocation, compression, validation and independent refereeing. DuetLocal also reports 146,892 scatter operations. The clock includes step regeneration, raw and packet hashing (3,489,792 B total hash input before frame work), actual online computations, selected encoding, full decode and associated hash checks. It excludes input generation, module imports, disk I/O, meters and offline referees. The four runs per arm reuse the same data. Shared CPU timings are descriptive.

The 10,624 B archive-service allowance elsewhere in this release does not cover this separate offline producer, its working state or Python process. These are synthetic scalar cases and full 32-query reuse. They imply no production, real model, GPU or latency guarantee.
