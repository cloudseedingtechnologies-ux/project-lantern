# Independent Fold resource and arithmetic review

**Fold stays within 14 summary records and 20,960 numerical credits per request.** Even the separate per-signed-key pricing rule gives an upper bound of 22,488. A dense constructed example needed 20,625 credits. Equal-coefficient grouping cannot increase the query bill in this model. Paying for the grouping before any queries can still lose overall.

The reader uses the finite scalar setup in the sibling fold7/PROTOCOL.md. These bounds concern correctly sealed physical inputs, 2,048 rows, 257 possible keys, four value lanes, nonzero query ticks ±1 through ±16 and inclusive 10% relative Euclidean error. They are logical bounds supported by integer-replayed checks, without a proof assistant. No throughput claim follows.

## Replay

Run inside this directory after checking the archive. Retain the sibling fold7, demand6 and demand_ceiling directories.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

No external packages, network, random draws or input panels are needed. On Codex Cloud Debian 13 CPU 4 at low priority, CPython 3.12.14 and 3.13.5 produced identical receipts. The script pins code before importing it. The independent observer and original high-precision fixtures in demand_ceiling provide the inherited gate checks. The Fold packet, front-end debit reconstruction, extra stress rows and direct target evaluation are new. No challenge generator, challenge input, hidden labels or measured result files were consulted.

## What was tested

* Sixteen constructed streams times q = −16, −1, +1, +16 give 64 requests. Grid, Sieve and Fold all matched the independently enclosed answer, Branch102 boxes and each other. All 192 full and 192 exactly funded calls passed. Every one of 984 deliberately underfunded calls withheld all words and remained within its cap. The recorded 27 negative controls cover public constants, packet fields and padding, source mismatch, route mismatch, invalid physical rows, queries and budgets.
* The verifier rebuilds every packet from physical sums. It sorts coefficients by their signed representation modulo 2^21, then copies singletons and repeated groups in stable order. The meter recomputation checks prices, every operation count, actual width peaks, attempts, result, route, pages and public load sizes. High powers are also computed with unrestricted products. The inherited numerical gate observer executes the original kernels separately from the ordered charge gate.
* A Taylor polynomial of order 184 with exact common denominator and twice the first omitted term as tail bound gives true Q656 exponential floors. The absolute argument is at most four, so all omitted ratios are less than one half. Negative arguments use reversed reciprocal endpoints. Direct per-key weights enclose the true signed sums and denominator by adding an uncertainty of less than one per nonzero key before applying the signed coefficients. Quotients are rounded outwards at 512 fractional bits in units of 2^−133. Binary search over the BF16 grid at both endpoints requires identical nearest signed words. Squared interval distances test the candidate vector and exclude every vector if the nearest fails. This is a separate, unrestricted offline check.
* The polynomial control uses a deterministic development search. With B given in pilots/construct.json, use A(X) = B(X) times the product of (X^(1+j mod 15) − 1) for 0 ≤ j <18, plus (X−1)^14. The added finite difference separates two equal coefficients. Put A's 257 distinct nonzero coefficients at keys −128 through 128 in each lane. The saved construction fits 2,048 rows and has 51 distinct counts. Both q = ±1 needed 20,625 Fold credits, returning four copies of 8006. A separate control places four times the thirteenth difference on keys −100 through −87 with mixed lane signs. At +1 it used 2,469 credits and at −1 it used 9,388. The 6,919 difference is exactly 187 additional transitions.
* The receipt includes every test row under details. Each checks tuple contains tick, credits, stage, result, hexadecimal words and count of short-budget tests. The ordering and cold sections hold additional synthetic stress witnesses for pricing, outside the 64 request count. Only one representative per cold cohort receives a direct fee check at +1. Every tick of every cold cohort is checked for the ordinary stage. Closed charge identities give the remaining totals.

The archived reader and Session interfaces re-create expected bytes before accepting an archived image. The internal meter takes previously authenticated images by contract. Calling it directly on untrusted bytes skips that binding. Ordinary physical completeness over the entire domain has not been claimed.

## Sharp setup, record and dot bounds

Let J count occupied signed keys including zero when present. Let N count occupied nonzero signed keys, M their distinct magnitudes and g the number of distinct positive counts. Write T for the number of nonzero entries in the five columns including counts, and G for the sum over columns of their distinct nonzero signed coefficients. A full mask skips the query arithmetic. For active calls the cost D of a single dot across all five columns is

| Method | D | Maximum | Setup maximum | Used bytes at most | Visits at most |
|---|---|---:|---:|---:|---:|
| Grid | 15J | 3,855 | 37,556 | 7,354 | 15 |
| Sieve | 3T | 3,855 | 38,841 | 7,354 | 15 |
| Fold | T + 2G | 3,461 | 39,390 | 7,010 | 14 |

A group of size r takes r−1 additions to sum the weights, one multiply costing two and one more addition. These operations remain narrow for both the low words and each high limb. Reordering these sums changes no exact integer total. Under Grid the counter instead charges even zero coefficients.

Positive counts force 2,048 ≥ J + g(g−1)/2, with the smallest distinct counts 1 through g. Let g*(J) denote the largest feasible g no greater than J. Thus G ≤ 4J+g, T ≤ 5J and T−G ≥ J−g. The maximum of 13J+2g*(J) over 1 through 257 is 3,461 at J = 257, g = 60. The full_dot witness attains it by making every lane sum nonzero and distinct within that lane.

Let t be the sum over distinct counts of the smaller of two and their multiplicity. The count section takes exactly 2J+2t bytes. A singleton takes four, and a repeated group takes four plus twice its multiplicity. To achieve t, the cheapest qualifying counts begin 1,1,2,2,3,3 and so on. This forces 2,048 ≥ J + floor((t−1)²/4). Each signed lane takes at most 6J bytes since a group of r≥2 takes 6+2r ≤6r. The 30-byte header and M magnitude bytes give Fold at most 30+min(J,128)+26J+2t, maximized at J = 257 and t = 85. The full_packet witness attains 7,010 with two copies each of counts 1 through 42, another 172 copies of 1 and a single 70. All four value columns have distinct nonzero sums. Grid and Sieve are bounded by 30+128+28×257, also attained.

The four masks and four proportionality tests cost at most 24J+24, including every flag update. Common setup pays 30,720 to validate and sum, 257 occupancy tests, J absolute values, 128 magnitude probes and two endpoint operations. Grid's maximum is attained by full_zero. Sieve adds 5J tests and reaches its maximum on the same input.

For Fold, add 5J tests, J+g for grouping counts and per-lane mask and grouping charges. Each lane costs at most 6J+max(6,g+4) for that last part.

1. An entirely zero lane pays 6J+6. A lane beginning with zero and having u>0 nonzeros breaks both checks by position J−u+1. Even with 2u grouping charges this is at most 6J+6.
2. A nonzero constant ratio pays one zero test, 5J proportionality work, three flag operations, J nonzero comparisons and g group classifications. This totals 6J+g+4.
3. A lane starting nonzero that fails proportionality at position p has at most g+J−p+1 distinct nonzero sums, since its prefix is proportional. Thus its charge is at most 1+5p+J+g+J−p+1 ≤6J+g+2.

Summing and maximizing over J gives 39,390, attained by full_proportional. Charging three further radix moves per live entry adds at most 3×1,285, giving 43,245, also attained. These setup totals are separate from the per-query budget.

## Full-budget query price

An active call pays 15+4M before the first dot. This covers the mask, absolute tick, sign, one 83-byte step, two 80-byte rank blocks and M public pairs of 64 bytes. Thus the table traffic is 243+64M bytes. Replacing the paired loads and rank blocks by two four-credit reads per signed nonzero key gives 7+8N instead. This sensitivity can actually cost less at very small N. A completely masked query uses one summary visit, no public loads and ten credits including the signed suffix.

The first mark costs nine, with three more if its first comparison passes. Write e for the final occupied position in query orientation and s = max(1,e). If a high walk is required it costs exactly

    19 + 37(s−1) + 2D + 2R

where R counts the five upper-limb dot outputs of absolute value at least 2^183. Two wide step splits, one maximum and two loop endpoint additions cost nine. Recombining five high-low pairs costs ten plus 2R since only the final add can be wide there. The 4,080 possible noninitial transitions for the sixteen magnitudes were checked, including their intermediate lower limbs of at least 307 bits. Four wide products and seven other wide operations cost 37. Initializing to the first step is exact. Reversing the occupied range preserves all requested terms. There is at most one high walk per call.

For the inherited computations see demand_ceiling/README.md. The marked correction and gate together cost at most 186+388. Ordinary correction, short gate and signed suffix cost at most 416+105 because a physically ordinary box cannot reach the long fallback. All three arms preserve these inputs. Substituting s≤256, R≤5, the appropriate D and the largest public bill gives

| Arm | Full ceiling | Per-signed-key sensitivity | Peak seen in this audit |
|---|---:|---:|---:|
| Grid | 22,142 | 23,670 | 21,993 |
| Sieve | 22,142 | 23,670 | 21,993 |
| Fold | 20,960 | 22,488 | 20,625 |

The ceiling is sufficient, with no claim that it is attained. All three fit 24,576. The high and low dot products remain narrow. A group adds at most nine bits to a 256-bit low weight or a 340- and 328-bit high pair. Coefficients fit 19 magnitude bits. Partial column sums are bounded by the sum of absolute physical contributions, with multiplier operands well below 511 bits. The original marked gate's 506-bit multiplier and 1,013-bit result ceilings still apply.

### Logical storage

The following separate packed phases fit 65,536 bytes of working storage.

* Public startup can cache 687 lower product pairs in 70 bytes each plus a 1,025-entry two-byte index map, a 956-triple six-byte plan, one step, one pair and 64 working slots of 128 bytes. This gives 64,215 bytes. Emit the directory into the public area directly, releasing grid construction arrays before caching powers. The public image occupies 65,072 bytes of 69,649 reserved.
* Sealing can retain two full 15,872-byte packets, 257 grouped rows of 24 bytes, two banks of 257 six-byte radix items, three 129-entry arrays of two-byte counters, 257 eight-byte descriptors, the 64 working slots and 7,354 bytes of payload in 59,372 bytes.
* A query can hold 7,680 record bytes, 7,354 bytes of fixed-field unpacking space, all 257 low and high powers at 32 and 84 bytes each, 160 directory bytes, a 64-byte pair, an 83-byte step, 64 working slots and a 514-byte key list in 53,859 bytes.

The reservation is 20,480 raw, 15,872 summary, 69,649 public, 65,536 work and 128 descriptor bytes. It totals 171,665. These are achievable logical layouts. Python objects, interpreter storage, audit work and temporary files lie outside that accounting. The 18,020-credit planning sensitivity refers to the constructive schedule in pair_audit. A literal numerical interpretation of the divisions in the separate Python grid builder would be a different tariff.

## When does grouping recover its setup bill?

Assume an active stream, full budgets and H requests. Each normal query uses one dot and each high query uses three. Define A = H + 2 times the high-query count. Exact savings of Fold relative to the named method are

    Sieve     2(T−G)A − T − G
    Grid      (15J−T−2G)A − 5J − T − G

Deduct another 3T under the radix sensitivity. The common public charges cancel. For a lower bound substitute A=H, T=5J and G=4J+g*(J), using T−G≥J−g*(J) for Sieve. This proves sufficient occupancy-only thresholds. The check builds maximally distinct counts and distinct nonzero signed sums at the last failing occupancy, then tests every query is ordinary. Those witnesses attain the lower bound. Thresholds below mean the smallest J such that every active stream of that occupancy or larger costs strictly less on Fold.

| H | Against Grid | Against Sieve | Grid with radix | Sieve with radix |
|---:|---:|---:|---:|---:|
| 1 | None | None | None | None |
| 4 | None | None | None | None |
| 8 | None | 151 | None | None |
| 16 | 114 | 91 | None | 248 |
| 32 | 82 | 75 | 116 | 101 |

Below a threshold many streams may still save substantial work. A complete zero mask leaves no dot work to recover extra setup.

## A cold guarantee against Branch102

Let C count Branch102 scheduled products, and B the number of negative keys. Grid saves 124+B+2C at seal, counting the Demand conservative negative indexing charge. Every active request saves 6+7C+J−4M before any high walk. This is at least three since C≥M−1, J≥M, and J=1 when M=0. The signed-load sensitivity instead gives 14+7C+J−8N≥0 since C≥N−2 and J≥N. Sieve and Fold can only improve the online savings. The skipped first high transition costs 31 in Branch102 because the lower limb of its starting power is zero. Accounting for three new loop and bound credits gives another 28+37(256−s) saved by each high walk, before any grouping benefit.

These are online and per-stream savings. To include expensive cold startup, consider a batch of 64 active streams. For each J, enumerate N in {J−1,J} no greater than 256 and M from ceil(N/2) through min(N,128). Use B≥N−M and C≥max(0,N−2,M−1). Combining with the previous lower bounds, the minimum per-stream savings of Fold before public startup is bounded below by

    124+B+2C − 14J − g*(J)
        + H [6+7C+J−4M + 2(J−g*(J))].

For all three stress prices together subtract 15J, replace the first four terms inside the bracket by 14+7C+J−8N, and charge the separate 18,020 planning cost. Deduct the public startup difference once over the 64 streams, 15,300 normally and 33,320 with planning.

| H | Prices | Minimum J on every active stream | Guaranteed net savings | Counterexample J | Witness net savings |
|---:|---|---:|---:|---:|---:|
| 4 | Main | 50 | 124 | 49 | −68 |
| 32 | Main | 3 | 60 | 2 | −1,092 |
| 4 | All stresses | None | None | 257 | −364,392 |
| 32 | All stresses | 120 | 664 | 119 | −1,704 |

Each counterexample consists of 64 distinct synthetic wires. Place N−M negative magnitudes starting at 1, all positive magnitudes 1 through M, and zero if needed. The schedules require no extra parent beyond those occupied magnitudes. Use g*(J) distinct counts and all distinct nonzero sums per value lane. Vary the lane totals among the 64 streams. All 8,192 stage checks across four cohorts and 32 query ticks per stream were ordinary. This makes the displayed thresholds sharp under their assumptions. It says nothing about a batch with a different mixture of active streams, a different number of streams, a different public startup allocation or a runtime clock.

## Development notes

The pilots directory preserves intermediate source and trial receipts. The search for the polynomial witness used seed 20261229 and produced pilots/construct.json. A first expression for the pricing threshold misweighted the setup coefficients in an exploratory command. The corrected closed forms are checked against physical metered examples. The initial review also looked for a separate fold7/SPEC.md before confirming the specification is in PROTOCOL.md and demand6/SPEC.md. These exploratory steps did not modify any frozen reader, plan or receipt.
