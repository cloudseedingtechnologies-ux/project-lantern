# Duet independent seal review

**Verdict** — The five candidate methods matched EagerReuse byte for byte on all 95 test packets. All 95 seal invoices agreed with a separate arithmetic count starting after the charged StrandGrid setup. Choose minimizes its dot calculation, but can spend more on the complete seal. A matching packet does not establish which original raw stream produced it.

## Replay and scope

From the directory containing this README, with the sibling project sources listed by digest in receipt.json, run

    sha256sum -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

Use a shell with pipefail if available. The checker uses only Python standard-library modules and the bundled subject and reference sources. It reads no panels and writes no files. Two isolated CPU runs in the Cloud workspace using CPython 3.12.14 and 3.13.5 on logical CPU 3 at nice 19 yielded identical receipts. This is a deterministic, targeted development audit. There is no random seed, elapsed-time claim or general model qualification.

Each of 19 synthetic streams contains 2,048 signed five-field rows. All 32 nonzero signed ticks are tested. The independent low and high dot arithmetic uses dense scalar sums from the fixtures. Exponential floor enclosures and the final BF16 word and relative-error oracle come from the existing Demand physical reader. The checker reconstructs the 63-byte signed fields, mask, stage, order and padding, compares with EagerReuse, and checks all candidates including the instrumented execution. It invokes the actual pre-existing setup and online gate. Independence of numerical seal credits begins **after** count.setup(raw,reader.TABLE), including a separate check of masks, link count and direct dot price. Online accounting is checked for agreement, exact-cap replay and two denials per call, without repricing the inherited gate.

- 608 reference verdicts, 600 YES and 8 IMPOSSIBLE. All five methods matched all 3,040 comparisons, including all delivered BF16 bits. There were 128 exact midpoint coordinates and 23 delivered negative zeros across the 608 addresses.
- 3,040 exact-cap repeats succeeded, and 6,080 shorter caps returned HOLD with no words. Seventeen input, table, packet and domain changes were rejected.
- The two one-mark fixtures need high arithmetic for opposite signs alone. Other marked fixtures exercise required endpoints 13 then 256, 256 then 13, 16 then 256 and 256 then 16. Both midpoint and signed-zero refinements require 175 then 256. Generation counts are cumulative, while needed records the minimum prefix by sign.
- Distinct inputs only-center and one-side are deliberately identical in response. A separately checked raw digest is required for provenance, even when the packet is re-sealed and verified.
- Observed maximum seal result and multiplier magnitudes were 980 and 346 bits. The power audit separately checks all 8,224 signed low entries and 4,112 nonnegative high recurrence entries, including shortening and extending views and ensuring reversal leaves the shared state intact.

## Algebra and integer widths

Let p,n be the five-field aggregate rows at +k,−k and u,v the corresponding Q250 weights for the positive tick. For each lane form E = sum (p+n)(u+v), O = sum (p−n)(u−v), C = 2·2^250 times the center coefficient. Then E+C+O and E+C−O are exactly twice the direct dots at positive and negative ticks. Right shift by one is exact even on negative entries. Each linked lane is a constant rational multiple of a direct lane over all keys, including wide rows. Its decoder's multiplication followed by integer division therefore has zero remainder, including on signed high and low limb sums separately.

The direct public table, local balanced schedule and EagerReuse linear recurrence were all checked against exact integer floors from upper and lower Taylor enclosures. For sparse local inputs each requested magnitude has the same deterministic ancestors as in the full schedule. Reversal swaps sign without changing values. EagerReuse carries a common factor of two in its low denominator and numerators. Quotients, marks and contacts survive this scaling, since for integer g the condition g ≤ floor(D/2^r) is equivalent to 2g ≤ floor(2D/2^r). At a zero gap the constant-lane flag is equivalent to checking the same ratio on every populated row. No tie direction depends on which sign ran first.

For a magnitude j define B = 2^328, L = B², I = floor(L exp(j/512)), W₀ = L, Wᵢ₊₁ = floor(Wᵢ I/L). Writing W = hB+l and I = uB+v gives exactly hu + floor((hv+lu+floor(lv/B))/B) for the next W. EagerReuse's first step is I. The weight of key k is W at index 128+k or 128−k. For either sign, any omitted higher index multiplies an absent row. Extending an existing prefix never changes an earlier word. Reversing a view leaves the original prefix intact. Thus the direct high sums and all signed floor divisions agree. The split quotient for signed N equals floor(2^624 N/D) by Euclidean division at the 312-bit split.

The following bounds cover the restricted scalar seal.

- Total absolute input coefficient per lane is at most 2^18. Parity sums and differences have the same bound separately. The largest paired weight is less than 56·2^250 < 2^256 since exp(4)<55. A grouped subtotal over 128 magnitudes is below 2^263. The center is included once with factor 2·2^250. Both E+C and O have absolute value below 2^274, and their sum and difference below 2^275. Pair sums require the full unsigned 256 bits.
- Since Wᵢ ≤ L exp(8) < 2^668, upper and lower unsigned limbs fit in 340 and 328 bits. The five high sums have magnitudes below 2^686 and the count denominator below 2^679. Limb dot products before links are below 2^358. The link factor uses a regular row of magnitude below 2^15. In precise division the first quotient has magnitude ≤ 2^319, because |N| ≤ 128D. Its products use split denominator limbs. The shifted numerator is below 2^998 and shifted remainder below 2^991. The midpoint multiplier t < 2^134 likewise uses split limbs. All multiplier inputs stay within 511 bits and scalar results within 1,023 bits.
- For packet storage in marked mode, compare both approximations to the true target in units of 2^-133. Low weight errors are below one Q250 integer unit and the integer denominator exceeds 2^255. Perturbing a weighted ratio changes it by at most (2^18+128·2^11) divided by the approximate denominator, times the largest weight error. Multiply by 2^126 for the target units. This gives low error below 2^-110. On the high path the shifted weight error is bounded by 2i exp(8) < 2^21 by iterating both rounding errors. Its denominator is at least 2^667, giving error below 2^-501 in target units. The mark limits the low magnitude to less than 16, so final marked fields have magnitude below 17·2^498, fitting 63 signed bytes. Ordinary fields easily fit by the ratio bound. These are width and equivalence arguments. The exact 10% outcome was tested by the separate enclosure oracle on these fixtures.

## Independent accounting

Use M for occupied nonzero magnitudes and A for the number of distinct balanced schedule outputs ≥2, including requested ones. One direct dot costs T, with one credit per direct term and two per distinct coefficient group. Wide rows are separate singletons including zeros. A rational link costs ten instead. For parity use U nonzero terms and G coefficient groups across ten lanes. Let H count groups of multiplicity ≥2 across direct and parity lanes combined.

    P = 2M + 25 + U + 2G
    preparation = 20M + 5 + U + G
    selection = 56 + 2H

The 25 covers adding center, two signed combinations and two shifts per lane. Preparation covers forming the pairs and center, zero tests, grouping and singleton tests. The selection tariff scans all fifteen lane directories plus repeated groups. Radix work adds 3U scatter operations separately whenever parity is prepared. It is excluded from numerical credits. In active streams the exact seal differences in credits are

    Parity    − Duet = preparation − 16(2T − P)
    Choose    − Duet = preparation + selection − 16 max(0,2T − P)
    DuetLocal − Duet = 366 + 226A − 31M
    Solo      − Duet = 16(16+4M) + sum_j [6 + 37(min(end+,end−)−1)]

The final sum uses only ticks j where both signs need high arithmetic. Each end is at least one. Duet spends 14+4M low public credits per tick. Local planning costs M+254+2A, then 21+14A+2M per tick. A shared high request costs 2T plus the join arithmetic, three prefix controls, six on first use and 37 per new recurrence step after the seed. The checker evaluates all remaining mark, division, sign, contact and width charges directly. An all-zero mask bypasses these terms with one core credit. Initializing a fresh local session saves 15,300 credits once relative to the public grid.

| Fixture | 2T | P | Parity − Duet | Choose − Duet |
|---|---:|---:|---:|---:|
| tie-price | 44 | 44 | +55 | +113 |
| prepare-reversal | 58 | 57 | +49 | +117 |
| choice-reversal | 42 | 39 | −15 | +41 |
| choice-win | 42 | 36 | −65 | −9 |

A future selector could skip parity preparation when M>0 and 16(2T−3M−27) ≤ 21M+6. Each magnitude supplies a nonzero even count, so U≥M and G≥1 imply P≥3M+27 and preparation≥21M+6. This is a sufficient skip condition only. Retrieving T and testing the condition would need their own charges. The current implementation is unchanged.

## Packed scratch design

This is a constructive layout estimate for a compact implementation, excluding input and public initialization. Python heap use and timing are unmeasured. Retain the original unpadded StrandGrid directory and read groups via offsets, including wide singleton references. A safe upper bound is 13+128+9·20+5·9+256·14 = 3,950 bytes. A repeated group costs no more than its separate singleton codes. Allow 6,440 bytes for ten parity lanes of up to 128 terms with three signed coefficient bytes, one site, one boundary marker and four header bytes per lane. Reserve 1,028 bytes for two index views, 96 independent 128-byte arithmetic slots and 2,048 bytes for small metadata including the public step, rank directory, lane offsets, flags, magnitude and schedule controls. This totals 25,754 bytes before phase-local arrays.

| Stage | Reusable bytes | Scratch including common space |
|---|---:|---:|
| Prepare rows and parity, two radix buffers plus bins | 4,112 + 3,840 + 4,096 | 37,802 |
| Low, larger of grid parity and two local banks plus positions and plan | max(16,480, 18,406) | 44,160 |
| Shared high, 257 pairs of 43 and 41 bytes | 21,588 | 47,342 |

Retire low arrays after both five-lane dots and before any high request. Pad by index views and reverse the views. Only one prefix is live, even when both signs refine. The resulting 47,342-byte scratch estimate plus 15,872 output bytes gives 63,214 bytes. This is an upper bound for the proposed schedule, without claiming a minimum or a built native allocator.

## Review history

An initial development meter could not compile the original conditional and list-concatenation forms. The author corrected them before this receipt. The final source digests are recorded. During checker development a tuple/list comparison falsely rejected matching EagerReuse power values. Normalizing container types fixed that comparison. No mismatch remained on replay. The controls and arithmetic are scoped to the bounded scalar benchmark. They confer no deployment or throughput status.
