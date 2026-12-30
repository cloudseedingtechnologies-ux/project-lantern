# Independent replay of the 128-column experiment

This check rebuilds both panels from the frozen scalar inputs. It imports no candidate receiver or floating search. It uses the independent arithmetic in `anglecheck/audit.py`, `weightedcheck/audit_weighted.py` and `crosscheck/recheck.py`. It shares the seeded row and question primitives and spectral cap proposal. It then verifies the proposed caps by exact elimination. The later panel's mass assignments and shuffles are regenerated separately.

## Replay

From the release root run

```sh
set -eo pipefail
python3 -IBS capcheck/verify.py prior | cmp - capcheck/prior.json
python3 -IBS capcheck/verify.py further | cmp - capcheck/further.json
python3 -IBS capcheck/directions.py | cmp - capcheck/directions.json
```

All checks use the Python standard library. They need the staged poly.json, the recipe files, the local source files named in receipts/CAP.sha256 and the five data files named in each decision lock. The receipts pin the source commitment and both decision locks. Compare the receipts against an independently verified package.


## Results

The table counts each case ID once, dropping its explicitly shuffled presentation. Different draw IDs can still describe the same numbers. The machine-readable counts are physical records including repeats.

| Panel | IDs | Kept | Replaced | Held | Final terms in delivered proofs | All attempted terms |
|---|---:|---:|---:|---:|---:|---:|
| Earlier cases, retrospective | 6,912 | 6,580 | 332 | 0 | 27,007 | 34,127 |
| Later 24 streams | 1,728 | 1,553 | 173 | 2 | 14,344 | 21,128 |

The verifier rebuilds the canonical state, query IDs, polynomial weights, mass-weighted residuals, integer decisions, all 64 original and delivered BF16 words, the selected proof, and usage for every row. It checks the selected path against the successful attempt, requires the preceding attempts to be unresolved and verifies all other integer evidence. It validates each support, including failed fits, as a list of no more than 128 distinct columns. Multiple trials may reuse columns. It checks order parity of the query, primary and additional integer fits, final decision and charged terms. The receipts include the per-retry degree-72 direct checks in addition to the certificate arithmetic. In each receipt `before` and `after` are enclosing integer pairs for relative error times 10¹⁵. An absent value for `after` marks a refusal. See the separate dense oracle for other rows.

Earlier, six correct originals and six repairs needed the additional search. Ten of these twelve completed with directional fits. The remaining two completed with a scalar exchange. All were already seen when this method was designed. The later set required only three retries. Each one is listed below. Charges include the initial trial.

| Seed, draw, T, gain | Original error, % interval | Decision | Fits | Total terms | Distinct columns across fits |
|---|---|---|---:|---:|---:|
| 1988211, 0, 2, 16 | 10.0168854206795–10.0168854206796 | HOLD | 26 | 3,328 | 555 |
| 1988214, 3, 1, 16 | 9.9715239335109–9.9715239335110 | Keep original | 2 | 256 | 249 |
| 1988223, 5, 1, 16 | 10.0120634602167–10.0120634602168 | HOLD | 26 | 3,328 | 551 |

A HOLD delivers no answer. In the frozen ledger `winner` on such a case is only the last fit attempted. Both refusals would add 128 final terms apiece if included in a simple sum of the last fit sizes. The delivered-only total excludes them. These limits and counts apply to the integer witnesses. They omit the full D64 evaluation, preprocessing, unsubmitted search candidates and other computations.

## Edge checks

On an actual retained retry and, when present, an actual replacement, the checker rejects 14 changes including the last output word, an incorrect state or input identity, 129 columns, missing proof, unused suffix, a boolean coefficient and altered costs. The receipts name all changes. The independent data reconstruction is essential. Recorded costs for verified fits are recomputed. The floating search work estimates are preserved as data only.

`directions.py` checks two legal examples that invalidate a normalization in an unrestricted floating proposer. All omitted coordinates are zero, with T = 1.

* Use five rows with (a₀, V₀, m) equal to (0,−16,1), (0,+16,1), (1,−16,2), (1,+16,1), (1,+16,1). Take u = e₀ and gain zero. Each key has zero total value. The first guard withholds and the vector being normalized is exactly zero. The original zero words are correct.
* For j from 0 through 8, set b₀ = j−4 and use three rows of multiplicity binom(8,j) each. The values in coordinate zero are (5,5,5) at even j and (5,−8,−12) at odd j. Use u = 0, d = e₀ and gain one. All three values have the same residual in doubled units. Thus the centered covariance vanishes even though the direction is nonzero. The true answer is (5/16) tanh(1/512)⁸ e₀ by the binomial identity. The original BF16 word `b51f` has the wrong sign. A direct degree-72 numerator interval independently proves positivity. The generic narrow relative-error display declined on this extreme scale, so this check uses a sign proof. The compressed guard excludes the old answer and cannot prove a replacement from its initial fit.

Both controls concern proof inputs and do not run the proposal code. For a new caller, handle a zero direction, zero directional covariance and zero remaining fitted residual explicitly. The directional score at unit balance can be interpreted as the normalized change in a signed scalar uncertainty endpoint after deleting one direction. For initial unit vectors with projections a and b, the two remaining norms multiply to sqrt((1−a²)(1−b²)). The score 1−s ab−sqrt((1−a²)(1−b²)) uses sign s. Changing balance is a heuristic. In the ordinary unpaired case the stored Gram includes an additional n, so the frozen normalized correlation is attenuated by 1/sqrt(n). The integer decision does not assume optimality of this search.

A separate implementation detail matters when generalizing. The frozen multi-block iterator requests its next rung before testing the rung number. If it were still undecided after a full 128 terms, it could compute and then discard a 160-term trial. All multi-block requests in these archived panels completed by 128. Future search code should cap the producer itself. The independent audit concerns the saved integer fits and makes no claim about arbitrary unseen proposals or real-model behavior.


## Execution

The full replay ran offline in Codex Cloud on Debian 13 with CPython 3.12.14 on one CPU thread. Observed wall times were about 124 seconds for the earlier panel and 38 seconds for the later panel. The later panel and both edge controls also produced byte-identical receipts on CPython 3.13.5. These times describe the audit only.
