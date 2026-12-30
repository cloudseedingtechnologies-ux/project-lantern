# Same answers with less arithmetic

Read [the inherited numerical argument](source/Demand-argument.md) for center construction and radii, [the independent power audit](pair_audit/README.md) for integer recurrence bounds and [the packet audit](strand_audit/README.md) for an independent parser, capacities and costs. This note describes the new invariants. The scope is the authenticated 2,048-row synthetic model.

## Which terms may cancel?

For count c_k and signed sum vector v_k at key k, let w_k = exp(qk/512). The target in real output units is

    D = Σ c_k w_k > 0
    N = Σ v_k w_k
    y = N/(128 D).

An all-zero v_k still contributes c_k w_k. Keep all 257 positions logically distinct even when a representation omits individual zeros. Folding two coefficients with the same signed integer t uses t w_a + t w_b = t(w_a + w_b). Only integer fixed-point weight words are added at this step. Their exponents remain attached to their original keys. Apply this separately to each lane, including the counts. The construction avoids assuming that nearby unequal keys have interchangeable weights.

If a later lane j agrees with a rational multiple of an earlier direct lane i at **all** occupied keys, store a link only after checking b v_kj = a v_ki with b nonzero, including the wide rows. Summing proves that b divides a times the direct integer dot product, even for negative b. Use exact signed floor division to obtain the same integer answer. The same argument applies to the count lane as source. A link cannot point to another link. The check requires at least eight participating ordinary entries so the ten-credit multiply and division cannot cost more than the displaced computation.

## Why the low integer answers agree

Set K = 2^274. For each q magnitude use the positive root floor(K exp(|q|/512)) and the downward reciprocal floor(K²/(root+1)). Require children on the same sign branch. Combine them by floor(x y/K). After discarding 24 guard bits the required output is floor(2^250 exp(qk/512)). A change in the multiplication tree can change intermediate bits.

A direct recurrence makes the check independent of the chosen split. Fix the sign and initialize the smallest available root at a position. For each larger magnitude, minimize over all available decompositions into two smaller magnitudes and direct roots. Since the children are nonnegative and the floor is monotone, the recurrence bounds every permissible tree from below. Each such tree is already a lower bound for the exact exponential. If its smallest possible value after the final shift equals the independently enclosed floor, every allowed tree agrees there. The verifier also supplies an analytic error envelope. The tested domain contains 8,224 signed addresses including zeros and only 956 distinct nonzero product magnitudes.

For this family, 273 fractional bits suffice. At 272 even a fixed construction misses +1,736 by one Q250 unit. At 274 a proposed enlargement to all magnitudes through 2,048 still fails at +1,346 and three others. The committed readers retain 274 and the original domain. These are counterexamples to an intermediate identity. They do not by themselves exhibit a wrong BF16 result.

Branch102 uses balanced splits. Strand and Local compare that plan with a plan that constructs short steps up to eleven, one choice per sign. They encode the length of a consecutive prefix and retain the remaining triples. A prefix can be regenerated as previous times root. The recurrence justifies this rewrite. The grid variants obtain the same floors from the independently checked 65,072-byte table. Key zero has exact weight 2^250.

## Why the high route, words and decisions agree

A marked or ambiguous input may require Q656. Start with the first known step. Stop at the last occupied position in the requested orientation, while retaining all transitions through gaps. The omitted first operation would have multiplied by the identity. The omitted tail has no coefficient. Apply grouping and rational links independently to both limbs before recombination. Neither rounding across limbs nor dividing an inexact ratio is allowed.

These identities preserve all low sums, all high sums used, masks and decisions about when to refine. Use exactly the parent center and radius, contact, signed-underflow and BF16 rules. Recompute the packet from raw bytes when using stored evidence. The result is a conditional identity with the parent computation. On a new input the parent can abstain.

With Z the vector actually delivered, the sign of 100||y−Z||² − ||y||² is the sign of ||99y−100Z||² − 100||Z||² because the second expression is 99 times the first. The interval gate accepts equality, including exact zero against zero. A strict exclusion requires proof that even minimum error over the grid exceeds the threshold. Coordinatewise nearest BF16 minimizes squared Euclidean error. Ties have equal loss. Signed nearestness is recorded separately. Refusing at an insufficient budget supplies no coordinates.

## Which economic claims hold per request?

Let C and A be original and selected numbers of scheduled products, J the occupied keys, T the price for the five grouped sums. Then A ≤ C. A direct group of f terms costs f+2 ≤ 3f, and a link replaces enough work, so T ≤ 15J. For either local arm the low saving on an active compact query is

    7(C−A) + 15J−T.

For a high visit, add 2(15J−T) and 28 + 37(256−max(1,e)) for the last oriented position e. This includes the additional loop arithmetic. A complete all-zero mask and a reverted packet have zero online difference. The standby format is the unmodified Branch packet. Reject any local proposal needing more 512-byte records than the parent, after charging the attempted preparation. Both local variants thus weakly improve online work, record count and public traffic under this tariff, independently of the examples. They inherit the 23,705-credit full-query ceiling. Their selected payload is at most 4,096 bytes. A larger temporary proposal must fit inside working storage.

The grid variant replaces the first term by 6+7C+J−4M for M occupied nonzero magnitudes. M ≤ C+1 and M ≤ J suffice for nonnegativity. Its public traffic and visits can rise. Two constructed cases grow from one to two and two to three records. The audit establishes that these are the only possible increases in summary visits for StrandGrid. The earlier Fold layout is different and can require 14 records. Setup and time are separate questions for every variant.

## What information must survive?

The [second count checker](moment_judge/README.md) reconstructs two 2,048-row streams with the same 266 nonzero rows, identical signed per-key sums and exact count moments through degree 38. The remaining rows have zero values. Their counts first differ in moment 39. At q = 1 both nearest outputs are 0001 0000 0000 0000, yet A passes and even the nearest vector fails for B. Consequently these moments plus all per-key sums cannot support a sound mandatory decision on both streams. A refusal remains possible.

For the upper bound, subtract two potential histograms and shift to positions 0 through 256. The resulting integer polynomial p has degree at most 256 and absolute coefficient sum at most 4,096. Agreement through degree 41 would require (X−1)^42 to divide p by the triangular conversion between powers and falling factorials. The exact proof forces further factors and excludes all surviving endpoint cases. The shortened checker validates 238 exact linear certificates followed by 66 finite trees, 397 nodes and 770 inequalities. It also rejects 13 modified proof or witness controls.

Thus exact count moments of orders 0 through 41 determine the counts. The largest possible degree of agreement compatible with an opposite verdict is between 38 and 40. A separate trial first differed at 40 but needed 2,200 rows on each side, exceeding the budget by 152. It is retained as a rejected example. This computer-assisted result has no proof-assistant formalization here. It gives no economical reconstruction procedure for exact moments and says nothing comparable about rounded moments or general attention.
