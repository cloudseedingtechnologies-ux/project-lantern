# Independent review of the v2.9 policy

This review used the locked source, protocol and ROM, the v2.8 mathematical model and its accounting conventions. I did not inspect any challenge generator, inputs, labels or results. The check is a same-session independent derivation with a separate test script. There is no formal proof assistant or physical implementation here.

**Verdict.** Under the stated valid nonempty bank and trusted ROM assumptions, I find YES and NO sound at the inclusive 1/10 limit. The primary verifier is incomplete for infeasibility. The proof below forces a HOLD on at least one legal infeasible request. It leaves universal feasible coverage open.

## Why the two answers are safe

Write A=2^149, U=2^133, t=|T|/A, X=exp(t), S=2^1936. Reverse bins for negative T as in the model. Then total D mass is at most 2^160 and each component of N_j has magnitude at most U D_j. At least one D_j is positive.

* The Horner weights round down. At most 65 coefficient ticks, 65 multiplication ticks and one tail tick are lost before squaring. The last bound follows from 2S < 66! 2^(25·66). Through 25 squares an initial error grows by at most 2^25 X. A fresh tick lost after square i grows by at most 2^(25−i) X, by telescoping the squaring differences. Thus 0 ≤ SX−L₁ < 3(132·2^25−1) < 2^34. Telescoping powers then gives 0 ≤ SX^j−L_j < 6·3^5·2^34+5·3^4 < 2^45 for 1 ≤ j ≤ 6. At T=0 every weight is exact.
* The index selects BF16 spacing 2^s in minimum-subnormal units, with s=max(0,floor(log₂(|num|/den))−7) for nonzero num. The bit-length estimate can exceed this by one and the comparison corrects it. Divmod increments on a strict upper half or an exact tie with odd quotient. The same indexing continues through a binade boundary. Opposite signs are symmetric. Zero is canonical. The artificial outer neighbor at each end is harmless since the exact and proposed ratios both lie in [−U,U].
* Let m be either doubled midpoint around a proposed coordinate. The slack is ±∑(2N_j−mD_j)L_j. Since |m|≤(2+1/128)U, the deviation from the true slack in S units is bounded by (4+1/128)U·2^160·2^45 < 2^341. The two nonnegative proposal slacks sum to at least 2den, hence the larger is at least den ≥ S. The smaller is safe when it exceeds 2^342, at T=0, or when all seven of its difference coefficients are zero. The last test uses a bitwise OR and is exact also for negative operands. The guard is sufficient for nearest, including ties. Coordinatewise nearest minimizes the full Euclidean error, so a strictly negative upper bound with the guard proves infeasibility.
* Expanding the 28 symmetric entries, doubling off-diagonal terms and collecting equal powers gives precisely P(x)=‖N(x)‖²−100‖N(x)−D(x)Z‖² for the returned words. The sign convention follows since D(X)>0. At a zero target only an actual zero answer passes.
* With B=2^160 and a=floor(BL₁/S), the in-place shift computes the coefficients of Q(u)=B^12 P((a+u)/B). The intended argument u=BX−a lies between (L₁−aS/B)/(S/B) and that number plus 2^34/(S/B), with zero increment at T=0. It is always nonnegative. In a product with low limbs v,z and signed high limb u₀, the discarded fraction of vz/2^k is less than one and cannot change the next integer floor after addition to the integral cross terms. This proves the signed split formula. Negating a downward product of the negative operand gives the upward product. Selecting the endpoint by sign therefore encloses each Horner step.
* YES uses the lower bound ≥0, even if the diagnostic sign reads OPEN for [0,h] with h>0. ZERO requires [0,0]. NEG alone never authorizes NO. These tests do not add a tolerance.

## Logical width and costs

The sum of absolute Gram contributions, counted with symmetry, is bounded by 401·64·U²·(2^160)² = 401·2^592 < 2^601. This dominates all partial bands. Taking absolute values before translation majorizes every intermediate by the final positive-coefficient expansion. Since a+1<3B, the translated coefficient sum is below 2^601·(3B)^12 < 2^2541. The local argument upper endpoint is below 1+2^−768. Twelve directed rounding losses and this factor to the twelfth power keep both Horner accumulators below 2^2542 in magnitude. For k=888, the high factor limb is at most 2^k+1. The signed high accumulator limb has magnitude at most 2^(2542−k)+1. All four products and the cross sums are below 2^2545. Earlier weight split products have k=968, weights below 729S and second factor below 3S, hence their partials are below 2^1960. Horner pre-shift products are below 3S·A, contractions below 729S·U·2^160, and doubled midpoint arithmetic below 2^2243. These are within 2,559 magnitude bits. The full unrestricted products in the test oracle are offline only.

| Online work | Products | Adds and subtracts |
| --- | ---: | ---: |
| Horner and 30 four-product updates | 185 | 155 |
| 65 contractions | 455 | 390 |
| Two adjacent sums and midpoint slacks per coordinate | 128 | 256 |
| Seven midpoint coefficient checks per coordinate | 448 | 448 |
| 28 Gram dots, seven output dots, one norm | 2,304 | 2,304 |
| Seven auxiliary scalars and 28 Gram entries | 105 | 63 |
| Collect bands, 78 translations | 78 | 106 |
| 24 directed interval updates | 96 | 96 |
| Local endpoints and coefficient norm check | 0 | 14 |
| **Total** | **3,799** | **3,832** |

As in frozen/COST.md, the 65 contractions start with the first term. Vector accumulations charge the initial add into zero. Constant multipliers count as products, doubling as a shift. Every split operation costs four products and three adds before any outer addition. The ledger excludes scalar control, addresses, shifts, masks, signed comparisons, divmod and BF16 coding logic. Extra work includes 64 rounding divmods, 128 neighbor decodes in addition to 64 proposal decodes, 448 OR updates, and per coordinate a slack ordering, range checks, threshold comparison and zero test. The ordering can be shared by min, max and selection. Width assertions, sign selection for 24 interval products, the final lower and upper tests and diagnostic equality checks are extra too. The proposal is unique. A single margin interval supplies the two decision bounds. Width and logical counts do not establish latency or literal constant-time Python execution.

One possible scratch reservation in bytes is 1,024 control and output, 7×256 weights, 28×80 triangular dots, 13×320 bands overwritten by translated coefficients, 7×80 output dots, 7×48 current column and 20×320 reusable temporaries. This totals 16,512 bytes within the 24,576 ceiling. Stream the bank and replace dots by auxiliary scalars in place. The bank and policy use 16,727 and 8,066 bytes separately. Diagnostics retained offline are excluded.

**Ablation caution.** The two 963-bit variants need S=2^963 in the proposal's module globals as well as p=963 and e=2^32 at the interval evaluator. Simply passing p does not adjust the scale used by the denominator and far-midpoint assertions. Use a separate module instance for those variants and keep the original policy bytes fixed.

## A legal infeasible HOLD exists

This is a counting argument, independent of any sampled challenge. Take T=A and a single active coordinate. Consider 2^(7·278) coefficient vectors q with 0 ≤ q_j < 2^278. All numbers ∑ q_j e^j lie in an interval of length less than 1093·2^278 because ∑3^j=1093 for j=0,…,6. Sorting them gives two distinct vectors whose difference r satisfies

    |R(e)| = |∑ r_j e^j| < 1093·2^278 / (2^1946−1) < 2^−1657.

Write each r_j in signed binary, with digits ε_ji in {−1,0,1} for 0 ≤ i ≤ 277. For every slope and bit use a pair of multiplicity-one rows. Give both rows mass d_i=2^max(0,i−133), so their original exponent is max(0,i−133)−144. In minimum-subnormal units their active coordinates are 1 and ε_ji·2^min(i,133). Every value is legal BF16. There are 3,892 rows. The bank satisfies N=D/2+R.

The exact active ratio differs from 1/2 by less than 2^−1657. The proposal differs from 1/2 by less than 2^−1609 since

    |2∑ r_j L_j| < 2^280 + 14·2^278·2^45 < 2^328,    den ≥ 2^1936.

Both are inside (0.49,0.51). The proposal word must be 0 or 1. Either way the nearer of its two adjacent midpoints has m=1. Its scaled slack is below 2^342 and the corresponding coefficients 2r_j do not all vanish. The nearest guard is false. Both adjacent words fail the exact rule, and every other output has at least their minimum error. This is a genuinely infeasible request. A sound YES is impossible, so the policy returns HOLD. A separate diagnostic bounding the target inside (0.49,0.51) would reject both adjacent words without selecting the nearest. That diagnostic is outside the scored policy.

## Replay

From the kit root run `python -B review/selftest.py`. The test checks the three relevant lock records, the ROM, integer bounds, 224 signed split products, 97,536 midpoint probes, and 81 fixture/query pairs. The independent checks use a 2,304-bit direct series, full-product binomial interval arithmetic, midpoint inequalities and direct margin expansion at 13 points. All passed. The pigeonhole argument proves existence without exhibiting the particular pair of coefficient vectors.
