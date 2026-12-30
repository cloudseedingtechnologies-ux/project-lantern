# Unequal-mass witness audit

All six runs matched the archived state, witness bindings and decision records. There were no mismatched seals, unsupported verdicts, lost accurate originals or unverified deliveries. This statement covers the 14,976 archived physical records, including order repeats. It does not imply 14,976 independent questions.

## Recovery on the four previously imbalanced development streams

Each representation delivered on 288 distinct questions in both orders, preserving 258 accurate originals and correcting 30 strict misses. Of the 23 previously refused, three accurate originals survived and 20 strict misses were corrected. Neither receiver lost a prior delivery. Both changed the words on ten earlier replacements. The largest upper endpoints for relative replacement error were 0.2412380184038% with sum symbols alone and 0.2422942405705% with four-bit centroids. This is a retrospective recovery exercise.

## Separate 24-stream challenge

Every method kept the same 1,632 accurate originals and replaced all 96 strict misses among 1,728 distinct questions in both orders. Every changed answer passed the 1/200 bound and the 1/10 cross-check after BF16 rounding. The independent direct degree-72 enclosures agreed. No arm refused an answer.

| Representation | Projection | Total terms | Peak terms | Maximum Gram entry width in bytes | Peak replacement error upper endpoint |
|---|---|---:|---:|---:|---:|
| Sum only | On | 23,534 | 197 | 8 | 0.3063167035508% |
| Sum only | Off | 23,811 | 196 | 4 | 0.2816052078545% |
| Four-bit plus sum | On | 7,037 | 143 | 4 | 0.3146546431564% |
| Four-bit plus sum | Off | 7,106 | 147 | 2 | 0.3129532802059% |

Projection decreased total selected columns by 277 for sum symbols and 69 for four-bit. Support decreased on 178 and 54 questions, respectively, and increased on 76 and 29. With sum symbols the peak support increased by one. The largest Gram entry width doubled in both representations. On replacements whose words changed, projected sum had smaller error 43 times and larger error 52 times. Projected four-bit had smaller error 51 times and larger error 37 times. The four-bit representation also stores 32 additional bytes per pair. The comparison incorporates the recorded proposal choices. It does not prove a coverage or wall-time advantage from projection. The current data support weighted pairing across the listed imbalances, with only a small aggregate support saving from projection.

All percentages are outward upper endpoints. The machine-readable receipt records relative-error units of 10^−15 before conversion to a percentage, counts unpermuted questions once in the aggregate terms, and includes the physical counts separately. On the projected routes 2β reached 130,050. For controls on the supplied receipts after independent replay, run

    python3 -IBS compare_summary.py | cmp - comparison.txt

This optional comparison needs weighted/recovery/summary.json and weighted/dense/summary.json. It compares the six run totals, retention, replacements, refusals, support, peak error endpoints, prior recovery counts, order matches and stated correctness flags. It is separate from the independent arithmetic program.

## Independent reconstruction

Let m_i be a stored positive integer multiplicity and n their sum. For each pair (i,j), write Δ = V_i + V_j with Δ either zero or a signed coordinate unit. The verifier exhaustively checks candidate edges by squared distance using unit weights during pairing, then restores the physical multiplicities. It reconstructs the sum bytes, four-bit code words if active, pair order, controls, residual matrix and its width, histogram and D64 moments before comparing state seals.

Let H be either Δ or twice the four-bit centroid for the first endpoint. Define E_i = 2 V_i − H_i, d_i = m_i − m_j, and β = max(1, ||d||²) across pairs. In the ablation d is the zero vector while m and all weighted query coefficients stay unchanged. Write U = Σ m_i V_i over physical rows. For the centered arms,

    M = Σ d_i E_i = 2 U − Σ(2 m_j Δ_i + d_i H_i).

The raw row computation and the stored-total formula must agree. For an ablation M is zero. This independent implementation reconstructs two imputed endpoints per pair, in units of 2β,

    A_i = β H_i + d_i M
    A_j = 2β Δ_i − A_i.

The true endpoint errors are T_i = β E_i − d_i M and −T_i. Consequently dᵀT = 0. The checker constructs G = TᵀT/β from these projected rows with exact integer division and verifies that L I − G is positive semidefinite by exact elimination. Each input cap L is proposed by a shared spectral routine. Unlike subtracting a rank-one matrix after forming the raw Gram, this construction starts with projected vectors. All packed products have a checked bound on signed lane magnitude.

Let P be the exact floored exponential polynomial, f the fitted weights, r = P − f and c_i = m_i r_i − m_j r_j. For each recorded attempt, including the first zero-column fit after an unsuccessful ordinary test, the verifier recomputes

    hat = 2β n Σ m_i f_i V_i + n Σ m_i r_i A_i
    t   = β c − (cᵀd) d
    Q   = n² ||t||² / β = n² (β ||c||² − (cᵀd)²).

Both sums in hat run over all physical endpoints. The verifier separately checks the full polynomial contraction minus hat equals J = n Σ t_i E_i. Since t is orthogonal to d, J = (n/β) Tᵀt. It follows that ||J||² ≤ Q L and (BᵀJ)² ≤ Q BᵀG B. These inequalities are additionally tested against actual uncompressed residuals for the radius and every direction used. The raw contraction checks never select the route.

The response guard independently rescales the exact relative-error test with u = 2β. For p = 10 or 200 and complete rounded BF16 output z = Z/S, write K = (p² − 1) S and D = Σ m_i P_i. The transformed center is B = K hat − 16 p² n u D Z. Both Taylor charges and the target radius carry u. The radius on KJ already includes it through Q and G. The verifier applies the radius, directional, then one-block rational or strict separating test in order. The ordinary original-only pretest uses u = 1 without a split, even when the data admit pairs. Queries with constant scores are outside these six panels and the reviewer would explicitly stop on them. The angular review describes the full Taylor allowance and resolvent proof.

The input seeds, source polynomial, six decision locks and prior challenge decisions have fixed SHA-256 digests. The checker verifies the bodies against those locks, consumes the recorded integer coefficients and supports, reconstructs all query identities, compares each saved decision line byte-for-byte and requires full witness exhaustion. It checks the two physical orders form identical canonical tables before reusing the prepared state. Each physical order's proposals, outputs and direct degree-72 enclosures are checked again. The per-arm record digest covers both orders, all decision fields, supports, methods and direct error bounds.

## Reproducibility

In the directory containing this report run

    sha256sum -c SHA256SUMS
    python3 -IBS audit_weighted.py | cmp - receipt.json

The optional argument --scope repair or --scope challenge checks a subset and prints just that section plus the polynomial digest. A positional sources path selects the extracted v22 input directory's parent. The --root option selects the project root for the stored evidence. File lookup otherwise follows the script location, independent of the working directory.

This standard-library run used a single CPU process in Codex Cloud on Debian 13, with CPython 3.12.14. It reads the two earlier independent verifiers anglecheck/audit.py and crosscheck/recheck.py for input generation, integer moments, numerical primitives, rational bounds, BF16 rounding and a distinct degree-72 check. Shared primitives include scripts/latent.py, its intake dependency, and proof/spectral.py. It requires sources/v22/poly.json, confirm/streams.json, confirm/new/decisions.jsonl, weighted/challenge.json and the six weighted evidence directories. No candidate receiver, proposal search, judge, external producer, network or GPU is used. The replay verifies the saved integer proposals. It does not independently regenerate a floating search, certify runtime savings, or qualify real V72.
