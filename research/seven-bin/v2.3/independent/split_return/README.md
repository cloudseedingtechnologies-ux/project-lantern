# Direct paired terminal check

The offline checker reconstructed the two value scatter matrices from raw rows for the equal-mass pairs. For each sign, it computed the Gram matrix of pair sums or differences of rows nV minus the weighted value sum. Each matrix was then divided by n. The matrices added to exactly twice the ordinary centered scatter matrix. This directly checks the subtraction used by the paired implementation. An analogous identity was checked for the corresponding centered residual energies. Every row pair had equal multiplicities and every physical key in each prefix was distinct.

The terminal test was recomputed for all 1,728 contrast witnesses with zero discrepancies in the doubled slack or flags. There were 1,678 accurate passes, including 335 previously deferred accurate answers. At their terminal trial, 124 of those 335 passed the paired bound while the ordinary bound on that same proposed fit was inconclusive. A different sequence of unpaired fits can still accept all 335. The checker does not claim the paired method is necessary.

Run in a fresh folder using CHECKER_DIR for check_frozen.py and verdicts.jsonl, and AUDIT_DIR for terminal.py. Supply the extracted v2.2 parent folder, the paired witness, and the result of replaying that witness. Only standard-library Python and the two audit modules are used.

~~~bash
set -eo pipefail
python3 -IBS pair_terminal.py "$CHECKER_DIR" "$AUDIT_DIR" "$V22" "$CONTRAST_GZ" "$RESULTS_JSONL" | cmp - pair_terminal.json
~~~

This checks each final trial. It does not independently assess the branch selection threshold or all preceding trial costs.
