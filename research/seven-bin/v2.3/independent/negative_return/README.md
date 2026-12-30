# Independent strict miss check

All 50 incorrect D64 candidates have a strictly positive rejection slack at their recorded trial. All 50 used the contrast route. At these same fitted weights and trial indices, 50 passed the split rejection inequality and zero passed the ordinary rejection inequality. This comparison concerns the observed trials only. A different fit or more terms could make another bound conclusive.

The largest saved negative witness selected 192 terms. The 50 negative witnesses used 3,968 terms summed over their final trials. The study also checked the recorded cumulative path charges, which include earlier trials. None of these counts measures runtime or storage.

## Method

The checker constructs the nominal comparison vector B directly from original raw values and residual scores, avoiding packed value moments. Project each original value row onto B first. Center the resulting scalars, then take sums and differences in equal-mass pairs. This computes the directional quadratic forms from scalar sums of squares without constructing any covariance matrix. The code checks conservation of both projected energy and residual energy under the pair split.

Write r for the centered residual including the Taylor enclosure and X for the exact comparison vector. A lower bound on the projection of X along B is obtained by subtracting weighted Cauchy–Schwarz charges and the uncertain Taylor mean from the squared norm of B. The ordinary charge uses one centered block. The split charge uses two blocks with a factor one half from the sum and difference transformation. A strictly positive slack guarantees B is nonzero and the projected lower bound exceeds the largest allowed 10% radius. Every square root in a penalty is rounded upward. Equality is inconclusive for rejection.

Each of the 1,728 records is matched by query identities, frozen BF16 bytes, chosen branch, trial index and counts. The checker assesses the 50 negative slacks directly, including every digit of the reported doubled integer slack. Positive certificates and route selection have separate audits. Earlier trials and minimality are outside this check. The signed slacks digest covers ASCII rows giving the receipt line, zero-based trial index, terms, ordinary slack, doubled split slack and best doubled slack, in that order, comma separated with LF termination.

## Reproduce

Use the v2.3 kit, extracted portable v2.2 parent and the CSV created by reject.py. Standard-library Python 3.12 suffices. The script imports the independent frozen reader and its raw-row arithmetic helpers.

~~~bash
set -eo pipefail
python3 -IBS projection.py "$KIT" "$V22" "$REJECT_CSV" | cmp - projection.json
~~~
