# Raw-row terminal audit

The verifier in this directory independently re-evaluates the final proposal of both adaptive arms on all 1,728 original inputs. It rebuilds the raw values and keys using the frozen-input checker. It never imports the v2.3 sketch, fitting routines, packed moments, production gate or score script. It is a dense offline cross-check. Its cost is excluded from the online algorithm.

## Findings

- Both arms were checked on 1,728 queries, giving 3,456 final inequalities. The exact residual scatters, integer slacks, selected feature counts, selected pair counts, and three gate flags matched in every comparison.
- Each arm certified the same 1,678 accurate vectors. Each preserved all 1,343 earlier passing vectors, recovered the 335 accurate deferrals and refused 50 incorrect candidates.
- The checker verified the scaled degree-30 error bound against independently generated interval enclosures on every one of the 1,537 signed score ticks. It also confirmed every one of the 129 lifted exponential floors on their grid.
- These are the final trials only. This audit does not validate the numerical quality of the untrusted solver, the minimality of the selected channel count, first-stopping-point claims, or the separate contrast variant.

## Reproduce

Run the following with Python 3.12. CHECKER_DIR contains check_frozen.py and its verdicts.jsonl. V22 is an extracted portable parent. ADAPT_GZ is the two-arm proposal file and RESULTS_JSONL is the derived adaptive.jsonl.

~~~bash
set -eo pipefail
python3 -IBS terminal.py "$CHECKER_DIR" "$V22" "$ADAPT_GZ" "$RESULTS_JSONL" | cmp - terminal.json
~~~

## Bound and scaling

Use signed integer values V in sixteenths, output Z in BF16 subnormal units with scale S = 2^133 and scaled polynomial weights p in units 2^-85. Each histogram row represents multiplicity m. Write n for total multiplicity. Let r be p minus the D64 weighting and the integer feature correction. Let r0 be its weighted sum. Compute the nominal center directly as

    B = 99 S sum m [n p - (n r - r0)] V - 1600 n (sum m p) Z.

This expression uses the raw row vectors after subtraction of the centered residual. It differs computationally from decoding a packed fitted correction and adding the mass-weighted mean. For the centered covariance G = n sum m VV' - (sum m V)(sum m V)', we have the exact residual energy Rs = sum m (n r - r0)^2 / n. The unknown individual Taylor errors bounded by E contribute at most n E to the square root of that energy. For any unit direction u, weighted Cauchy–Schwarz gives the remaining directional charge

    99 S (sqrt(Rs) + n E) sqrt(u' G u).

Taking the direction B in the cross term of the squared norm and using a spectral upper bound on the squared remainder proves the directional test. The unknown scalar Taylor mass contributes an additional n E times the norm of 99 S sum m V - 1600 n Z. The available right hand side is 160 n (sum m p - n E) times the norm of Z. Norms and all cross terms are rounded conservatively by integer square roots. The final inequality is tested before consulting the independent dense verdict.

The live scalar support may contain every stored key. A feature count smaller than the number of distinct keys does not establish that the computation touches fewer than all keys. Both arms eventually reach equal coverage on this cohort. Any benefit from mixed pairs must be reported at a specific budget or as a reduction in selected terms.
