# When a low error cannot be certified

The [proof and independent construction](../limitscheck/README.md) give two streams with equal stored numerical summaries, including full key order, codes, residual covariance and D64 moments, and opposite nonzero attention outputs. Even their full value covariance agrees. At least one of the two relative errors of a common answer must reach 100%. A different aligned example needs at least 3/29 in real arithmetic. A source identifier distinguishes files. It does not supply missing numerical information to a summary-only algorithm. These findings are specific to this summary.

The main benchmark behaves differently. Its moment matrices have full rank on the distinct keys. The [integer decoder](../rankcheck/README.md) and [second reconstruction](../rank/README.md) check that distinction. Do not attach these stress cases to the benchmark denominator.

## Escalating the information available

We tested optional records that are computed and checked from the original rows during preparation. The cap of 64 additional bytes per stream, including the tag, is my experimental choice. It excludes the keys, multiplicities, codes, index, original moments and working storage. Each route is separate from the originally frozen proof policy.

1. A nine-byte per-coordinate extremum choice helped 10 of 14 refusals among the initial 20 cases. Six other cases already had answers. Interior values and a mixture of extremes defeat this rule.
2. Exact totals at identical scalar keys can be much smaller than the physical value array. A mixed-radix choice among possible totals resolved the original 20. Four shifted-key cases then required extra evidence. The [axis construction](anchors.py) brought the first 24 through, with ten further opposite-target cases withheld.
3. Sparse exact totals returned all 34 controls. They returned 18 of the 36 subsequent width cases. Factoring repeated directions returned all 36 width cases and 21 of the 36 subsequent multi-pattern cases.
4. The signed key-mean dictionary in [dictionary.py](dictionary.py) reuses the known multiplicities. It requires integral means for that encoding, otherwise it can keep an earlier exact format. This returned all 106 then-known controls and 24 of 36 new queries. The 12 withheld calls required 74, 82, 114 or 170 bytes with these encodings. The uncapped comparator resolved all 36. Preserve this original [locked outcome](final64/summary.json).

Later the [conditional coding experiment](../condition/README.md) used the existing bins to recover all 12 retrospectively. Its [separate check](../conditioncheck/README.md) delivered 102 of 108 new nonzero calls plus all 36 zero controls, with six HOLDs. Neither optional cap qualified on any of the original 168 presentations. This is a selective recovery method for highly structured data. More general application needs separate evidence.

## Two reproducible examples

Run `python3 -IBS rescue.py demo` from the package root. The first case recovers its primary refusal with 19 bytes. The second case stores the one-byte unavailable marker and still withholds the answer. That marker reports no delivered result. The exact input, proof and [expected summaries](../integration/rescue_demo.jsonl) are included. For the latter cases the receiver is allowed exact key totals, and checks independently rounded interval endpoints before delivery. It preserves the primary answer where one already exists.

```sh
python3 -IBS rescue.py check integration/recovered_input.json integration/recovered_proof.json
python3 -IBS rescue.py check integration/withheld_input.json integration/withheld_proof.json
python3 -IBS replay.py --limits
python3 -IBS replay.py --storage
```

The first replay suite covers the initial families, auxiliary formats and original final panel. The second covers the two exact decoders, conditional claims and their new stress test. `rescue.py` deliberately keeps the older record format. Never apply a packet chosen for another stream. A parseable packet with the correct total can still describe the wrong physical source. The [mispaired control](../condition/pairing.json) demonstrates the consequence.
