# Lantern • Six Stars • 27 December 2026

## Scope and result

For every independent signed box with 1 to 16 uncertain pages, 1 to 64 Euclidean coordinates and exact integer coefficients, the complete search computes the **exact maximum squared gap over the corners**. It needs at most 15 live search prefixes and a separate best witness. The exact fallback can therefore decide every safe box of this form within 256 retained candidate states. It changes the algorithm and may do considerable extra work.

node-b reported 154 of 160 safe decisions, with one common-coordinate and five dense mixed holds. The original numerical cases were unavailable here. This report makes no direct claim about the values, order, cost or implementation behavior of those six. The prior 532-row table is a different experiment. The identity of the reported 240 rows, whether the model matches and whether the original safe decisions survive the sign guard must be established on the original data.

## 1. From attention to signs

For returned vector z, target y, 0 ≤ τ < 1 and d = 1 − τ²,

    ‖d y − z‖² − τ² ‖z‖² = d (‖y−z‖² − τ² ‖y‖²).

For disjoint exhaustive groups with nonnegative masses m_i in [L_i,U_i] on one scale, positive total lower mass and conditional means in Euclidean balls (q_i,r_i), put x_i = d q_i − z and b_i = τ ‖z‖ − d r_i. For fixed masses multiply through by total mass and account for the summed radii. The independent full-ball model requires ‖Σ m_i x_i‖ ≤ Σ m_i b_i. It is sufficient if the balls or masses are correlated. The failure of the outer box is then inconclusive for the real output. No use of overlapping physical tokens without a separate sound enclosure.

To avoid halves, take v0 = Σ (U_i+L_i)x_i and a = Σ (U_i+L_i)b_i, including fixed groups. For uncertain groups set u_i = (U_i−L_i)x_i, c_i = (U_i−L_i)b_i. Both sides doubled, so squared gaps scale by four. Clear remaining denominators with one positive common multiplier for both sides. For inexact upstream values, use outward enclosures and charge vector errors against the available allowance. Never round a nominal input and treat the result as an exact guarantee. These scripts take normalized integers, they do not prove upstream enclosures or audit returned bytes.

Let V = v0 + Σ σ_i u_i and H = a + Σ σ_i c_i. Check a − Σ |c_i| ≥ 0 first. If it fails an endpoint has negative allowance and cannot satisfy ‖V‖ ≤ H, even if the squared comparison passes. Once the guard passes, the corner test is exactly

    max over σ in {−1,+1}^n of Q(σ) = ‖V‖² − H²  ≤  0.

This determines safety on the whole independent box. Every point is a convex combination of corners, and the UNSQUARED deficit ‖V‖ − H is convex. No convexity of Q or equality of its continuous and corner maxima is assumed. Equality in the guard and gap is allowed.

## 2. Keep the credit and the vector together

At a corner σ_i²=1. In the expanded gap Q = D + Σ h_i σ_i + Σ_{i<j} J_ij σ_i σ_j, compute

    D    = ‖v0‖² − a² + Σ (‖u_i‖² − c_i²)
    h_i  = 2 (v0·u_i − a c_i)
    J_ij = 2 (u_i·u_j − c_i c_j).

This removes the need to preserve a separate credit bucket for this particular objective. For a prefix with remaining suffix signs η, the score has form g + 2 z·η + F(η). Here g includes all fixed interactions and z_j = Σ_fixed σ_i (u_i·u_j − c_i c_j). F is common to every prefix at the same cut. In a recurrence with p + 2 w·η + F0(η) − (s + c_future·η)² this is g = p − s² and z = w − s c_future. Count the constant offset and linear credit term exactly once. Use the expanded Q above directly to avoid convention mistakes.

Identical z permits keeping the largest g. More generally, if records A and B remain, discard X whenever some 0 ≤ λ ≤ 1 satisfies

    g_X + 2 ‖z_X − λ z_A − (1−λ) z_B‖₁ ≤ λ g_A + (1−λ) g_B.     (1)

For each η, the left residual dotted with 2η costs at most the displayed norm charge. The resulting score is bounded by a convex combination of the other two, hence by their maximum. This preserves the maximum pointwise and does not invent a fractional physical state. One parent is obtained at either endpoint. The difference in (1) is piecewise linear in λ, so it suffices to test 0, 1 and every in-range coordinate crossing (z_Xj − z_Bj)/(z_Aj − z_Bj) with nonzero denominator. The routine hull.mixture uses integer cross multiplication to supply a checkable numerator and denominator. Its cost per triple is O(m²) for m remaining pages. Search among triples may cost much more. Try deterministic candidate parents such as projection extremes first. Recheck each deletion against records still retained, preserve the deletion order and avoid circular support.

**Limit.** Compare only prefixes with identical allowed continuations and the same remaining objective. If conditional maxima by final credit, separate guard classifications, shared-token commitments, capacities or other observables matter, preserve the corresponding constraint information. Folded states optimize the unconditional squared maximum after the global guard. They do not reproduce a whole table of conditional maxima.

## 3. A case in which two records beat 256

This is a new diagnostic control, independent of the missing rows. In 64 coordinates use mutually orthogonal unit axes e_0 to e_9, f_0 to f_5 and three more for v0. All other entries vanish. Give v0 the three coordinates (28,10,8), take a=637, c=0. The first ten directions are 2^i e_i. Let w=Σ e_i. The last six are w + 16(6f_j − Σ f_k).

Write S = Σ_{i=0}^9 2^i σ_i and t = sum of the last six signs. The squared gap is

    948 + 349525 + 55296 − 637² + 2 S t + (10−1536)t²
      = 2 S t − 1526 t².

Since |S| ≤ 1023 and every nonzero |t| ≥ 2, all nonzero-t cases have gap ≤ −2012. Every balanced t=0 corner touches equality. The true maximum is zero.

After nine prefix signs, there are 512 distinct projection records z=(0,s,s,s,s,s,s), where s runs from −511 to 511 in steps of two, and all g are equal. Compare two ways of compressing this particular layer.

* A single-center replacement for a group uses g* = max_i (g_i + 2‖z_i−z*‖₁). Any group of two distinct records has radius at least 6 by the triangle inequality. For balanced suffix signs, including the remaining tenth sign and the complete negation of that continuation, both original completions score zero. The two surrogate scores average twice the group's radius. One is therefore at least +12. At width 256 at least one group must merge. Pair adjacent s values at their midpoint to attain exactly +12, since each replacement is 12 plus the mean of the two original scores. More generally the optimum at this layer is 12(ceil(512/K)−1) for 1 ≤ K ≤ 512 by the largest-group size and contiguous groups. This is a lower bound for one simultaneous layer, this order, one L1-charged center per group and no later correction. Earlier pruning, a different order, a second bound or retaining original extremes can avoid it. It is not a lower bound on all algorithms or a claim about the unseen implementation.
* Two extreme original records, s=−511 and s=511, dominate every interior one by (1). Both extremes exist. This is exact for all 128 remaining continuations. The same idea works after each of the first ten signs. The reference implementation takes 38 prefix transitions, with at most four freshly generated candidates per batch and two retained records. It then evaluates the two extremes against 64 suffixes. That is 128 more scores. This does not count scalar operations, checks or CPU time. There is no need to materialize 512 candidates in the solver. The separate proof experiment does materialize them to check all comparisons.

Controls at a=636, 637, 638 give exact maxima +1273, 0, −1275. Repeat after a 64×64 unnormalized Walsh transform with allowance scaled by 8, and again with strictly positive credit slopes. For the latter let Q0=1024, B_i=2^(9−i) on the ten e axes and zero elsewhere, M=B·B, L=Q0²−M=699051. For every vector-scalar pair (x,T), transform

    x' = L x + 2 B(B·x + Q0 T)
    T' = (Q0²+M)T + 2 Q0 B·x.

Expansion gives x'·y' − T'R' = L²(x·y − TR). The code checks all signed inner products, positive slopes and guard. All three variants thus test the same geometry under different encodings. The +12 statement uses the original units and zero-credit construction only. These nine supplementary checks are outside the main 2,839. All nine matched direct enumeration, the two-parent solver and full depth-first search. The last took 13 visited prefixes and 6 peak prefixes each. On 500 additional synthetic triples, the mixture criterion agreed with an independent intersection of exact rational constraints over all sign choices, proving 119 and declining 381. A decline only means this sufficient test failed.

## 4. Exact fallback for arbitrary dense overlap

The full solver is independent of the two-parent shortcut. Compute one feasible score by coordinate ascent. For a chosen sign σ_i=s, add s h_i to D, add s J_ij to each remaining h_j, and restore these exactly on backtrack. Keep a bit mask and a small stack, with no cache of past paths.

1. Upper bound each term by its absolute best. Where h_i h_j J_ij < 0, no choice attains all three preferred signs. Allocate δ up to the minimum of the unused two field magnitudes and this edge magnitude. The sum must lose at least 2δ. Debit the fields and visit the edge once, so no term is charged twice. Prune when the resulting bound is no larger than the current witness.
2. If |h_i| ≥ Σ |J_ij|, a maximizing assignment exists at sign(h_i), ties allowed. If all live fields vanish, negating every live sign preserves the value. Fix one sign. Otherwise branch both ways unless an exact terminal applies. Pivot heuristics only affect work.
3. Disconnected components separate. If changing individual sign conventions makes every interaction in a component equal to κ, optimize over k positive signs. The linear maximum at k is twice the sum of the k largest reoriented fields minus the sum of all fields. The pair contribution is κ((2k−m)²−m)/2. Verify every edge before using this shortcut. For two remaining signs take max(J+|h_1+h_2|, −J+|h_1−h_2|). One sign contributes |h|.
4. Each terminal is exact or bounded by a feasible score. Cover both children wherever neither dominance nor symmetry applies. Induction proves the returned corner maximum.

**State accounting.** The last two signs close without child nodes. For n ≥ 2 the stack holds at most n−2 triples plus one currently active prefix. Count the best complete witness separately. At n=16 this gives 15 prefixes plus one witness, with at most 2^15−1 = 32,767 visited prefixes. For n=1 there is one visit. Fixed arrays include 120 pair coefficients, 16 fields and linear scratch at n=16. Arbitrary precision integers, masks, stack frames, input rows, I/O buffers, proof files, language runtime and independent receiver memory have separate byte costs. This is a live candidate budget. A large proof can be streamed, one byte per visited prefix. A work limit can return FAIL with a negative guard or an actual positive witness. It must return HOLD on any unfinished search without such evidence.

**Supplementary screen.** For any integer κ, use the constant-interaction formula at the root with the true fields plus D and add Σ |J_ij−κ|. Every neglected pair term is bounded by its absolute discrepancy. The code chooses the nearest integer to the mean, checks the guard and spends n+1 rank trials before allocating the rest of a 256-unit limit to prefix visits. The units differ in cost, and still exclude input preprocessing. This screening experiment followed inspection of the data. It closed four holds on the same deck but left all eight closer safe controls unresolved. At zero slopes the minimum safe integer a is ceil(sqrt(max Q + a_old²)), so these controls reuse exactly the same physical extrema. No additional independent sample is implied.

## 5. Evidence boundaries

The proof stream verifier rebuilds fields from frozen signs, reconstructs a physical witness and checks every branch, bound and terminal. The separately written coordinate oracle updates one raw vector at a time and does not use the Gram expansion. Both ran in the same cloud environment. No formal proof assistant, machine-independent replay or peer review is claimed. The intermediary versions and their negative findings are retained. No claim of novelty, measured speedup, production arithmetic, vector delivery or V72 certification follows. In particular an incorrect Q112 arithmetic path is not repaired by a better geometric bound.
