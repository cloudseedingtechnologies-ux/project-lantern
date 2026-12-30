# Independent offline checks for the v2.4 study

The review uses CPython 3.12 and the standard library. Point V22 at the original v2.2 folder containing fixtures.py, poly.json, observations and the D64 deferral table. Point ANSWERS at the JSONL file being tested and COEFF at coeff.json. Output directories must be fresh.

```sh
python3 -IBS independent/check_v24.py "$V22" "$ANSWERS" "$OUT/dense"
python3 -IBS independent/proofs_v24.py "$V22" "$ANSWERS" "$COEFF" "$OUT/proof"
```

Both readers reconstruct rows and queries and join by the full six-field request key. The first starts with the v2.3 independent dense reader check_frozen.py. The v2.2 artifacts, original output bytes and the earlier permutation study's ordered output bytes are pinned. For the four permutation pairs the pin uses keys in lexicographic order, with the BF16 vectors stored as 64 big-endian words. Each key is evaluated using its own row order. Each permutation is an additional test of one request, so 576 records here cover 288 requests.

The dense reader re-derives the legacy proxy with scalar row evaluations and rounds by binary search for the two adjacent BF16 candidates. Independently of the proxy and certificate, it bounds the true attention result using outward integer arithmetic on a 512-bit fractional grid. From the elementary squeeze on exp(2^-232) between 1+x and 1/(1-x), 224 squarings enclose exp(1/256). Multiplication gives every required nonnegative logit difference. The reader propagates all signs and the positive normalization interval and compares squared errors using the exact inclusive factor 100. A target whose enclosure includes zero requires exact cancellation in every score class, or the audit stops. Reported relative errors have outward units of 10^-15. When the two vectors coincide the verdict is reused. Retained output and proposed replacement are evaluated separately.

In the summary, delivered and new_accurate refer to the proposed new vectors. same_proof_old_pass refers to the historical bytes tested under those selected new proof parameters. This latter count does not supersede prior proofs. Neither check makes a policy decision about which vector to send.

The second reader re-derives each tilt by clearing the 30th-degree Taylor denominator, and tests the envelope of each selected coefficient tuple at all 129 core ticks and 33 residual ticks, using the independent dense reader's exponential intervals. It substitutes each original row directly into the proposed polynomial, forms the weighted means and second moments independently, and tests both trace and maximum absolute row sum for the symmetric scatter bound. It recomputes the denominator, squared error charge, nearest BF16 vector, two integer slack values, positive-denominator guard and both verdicts. The digest direct_rows_sha256 covers canonical generator-order rows [key,m,cap,D,rho,old_slack,slack,sha256(new_bytes)], one compact JSON list per LF-terminated line.

These checks do not run the candidate code or use its packed lanes, fit routine, sparse projections or moments. They test the recorded proofs and output vectors. They do not test minimal degree, timing, peak memory, unrepresented inputs or hardware execution.

## Compact branch

```sh
python3 -IBS independent/cubic_v24.py "$V22" "$CUBIC" "$COEFF" "$OUT/cubic"
```

CUBIC points at cubic.jsonl. This check binds keys independently and recomputes each selected proof from the original rows, then runs the dense accuracy check. In two_cell it removes exactly the two entries of multiplicity 256 from the cold scatter and recomputes their hot contributions separately. The direct cold squared charge is augmented by the nonnegative term Σ a c₂² z² (256 − z²). For the selected polynomials it checks the entire exponent grid, plus a separate hot-grid check at all gains. It verifies that the first flag in the supplied per-degree ladder agrees with the selected degree and verdict. Only the selected proof is recalculated, so the unused candidate flags and tie-breaking strategy remain outside this review.

The earlier primary results retain their original filenames. The compact audit emits cubic_summary.json and cubic_verdicts.jsonl. Both sets report the exact head-level criterion with tolerance 1/10. In all scripts the term fresh labels the v2.3 transfer sample relative to v2.2. These four seeds were already known before v2.4.
