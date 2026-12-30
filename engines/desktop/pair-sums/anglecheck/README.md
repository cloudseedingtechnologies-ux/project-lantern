# Independent check of the two 1/200 follow-ups

This review concerns synthetic 64-dimensional, 1/16-scaled attention inputs and the final rounded BF16 words. The acceptance criterion for an existing answer is Euclidean relative error at most 1/10. A proposal must first have a proven strict miss of the original and then meet both 1/200 and 1/10. Refusals are separately visible in the counts. This is a retrospective review from the supplied integer witnesses. It is neither a new search nor a throughput or model result.

## Findings

Both saved follow-ups reproduced all 4,032 physical records apiece including state and query seals, output words, route and cost fields. In each, 2,761 accurate originals survived unchanged and the same 119 distinct inaccurate originals were replaced. Counting physical orders gives 188 replacements apiece. There were no refusals. The independent dense enclosures agreed with each accepted result. New vectors differed between the two methods on all 119 inputs.

| Distinct queries | Directional | Radius only for replacements |
|---|---:|---:|
| Valid replacements | 119 | 119 |
| First accepted by the radius | 5 | 119 |
| First accepted by directional sum | 19 | 0 |
| First accepted by single-block rational test | 95 | 0 |
| Tilted outputs | 4 | 0 |
| Peak upper endpoint of replacement error | 0.2898863629557% | 0.2263192632766% |
| Final selected columns across all queries | 9,480 | 12,348 |
| Maximum final support | 159 | 192 |
| Cumulative attempted columns | 9,480 | 28,712 |

Each changed directional answer used fewer final and cumulative columns. The directional answer also had higher relative error on 113 of the 119 and lower error on six. The error enclosures being compared were disjoint. This comparison combines a changed proposer schedule and a changed sufficient proof. It does not isolate their individual contributions. Counts of columns omit preparation, proposal arithmetic, and matrix tests.

The 114 one-block directional replacements used the radius four times, directional sum 15 times and rational test 95 times. Among five two-block replacements the directional sum proved four and the radius proved one. No multi-block acceptance required a one-block rational test.

## Arithmetic review

Let m count the copies of each stored row, n their total, U the weighted value sum, and S = 2^133. The integer polynomial P is the degree 30 Taylor sum at the exact grid score multiplied by 2^85 and floored. For scores in [-3,3], the absolute omitted series is at most (3^31 / 31!) / (1 − 3/32). Scaling, rounding up and adding one for the floor gives E = 3,206,557. Write D = ΣmP and e = 2^85 exp(s) − P. The replay requires D > nE. The degree 72 grid used for the separate direct check scales by 2^168, with per-row error at most two. It brackets the actual score-weighted sums coordinate by coordinate, with no division by a rounded norm.

For d = 2, let H approximate dV with integer centroids and R = dV − H. Half-centers come directly from the consecutive bins of [-16,16]. For a qualifying equal-mass pair (i,j), the signed delta is V_i + V_j. The replay forms H_j = 2 delta − H_i, so R_j = −R_i exactly. Given fitted f, residual r = P − f, a = Σmr, and c_i = m_i(nr_i − a), compute

    hat = d(n Σm f V + a U) + Σc H
    J   = d n Σm P V − hat = Σc R.

The replay computes the true polynomial J separately to check each inequality. It does not use J to pick an answer. The ordinary covariance is G = n Σm RRᵀ − (Σm R)(Σm R)ᵀ with coefficient energy Q = n Σm r² − a². For pairs, in each equal-mass class g, the columns of A_g are R_i at first endpoints, G_g = A_g A_gᵀ, and Q_g = Σ(c_i − c_j)² in that class. These formulas include the entire pair weight and the entire factor of two.

In both cases the residual is a sum of vectors in images of balls with squared radii Q_g and shape matrices G_g. Write L_g for upper bounds on the largest eigenvalues. The replay checks L_g I − G_g is positive semidefinite by exact elimination. Squared cross-operator norm is at most both L_g L_h and tr(G_g G_h), by submultiplicativity and the Frobenius norm. Therefore

    ||J||² ≤ Σ Q_g L_g + 2 Σ_{g<h} sqrt(Q_g Q_h min(L_g L_h, tr(G_g G_h))).
    |Bᵀ J| ≤ Σ sqrt(Q_g Bᵀ G_g B).

All upper square roots round outward. Use the resulting norm radius r0. The old pretest uses d = 1 without codes and a separate paired projection when available. The two paired spectral budgets intersect the constraints x ≤ L_plus, t − x ≤ L_minus and t ≤ 2 L0. Maximizing sqrt(p x) + sqrt(q(t − x)) uses t = min(2 L0, L_plus + L_minus) and x = p t/(p+q) clipped to the feasible interval, followed by outward rounding and division by two.

For p in {10,200}, put K = (p² − 1) S and z = Z/S for the **already rounded** vector. Expanding the difference of squares proves equivalence of p ||y−z|| ≤ ||y|| and ||(p²−1)y−p²z|| ≤ p ||z||. Scaling the latter by 16 d n S (D + Σm e) gives an exact left vector

    B + K J + d K n Σm e (V − U/n) + d (K U − 16 p² n Z) Σm e,
    B = K hat − 16 p² n d D Z.

Let L0 cap the original centered value covariance n Σm VVᵀ − UUᵀ. The last two terms have combined norm at most

    d K n E sqrt(L0) + d n E ||K U − 16 p² n Z||.

Subtract this charge from a lower bound on 16 p n d (D − n E) ||Z|| to form lo. Add it to the corresponding upper bound using D + n E to form hi. A negative lo cannot prove acceptance. First compare ||B|| + K r0 to lo. The directional upper bound on squared norm is ||B||² + 2 K Σ sqrt(Q_g Bᵀ G_g B) + (K r0)². On the original answer, a lower bound from projection onto B may instead prove strict exclusion beyond hi. Equality never proves exclusion.

For one covariance only, put b = ||B||², h = Bᵀ G B, h2 = ||GB||² and c = K ceil(sqrt(Q)). Completing the square at any rational t > L bounds the objective by b + t c² + Bᵀ G(tI − G)^−1 B. In the eigenbasis, λ/(t−λ) = λ/t + λ²/(t(t−λ)) ≤ λ/t + λ²/(t(t−L)). Hence b + t c² + h/t + h2/(t(t−L)) suffices. The replay uses exact fractions for all three trial shifts. Each bound is valid on its own, with no assumption about convergence. It also checks the one-block strict lower bounds with explicitly constructed separating vectors.

## Independence and limits

The verifier imports the earlier independent crosscheck/recheck.py for physical stream reconstruction, polynomial/grid arithmetic, BF16 lookup, integer moments, the separate degree 72 reference and basic integer routines. Shared data primitives are scripts/latent.py and proof/spectral.py. The latter proposes a cap and the audit verifies it independently. For odd multiplicity counts the process-local pairing helper returns no partition. No package file is changed. The reader consumes integer proposals in supplied order, validates all prefixes, and compares the exact canonical line only after recomputing decisions. It imports no receiver, fitting solver, archived decision function or external producer. Original follow-up files have fixed SHA-256 pins. The optional extra streams use separately recorded hashes and verify a decision lock when provided.

The two saved input sets contain no exact-group shortcuts. The verifier explicitly stops on an unexpected exact group or ambiguous dense interval. Its direct reference requires a proven nonzero numerator. Original zero-target and exact-group coverage remains in the separate synthetic controls. The scalar guard assumes its intermediate radius and matrices come from trusted reconstruction. A hypothetical caller supplying a forged radius can invalidate it. The actual audited path reconstructs the intermediate data and never consumes a claimed radius from the witness. The arithmetic checks do not qualify other receivers, resource accounting, search reproducibility, or real V72.

## Additional challenge

The optional mixed dispatch uses the angular path for one covariance and the radius-only replacement path for multiple covariance blocks. Its saved decisions also matched all 4,608 physical records. The 2,304 distinct queries contain 2,187 accurate originals. It kept 2,184 of those, replaced 97 inaccurate originals, and refused 23 queries. The peak upper endpoint across the 97 replacements was 0.2442966679503%. All deliveries met the relevant limits. Each of the 23 refusals occurred on an imbalanced stream with no full equal-mass partition. Twenty had inaccurate originals. Three were accurate under the dense bound, all with original guard HOLD at 256 columns.

| Seed | Draw | Radius | Gain | Original error upper endpoint |
|---:|---:|---:|---:|---:|
| 672226 | 3 | 1 | 16 | 9.8889476332070% |
| 672227 | 5 | 2 | 16 | 9.9800397623430% |
| 672228 | 3 | 1 | 16 | 9.8126153681135% |

The per-refusal file records both physical record IDs, seed, physical count, draw, radius, gain, original verdict, final support and an enclosing relative-error interval in units of 10^−15. These are challenge cases for future work. No evidence from this diagnostic was used for the saved decisions.

## Controls and limitations

The controls cover 13 small checks. In particular a nonzero numerator (exp(1/256) − 1)^9 rejects a zero answer even though an incorrectly squared negative margin would pass. The unrounded value 251/500 is within 1/200 of 1/2, but rounds to 129/256, which lies outside tolerance. A synthetic heavy pair has zero values, unequal scores and nonzero half-centroid error. Its contribution is required to avoid a spurious nonzero result for a zero target. Forging a zero intermediate radius would incorrectly pass this example if a caller bypassed reconstruction. Neither audited format accepts a supplied radius. Tests also reject a missing mass energy, missing cross term, corrupted evidence, and a 10%-only answer.

The first draft of the mixed-cross-term control used lengths three and four. Rounding the shortened bound up masked its strict difference. The final version uses lengths four and four, where omitting the factor of two rounds to seven instead of eight. The draft did not change either replay.

## Replay

Run the following inside anglecheck on a copy of the project. The first command checks the local review files. The next three commands emit the development, challenge and synthetic objects from receipt.json, in that order. The last command compares the per-refusal diagnostics. The optional --rows input is a directory with states.jsonl, decisions.jsonl and witness.jsonl.gz. A decision_lock.json is checked when present. A positional sources directory can follow audit.py or refusals.py when the v22 inputs are staged elsewhere.

    sha256sum -c SHA256SUMS
    python3 -IBS audit.py
    python3 -IBS audit.py --seeds ../confirm/streams.json --rows ../confirm/new
    python3 -IBS controls.py
    python3 -IBS refusals.py | cmp - refusals.jsonl

Requires crosscheck/recheck.py, scripts/latent.py and its intake dependency, proof/spectral.py, sources/v22/poly.json, receipts/extension.json, both saved follow-up directories angular and posthoc, and for the optional extra run confirm/streams.json and confirm/new. Standard library only. The full replays and refusal extraction ran in Codex Cloud on Debian 13 with CPython 3.12.14 and one CPU process at a time. The small controls also reproduced identically on CPython 3.13.5. Approximate wall times were 69 s, 65 s and 7 s for the three file-based checks. They are audit times, not benchmark results.
