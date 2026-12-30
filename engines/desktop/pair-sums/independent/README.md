# Independent dense oracle for Lantern mixed synthetic attention

The oracle reconstructs every frozen query, computes attention directly, and scores the final BF16 words using the exact closed 10% relative Euclidean criterion. The calculation is independent of the mixed-feature dictionary, fitted features, pairing, compressed proofs and output labels. It deliberately reads every raw value for validation and must stay separate from any claimed compressed path.

## Run

From a review directory containing this folder and the original Astra ZIP under `drive/`, choose new output paths.

```sh
python3 -IBS independent/oracle.py --sources drive --out baseline-new
python3 -IBS independent/oracle.py --sources drive --out candidate-new --candidates candidates.jsonl
```

A directory containing unpacked `v22/` and `v23/` also works with `--sources`. Required input byte hashes are pinned. The checker uses the Python standard library only and imports no archived modules. It creates a new output directory, refuses to reuse one and never updates the input files. No model, GPU, network, compilation or installation is required.

Each candidate JSONL line has three fields. Extra fields are ignored.

- `"key"` identifies a query as a six-item array. Main keys are `[route,family,prefix,draw,radius,gain]`, where the route is `initial`, `plain` or `two_cell`. Sensitivity keys are `[order,row_seed,512,draw,radius,gain]` with order `original` or `permuted`.
- `"hex"` supplies all 64 final BF16 words as 256 lowercase hexadecimal digits, high byte first per word.
- `"variant"` is an optional name for comparing methods. The default name is `default`. Duplicate identity and variant pairs are rejected.

For a subset, the oracle evaluates only the supplied candidates against independent dense targets while always auditing the complete baseline. `--require-full` additionally requires every identity per variant and exact equality of candidate words across both orders. A completed run validates input integrity and writes verdicts. Successful process exit alone does not establish accurate candidates. Read the status counts in `receipt.json` and individual `PASS`, `FAIL` and `HOLD` records in `checked.jsonl`.

Additional synthetic streams are optional. Supply `--seeds seeds.json` with a JSON array like the following.

```json
[{"family":"signed","row_seed":167977,"query_offset":28117,"shuffle_seed":79001}]
```

Each item uses a distinct row seed and the initial-style 512-row generator, with family `coherent`, `signed` or `paired`. The query seed is 2209400 + 1000 × query_offset + 512. Each adds 72 synthetic queries in two orders. Supplied extensions have no earlier archived answers to compare.

## Scope and derivation

The CPU reference reimplements the published RNG recipe in Python, preserving discarded draws. It verifies the initial and transfer latent hashes, computes each 64-dimensional Walsh wire explicitly from parity, and checks the dot product against the latent inner product. A score is an integer tick divided by 256. The first two rows of the two-cell stream have multiplicity 256. It independently computes the original D64 scalar approximation on each row from the public polynomial coefficients, sums the vectors without packed lanes and rounds by comparing exact distances to neighboring BF16 values, with ties to even. This reproduces all 2,304 archived D64 vectors. The source data, CPython RNG and polynomial coefficients are shared dependencies.

For dense attention, shift by the maximum score. The shifted weight is exp(−x) with 0 ≤ x ≤ 6. Sum the positive Taylor series for exp(x) exactly through degree 120. The omitted tail lies between zero and term 121 times 122/116, since subsequent ratios are at most 6/122. Invert the endpoints and scale by 2¹⁹², taking the lower floor and upper ceiling. For all 1,537 possible grid gaps, the enclosed weight width is at most one scaled integer unit.

Take D as the multiplicity-weighted sum of the lower weights, Δ as the sum of their widths, and N as the value-weighted vector using those lower weights. Then the exact denominator lies between D and D+Δ. The magnitude of the coordinate correction to N is at most 16Δ since every raw value is in [−16,16]. When each equal-score group sums exactly to zero, the numerator is zero. For an output z = Z/2¹³³, compare the exact quantity 100 ‖2¹³³ N − 16 D Z‖² with ‖2¹³³ N‖², accounting for the uncertainties in N and D on both sides. The common positive denominator cancels. The verdict is PASS if the worst left side is at most the best lower bound on the right. FAIL requires a strict separation in the opposite direction. Otherwise the result is HOLD. For an exact zero target only a zero return passes. All decisions use integer arithmetic. Reported error intervals are outward multiples of 10⁻¹⁵ in relative units, with null endpoints when the ratio is undefined.

The original votes are compared only after computing the dense decisions. The main result is 1,343 accurate accepted records, 335 accurate deferrals and 50 wrong deferrals. The separate 288-query sensitivity check gives 255 accurate and 33 wrong in both orders. The two orders are repeated observations of the same queries. Every frozen interval width is 10⁻¹⁵. Twenty controls cover exact boundaries, one-word perturbations, zero and nonzero targets, nonfinite values, rounding and candidate linkage. The numerical reference supplies no proof of query-time memory traffic or of real-model accuracy.
