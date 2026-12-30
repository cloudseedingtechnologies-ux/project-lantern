# Project Lantern · Compatible Credit v1.3
## The Six Remaining Stars

Independent CPU-only mathematical study for Cloud Seeder and Astra, 27 December 2026. **Real V72 qualification stays on HOLD.** The promoted result concerns the disclosed normalized uncertainty model in exact arithmetic. It does not certify any arithmetic implementation, production router, real attention head or speed.

### What changed

All six previous holds are resolved by one algorithm. It treats the scalar credit penalty as part of a signed quadratic, fixes signs whose choice cannot hurt a maximum, pays for contradictory edge preferences and branches only when its remaining upper bound is inconclusive. Every pass in both 240-row suites has a separate checkable tree. There were 320 passes on 320 safe decisions and none on the 160 unsafe controls. The method has a finite budget and can hold on safe inputs outside these suites. Section 7 gives a concrete example and a complementary test.

Astra's conditioned merge is sound. It closes four of the six holds at the strict 256-record cap. The full solution used a different calculation. In particular no per-credit table is needed for the winning algorithm. The mathematical work extends the earlier pair and sign-elimination results. No historical priority claim is made.

## 1 · Lineage and experimental protocol

The starting point was /home/research/Lantern-Compatible-Credit-v1.2.mG6uHPAA/, Astralis 000004. The original 169-entry root manifest, the archive, and the selected checkpoint matched the supplied pins or their nested hashes. The parent report, handoff, fixture, frontier and merge implementations, screen, window calculation and Lean support were examined. A private temporary copy of the pinned 54-member ZIP replayed successfully. It reproduced 154 safe passes, six safe holds, and zero unsafe passes. No parent file was edited. See MISSION.md, baseline.log and parent.zip.

original.csv is the exact v1.2 decision CSV. The earlier fields named cap256 and method describe an intermediate width-two path. The historical **final** decisions and six misses come from the decisions section of stages.csv in the original package. original-labels.jsonl pins those rows and six.jsonl identifies the six individually. Original scores are in the unscaled integer units of the v1.2 higher-dimensional experiment. The older two-page grid is a separate regression replayed as part of the parent package.

The 80 development profiles consist of five 64-coordinate families, n in {4,8,12,16} and four seeds per cell. The generators in fixtures.py reproduce the original recurrence. There are chains with adjacent overlap, four-page clusters, a shared-coordinate hub, dense orthogonal Walsh patterns and dense mixed-sign patterns. Each profile uses the very same three credits as before. The 80 new profiles in blind.jsonl were generated before method selection, using independently derived, disjoint deterministic seeds from a fixed namespace. Their profile digest is d7b3bd1e4c50dac3a6eccc36c505aec66542a4d0efca7fdd17d9b7a22adcd2c7. The recurrence and family definitions were kept fixed.

The new labels were absent when the inputs, graph policy, and subsequently the 26-method campaign were hashed in inputs.sha256, policy.sha256 and selection.sha256. The development pilot preceded the holdout run. truth.py checks the selection pins before producing blind labels. No changes to the sealed solvers were made using holdout results. This is a procedural blind split under one investigator, with no external custodian or hidden model trace. The new observations cover different seeds from the same synthetic distribution. Additional diagnostics and the independent compact implementation are labeled as post-selection.

The new oracle splits each sum into a streamed prefix and at most 16 small suffix vectors. It evaluates every sign assignment in original coordinates, keeping the maximum squared norm N(s) by signed credit. The threshold is T = max over s of (ceil√N(s)−s). Exactly as before, credits are T−1, T and T+max(1,floor(T/8)). Each profile contributes one unsafe and two safe decisions by design. The estimator receives the input vectors, credit coefficients and D only. It receives neither T nor a maximizing mask. We check every deciding witness afresh. Each suite required 1,398,080 vertex checks. The oracle is separate from both the online state and the proof reader.

## 2 · The exact problem

Let z be the delivered answer, 0 ≤ τ < 1, d₀ = 1−τ² and R = τ‖z‖. The Euclidean identity

    ‖d₀y−z‖² − R² = d₀ (‖y−z‖² − τ²‖y‖²)

includes the zero-output case. Use exhaustive disjoint groups on a common nonnegative mass scale and a strictly positive total mass. Group i has conditional values in a Euclidean ball with center μᵢ and radius ρᵢ. Put xᵢ=d₀μᵢ−z and aᵢ=R−d₀ρᵢ. The robust unsquared comparison is ‖Σmᵢxᵢ‖≤Σmᵢaᵢ. Independent full balls can attain their worst error by alignment with the vector sum. Enclosing balls or boxes with correlations make this sufficient and possibly conservative. Overlapping residual coordinates are allowed. Shared tokens must still contribute exactly once. The earlier consecutive-window proof in parent.zip is the starting point for overlapping token summaries.

The unsquared deficit is convex in the masses. Therefore vertices suffice for box uncertainty. Include fixed terms and midpoint contributions in v and D. The half-width increments are uᵢ and cᵢ. For σᵢ in {−1,+1} the signed credit is q=Σcᵢσᵢ. Check D≥Σ|cᵢ| **before** squaring. This condition is necessary for the full box. If it fails, at least one corner has negative credit. A constrained set requires its own attainable lower bound. For all sign-guarded vertices define

    Q(σ) = ‖v + Σσᵢuᵢ‖² − (D+q)².

Certify if a valid upper bound on max Q is ≤0. A positive upper alone is a HOLD. A specific attainable vertex with Q>0 refutes box safety. The squared expression need not be convex away from those vertices.

## 3 · Why the six cases close

Write

    C = ‖v‖²−D² + Σ(‖uᵢ‖²−cᵢ²)
    fᵢ = v·uᵢ−Dcᵢ
    gᵢⱼ = uᵢ·uⱼ−cᵢcⱼ
    Q = C + 2Σ fᵢσᵢ + 2Σᵢ<ⱼ gᵢⱼσᵢσⱼ.

The negative credit square is fully included. The graph here is the signed quadratic graph of g. Graph ordering diagnostics later study the raw vector Gram graph, which can have very different sparsity. The root test visits no terminal credit classes separately.

### 3.1 Substitution and forcing

For a sign z fixed at i, add 2zfᵢ to C and zgᵢⱼ to fⱼ, then remove i. On the remaining signs, if |fᵢ|≥Σⱼ|gᵢⱼ|, then fᵢ+Σⱼgᵢⱼσⱼ has the weak sign of fᵢ for every suffix. One can choose sign(fᵢ), taking plus on ties, without decreasing the maximum. The opposite branch need not be searched. Recompute after each substitution. The equality case claims existence of a maximizing representative, not uniqueness.

### 3.2 Packing contradictory preferences

Start with H=C+2Σ|fᵢ|+2Σ|gᵢⱼ|. A zero field can use either preferred sign. For an edge that disagrees with the product of its two endpoint field preferences, the two fields and the edge cannot all attain their preferred signs. At least one term loses four times its magnitude in Q relative to H.

Give each field initial capacity |fᵢ|. In deterministic pair order allocate to each disagreeing edge an amount t equal to the minimum of its magnitude and the two unused capacities. Decrease both capacities by t. Subtract 4t from H. This remains valid even when triangles share a field. To prove it, split field and edge magnitudes into allocated and unallocated portions. On each allocated triangle the three preferred signs have negative product. Its allocated contribution is bounded by the sum of magnitudes less the mandatory loss. All portions are nonnegative and no field or edge is spent twice. Summing the individual bounds proves the result. This sharpens an edge-disjoint-only treatment without using an unsafe repeated deduction. SixStars.edgePacking is the unscaled one-triangle inequality.

### 3.3 Adaptive branching

At each node, try the fully preferred assignment as a lower witness. If it violates the comparison, safely return HOLD. A nonpositive H proves the entire node. Otherwise, if budget permits, split the highest absolute interaction row sum, trying the field-favored sign first. A single child hold can stop the attempt. A positive certificate requires both children. When both are evaluated the upper is min(H,max(left,right)). All recursive inputs are substitutions into the identical signed objective. Earlier successful tests remain valid. Returning the parent H on exhaustion preserves soundness. In this policy B limits both live search records and total node visits per decision. No precomputed corner labels enter the search.

If k signs remain after reductions, an unbounded search can take exponential time in k. In the actual primary runs, 218 of 240 development inputs and 215 of 240 holdout inputs ended at the root. The two suites used 339 and 321 total node inspections. The largest individual trees visited 23 and 11 nodes respectively. Every safe answer was certified. Equality occurred on one of the new safe decisions. The upper equals the actual maximum on 149 of the development passes and 146 of the holdout passes. A certificate often suffices without optimizing Q exactly.

### 3.4 Six individual decisions

The legacy column is the v1.2 final upper. Conditioned uses a separate pass for every reachable terminal credit under the strict live cap. Graph is the final signed bound. All entries are signed squared gaps. The final column counts visited graph nodes.

| Frozen row | Profile and D | Legacy | Conditioned | Graph | Exact maximum | Visits |
|---:|---|---:|---:|---:|---:|---:|
| 134 | hub.16.0, 51 | 4 | −20 | −20 | −20 | 1 |
| 224 | dense.12.2, 70 | 17 | −7 | −7 | −7 | 5 |
| 230 | dense.16.0, 84 | 663 | −5 | −5 | −5 | 7 |
| 233 | dense.16.1, 89 | 745 | −15 | −15 | −15 | 1 |
| 236 | dense.16.2, 81 | 897 | 1915/3 | −27 | −47 | 23 |
| 239 | dense.16.3, 80 | 450 | 818/3 | −34 | −110 | 11 |

* **134** — All 16 signs are forced. The shared coordinate alone does not create a difficult instance. Folded order in the strict merge also succeeds.
* **224** — Two splits suffice. The cumulative forced substitutions across its tree number 16. Four bands still give +17, eight bands reach −7. Explicit terminal filtering without the conditioned penalty is sufficient here.
* **230** — Three splits and 33 forced substitutions across the tree reach −5. Filtering alone gives +931. Conditioned merging is decisive on this dense example.
* **233** — Thirteen forced signs at the root leave an immediate decision. The filtered-only bound is +541. The conditioned bound also reaches the exact −15.
* **236** — The hardest primary tree uses 11 splits, 84 substitutions and 4,110 interaction visits under the implementation's counter convention. The final allowance of 20 squared units above the true maximum still certifies. At B=16 this row needs more work.
* **239** — Five splits, 31 substitutions. The upper has 76 squared units of slack over the exact maximum. It avoids reopening a page in this mathematical model.

All six are in six-analysis.csv with original mask identifiers and every alternative. The full trees are in original-proofs.jsonl and blind-proofs.jsonl. Records use the least significant mask bit for sign zero, with one for plus.

### 3.5 Independent certificate verification

proof.py reads a preorder certificate, reconstructs the physical vector and scalar credit after each substitution, and recovers fields by differencing two signed squares. It independently reconstructs signed edge capacities, rejects unsupported forcing, requires both branches at each split and demands a nonpositive bound at every terminal leaf. It rejects trailing records and incomplete trees. Five deliberate changes to a saved tree were rejected. Verification does not rely on the search's reported optimal mask. The direct coordinate oracle is a third line of evidence. These are independently implemented checks by the same investigator, without external peer review.

compact.py is a second, iterative implementation of the chosen policy, with a 200-word typed work array on the guarded 16-sign interface. It matched all 480 decisions and the certificate upper values on all passes. It was written after sealing the policy. The exact operations, state definition and measured memory are in COSTS.md and ARITHMETIC.md.

## 4 · Astra's credit-conditioned support

Suppose s is the prefix credit, q the final credit, r=q−s, c the remaining coefficients, η the remaining signs, and d the difference of old and representative future projection vectors. A compatible suffix satisfies c·η=r. For **any** scalar λ,

    d·η = λr + (d−λc)·η ≤ λr + Σ|dⱼ−λcⱼ|.

The bound holds for each feasible η, so it holds for their maximum and one may minimize the right side. If an old prefix score is pᵢ and the common projection is w*, the justified merged score for that class is

    p*(q) = maxᵢ [pᵢ + 2 H(wᵢ−w*,q−s)].

The factor two comes from the quadratic cross terms. The same-credit restriction ensures that the full suffix quadratic, the fixed terms and −(D+q)² are identical for the comparison. The support may be negative, which can legitimately lower the representative's score. The zero multiplier always permits the original L1 bound. A favorable conditional score cannot be transferred to a different final credit. An empty class contributes no candidate and must be proved empty. The implementation computes the exact integer reachable set before applying this test.

### 4.1 Minimization, attainability and integrality

For cⱼ≠0, put xⱼ=dⱼ/cⱼ and wⱼ=|cⱼ|. Terms with cⱼ=0 add |dⱼ| independently. The one-dimensional convex objective is a constant plus λr+Σwⱼ|λ−xⱼ|. With W=Σwⱼ, the far-left slope is r−W. At each ordered breakpoint xⱼ it jumps by 2wⱼ. The first breakpoint whose cumulative weight reaches (W−r)/2 is a minimizer. At r=±W an extreme breakpoint also works. If W=0 only r=0 is feasible. Negative coefficients are included through the signed ratios. When |r|>W even the continuous slice is empty. Inside this range a discrete class may still be absent.

This is the exact support of the **continuous** slice −1≤ηⱼ≤1. For an optimizing λ choose every non-tied ηⱼ as the sign of dⱼ−λcⱼ. Tied coordinates can range over the box. The zero-subgradient condition says precisely that the resulting credit interval contains r. This yields equality in the bound. For binary signs, equality holds exactly if the tied coordinates can make up the same remaining credit by signed sums. For a band an optimizing assignment must also attain the larger multiplier endpoint whenever λ≠0. With equal nonzero coefficient magnitudes and attainable r the tied sums run along the same parity lattice, so an attainable single class has no integrality gap in this support problem.

For integer data the reachable set is generated by a bit set. Start with bit zero and union each current set with its shift by |cⱼ|. Bit k means credit 2k−W. Distinct totals can grow exponentially for dispersed large coefficients. The 64-dimensional development and holdout fixtures have W≤48, so masks use at most 49 bits. No rounding of coefficients is used to reduce the number of states.

### 4.2 Bands

For a terminal interval [a,b] subtract the current s and intersect with the exact reachable suffix set. Let [l,h] be the hull of its surviving values. If none survive skip this state for this band. A valid bound is

    minλ max(λl, λh) + Σ|dⱼ−λcⱼ|.

Using the literal endpoints a−s and b−s is also sufficient and can be looser. At λ=0 the unconstrained sign maximizers give credits in the continuous interval [M−T,M+T], where M=Σ over dⱼ≠0 sign(dⱼ)cⱼ and T=Σ over dⱼ=0 |cⱼ|. If the credit band intersects it, zero is optimal. If the desired band is strictly below it use the weighted quantile for r=h. If above, use r=l. This follows either from the subgradient at zero or from the two half-lines of λ.

An exact discrete alternative keeps the best d·η per attainable suffix credit and takes the largest over the interval. It is used only while both of its live layers fit the state ledger. On overflow the valid continuous penalty remains. Computing this correction on every merged row can be costly. At B=256 the discrete four-band method tightened scores without changing either suite's four-band pass count.

The finite algorithm uses one terminal band at a time. Prefixes are removed only when no suffix can enter that band. For each surviving exact prefix credit it sorts the projections, allocates groups and uses integer coordinate midpoints. The score compensation compares each original projected contribution with the representative under every continuation allowed by that band. When extending a state by one sign, use the same partial score plus the signed field and signed future effect. Appending the new projection row preserves the prefix upper bound by substitution. Taking a maximum over all histories represented at one state and then applying the compensated merge preserves it again. Induction to the terminal step gives an upper bound for every assignment in the band. Only at this step subtract (D+q)² with the **same** final q. Take the maximum over a cover of all reachable q. Positive bounds are never reported as certificates.

Fixed partitions use 1, 2, 4 or 8 contiguous ranges of the full integer credit interval, with empty ranges dropped. Adaptive refinement starts at the full band, splits only positive bounds, stops at a singleton, nonpositive bound or depth three, and inherits the minimum with the valid ancestor bound. The exact-class method makes one pass per attainable q. Scores are never shared across disjoint q. If even distinct credit labels do not fit, a sign-independent absolute-interaction upper bound takes over for that band. The caps count intermediate states as well as the output layer.

### 4.3 Direct challenges

| Control | Result |
|---|---|
| A, c=(1,1), d=(1,1) | Original +3. At q=−2,0,2 the exact and conditioned scores are −9,−1,−1. Maximum −1. |
| B, c=(1,1), d=(2,2) | At the same credits both give −13,−1,+3. Looking only at zero would falsely certify. |
| C, c=(1,2), d=(1,0), r=1 | Continuous +1, binary −1. Only (−1,+1) is feasible in the sign set. |
| Missing factor two | One remaining sign, c=0, d=1, prefix −1. The incorrect maximum is 0, the true maximum +1. |
| Empty class | c=(2), r=0 is continuously feasible but unattainable in signs. |
| Negative coefficient | c=(−1), d=(−1), r=1 has only η=−1 and support +1. |

support.py compared the weighted rule and independent rational kink evaluation with exhaustive binary choices in 29,216 nonempty small bands and checked 21,512 empty cases. The discrete DP matched every exact support. The finite enumeration includes empty suffixes, zero and negative coefficients. See controls.json for exact counts. challenge.py separately exercised six strategies on 480 small signed instances, producing 2,874 sound finite upper checks and six negative-credit guard outcomes.

## 5 · Common components and latent coordinates

To avoid confusion with the midpoint v, denote the candidate common vector by a and the transformed sign increments by rᵢ=uᵢ−cᵢa. At fixed q,

    v + Σσᵢuᵢ = (v + q a) + Σσᵢrᵢ.
    ‖v + Σσᵢuᵢ‖² =
        ‖v + Σσᵢrᵢ‖² + 2q a·(v + Σσᵢrᵢ) + q²‖a‖².

All terms are necessary, including the fixed midpoint cross term. The credit stays D+q. For k=Σcᵢ²>0, b=Σcᵢuᵢ, completing the square in Σ‖uᵢ−cᵢa‖² gives a=b/k and excess k‖a−b/k‖². When k=0 the common shift changes nothing. The experiment uses transformed integers kv+qb and kuᵢ−cᵢb, with denominator k² on the final squared gap. The off-diagonal formula is evaluated once per profile and all fixed-q field updates use exact products. coordinates.py checks the transformed Gram identities against direct vectors.

The least-squares residual is the left projection (I−ccᵀ/k)U for U having the increments as rows. Its rank drops by one exactly when c is a nonzero column-space vector of U. Rank reduction alone need not remove costly pair interactions. A common coordinate is removed exactly when its column is proportional to c. In a hub with private disjoint coordinates, subtracting just the exact shared loading can eliminate every edge. Least squares can also subtract components of the private coordinates and introduce new coupling.

Three controlled choices were compared on off-diagonal edge count, L1 interaction mass, squared Frobenius objective and weighted natural span in gauges.csv. The coordinatewise weighted median of uᵢⱼ/cᵢ with weights |cᵢ| minimizes the sum of absolute residual entries in each column. It is a candidate for sparse structure, without a guarantee of minimum edge count. On the matched eight-page hub, no transformation gives 28 edges and ordered off-diagonal L1 mass 1,116. Least squares gives 28 edges and 31/5. The median leaves zero edges. In a two-page orthogonal control least squares creates an edge. Across the 16 chain profiles the nonzero edge total rises from 144 to 870 under least squares. In the dense orthogonal profiles it rises from 0 to 685. Compare gauge against filtered for an equal terminal partition, since the transformation itself requires fixed q.

A useful invariance is H(d−αc,r)=H(d,r)−αr by changing the multiplier. For equal-credit prefix differences, shifting the increments alters their future projection difference only along c. For a consistently transformed representative and exact final class, the linear shift cancels against the changed prefix score. Pure translation of this kind cannot cure the integrality gap. Practical differences arise through changed grouping, sparse structure, representative selection or a weaker unconditioned penalty. The transformation experiment explicitly separates the filtering-only and least-squares versions.

### 5.1 Low rank and a paid remainder

For the raw Gram matrix use G=Dg+BBᵀ+E. Absorb diagonal contributions exactly since all signs square to one. Keep the latent total t=Σprocessed σᵢBᵢ. Extending by z at i adds 2z Bᵢ·t to the internal cross score in addition to the unchanged linear field, and changes t by zBᵢ. When centers in latent space merge, use their induced differences on the remaining rows Bⱼ. This costs O(r) stored projection entries per state for rank r, with extra work to evaluate compensation over the suffix. It is most useful for genuine low-dimensional structure.

For every omitted symmetric off-diagonal term pay 2Σᵢ<ⱼ|Eᵢⱼ| once. This follows by expanding the signed quadratic. Equivalently a certified Frobenius bound gives |σᵀEσ|≤‖E‖F‖σσᵀ‖F=n‖E‖F. A small unscaled norm alone cannot justify a pass. For four identical scalar increments with zero credit coefficients and D=3, the exact vector square is 16. Keeping diagonal 4 and adding even 4 as an upper on the bare residual norm √12 would pass against 9. The missing factor matters. For (100,1) and (0,1), discarding the lone cross interaction gives 10,002 while the true square reaches 10,004. The threshold (20003/200)² lies strictly between them.

The rank-1/2/4 ablations select actual columns according to their absolute pair contribution and charge the residual using full Gram information. The Gram construction is included. On the development data they certify 83, 85 and 92 safe rows at B=256, well below the strict full-vector merge's 147. The compressed representation has no general tightness advantage. The savings in latent dimension can be overwhelmed by the price of discarded interactions. The implementation also pays for the latent-to-physical compensation.

## 6 · Interaction order and monotonic refinement

A small separator and a small numerical frontier are related, but different. At a cut X|Y the exact raw projection is G_YX σ_X. A future state also needs c_X·σ_X. If b past vertices touch Y, at most 2ᵇ times the number of attainable credits is needed. Bandwidth r in an ordering implies b≤r. More tightly the state count is the number of distinct signed sums in the augmented cross-cut map. Rank bounds the dimension of its image, without necessarily bounding the number of values. One row with coefficients 1,2,4,… has rank one and 2ⁿ distinct signed totals. Repeated small integer coefficients can give very few totals even on a clique. Exact zeros matter. Small nonzeros can be removed only with a stated charge.

orders.py compares natural order, end folding, minimum degree and minimum fill with induced fill, a greedy exposed-frontier criterion, minimum weighted cut increment, recursive BFS level separators and reverse Cuthill–McKee. A pre-enumeration predictor compares four inexpensive candidate permutations, preferring smaller discarded weight beyond distance two, then smaller weighted length and earlier small credits. It uses no labels or oracle estimates. It reaches 148 safe decisions on each suite in the strict merge. Full-width folding alone can make performance worse.

diagnostics.py measures bandwidth, maximum exposed prefix, cutwidth, weighted cut, cross-cut rank and state count. For all 40 profiles with n≤8 it computes individual optima. Bandwidth uses exhaustive permutations. Subset recurrences minimize the maximum boundary or state count accumulated so far. The exposed-vertex optimum is the vertex separation definition of pathwidth. Treewidth uses the minimum peak remaining degree with fill, where two surviving vertices are connected if joined by a path through eliminated vertices. This is a comparison of different resources. There is no assumption that one permutation minimizes all objectives. These offline searches are excluded from the cheap predictor.

| Eight-sign profile, seed 0 | Bandwidth | Pathwidth | Treewidth | Cutwidth | Smallest peak exact state count |
|---|---:|---:|---:|---:|---:|
| Chain | 1 | 1 | 1 | 1 | 20 |
| Cluster | 3 | 3 | 3 | 4 | 36 |
| Hub | 7 | 7 | 7 | 16 | 64 |
| Walsh | 0 | 0 | 0 | 0 | 14 |
| Dense | 6 | 6 | 6 | 15 | 64 |

### 6.1 Nested bounds

The original hub reversal was reproduced from the pinned v1.2 code. For eight signs, seed 38, D=30, truth −19, the old retained caps 15 and 16 yield −3 and +9. The valid incumbent stays at −3. For the same mathematical problem, the minimum of two sound upper bounds is sound and no larger than either. Never transfer an incumbent to a different mask, output, scale, tolerance or uncertainty set without proving containment.

A stronger hierarchy enforces pointwise domination. Given a parent representative (p,w), permit child (p',w') only if it covers every member of its own subgroup and

    p' + 2‖w'−w‖₁ ≤ p.

Then p'+2w'·η≤p+2w·η for every continuation. Reusing w with the same compensation rule on fewer members is always feasible. At a singleton the original member is feasible. Split one group, recompute just its children, and keep all other bounds. No previous improvement can disappear. At a fixed credit the analogous condition uses 2H(w'−w,r). For an interval use the compatible band support.

Nested membership alone is insufficient. Four equally scored projections at (±2,0),(0,±2) have midpoint zero and paid score 4. Grouping the two positive vertices gives midpoint (1,1) and paid score 4. Its value at continuation (1,1) is 8 instead of 4. The domination test rejects that recentering.

monotone.py materializes a six-sign prefix on 40 smaller development profiles plus the historical reversal, then refines the highest upper cell using the local score inflation as a tie breaker. The original and child envelopes were compared on 144,536 actual continuations. All child inequalities passed. Initial envelopes certified 29 cases. Singleton refinement matched all 41 exact maxima. This is an isolated hierarchy test with suffix evaluation, separate from the bounded online solver.

refine.py tests a cheaper alternative. It records the largest single merge score inflation, the credit where it arose and the layer that introduced the page. It conditions that sign both ways, recomputes, and clamps each child to its ancestor. Two split levels mean at most seven passes. This signal identifies a particular local charge and is not a proof that the merge caused the final loss. The selective method recovers 152 and 153 safe decisions respectively. Its repeated work is included in the matrix. Independent partitions in the two documented refinement sequences produced 55 numeric upper regressions at B=256. Retaining the incumbent prevents loss. The historical 15/16 example gives a strict pass-to-hold reversal.

## 7 · Structured scaling and limits

### 7.1 Independent analytic families

structured.py evaluates nine families at n=32,64,128,256,512. The generator reports actual dimension, upper scores at the first integer pass and one unit below, and analytic and independent reference work separately. The rank and block constructions can be tested by their closed forms without a frontier table. No enumeration of 2⁵¹² assignments is claimed.

* **Rank 1, 2 and 4.** Each increment is a positive multiple of a single selected axis, repeated in a cyclic assignment of axes. Coefficients have a fixed small pattern. All signs minus simultaneously maximize the vector norm and minimize credit. The squared threshold term is the sum of squared axis totals. All use 64-dimensional embeddings.
* **Clusters.** Four increments per axis, with mutually orthogonal clusters. Maximum square 4n, same maximizing orientation. Dimension max(64,n/4), so the 512-page example uses 128 coordinates.
* **Dense mixed signs.** Repeated rows of the 64-dimensional Walsh construction. Distinct rows are orthogonal by pairing coordinates at a differing binary position. With r=min(n,64) directions, maximum square 64r(n/r)². These are dense signed vectors with repeated structure rather than unstructured random correlations.
* **Weak common direction.** A scaled 32-dimensional Walsh block with one additional shared coordinate, padded to 64. Distinct directions have dot product 1 against squared norm 2,049. Repetition is explicit. Maximum square 2,048·32(n/32)²+n². All-minus witnesses attain the upper bound.
* **Cycle.** uᵢ=4(eᵢ−eᵢ₊₁), final index wrapped, cᵢ=1 and v=0. For k plus signs the maximum squared norm is 128 min(k,n−k). Each transition contributes 64 and isolated minority signs attain the maximum number. A direct transition-count recurrence independently checks all k.
* **Cycle with a weak long chord.** A unit coordinate shared only by opposite pages adds at most 4 to the square. The bound is attainable at every k by placing minority signs on odd positions, keeping both chord endpoints equal. It provides a controlled test of charging a distant interaction.
* **Sparse plus rank one.** Add a unit coordinate common to every cycle row. The exact additional square is q². It cancels the credit q² term algebraically without losing the −2Dq term. The graph can be dense in the vector coordinates and sparse after credit absorption.

Cycles use max(64,n) dimensions, and the two augmented cycles use max(64,n+1). Thus the 64-page plain cycle is physically 64-dimensional. Its augmented variants use 65 coordinates. Structured cases of higher dimension are mathematical controls only. The count formula streams n+1 classes with one active class and scalar accumulators. The independent larger path table and all witness construction are offline verification work. structured-time.json includes these costs. The separated count should never be interpreted as the performance of the general solver on arbitrary large inputs.

### 7.2 Larger dense controls

gray.py uses a direct coordinate pilot at n=12 before attempting n=20 or 24 with seed 317. The reflected Gray walk stores higher-neighbor fields. Before flipping sign j all lower bits are fixed, with only j−1 positive when j>0. The J-dependent lower contribution can therefore be cached at initialization. Each flip updates only lower fields. Over 2ⁿ−1 flips the total lower updates are 2ⁿ−n−1. This is independent of the proof search. Reconstructing every per-credit maximizing assignment in original coordinates guards the recurrence. The 72 CPU-second ceiling, 1.6-fold forecast margin and explicit timeout are recorded in the source.

| n | D | Exact maximum | Graph upper | Nodes |
|---|---:|---:|---:|---:|
| 20 | 92 | 130 | 2458 | 6 |
| 20 | 93 | −9 | −9 | 19 |
| 20 | 104 | −1670 | −46 | 1 |
| 24 | 98 | 58 | 4670 | 16 |
| 24 | 99 | −109 | −9 | 177 |
| 24 | 111 | −2101 | −217 | 17 |

The 20- and 24-sign walks took about 0.32 and 4.98 CPU seconds respectively. Each size has one new profile, with three credit decisions from one reference walk. The 24-sign boundary consumed far more nodes than the original 16-sign worst case. The compact 200-word implementation deliberately rejects n>16. These larger profiles use the Python search with a separate Gram array.

### 7.3 A limitation of the winning method

For n=16 let uᵢ occupy two disjoint coordinates at 4 each, v=Σuᵢ, cᵢ=1 and D=32. Then ‖uᵢ‖²=2n, C=−n, every field is zero and every signed interaction is −1. The gap simplifies to

    Q(σ) = −(Σσᵢ)².

This safe equality case consumed 255 visits and returned HOLD at the graph budget. Its reported upper was +224. The earlier coordinate credit-square bound with zero shift is exactly zero because the supports are disjoint and the linear terms vanish. The 32-sign counterpart also reaches the cap. A universal guarantee from a fixed graph budget would be false. This control explains why the original cheap certificates should be retained alongside the new method.

## 8 · Formal and arithmetic scope

The upgraded Lean file imports Std only. The compiler version and all reported dependencies are in lean.version and lean.log. The promoted declarations are

| Lean name | Checked statement |
|---|---|
| SixStars.conditioned | Rational signed-list projection bound for each multiplier |
| SixStars.interval | Linear scalar maximum over an interval is bounded by endpoints |
| SixStars.band | Combined band inequality |
| SixStars.merge | Compensated replacement at an arbitrary common suffix, including factor two |
| SixStars.commonComponent | Shift identity by sign-list induction for one coordinate |
| SixStars.commonSquare | Cross term and squared common component |
| SixStars.keepBound | Minimum of two independently valid uppers |
| SixStars.invariant | Induction over a chain of covered partial-score transitions |
| SixStars.dominance | Local nonnegative-field forcing inequality |
| SixStars.edgePacking | Signed two-field, one-edge packing inequality |

Lean 4.36.0, commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9, reported propext, Classical.choice and Quot.sound for the promoted declarations. No admitted theorem is used. The first compile left two zero-case obligations. Its source and failure log are retained as evidence only. The checked recurrence invariant presupposes each local covered transition. This is a supporting lemma, not a machine-checked verification of all dictionary updates, bit masks, branch schedules or the whole algorithm.

Remaining bridges include instantiating the local rational inequalities for the intended real input model, Euclidean expansion and independent ball interpretation, weighted minimizer existence and support completeness, connecting the scalar common-square identity to full vector sums, global allocation bookkeeping and accepted search certificates, and sound finite-precision conversion. See ARITHMETIC.md for precise engineering obligations. Real W142 and V72 arithmetic are outside this work. No Carbon experiment was repeated.

## 9 · Next decisions

1. **Cobalt** — Replay the certificate trees and compact range guards against identical integer summaries. Keep the existing cheap scalar, two-page and disjoint-support credit-square tests. When reliable Gram data are already available, test the bounded signed search before the next physical read. Record root solves, node visits, arithmetic fallbacks, Gram setup, all-head status and every hold. No hardware change follows from these mathematical counts.
2. **Carbon** — Check the input scaling, product and signed accumulation bounds in ARITHMETIC.md, especially the dominance comparison and the factor-four loss in a packed triangle. Demonstrate outward certification on the equality controls before trusting a finite-width kernel.
3. **Astra** — The conditioned merge is valid. Distinguish terminal filtering from reduced compensation, and retain the same compatible final credit in the last negative square. Investigate weighted low-dimensional transformations against interaction cost, using the matched and unmatched hub controls.
4. **Codex Desktop** — Bind the input and mask hashes, actual delivered precision, certificate tree, state limit and method revision to each result. Require both children, recompute projections, and keep an arithmetic HOLD separate from a proved mathematical failure. Five deliberately malformed trees in challenge.py must be rejected.

The most useful next scientific step is a separately specified, independently held-out distribution of dense and nearly symmetric sign interactions. Include cases that defeat individual proof families. Preserve the graph and scalar upper bounds as independent routes, and decline if neither proves the result. This investigation provides no routing decision, model-level quality guarantee, hardware measurement or production promotion.


## 10 · Post-selection supplement

See SUPPLEMENT.md for two further tests using separate data or development inputs only. The first proves an upper bound on the cost of replacing a group of nonparallel increments by their signed sum. It preserves the exact maximum under a checkable variance and cross-term condition. The ten synthetic examples include a 512-page, 64-dimensional construction with no parallel rows. The second uses a signed Laplacian witness to resolve the symmetric equality case. It illustrates why even a true maximizing assignment can fail to give a short positive semidefinite proof. These findings were not used for policy selection or evaluated on the blind set.
