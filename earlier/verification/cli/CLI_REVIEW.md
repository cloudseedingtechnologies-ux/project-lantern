# Eight Stars II · Independent review

The input was a CLI message, SHA-256 08c93df542997df90c346cdf1ac286e3c6533d44f71a30bf987ddffb33ed3f4c. This reconstruction does not depend on the original CLI implementation. It does not verify the reported Lean source, checkpoint chain, 90-case high-dimensional grid or the original files on node-b.

Run from this directory with Python 3.12 or 3.13. Both commands produced the supplied JSON on Python 3.12.16 and 3.13.5, using only the standard library.

    python3 -IBS check_cli.py | cmp - results.json
    python3 -IBS one_bit.py | cmp - one_bit.json

## Independent counts

Use the eight weights (27,9,9,27,9,9,1,9) and exactly five highs, each 1/4 volt. Enumerate hidden subsets of sizes 2,3,4 and group by the visible readings. The hidden count is determined. Condition on a uniform distribution over the 8,624 ordered cases. Relative error tolerance is 1/10.

| Hidden | Rows | Fixed safe | Adaptive safe | Ambiguous safe |
|---|---:|---:|---:|---:|
| 2 | 1,568 | 560 | 1,208 | 150 |
| 3 | 3,136 | 380 | 1,516 | 450 |
| 4 | 3,920 | 120 | 1,060 | 520 |
| Total | 8,624 | 1,060 | 3,784 | 1,120 |

All four formats reproduce the counts and exact worst errors. Of the 2,724 newly safe rows, 850 admit distinct possible true answers. Of 3,654 visible classes, 505 admit the retained answer, 2,329 admit a common adaptive answer and 1,994 determine the exact output. The class counts and assignment counts answer different questions.

The script enumerates all binary splits at each nonterminal node and independently tests literal reading questions and a parity construction. The minimum aggregate cost with literal readings is 5,515 bits. With arbitrary binary questions it is 4,960 bits. Both have minimum worst depth two. The parity construction meets the unrestricted lower bound. The cost assumes unit response bits, prearranged queries, and the specified prior. No inference about page transfers follows without pricing storage, selection and access.

Both planar examples check out. Optimal squared relative errors are 8/797 and 4/405. For each example the proposed real answer is a positive mixture of the three active targets. At that tolerance the weighted average of their squared deficits is zero at the proposed answer and positive elsewhere, proving optimality. In example B, coordinate-wise necessary cuts leave 27 × 8 possible positive BF16 coordinates to check. None of these 216 pairs passes all three disks. The CLI used a larger bounding rectangle. Both establish the same conclusion.

## The exact information content of the two moments

For fixed hidden weights w, known visible numerator B, total positive mass T, m hidden rows with exact sum s and total squared norm Q, put

    μ = s/m,   u = w − mean(w),   L² = Q − ‖s‖²/m
    c = (B + (Σw)μ)/T,           ρ = ‖u‖ L/T.

Cauchy–Schwarz gives ‖y−c‖ ≤ ρ for every compatible output y. Suppose the hidden vectors may be arbitrary real vectors constrained only by these two moments. When ρ>0, choose any unit vector e and set

    vᵢ = μ + L (uᵢ/‖u‖) e.

This preserves both moments and realizes y = c + ρe. Every sphere point is attainable. At zero radius there is just the center. Since the squared deficit F(z,y) = ‖z−y‖² − τ²‖y‖² is convex in y for τ<1, a fixed z works on the attainable set exactly when it works on the entire ball, including for a finite-format z. This explains when the earlier 64D ball solver exhausts the available information. With a known multiset, finite alphabet, additional partial reads or correlated constraints, the ball can be conservative. The accompanying script recomputes 128 exact boundary examples in 64 dimensions.

## A strict one-bit separation in 64 dimensions

This additional synthetic result uses BF16 inputs and an actual BF16 candidate. It concerns **one extra binary flag after the two exact moments are supplied**. It neither prescribes a universal flag nor claims a physical one-bit read.

Take two hidden rows with weights 1 and 3, no other rows, and center c = (27,13) repeated 32 times. Both rows have the form c−h, c+h, so y = c+h/2. Supply only s=2c and Q=59,776. They imply ‖h‖²=1,152 and ‖y−c‖²=288. Take τ=1/10.

**Zero additional information is insufficient.** The four possible outputs (24,13), (30,13), (27,10), (27,16), each repeated 32 times, are induced by BF16 rows with these exact same moments. Give the four outputs probabilities (177,123,163,137)/600 for a lower-bound argument. Their mean is M = 0.99c. The expected squared deficit of any proposed z is

    E F(z,y) = ‖z−M‖² + 396/625 > 0.

Thus at least one compatible output fails for every z, even with real-valued output.

**A single flag suffices on its positive branch.** Group A consists of the 32 first coordinates of the pairs. Let Q_A and s_A be the corresponding partial moments. Store the predicate

    2 Q_A − ‖s_A‖² ≤ 1/2.

When true it implies ‖(y−c)_A‖² ≤ 1/32. Group B has ‖(y−c)_B‖² ≤ 288. Choose z = (27,103/8) repeated 32 times. Both components are BF16. With u = 0.99c − z, bound the two linear contributions by Cauchy–Schwarz. For every compatible y,

    F(z,y) ≤ F(z,c) + 0.99 × 288 + 2(‖u_A‖/√32 + ‖u_B‖√288)
           = F(z,c) + 0.99 × 288 + 2(27/100 + 12/25)
           = −6/25 < 0.

The code verifies two different BF16 assignments with nonzero variation in both groups, each satisfying the flag and the same global moments. It also verifies the four-point lower bound. The flag need not resolve the other branch. The reduction from an impossible decision to a provably safe answer requires neither exact individual recovery nor a known constant group. This is a mathematical separation for purpose-built inputs. To assess its utility, freeze a channel grouping and thresholds before replay on fresh heads, price all header bytes and certify stored moment error. Measure the fraction of previously failing **groups** now passing before collecting any performance claim.

## Evidence recommendation

For a claimed early return, retain the exact bytes received, output dtype, identifiers of the observed state and independent reference, all summaries including the flag, their outward error intervals and a checkable post-rounding inequality. Separate actual-output agreement on a single assignment from an all-completions certificate. For the four-point control, even a correct result on one hidden assignment cannot certify the unflagged class.
