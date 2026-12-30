# V72.3-Audit fallback arithmetic

Checked in the Cloud Linux CPU workspace with CPython 3.12.14 and the standard library. To reproduce from the enclosing audit directory, put the pinned archives in `drive` and run

```sh
python3 -B -m unittest discover -s checks/second -v
python3 -IB checks/second/check_budget.py drive | cmp - checks/second/budget_receipt.json
```

The checker verifies both archive digests and all top-level SHA256SUMS entries, compares the two Build 5 headers and reads the CTH and JAG V72.3-Audit streams independently. The receipt lists matching metrics once. The two streams contain 15 corresponding cases, with 960 coordinates per device. The code is specialized to the observed positive budgets and normal, nonzero BF16 range.

## Interpretation

The V72.3 auditor's lines 1609–1615 store the GPU delivered-vector lower norm under `h_norm_lo`. All 15 per device fail the GPU inequality even with an exact product of 11 and the logged error bound. Lines 2284–2286 supply zeros for representation and omitted-row terms, set the CPU relative tolerance to 0.1 and enable all repairs. Lines 2313–2329 log the fallback disposition and words.

Build 5 header lines 344–419, 1075–1114 and 1736–1757 specify the nonzero conversion and threshold checks. Exact dyadic arithmetic confirms nearest-even BF16 delivery, the output-charge inequality and the threshold for the sum of the recorded components. A second calculation uses directed sums, adjacent binary64 products and the guarded square inequality to find a norm bound. It matches all logged output charges and yields a conservative CPU comparison on every pair. The CPU total and lower norm in the receipt are independent calculations. The streams do not log those two scalars.

The maximum conversion movement relative to the delivered norm is 0.223854% at T8196 L00 head 3. It measures only the difference between the logged nominal and delivered vectors. Neither the weight nor the arithmetic charge can be validated from these vectors. One synthetic test illustrates how reducing a supplied weight charge can leave the comparison unchanged. No Q/K/V data or interval witnesses enter this check. It cannot establish the original run's outcomes or the accuracy of attention against the true reference.
