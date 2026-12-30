# How to certify page uncertainty

This is a mathematical derivation and integer reference for a specific envelope model. All times, speed, recall and hardware claims are outside the experiment. The scripts check arithmetic and finite examples. They provide no proof about a deployed build.

## 1. Contract and scale

Let z be the delivered vector, y the mathematical target, 0 ≤ τ < 1, d = 1−τ² and R = τ‖z‖₂. Then

    ‖d y − z‖² − R² = d (‖y−z‖² − τ²‖y‖²).

Represent all active and omitted values using disjoint exhaustive groups. Group i has actual mass mᵢ ∈ [Lᵢ,Uᵢ] on a common nonnegative softmax scale, with strictly positive total lower mass. Its conditional mean is in the closed Euclidean ball (cᵢ,rᵢ). The mean of a zero-mass group can be arbitrary inside the ball. Define

    xᵢ = d cᵢ − z,          aᵢ = R − d rᵢ.
    X = Σ mᵢ xᵢ,            H = Σ mᵢ aᵢ.

Here aᵢ is the negative of tᵢ in the baseline and planar references. For any fixed masses the errors contribute at most d Σmᵢ rᵢ. They can reach that bound along the vector sum in the independent full-ball model. Therefore the robust gate for this model is precisely

    ‖X‖₂ ≤ H for every allowed mass tuple.

If masses or errors are correlated the same test is sufficient and may be conservative. A failing box can still contain good actual outputs. Equality passes. If y is zero only z=0 can meet the relative contract.

The unsquared deficit ‖X‖−H is convex in m. Every tuple is a convex combination of endpoints, so it suffices to check vertices. Never assume convexity of the squared deficit. Sign guard first, then square. The exact integer API in core/gram.py takes rows (L,U,x,a). Clear denominators using one positive common mass scale and a second common positive vector/allowance scale. At τ = 1/10 use x = 99c−100z and a = 10‖z‖−99r. A lower bound on ‖z‖ and upper bounds on r shrink the certified region soundly. For an approximate x, debit a by an upper bound on its vector error.

## 2. The two-sign identity

Absorb the mass midpoints into C = Σ (Lᵢ+Uᵢ)xᵢ/2 and b = Σ (Lᵢ+Uᵢ)aᵢ/2. The uncertain halfwidths give vectors vᵢ = (Uᵢ−Lᵢ)xᵢ/2 and scalars hᵢ = (Uᵢ−Lᵢ)aᵢ/2. All fixed terms are now in C,b. The code doubles each of C,b,v,h, so its squared scores are four times the written ones. Require b ≥ Σ|hᵢ|. For endpoint signs σᵢ ∈ {−1,+1},

    ‖X‖²−H² = c + Σ fᵢ σᵢ + Σ_{i<j} Jᵢⱼ σᵢ σⱼ
    c = ‖C‖² − b² + Σ (‖vᵢ‖²−hᵢ²)
    fᵢ = 2(C·vᵢ−b hᵢ),        Jᵢⱼ = 2(vᵢ·vⱼ−hᵢ hⱼ).

With two uncertain groups the maximum is exactly

    c + max( J₁₂ + |f₁+f₂|, −J₁₂ + |f₁−f₂| ).

The first term checks equal signs. The second checks opposite signs. Use zero padding for absent terms. A distinct uncertain active mass counts as a sign too. Even perpendicular vector directions may interact through −hᵢhⱼ. Replacing every term by its absolute value recovers 516 of 532 as an addition to the old gate. Keeping the interaction resolves the other 16. In the 65,610-row test, all extra row identities match independent/held.csv.

Example: active mass 1, two orthogonal pages of signed magnitude −16 and allowance 10, each mass in [0,1]. Active contribution (−1,0), allowance 10. The old split gives +1. The four true deficits are −9, −3, √257−20 and √545−30. The worst is −3. The old approach separately spent both residuals along the same direction. That lost the incompatible directions.

## 3. General exact reductions and bounded work

Use a reference sign σ₀ and replace each fᵢσᵢ with fᵢσ₀σᵢ. Both orientations of the reference encode the same objective by global sign reversal. Treat all signs symmetrically.

- Eliminating one sign exactly gives |Σ wⱼσⱼ| on its neighbors. With at most three neighbors any even sign function is a constant plus pair products. Average over assignments with one sign fixed to +1. The mean gives the constant. Averaging the function times each pair gives that pair coefficient by orthogonality. Each elimination divides by at most four. The code uses a sufficiently large common power of four, then floors the final upper bound since the objective at an endpoint is integral.
- If one incident edge has magnitude at least the sum of the other magnitudes, set the relative sign to favor it. For every neighbor assignment this choice maximizes the eliminated sign's contribution, including ties. Merge its other edges into the selected neighbor with the required sign.
- When neither reduction applies, a conservative upper bound keeps three edges of a selected sign and adds the magnitudes of all its discarded edges to the constant. Then apply the exact local rule. This discards information, so a positive bound only means HOLD.
- At a branch, fix the relative sign of a pair both ways. Take the larger child upper bound, then the smaller of that value and the unbranched upper bound. A bound ≤0 stops the search. That can establish a decision without computing the exact maximum.

Any number of fixed groups is allowed. With at most three varying groups the homogeneous graph has at most four nodes and every elimination is exact. For n varying groups a budget of max(0,n−3) branch levels suffices for the exact **decision** because every branch removes one sign. A fixed smaller cap can miss safe cases. At depth four at most 31 branch-tree nodes are visited, each doing its own reductions. The Gram matrix costs O(D n²) arithmetic and O(n²) memory after center formation. The Python implementation uses repeated sorting and graph scans. A small node count alone says little about elapsed time.

**Prior art.** The exact degree and dominant-edge reductions are established Ising techniques, e.g. S. Boettcher and J. Davidheiser, Physical Review B 77, 214432 (2008), rules I–VI, https://doi.org/10.1103/PhysRevB.77.214432 . Here the objective is maximized, with an explicit reference sign and signed scalar headroom. This is a targeted comparison, not a novelty search.

## 4. Further routes for many groups

**Full enumeration at small n.** core/exact.py defaults to n ≤ 16. In reflected Gray order only bit j = index of the least significant set bit of step t changes. Just before flipping j, its lower bits are all zero except bit j−1 when j>0. Hence the lower-index contribution for each j is a precomputed constant. Cache each sign's field from higher indices and the linear term. A change by ±2 multiplies that sign's current field, and updates just the j lower caches. Summing j over the traversal gives 2ⁿ−n−1 updates. After Gram formation the walk takes O(2ⁿ) arithmetic operations, with arbitrary-precision integer cost additional. Re-evaluate the maximizing assignment in the original coordinates. That witness can disprove a bound. For a pass, demand a complete replay or sufficient upper certificate. Never certify a partial scan.

**Rank by number of upper endpoints.** For a fixed number k of plus signs, a plus row has k−1 same-sign neighbors and a minus row has n−k−1. In the pair score, subtract the sum of all unordered edge weights and add the sum over directed same-sign edges. For each row use the largest required number of its incident weights. Include the linear term for each choice. Starting with the minus options, take the k largest gains from switching to plus. Consider k=0,n separately. The maximum over k is a valid upper bound, even if the row choices disagree. Independently flipping a fixed set of sign labels before applying the same method gives another valid bound. Take the minimum. Sorting yields O(n² log n) work after Gram formation. Uniform pair interactions make each row bound exact. For xᵢ = n eᵢ−1ₙ embedded in 64D, m ∈ [0,1], aᵢ=0, X fixed part zero, k upper endpoints yield ‖X‖² = n k(n−k). Thus H=32 at n=16 and H=256 at n=64 are sharp. The rank method certifies both and withholds one unit below. Four branch levels alone held the 16-page equality case.

**Discrete scalar totals.** core/bands.py groups signs by r = Σσᵢhᵢ. For each r retain the greatest attainable Σ2σᵢ C·vᵢ by dynamic programming. Add ‖C‖²+Σ‖vᵢ‖², subtract (b+r)², and charge 2Σ_{i<j}|vᵢ·vⱼ|. Maximize over r. Exact when the uncertain vectors are mutually orthogonal. State count is capped using the scalar gcd. Never silently round an allowance to force fewer states. On a designed 63-direction 64D example, 273 distinct totals suffice in the last layer. A wide scalar range may defeat this route.

**Small exact subset.** core/focus.py keeps the old split for pages outside the chosen set, combining their vector anchors and certified scalar allowances into a fixed term. The selected pages stay intact. For each fixed endpoint choice their exact vectors can only improve on the triangle bound that compressed them. Hence, with a common split and exact inner decision, enlarging a nested set cannot lose a pass. Priority is width times max(0, norm minus absolute allowance), with an upward norm. Fixed choice is heuristic. Three selected pages certified 321 of 696 edge cases, up from 29. Six reached 463 but only one of the 120 edge cases at 12 or 16 pages. Do not expect a fixed small subset to cover diffuse uncertainty.

**Other structure.** stream/STREAM.md gives an O(nD) two-pass sufficient screen, exact through two uncertain groups. Its coordinate bound can loosen under a rotation. plane/PLANAR.md gives an exact directional sweep when the lower-endpoint aggregate and uncertain increments span at most two dimensions. The sweep can be applied to a surrogate plane only after charging projection residuals. The 256-page full-rank example is close to planar by design.

## 5. Axis-aligned active errors can still dominate

At fixed delivered z, one can improve the active proof without changing a single returned byte. For a chosen center p take

    r ≥ upper_norm(Σactive mᵢ (uᵢ−p)) / lower_mass(active).

Here uᵢ are the exact active values. A valid enclosure over every active weight makes p,r a ball for the exact active mean. core/center.py uses rational Taylor enclosures for the exponential of each exact dyadic score and an outward box bound on the residual. First it uses p=z, then a rounded weighted mean of exact values using midpoint weights. The midpoint choice is only a proposal. The recomputed residual radius pays for the center's rounding. The original split and new Gram decisions agree on all 60 synthetic heads at each refinement, going from 25 to 36 to 38 passes. The full direct reference found 38 within tolerance and 22 outside. The remaining two gains at the last step are zero-based heads 37 and 38. The original eight active tokens were reread. An engine would need resident data or an equivalent accumulator. Do not count this as free.

## 6. Limits and implementation obligations

- Cover every allowed position once, use the same shift for every mass, include mandatory active terms, verify returned precision, and bind input, mask, group membership and output bytes. A valid ball can be much wider than the true uncertainty.
- Charge score, exponent, value and final arithmetic errors exactly where needed. The transformation itself needs outward rounding. For variable products with unknown signs use intervals or exact dyadics. A point estimate of J, a near-equality test or an unverified truncation can incorrectly accept. For approximate graph coefficients c₀,f₀,J₀ add absolute error bounds for the constant and every coefficient to the computed upper bound. Verify the sign guard independently and round the final upper bound upward.
- Timing requires matched trace replay, including failed screens, metadata traffic, promotion, and all-head success. The experiment measures coverage of synthetic boxes only. No retrieval or token ranking guarantee follows.
