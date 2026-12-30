# When is an equal-score merge worth its cost?

Mosaic 1.1 • 29 December 2026 • Post-run derivation for the frozen reader

## The decision that is available online

Compute each integer score once. Start a fresh group on a miss and add the five signed fields only on a hit. Discard an all-zero group. Once matches have been found, using them is always profitable under the arithmetic model below. Searching for matches can still lose money. The program charges for the search even when it finds nothing. It never runs another reader to choose its answer.

At least **two eliminated weights** guarantee a net gain, including discovery. If there is just one, the guarantee depends on the number of sites and nonzero fields. For example, when both readers use the same summation branch and there is no field reduction, a single eliminated weight guarantees a strict gain through 26 sites and breaks even or better at 27. That guarantee disappears at 28. These statements compare with the optimized ungrouped reader. The original Mosaic v1 already groups every request routed to Mosaic.

## Conditions

Use complete unsaturated calls with the same trusted Mosaic packet, table, signed query, and final gate. Compare the split-only and adaptive readers in adaptive.py. Non-Mosaic routes are identical and outside this calculation. Count arithmetic and public-memory accesses by the published Fold tariff in base/fold.py. This is a bound in credits. It does not charge Python object allocation or dictionary mechanics beyond the stated membership test. The proof does not estimate elapsed time.

Let n be the number of nonzero site corrections, from 1 through 32, h the number of repeated scores and c the number of entire groups that vanish. R = h + c weights disappear. Let J and K count nonzero site-by-field coefficient products before and after grouping. Each site starts with at least one such field. Thus J ≥ n and 0 ≤ K ≤ J. Each field is either a count or one of four signed value sums.

For the same integer score s the weight W(s) is identical. Split the already reconstructed weight as W = H·2^408 + L. The exact update for each field is

    Σ_i a_i W(s_i) = 2^408 Σ_s H(s) A_s + Σ_s L(s) A_s,
    A_s = Σ_{i:s_i=s} a_i.

Using the split after reconstruction preserves all table rounding. The low sum is signed and is never truncated. The integer input to the original gate stays identical. See DESIGN.md and base/ERROR.md for width, error and input conditions.

## Lower bound

For saved = credits(split) − credits(adaptive), the following bound is evaluated by audit.minimum.

    saved ≥ 26 R + L(J,K) − (n − 1)

    L =  6 (J − K)          when 10 ≤ K
       11 (J − K)           when J < 10
        6 J + 15 − 11 K     when K < 10 ≤ J

1. Both readers form the same dot products. The adaptive reader spends n − 1 comparisons on membership. Each of h hits costs five small additions and removes five zero tests. The remaining groups, including any that vanish, each pay five tests. Both readers pay the same one comparison to select a summation branch.
2. Each avoided weight saves at least 26 credits. There are three for addressing, at least 17 for the reconstructed product and six for splitting the resulting wide integer. The product uses four multiplies, three additions and two shifts, with a two-credit surcharge each for the high-by-high multiplication and the final addition. Both upper limbs have magnitude at least 2^402 by the exact table bounds at scale 2^816, since exp(−4) > 1/64. This also holds at score zero. Dropping scores can only remove members of the per-call table cache and extension-block set.
3. Immediate summation costs 11 per active field. It uses two multiplies, a shift and two wide adds. Deferred summation uses six per active field, then 15 to 35 across five final shift/add/add sequences. When both defer, the two final sums for each field are identical by distributivity. Thus the last operations cost exactly the same. When only the split reader defers, its final cost is at least 15. The opposite branch change is impossible because K ≤ J. This proves all three cases.

Before charging the membership search, even the least favorable branch change saves at least 26 + 60 + 15 − 99 = 2 credits for R ≥ 1. Including the search, for R ≥ 2 the same-branch floor is 52 − 31 = 21. The crossing floor is at least 52 + 6 max(10,n) + 15 − 99 − (n − 1), minimized at n = 10 with 19 credits. If R = 0 the exact loss is n − 1. The check of the lower bound is an offline audit, excluded from serving cost. A reader promising to avoid every unprofitable search would need additional information before looking.

## A tight example and the measured comparison

The post-run control in audit.sharp uses two rows at each of four x coordinates −60, 0, 1 and 40 for all y from −128 through 127. Move both rows at (40,70) and (40,71) to x = 60. On the second row only, place one tick in field one at x = 0 for y = 0 through 26 and one tick in field two at (1,−1). All other values are zero. The query (1,1) makes two corrections share score zero in different fields. The 32 corrections eliminate one weight and no fields. No public read is saved. The floor is attained at 26 − 31 = −5. All five readers give the same certified nearest vector.

| Reader | Constructed control credits |
|---|---:|
| Frozen v1 | 8,257 |
| v1 ungrouped | 8,193 |
| Split only | 8,061 |
| Single scan with immediate sums | 8,198 |
| Mosaic v1.1 | 8,066 |

The constructed example was kept outside both draw totals. In the primary and stress panels, all 423 and 502 hit calls, respectively, had a positive lower bound. The smallest bounds were 13 and 1. The 601 and 650 misses spent an extra 9,217 and 9,099 credits in aggregate. Another 128 primary calls used the unchanged fallback. For detailed comparisons see evidence/analysis/bounds.csv, comparison.csv and counterexample.json.

## Preserving v1

Against v1, the first saved membership comparison pays for the new branch comparison. A single scan avoids duplicate zero tests. At K ≥ 10, deferred summation saves at least 5K − 35 ≥ 15 more credits. The order of surviving weights and public reads is unchanged. For valid packets on which v1 completes, the new arithmetic therefore fits the same credit cap. The proof assumes the original trusted preparation and meter. The 10% decision and the treatment of exact zero are unchanged.
