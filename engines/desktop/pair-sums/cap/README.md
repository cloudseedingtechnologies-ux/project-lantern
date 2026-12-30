# Short proofs for difficult decisions

The main method's [wider proofs](../integration/README.md) choose up to 256 columns. Some exceeded 128 in the sensitivity test. The separate study here asks what happens when a verifier can consume only **128 additional fit terms at once**. It uses the same prepared information and integer checks. Numerical support selection can visit all 6,489 features. It can try different supports and visit substantially more than 128 features in total.

## Directly comparable with the illustrated problem

The 385 records are joined by all six input fields and the digest of all original BF16 words. A kept result is a proof of the original. A corrected result requires both a strict miss on the original and a separate acceptance of the replacement. The table counts the selected support in the final certificate. It is a histogram of the final proofs. It does not simulate stopping the entire calculation after that much work. In particular zero means no fitted correction columns, while key and coded-table work can still be necessary.

| Maximum final terms | Original PASS retained | Strict MISS with a new certified answer | Final proof exceeds cap |
|---:|---:|---:|---:|
| 0 | 324 | 0 | 61 |
| 16 | 333 | 11 | 41 |
| 32 | 333 | 22 | 30 |
| 64 | 333 | 24 | 28 |
| 96 | 333 | 39 | 13 |
| 128 | 335 | 50 | 0 |

Together with 1,343 earlier positives, the 1,728 main cases had 1,678 unchanged and 50 replaced answers. Peak 127. This used 3,225 final terms and 3,373 attempted terms across the 1,728. The 50 changed answers alone used 2,963 final and 3,111 attempted. The additional coordinates, state and proof engine differ from Astra's original two-sided demonstration. This comparison counts the original accuracy challenge and the subsequent corrected delivery separately.

All 288 sensitivity IDs fit at most 128 terms. Of these, 255 retained the original and 33 got a certified replacement. The largest replacement error was at most 0.25322%. Every output and witness matched in the second input order. The earlier combined rule required 146, 159 and 137 columns on three of these cases. The new search also eliminated the other nine longer proofs.

## Full comparisons

| Study and policy | Case IDs | Unchanged | Corrected | HOLD | Peak fit | Terms in returned proofs | Attempted terms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier streams, wider | 6,912 | 6,580 | 332 | 0 | 170 | 27,169 | 29,297 |
| Earlier streams, 128 | 6,912 | 6,580 | 332 | 0 | 128 | 27,007 | 34,127 |
| New streams, wider | 1,728 | 1,553 | 175 | 0 | 172 | 14,689 | 14,689 |
| New streams, 128 | 1,728 | 1,553 | 173 | 2 | 128 | 14,344 | 21,128 |

**No universal 128-term guarantee follows.** Earlier results are retrospective, including all twelve shorter proofs. All twelve got a new witness. Six already accurate originals retained exactly the same words, and six already corrected answers received different valid replacements. One of the latter got closer and five got farther from truth. All remain below the 0.5% replacement ceiling. Across the six previously long retained cases and six previously long replacements, ten new proofs used direction selection and two used scalar exchanges.

The 24 new streams were fixed after that design, yielding 1,728 case IDs, 1,712 distinct numerical inputs. The two HOLDs remain HOLD in this study. Their previous guesses were both inaccurate. All 1,726 common returned vectors matched between policies. The wider rule was already available and was applied separately after the capped experiment. With support 151 and 172, its two additional results had at most 0.17069% and 0.14318% error. See the [matched rows](comparison.json) and [per-order audit](../capcheck/README.md).

The maximum number of different indices in the union of a single retrying case's fit attempts was 355 on the earlier set and 555 on the later one. Each of the two HOLDs spent 3,328 attempted terms in 26 fits. A HOLD has zero returned terms. In the machine summary `terms` includes the last attempted fit on each of the two withheld cases, giving 14,600. The corresponding delivered count is 14,344. In `usage.jsonl.gz` the historical `winner` field is the last attempted strategy, which can also have status HOLD. Check the actual delivery field before claiming a success.

The original frozen script is a research experiment. Only the checked fits have a 128-column guarantee. On an unobserved multi-block refusal, the generator could compute and discard a higher rung. A zero orientation or zero variance would also invalidate the floating hint. [The live research option](../live/README.md) constrains the generator itself and handles the zero cases. This distinction has no effect on the archived integer verdicts.

## Derivation

The new part selects promising columns for the existing proof. Let y here denote the normalized scalar score residual in pair space, before fitting. It is distinct from the attention target in the main document. Let X contain unit candidate **rows** obtained after pair differencing, mass weighting and removing the known total direction. Fix a unit direction t in the 64-dimensional output space along the initial shifted error. The doubled quantization residuals, projected against the same mass direction, form a matrix E. Define $g=Et/\|Et\|$ if this denominator is positive.

The coefficient geometry gives $\|g\|=1$ and the moment bank gives all inner products $Xg$ without querying a dense reference. For example, the signed pair difference with coefficients $m_i F_i-m_j F_j$ contracted against $2V_i-x$ equals twice the value moment minus twice the known sum contributions $m_j F_j\delta$ and the coded part. When masses differ, remove the additional known $d$ component from [METHOD section 4](../METHOD.md). In code the denominator includes the appropriate factor $n\sqrt L$ with the scaled Gram. We use this unit-vector interpretation on paired geometry only.

For a selected subspace with orthonormal columns Q define $a=Q^\top y$, $b=Q^\top g$, $r=y-Qa$ and $v^2=1-\|b\|^2$. Consider the linear-direction surrogate

$$
\min_h \big[\sigma b^\top h + \|y-Qh\|\big]
= \sigma b^\top a+\|r\|v,\qquad \sigma=\pm1.
$$

When $v>0$ the minimizing coordinates are $h=a-\sigma\|r\|b/v$. Indeed, for a fixed displacement length the linear term is smallest antiparallel to $\sigma b$. Differentiating the remaining convex scalar expression yields the formula. If v is zero take the infimum, which can require an unbounded displacement. No such limit authorizes a numerical claim.

For a new unit direction u orthogonal to the selected span, put $p=u^\top r/\|r\|$ and $q=u^\top g/v$. The normalized improvement is

$$
1-\sigma p q-\sqrt{(1-p^2)(1-q^2)}.
$$

This is the difference of the directional surrogate before and after adjoining u divided by $\|r\|v$. It motivates the direction score. Damping q, shrinking the tilt and limiting the iteration count are heuristics. They may be less successful and are never used to certify a pass. The two signs target opposite sides of the decision boundary. The scalar exchange alternative instead minimizes the ordinary residual length. In the original scalar-only screen it resolved just 2 of the 12 long proofs.

For the later joint exchange, remove basis row i and express its one freed unit direction as w, the normalized dual vector. Its known coordinates are $a_i'=w^\top y$, $b_i'=w^\top g$. For candidate row x the squared residual length after deletion is $\ell=\|(I-QQ^\top)x\|^2+(x^\top w)^2$. If it is positive, set

$$
p'=\frac{x^\top r+(x^\top w)a_i'}{\sqrt{\ell}},\qquad
q'=\frac{x^\top(g-Qb)+(x^\top w)b_i'}{\sqrt{\ell}}.
$$

The proposed projection product becomes $a^\top b-a_i'b_i'+p'q'$. The squared residual norms become $\|r\|^2+(a_i')^2-(p')^2$ and $v^2+(b_i')^2-(q')^2$. Substitution evaluates each possible exchange without rebuilding every QR factorization. These formulas follow by deleting and adding a single orthogonal direction. The full nonlinear Euclidean goal can disagree with this linear surrogate. Every proposed coefficient list is quantized, then the old integer receiver recomputes the full 64-lane claim and its separate replacement bound. The [post hoc cases](../live/independent.json) are outside this experiment.

## Reproduce and inspect

From the release root `python3 -IBS replay.py --short` checks the three full sets, including both orders, the signed decision on originals, all successful and unsuccessful integer trials, all final BF16 words, the independent raw interval reader and the matching tables. The uncompressed trace and state digests are in each `lock.json`. This is a long offline CPU replay.

* [Original 128 results](prior_scores/summary.json) and [retries](prior_scores/retries.csv)
* [Further 128 results](further_scores/summary.json) and [retries](further_scores/retries.csv)
* [Further wider rule](wider_scores/summary.json) and [matched differences](comparison.json)
* [Source commitment](../receipts/CAP.sha256), [initial schedule](PLAN.md), [integer evidence audit](../capcheck/README.md)
* [Earlier trial attempts](screening.json) include the scalar-only method, the directional search and the two later diagnostics. These diagnostic searches did not supply a label to either full batch. A successful replacement-only subcheck without an original strict negative is **never** an acceptance.

For a fresh search, under the original package versions, use `python3 -IB cap/batch.py prior --propose "$scratch/prior"`, then `python3 -IBS cap/evaluate.py prior "$scratch/prior" "$scratch/scores"`, substituting `further` for the other panel. The comparison at 256 uses `python3 -IB cap/wider.py --propose "$scratch/wider"` and `python3 -IBS cap/evaluate.py wider "$scratch/wider" "$scratch/wide-scores"`. Each output path must be new. Existing evidence remains intact.
