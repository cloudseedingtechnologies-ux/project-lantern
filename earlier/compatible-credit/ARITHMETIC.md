# Arithmetic contract · for Carbon and Cobalt

These requirements are for the new mathematical certificates. They neither test nor clear the reported W142 failures. No fixed-point divide, softmax implementation, GPU kernel or real-model representation has been approved.

## 1. Integer inputs and storage

The scripts use Python arbitrary-size integers, exact fractions and no numeric tolerances for acceptance. The compact second implementation restricts its typed array to signed 64-bit integers and uses exact Python expression evaluation before assignment. This provides a reference for valid inputs. It is not a proof of compiler overflow behavior. A port must range-check every conversion, multiplication, subtotal and allocation. Overflow, a missing bound, NaN, infinity or unsupported input is a HOLD.

Put p for dimension, n for varying signs, V=max|vⱼ|, U=max|uᵢⱼ|, C=max|cᵢ| and D≥0. These symbols refer to integer coefficients after any agreed positive common scaling. For a nonnegative magnitude bound M, use at least 1+bit_length(M) signed bits, allowing both signs. For nonnegative indexing 0 through M use max(1,bit_length(M)) unsigned bits. These are sufficient storage prescriptions, not minimal two's-complement optimizations.

The guarded compact profile permits p≤64, 1≤n≤16, V≤3, U≤5, C≤3 and 0≤D≤256. The actual maximum D was 100 in development and 94 on holdout. Benefits of a tighter empirical D must not be used to weaken the guard.

| Quantity | Absolute bound at the guarded limits | Sufficient bits |
|---|---:|---:|
| Raw vector and credit components | 5 | signed 4, store at least 8 |
| D | 256 | unsigned 9, store at least 16 |
| Prefix vector coordinate | 83 | signed 8 |
| Signed credit offset | 48 | signed 7 |
| Total credit | 304 | signed 10 |
| Coordinate square summed over dimension | 440,896 | signed 20 |
| Squared credit | 92,416 | signed 18 |
| Raw vector Gram entry | 1,600 | signed 12 |
| Signed interaction | 1,609 | signed 12 |
| Initial field | 1,728 | signed 12 |
| Updated field | 25,863 | signed 16 |
| Absolute incident interaction sum | 24,135 | signed 16 |
| Magnitude of expanded signed polynomial | 533,312 | signed 21 |
| Conservative auxiliary graph allowance, 8 times that | 4,266,496 | signed 24 |

The field bound is pVU+DC+(n−1)(pU²+C²). Define T=p(V+nU)²+(D+nC)². Expanding the two nonnegative envelopes bounds the sum of absolute constant contributions, twice the absolute fields and twice the absolute interactions by T. Substitution only groups or signs these original terms. Absolute sums, preferred witnesses and packed charges use disjoint contributions or bounded repeated scalar factors. Eight T also covers signed-square differences and factor-four adjustments with ample slack for the stated loop order. Use widened signed 32-bit or 64-bit operations under the guarded inputs, including before unary minus and absolute value. Use signed 64-bit storage in the reference. Bound re-associations separately if changing the calculation.

Mask words require n bits each, or 2n bits when live and positive masks are packed together. The latter needs unsigned 32 bits for n=16. Watch the allocation of 1 shifted by 32. Use 64-bit mask arithmetic in the port. The global reachable-credit mask needs up to nC+1=49 bits in the two suites. The cap index through 1,024 needs 11 bits unsigned. Use checked 64-bit counters for these experiments. Structural descriptions of 2⁵¹² sign possibilities are arbitrary-precision counts, never iteration limits or allocation sizes. The dimension-128, 512-page and Gray diagnostics use Python integers with their own bounds. They are outside the compact profile.

## 2. Exact fractions and compensation

For dyadic or rational mass endpoints clear the two midpoint factors and all input denominators using a common **positive** scale for residuals and credits. Multiplying them by S scales every gap by S². If the centers and radii are enclosures, choose the correct directed side before conversion. The executable campaign already starts with integer v,D,u,c. It does not reconstruct them from real logits.

For the support problem, nonzero ratios dⱼ/cⱼ have positive denominator |cⱼ| after sign normalization. Sort using exact signed cross products with widened operands or equivalently the common multiplier L=lcm(|cⱼ| for cⱼ≠0), taking one when empty. The campaign has L≤6. Store L times the score. Shifted H terms use integer products and absolute values throughout. Multiplying L by any positive common denominator in d must be covered by the width guard. The continuous optimum can also be replaced by any exactly evaluated multiplier, at the price of tightness. With intervals a multiplier may be computed heuristically and then the entire inequality must be re-evaluated outward.

Least squares uses k=Σcᵢ²≤144 and b=Σcᵢuᵢ. The k=0 branch is identity. The transformed midpoint per coordinate is bounded by V'=kV+nC·nCU≤11,952, and the transformed increments by U'=kU+C·nCU≤1,440. Credit denominators enter as k², up to 20,736. A combined support and transform could require Lk²≤124,416. Current ablations keep the two experiments separate. More general ratios from the median gauge use the recorded lcm of positive reduced denominators. Bit sets and integer classes presume exact coefficients. A nearest-rounded credit is not an exact attainable label.

Here is a deliberately conservative workspace allowance for integer score operations in a merged DP. For the ordinary transform take k=1, V'=V and U'=U. For the common-component transform use the preceding bounds. Put

    A = p V'² + 2np V'U' + 8 n³p U'² + [k(D+nC)]².

Each projection component is at most np U'² in magnitude because addition contributes at most p U'² per step and the representative stays inside the coordinate hull. A difference is at most twice that bound. L1 compensation including its factor two is at most 4n²p U'² per layer. Summing over n layers and accounting for exact pair terms and paid dropped pairs fits the cubic term. A support minimizer at a breakpoint has |λ|≤max|dⱼ| for nonzero integer c. Temporary multiplier products and partial absolute sums can be larger than the minimized tax. For C≤3 and the implemented ordering, 64 L A covers these, sign changes and accumulated field terms. Under the guarded profile A is at most 52,552,512 in the ordinary case and 4,394,961,027,072 in the transformed case. The bounds 64·6·A need 36 and 52 signed bits respectively. Use widened 64-bit intermediates for those specific guarded kernels. Normalized Fraction comparisons between scores from **different** scales can need larger cross products. Retain arbitrary precision or check products in 128 bits. The same applies to diagnostics and proofs with different denominators. These range calculations are engineering obligations, not automatic clearance of any fixed-width port.

## 3. Directional enclosures and failure conditions

* Require complete token coverage, a common normalizer, positive total mass and exact identification of delivered output bytes. Validate that masks, causal boundaries, page identities and credits match the proof. Shared tokens cannot supply credit twice.
* Enclose d₀=1−τ² and every transformed residual component. For a fixed point approximation with Euclidean error e, debit an **upper** bound on e from the corresponding allowance at its valid mass scale. Lower-bound R when it is credit. Upper-bound radii and error costs. All subtracted products and uncertain products require endpoint-aware interval signs. Outward-round both ends of the mass interval.
* Lower-bound D−Σ|cᵢ|. Only a nonnegative lower bound enables the squared comparison. An uncertain sign on a deciding condition is a HOLD or a request for better arithmetic. An upper on ‖X‖² uses upper absolute coordinates. A lower on a square uses zero if its enclosure crosses zero and otherwise the endpoint nearest zero. This matters for the final negative credit square.
* For forcing, require the lower bound on the field magnitude to dominate the upper bound on every incident magnitude summed outward. Use the proved sign. For packing, allocate only certified nonnegative lower capacities on contradictory triangles with proved relative preferences. Start from an upward bound and subtract only downward-certified losses. An uncertain preference earns no such loss.
* Alternatively solve a fixed integer or rational surrogate with rigorous coefficient errors ε. Add εC + 2Σ εf + 2Σ εg to the final upper. This pays for every endpoint assignment at once. Exact reductions need then apply only to that surrogate, with the true sign guard separately verified. Never combine an optimistic surrogate result with an unverified rounding debit.
* Charge projection replacement by an upward bound on 2H or 2‖d‖₁. For a band, upper-bound both multiplier endpoints and their maximum. Include every feasible terminal credit. Do not discard a class on an uncertain membership test. If a discrete correction overflows, a valid continuous upper or ordinary L1 payment remains available. If the sign guard, common scaling, state accounting or integer arithmetic cannot be established, emit HOLD.
* Accept only a nonpositive certified **upper** after output conversion. All proofs in this package concern mathematical inputs. A passed synthetic case does not certify performance, retrieval quality, implementation precision or actual model behavior.

